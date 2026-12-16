// SW-ORC native twin checker (MCORE-54): C++ / Coal port of mcore_orc.twin's hot loop.
//
// Ported one to one from 02-design/orc/mcore_orc: validator.sample_path, validator.Twin.placed_moving / _check_pose /
// check_path / pose_ok, kinematics.fk_frames / flange / tcp, selfcol.SelfCheck._check and planner.rrt_connect.
// Python stays the source of the configuration: the rule table, the named allowances and all meshes are built from
// the live `Twin` object by checker.py and passed in. The Python checker remains the reference.
//
// One deliberate difference, in the stricter direction: when a moving body is in contact (d <= 0) with a static body,
// the designed-seat excuse applies only if EVERY contacting triangle is a seat face (Python looks at one of them).
#include <coal/BVH/BVH_model.h>
#include <coal/collision.h>
#include <coal/distance.h>
#include <pybind11/eigen.h>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <thread>
#include <utility>
#include <vector>

namespace py = pybind11;
using Mat4 = Eigen::Matrix4d;
using Vec3 = Eigen::Vector3d;
using Verts = Eigen::Matrix<double, Eigen::Dynamic, 3, Eigen::RowMajor>;
using Faces = Eigen::Matrix<std::int64_t, Eigen::Dynamic, 3, Eigen::RowMajor>;
using Q = std::array<double, 6>;
using Mesh = coal::BVHModel<coal::OBBRSS>;

static const double PI = 3.14159265358979323846;
static const double D2R = PI / 180;
static const double INF = std::numeric_limits<double>::infinity();

// Python round(x, n): correctly rounded on the exact binary value (glibc and Apple libc print the same way).
static double pyround(double x, int n) {
  if (!std::isfinite(x)) return x;
  char buf[64];
  std::snprintf(buf, sizeof buf, "%.*f", n, x);
  return std::strtod(buf, nullptr);
}

enum Status { OK = 0, AMBER = 1, RED = 2 };
enum Kind { STATIC = 0, WALLS = 1, DECK = 2, SELF = 3 };
enum BodyKind { LINK = 0, TOOL = 1, WAFER = 2 };
// self-check body slots: 0..6 links, then tool-fork, tool-none, tool-docking, fork-neck, fork-tines, wafer
enum { N_LINKS = 7, N_SELF = 13 };

struct Moving {
  int kind;
  std::shared_ptr<Mesh> geom, fine;
  Verts local;
  double dev;
};
struct Static {
  std::shared_ptr<Mesh> geom;
  std::vector<std::uint8_t> seat;
  double dev;
};
struct SelfBody {
  std::shared_ptr<Mesh> geom, hull, coarse;
  Verts hullv;
  double dev = 0, cdev = 0;
};

struct Model {
  Mat4 mount;
  std::array<Mat4, 6> fixed;
  std::array<Vec3, 6> axes;
  double flange_z, deck_z_m, fork_crank;
  Q q_lo, q_hi;                  // rad
  std::array<Vec3, 3> t_tcp;     // fork, none, docking
  std::vector<Moving> moving;    // link1..link6, tool-fork, tool-none, tool-docking, fork-neck, fork-tines, wafer
  std::vector<Static> statics;
  std::array<SelfBody, N_LINKS> links;
};

struct Contact {  // a named scoped allowance (simulation only), see validator._structure_rule
  std::vector<std::pair<Q, Q>> legs;
  std::vector<Q> anchors;
  double near_deg = 0;
  bool anchor_is_leg = false, handoff = false;
};

struct Ctx {  // everything that is constant along one path
  int tool = 1;  // 0 fork, 1 none, 2 docking
  bool wafer = false;
  int contact_ok = 0;  // 0 none, 1 seat, 2 tool
  std::vector<std::uint8_t> absent, own, structure;
  std::vector<Mat4> tf;
  std::vector<Vec3> lo, hi;
  std::vector<std::vector<double>> rule;               // [moving][static]; NaN = pair not checked
  std::vector<std::vector<std::vector<int>>> scoped;   // [moving][static] -> contact indices
  std::vector<Contact> contacts;
  double near_limit = 0;  // largest structure rule
  bool prune = true;      // stop distance queries early where the result cannot change (false: plain port)
  double wx0, wx1, wy0, wy1, roof_z, deck_z;
  double arm_walls, arm_deck, joint_margin;
  std::vector<std::pair<int, int>> allowed;            // self pairs under a named allowance
  std::map<std::pair<int, int>, double> floors;
};

struct Pair {
  int a, kind, b, face;
  double dist, rule;
  int status;
  bool bound;
};

static Mat4 transform_of(const Vec3 &axis, double q) {
  Vec3 a = axis / axis.norm();
  Eigen::Matrix3d k;
  k << 0, -a[2], a[1], a[2], 0, -a[0], -a[1], a[0], 0;
  Mat4 m = Mat4::Identity();
  m.block<3, 3>(0, 0) = Eigen::Matrix3d::Identity() + std::sin(q) * k + (1 - std::cos(q)) * k * k;
  return m;
}

static std::array<Mat4, 7> fk(const Model &M, const Q &q) {  // q in rad
  std::array<Mat4, 7> fr;
  fr[0] = M.mount;
  for (int i = 0; i < 6; ++i) fr[i + 1] = fr[i] * M.fixed[i] * transform_of(M.axes[i], q[i]);
  return fr;
}

static Mat4 flange_of(const Model &M, const std::array<Mat4, 7> &fr) {
  Mat4 t = Mat4::Identity();
  t(2, 3) = M.flange_z;
  return fr[6] * t;
}

static Vec3 tcp_of(const Model &M, const Mat4 &fl, int tool) {
  return fl.block<3, 3>(0, 0) * M.t_tcp[tool] + fl.block<3, 1>(0, 3);
}

static Q to_rad(const Q &d) {
  Q r;
  for (int i = 0; i < 6; ++i) r[i] = d[i] * D2R;
  return r;
}

static std::vector<Q> sample_path(const Model &M, const std::vector<Q> &path, int tool, double step_mm) {
  if (path.empty()) throw std::invalid_argument("empty path");
  std::vector<Q> out{path[0]};
  for (size_t s = 0; s + 1 < path.size(); ++s) {
    Q qa = to_rad(path[s]), qb = to_rad(path[s + 1]);
    Vec3 pa = tcp_of(M, flange_of(M, fk(M, qa)), tool), pb = tcp_of(M, flange_of(M, fk(M, qb)), tool);
    double la = (pb - pa).norm() * 1000.0, ja = 0;
    for (int i = 0; i < 6; ++i) ja = std::max(ja, std::abs(qb[i] - qa[i]));
    ja /= D2R;
    long n = std::max(1L, static_cast<long>(std::ceil(std::max(la / step_mm, ja / 1.0))));
    for (long i = 1; i <= n; ++i) {
      Q q;
      for (int j = 0; j < 6; ++j) q[j] = pyround((qa[j] + (qb[j] - qa[j]) * i / n) / D2R, 3);
      out.push_back(q);
    }
  }
  return out;
}

struct Placed {
  int body;
  Mat4 m;
};

static std::vector<Placed> placed_moving(const Model &M, const std::array<Mat4, 7> &fr, int tool, bool wafer) {
  std::vector<Placed> out;
  out.reserve(10);
  Mat4 off = Mat4::Identity();
  off(2, 3) = M.deck_z_m;
  for (int i = 1; i <= 6; ++i) {
    Mat4 m = off * fr[i];
    m.block<3, 1>(0, 3) *= 1000.0;
    out.push_back({i - 1, m});
  }
  Mat4 f = flange_of(M, fr);
  Mat4 fl = off * f;
  fl.block<3, 1>(0, 3) *= 1000.0;
  out.push_back({6 + tool, fl});
  if (tool == 0) {
    out.push_back({9, fl});
    Vec3 tcp = tcp_of(M, f, 0);
    double heading = std::atan2(f(1, 2), f(0, 2)) - M.fork_crank;
    Vec3 yp(std::cos(heading), std::sin(heading), 0.0), zp(0, 0, 1.0);
    Mat4 mp = Mat4::Identity();
    mp.block<3, 1>(0, 0) = yp.cross(zp);
    mp.block<3, 1>(0, 1) = yp;
    mp.block<3, 1>(0, 2) = zp;
    mp.block<3, 1>(0, 3) = tcp * 1000.0 + Vec3(0, 0, M.deck_z_m * 1000.0);
    out.push_back({10, mp});
    if (wafer) out.push_back({11, mp});
  }
  return out;
}

static coal::Transform3s tf_of(const Mat4 &m) {
  return coal::Transform3s(Eigen::Matrix3d(m.block<3, 3>(0, 0)), Vec3(m.block<3, 1>(0, 3)));
}

struct World {
  Verts w;
  Vec3 lo, hi;
};
static World world(const Verts &local, const Mat4 &m) {
  World o;
  o.w.noalias() = local * m.block<3, 3>(0, 0).transpose();
  o.w.rowwise() += m.block<3, 1>(0, 3).transpose();
  o.lo = o.w.colwise().minCoeff().transpose();
  o.hi = o.w.colwise().maxCoeff().transpose();
  return o;
}

static double box_gap(const Vec3 &alo, const Vec3 &ahi, const Vec3 &blo, const Vec3 &bhi) {
  return (alo - bhi).cwiseMax(blo - ahi).cwiseMax(0.0).norm();
}

// `limit` is an upper bound of interest: Coal starts from it and prunes every branch that cannot go below it, and
// returns `limit` when the true distance is not smaller. With limit = inf this is the plain distance.
static double mesh_distance(const Mesh *a, const coal::Transform3s &ta, const Mesh *b, const coal::Transform3s &tb,
                            coal::DistanceResult &res, double limit = INF) {
  coal::DistanceRequest req(false, false);
  res.clear();
  if (limit < INF) res.min_distance = limit;
  return coal::distance(a, ta, b, tb, req, res);
}

static bool on_leg(const Q &q, const Q &inner, const Q &outer, double tol = 0.05) {
  double dv = 0, dd = 0;
  for (int i = 0; i < 6; ++i) {
    double d = outer[i] - inner[i];
    dv += (q[i] - inner[i]) * d;
    dd += d * d;
  }
  double t = dv / dd;
  if (t < -1e-6 || t > 1 + 1e-6) return false;
  double worst = 0;
  for (int i = 0; i < 6; ++i) worst = std::max(worst, std::abs(q[i] - inner[i] - t * (outer[i] - inner[i])));
  return worst <= tol;
}

static bool excused(const Ctx &c, const std::vector<int> &ids, const Q &q) {
  for (int id : ids) {
    const Contact &k = c.contacts[id];
    for (const auto &leg : k.legs)
      if (on_leg(q, leg.first, leg.second)) return true;
    if (k.anchor_is_leg) continue;
    if (k.handoff) return true;
    for (const Q &a : k.anchors) {
      double m = 0;
      for (int i = 0; i < 6; ++i) m = std::max(m, std::abs(a[i] - q[i]));
      if (m <= k.near_deg) return true;
    }
  }
  return false;
}

static double joint_margin(const Model &M, const Q &q_deg) {
  double m = INF;
  for (int i = 0; i < 6; ++i) {
    double r = q_deg[i] * D2R;
    m = std::min(m, std::min(r - M.q_lo[i], M.q_hi[i] - r));
  }
  return m / D2R;
}

// Best (smallest) reported distance per pair over the poses checked so far; lets check_path stop a query early when
// the pose cannot change the path's minimum for that pair. A pair's status only worsens as its distance falls, so
// skipping such a pose changes neither the reported minimum, its status, nor the first worst pose.
using Best = std::map<std::array<int, 3>, double>;
static double upper(const Best *best, int a, int kind, int b, double devs) {
  if (!best) return INF;
  auto it = best->find({a, kind, b});
  return it == best->end() ? INF : it->second + 0.005 + devs;  // 0.005: results are rounded to 0.01 mm
}

// ---------------------------------------------------------------- arm self-collision (selfcol.SelfCheck._check)
static bool self_check(const Model &M, const Ctx &c, const Q &q_deg, const std::array<Mat4, 7> &fr,
                       const std::vector<Placed> &placed, double margin, bool first_failure, std::vector<Pair> *out,
                       const Best *best = nullptr) {
  struct Obj {
    const Mesh *geom = nullptr, *hull = nullptr, *coarse = nullptr;
    coal::Transform3s tf;
    Vec3 lo, hi;
    double dev = 0, cdev = 0;
  };
  (void)q_deg;
  std::array<Obj, N_SELF> o;
  Mat4 off = Mat4::Identity();
  off(2, 3) = M.deck_z_m;
  for (int i = 0; i < N_LINKS; ++i) {
    Mat4 m = off * fr[i];
    m.block<3, 1>(0, 3) *= 1000.0;
    const SelfBody &s = M.links[i];
    World w = world(s.hullv, m);
    o[i] = {s.geom.get(), s.hull.get(), s.coarse.get(), tf_of(m), w.lo, w.hi, s.dev, s.cdev};
  }
  for (const Placed &p : placed) {
    if (p.body < 6) continue;
    const Moving &b = M.moving[p.body];
    World w = world(b.local, p.m);
    o[N_LINKS + p.body - 6] = {b.geom.get(), b.geom.get(), nullptr, tf_of(p.m), w.lo, w.hi, b.dev, 0};
  }
  bool all_ok = true;
  coal::DistanceResult res;
  auto one = [&](int a, int b) -> bool {  // false = stop
    const Obj &A = o[a], &B = o[b];
    bool near = a < N_LINKS && b < N_LINKS && b - a == 2;
    double base = near ? 0.0 : 5.0;  // NEAR_RULE_MM, SELF_RULE_MM
    double rule = base + margin;
    auto emit = [&](double d, int status, bool bound) {
      if (out) out->push_back({a, SELF, b, -1, pyround(d, 2), base, status, bound});
    };
    double gd = box_gap(A.lo, A.hi, B.lo, B.hi);
    if (gd > rule + A.dev + B.dev + 1.0) return emit(gd, OK, true), true;
    bool allowed = std::find(c.allowed.begin(), c.allowed.end(), std::make_pair(a, b)) != c.allowed.end();
    if (allowed) return emit(gd, OK, true), true;
    // Each stage only has to run far enough to answer its own question: "clear of the rule?" and, on a path,
    // "below this pair's best so far?" (best == nullptr and out != nullptr: a full report, never cut short).
    double u = upper(best, a, SELF, b, 0.0);
    bool cut = c.prune && (best || !out);
    auto stage = [&](double devs) { return cut ? std::max(out ? u + devs : -INF, rule + devs + 1e-9) : INF; };
    double limit = stage(A.dev + B.dev);
    double hd = mesh_distance(A.hull, A.tf, B.hull, B.tf, res, limit);
    if (limit < INF && hd >= limit) return true;  // clear of the rule, and no new minimum
    if (hd > rule + A.dev + B.dev) return emit(hd, OK, true), true;
    if (A.coarse || B.coarse) {
      double cda = A.coarse ? A.cdev : A.dev, cdb = B.coarse ? B.cdev : B.dev;
      limit = stage(cda + cdb);
      double cd = mesh_distance(A.coarse ? A.coarse : A.geom, A.tf, B.coarse ? B.coarse : B.geom, B.tf, res, limit);
      if (limit < INF && cd >= limit) return true;
      if (cd - cda - cdb > rule) return emit(cd - cda - cdb, OK, true), true;
    }
    double exact = u + A.dev + B.dev;
    if (gd >= exact) return true;
    double d = mesh_distance(A.geom, A.tf, B.geom, B.tf, res, exact);
    if (d >= exact) return true;
    double dc = d <= 0 ? std::min(d, 0.0) : d - A.dev - B.dev;
    int status = dc <= 0 ? RED : (dc < rule ? AMBER : OK);
    if (near && margin == 0.0 && dc > 0) status = OK;
    auto fl = c.floors.find({a, b});
    if (fl != c.floors.end() && status == AMBER && dc >= fl->second + margin) status = OK;
    emit(dc, status, false);
    if (status != OK) {
      all_ok = false;
      if (first_failure) return false;
    }
    return true;
  };
  for (int a = 0; a < N_LINKS; ++a)
    for (int b = a + 2; b < N_LINKS; ++b)
      if (!one(a, b)) return false;
  for (int t = N_LINKS; t < N_SELF; ++t) {
    if (!o[t].geom) continue;
    for (int ln = 0; ln < N_LINKS; ++ln) {
      if (t < N_LINKS + 3 && ln == 6) continue;  // the changer is mounted on link6
      if (!one(ln, t)) return false;
    }
  }
  return all_ok;
}

// ---------------------------------------------------------------- check_pose
struct Pose {
  std::vector<Pair> pairs;  // in the Python insertion order, then sorted like res.min_by_pair
  int status = OK;
  double jm = 180;
};

static bool all_contacts_are_seat(const Mesh *a, const coal::Transform3s &ta, const Static &sb,
                                  const coal::Transform3s &tb, int &face, bool every) {
  // every = false: the seat answer is not used, one contact is enough to name the part
  coal::CollisionRequest req(coal::CONTACT, every ? sb.seat.size() : 1);
  coal::CollisionResult res;
  coal::collide(a, ta, sb.geom.get(), tb, req, res);
  if (!res.numContacts()) return face >= 0 && sb.seat[face];
  bool all = true;
  for (size_t i = 0; i < res.numContacts(); ++i) {
    int b2 = res.getContact(i).b2;
    bool ok = b2 >= 0 && b2 < static_cast<int>(sb.seat.size()) && sb.seat[b2];
    if (i == 0 || (all && !ok)) face = b2;  // report a non-seat triangle if there is one
    all = all && ok;
  }
  return all;
}

static Pose check_pose(const Model &M, const Ctx &c, const Q &q, const Best *best = nullptr) {
  Pose res;
  res.jm = joint_margin(M, q);
  std::array<Mat4, 7> fr = fk(M, to_rad(q));
  std::vector<Placed> placed = placed_moving(M, fr, c.tool, c.wafer);
  const int ns = static_cast<int>(M.statics.size());
  coal::DistanceResult dres;
  for (const Placed &p : placed) {
    const Moving &body = M.moving[p.body];
    World w = world(body.local, p.m);
    coal::Transform3s tf = tf_of(p.m);
    for (int i = 0; i < ns; ++i) {
      if (c.absent[i]) continue;
      double gap = box_gap(w.lo, w.hi, c.lo[i], c.hi[i]);
      if (c.structure[i] && gap > c.near_limit + 25.0) continue;
      double rule = c.rule[p.body][i];
      if (std::isnan(rule)) continue;
      if (!c.scoped[p.body][i].empty() && excused(c, c.scoped[p.body][i], q)) continue;
      if (gap > rule + 25.0) {
        res.pairs.push_back({p.body, STATIC, i, -1, pyround(gap, 2), rule, OK, true});
        continue;
      }
      const Static &sb = M.statics[i];
      coal::Transform3s stf = tf_of(c.tf[i]);
      bool seat_body = p.body == 11 || p.body == 10 || p.body == 9;  // wafer, fork-tines, fork-neck
      bool in_tool = p.body == 7 || p.body == 8;                     // tool-none, tool-docking
      // A designed-seat excuse depends on which triangle is closest, not only on the distance: never prune those.
      bool excusable = c.own[i] && c.contact_ok && body.kind != LINK && (seat_body || (c.contact_ok == 2 && in_tool));
      double u = excusable ? INF : upper(best, p.body, STATIC, i, sb.dev + body.dev);
      // For a link the hull value is also what decides whether the point model is used, so keep that exact too.
      double first = body.fine ? std::max(u, rule + sb.dev) : u;
      if (gap >= first) continue;
      double d = mesh_distance(body.geom.get(), tf, sb.geom.get(), stf, dres, first);
      if (body.fine && d - sb.dev < rule) d = mesh_distance(body.fine.get(), tf, sb.geom.get(), stf, dres, u);
      if (d >= u) continue;
      int nf = static_cast<int>(sb.seat.size());
      int face = dres.b2 >= 0 && dres.b2 < nf ? dres.b2 : -1;
      bool seat = face >= 0 && sb.seat[face];
      double dc = d - sb.dev - body.dev;
      if (d <= 0) {
        dc = std::min(dc, 0.0);
        // already recorded this deep: naming the triangle again cannot change the path result
        if (!excusable && best) {
          auto it = best->find({p.body, STATIC, i});
          if (it != best->end() && it->second <= pyround(dc, 2)) continue;
        }
        seat = all_contacts_are_seat(body.fine ? body.fine.get() : body.geom.get(), tf, sb, stf, face, excusable);
      }
      if (excusable && ((seat && seat_body) || (c.contact_ok == 2 && in_tool)))
        rule = -INF;
      int status = dc <= 0 && rule > -1e8 ? RED : (dc < rule ? AMBER : OK);
      res.pairs.push_back({p.body, STATIC, i, face, pyround(dc, 2), rule, status, false});
    }
    double dw = std::min({w.lo[0] - c.wx0, c.wx1 - w.hi[0], w.lo[1] - c.wy0, c.wy1 - w.hi[1], c.roof_z - w.hi[2]});
    res.pairs.push_back({p.body, WALLS, 0, -1, pyround(dw, 2), c.arm_walls,
                         dw >= c.arm_walls ? OK : (dw <= 0 ? RED : AMBER), false});
    if (body.kind == LINK && p.body != 0) {
      double dd = w.lo[2] - c.deck_z;
      res.pairs.push_back({p.body, DECK, 0, -1, pyround(dd, 2), c.arm_deck,
                           dd >= c.arm_deck ? OK : (dd <= 0 ? RED : AMBER), false});
    }
  }
  self_check(M, c, q, fr, placed, 0.0, false, &res.pairs, best);
  auto slack = [](const Pair &p) { return p.dist - (p.rule > -1e9 ? p.rule : 0); };
  std::stable_sort(res.pairs.begin(), res.pairs.end(),
                   [&](const Pair &x, const Pair &y) { return slack(x) < slack(y); });
  for (const Pair &p : res.pairs) res.status = std::max(res.status, p.status);
  if (res.jm < c.joint_margin) res.status = std::max(res.status, static_cast<int>(AMBER));
  return res;
}

// ---------------------------------------------------------------- check_path
struct PathAgg {
  std::vector<Pair> pairs;  // insertion order
  std::map<std::array<int, 4>, size_t> index;
  Best best;
  double jm = 180, worst_jm = 180;
  int worst = -1;
  void add(const Pair &p) {
    auto [b, fresh] = best.try_emplace({p.a, p.kind, p.kind == STATIC || p.kind == SELF ? p.b : 0}, p.dist);
    if (!fresh) b->second = std::min(b->second, p.dist);
    std::array<int, 4> k{p.a, p.kind, p.kind == STATIC ? p.b : 0, p.kind == SELF ? p.b : 0};
    auto it = index.find(k);
    if (it == index.end()) {
      index.emplace(k, pairs.size());
      pairs.push_back(p);
      return;
    }
    Pair &old = pairs[it->second];
    if (p.status > old.status || (p.status == old.status && p.dist < old.dist)) old = p;
  }
  void pose(const Pose &c) {
    jm = std::min(jm, c.jm);
    for (const Pair &p : c.pairs) add(p);
    if (c.status > worst) worst = c.status, worst_jm = c.jm;
  }
};

static PathAgg check_path(const Model &M, const Ctx &c, const std::vector<Q> &samples, int threads, bool prune) {
  int n = static_cast<int>(samples.size());
  int t = std::max(1, std::min(threads, n));
  std::vector<PathAgg> parts(t);
  auto run = [&](int k) {  // contiguous chunks, merged in order: same result as one thread
    for (int i = n * k / t; i < n * (k + 1) / t; ++i) parts[k].pose(check_pose(M, c, samples[i], prune ? &parts[k].best : nullptr));
  };
  std::vector<std::thread> pool;
  for (int k = 1; k < t; ++k) pool.emplace_back(run, k);
  run(0);
  for (auto &th : pool) th.join();
  PathAgg out = std::move(parts[0]);
  for (int k = 1; k < t; ++k) {
    out.jm = std::min(out.jm, parts[k].jm);
    for (const Pair &p : parts[k].pairs) out.add(p);
    if (parts[k].worst > out.worst) out.worst = parts[k].worst, out.worst_jm = parts[k].worst_jm;
  }
  return out;
}

// ---------------------------------------------------------------- planner (pose_ok, edge check, RRT-Connect)
static bool closer_than(const Mesh *a, const coal::Transform3s &ta, const Mesh *b, const coal::Transform3s &tb,
                        double limit, bool prune) {
  coal::DistanceResult res;
  return mesh_distance(a, ta, b, tb, res, prune ? limit : INF) < limit;
}

static const double PLAN_MARGIN = 0.5;

// `c.rule` / `c.scoped` here are built without a hand-off segment (the planner never plans one).
static bool pose_ok(const Model &M, const Ctx &c, const Q &q) {
  if (joint_margin(M, q) < c.joint_margin) return false;
  std::array<Mat4, 7> fr = fk(M, to_rad(q));
  std::vector<Placed> placed = placed_moving(M, fr, c.tool, c.wafer);
  if (!self_check(M, c, q, fr, placed, PLAN_MARGIN, true, nullptr)) return false;
  const int ns = static_cast<int>(M.statics.size());
  for (const Placed &p : placed) {
    const Moving &body = M.moving[p.body];
    World w = world(body.local, p.m);
    if (std::min({w.lo[0] - c.wx0, c.wx1 - w.hi[0], w.lo[1] - c.wy0, c.wy1 - w.hi[1], c.roof_z - w.hi[2]}) <
        c.arm_walls + PLAN_MARGIN)
      return false;
    if (body.kind == LINK && p.body != 0 && w.lo[2] - c.deck_z < c.arm_deck + PLAN_MARGIN) return false;
    coal::Transform3s tf = tf_of(p.m);
    for (int i = 0; i < ns; ++i) {
      if (c.absent[i]) continue;
      double gap = box_gap(w.lo, w.hi, c.lo[i], c.hi[i]);
      if (c.structure[i] && gap > c.near_limit + PLAN_MARGIN + 1.0) continue;
      double rule = c.rule[p.body][i];
      if (std::isnan(rule)) continue;
      if (!c.scoped[p.body][i].empty() && excused(c, c.scoped[p.body][i], q)) continue;
      rule += PLAN_MARGIN;
      if (gap > rule + 1.0) continue;
      const Static &sb = M.statics[i];
      coal::Transform3s stf = tf_of(c.tf[i]);
      if (!closer_than(body.geom.get(), tf, sb.geom.get(), stf, rule + sb.dev, c.prune)) continue;
      if (body.fine && !closer_than(body.fine.get(), tf, sb.geom.get(), stf, rule + sb.dev, c.prune)) continue;
      return false;
    }
  }
  return true;
}

static bool edge_ok(const Model &M, const Ctx &c, const Q &a, const Q &b) {
  std::vector<Q> s = sample_path(M, {a, b}, c.tool, 4.0);
  for (size_t i = 1; i < s.size(); ++i)
    if (!pose_ok(M, c, s[i])) return false;
  return true;
}

// CPython's random.Random on a state taken from getstate(), so the paths match the Python planner sample for sample.
struct PyRandom {
  std::array<std::uint32_t, 624> mt;
  int index;
  std::uint32_t next() {
    if (index >= 624) {
      for (int k = 0; k < 624; ++k) {
        std::uint32_t y = (mt[k] & 0x80000000U) | (mt[(k + 1) % 624] & 0x7fffffffU);
        mt[k] = mt[(k + 397) % 624] ^ (y >> 1) ^ ((y & 1U) ? 0x9908b0dfU : 0U);
      }
      index = 0;
    }
    std::uint32_t y = mt[index++];
    y ^= y >> 11;
    y ^= (y << 7) & 0x9d2c5680U;
    y ^= (y << 15) & 0xefc60000U;
    y ^= y >> 18;
    return y;
  }
  double random() {
    std::uint32_t a = next() >> 5, b = next() >> 6;
    return (a * 67108864.0 + b) * (1.0 / 9007199254740992.0);
  }
  double uniform(double a, double b) { return a + (b - a) * random(); }
  int below(int n) {  // _randbelow_with_getrandbits
    int k = 0;
    while ((n >> k) != 0) ++k;
    int r = static_cast<int>(next() >> (32 - k));
    while (r >= n) r = static_cast<int>(next() >> (32 - k));
    return r;
  }
  std::pair<int, int> sample2(int n) {  // random.sample(range(n), 2)
    if (n <= 21) {
      std::vector<int> pool(n);
      for (int i = 0; i < n; ++i) pool[i] = i;
      int j = below(n), first = pool[j];
      pool[j] = pool[n - 1];
      return {first, pool[below(n - 1)]};
    }
    int a = below(n), b = below(n);
    while (b == a) b = below(n);
    return {a, b};
  }
};

static double norm6(const Q &a, const Q &b) {
  double s = 0;
  for (int i = 0; i < 6; ++i) s += (a[i] - b[i]) * (a[i] - b[i]);
  return std::sqrt(s);
}

static std::optional<std::vector<Q>> rrt_connect(const Model &M, const Ctx &c, const Q &start, const Q &goal,
                                                 PyRandom rng, int iters, double step) {
  struct Tree {
    std::vector<Q> q;
    std::vector<int> parent;
  };
  Tree A{{start}, {-1}}, B{{goal}, {-1}};
  Tree *a = &A, *b = &B;
  auto extend = [&](Tree &T, const Q &q) -> std::pair<int, bool> {
    int best = 0;
    double bd = INF;
    for (size_t i = 0; i < T.q.size(); ++i) {
      double d = norm6(T.q[i], q);
      if (d < bd) bd = d, best = static_cast<int>(i);
    }
    Q near = T.q[best];
    double dist = norm6(q, near);
    Q nw = q;
    if (dist > step)
      for (int j = 0; j < 6; ++j) nw[j] = near[j] + (q[j] - near[j]) * (step / dist);
    if (edge_ok(M, c, near, nw)) {
      T.q.push_back(nw);
      T.parent.push_back(best);
      return {static_cast<int>(T.q.size()) - 1, dist <= step};
    }
    return {-1, false};
  };
  Q lo, hi, blo, bhi;
  for (int j = 0; j < 6; ++j) {
    lo[j] = M.q_lo[j] / D2R + 10.0;  // MARGIN, the ICD-03 joint-margin rule
    hi[j] = M.q_hi[j] / D2R - 10.0;
    blo[j] = std::max(std::min(start[j], goal[j]) - 60.0, lo[j]);
    bhi[j] = std::min(std::max(start[j], goal[j]) + 60.0, hi[j]);
  }
  for (int k = 0; k < iters; ++k) {
    double u = rng.random();
    Q q;
    if (u < 0.1) {
      q = k % 2 == 0 ? goal : start;
    } else {
      const Q &l = u < 0.7 ? blo : lo, &h = u < 0.7 ? bhi : hi;
      for (int j = 0; j < 6; ++j) q[j] = rng.uniform(l[j], h[j]);
    }
    int ia = extend(*a, q).first;
    if (ia < 0) {
      std::swap(a, b);
      continue;
    }
    Q target = a->q[ia];
    while (true) {
      auto [ib, reached] = extend(*b, target);
      if (ib < 0) break;
      if (reached) {
        std::vector<Q> path;
        for (int i = ia; i != -1; i = a->parent[i]) path.push_back(a->q[i]);
        std::reverse(path.begin(), path.end());
        for (int i = ib; i != -1; i = b->parent[i]) path.push_back(b->q[i]);
        bool from_start = true;  // np.allclose(path[0], a0)
        for (int j = 0; j < 6; ++j)
          from_start = from_start && std::abs(path[0][j] - start[j]) <= 1e-8 + 1e-5 * std::abs(start[j]);
        if (!from_start) std::reverse(path.begin(), path.end());
        for (int r = 0; r < 60 && path.size() > 2; ++r) {  // shortcut smoothing
          auto [i, j] = rng.sample2(static_cast<int>(path.size()));
          if (i > j) std::swap(i, j);
          if (j - i < 2) continue;
          if (edge_ok(M, c, path[i], path[j])) path.erase(path.begin() + i + 1, path.begin() + j);
        }
        for (Q &p : path)
          for (double &v : p) v = pyround(v, 3);
        return path;
      }
    }
    std::swap(a, b);
  }
  return std::nullopt;
}

// ---------------------------------------------------------------- bindings
static std::shared_ptr<Mesh> make_mesh(const Verts &v, const Faces &f) {
  std::vector<coal::Vec3s> ps(v.rows());
  for (Eigen::Index i = 0; i < v.rows(); ++i) ps[i] = v.row(i).transpose();
  std::vector<coal::Triangle> ts;
  ts.reserve(f.rows());
  for (Eigen::Index i = 0; i < f.rows(); ++i) {
    for (int j = 0; j < 3; ++j)
      if (f(i, j) < 0 || f(i, j) >= v.rows()) throw std::out_of_range("face index outside the vertex array");
    ts.emplace_back(f(i, 0), f(i, 1), f(i, 2));
  }
  auto m = std::make_shared<Mesh>();
  m->beginModel(ts.size(), ps.size());
  m->addSubModel(ps, ts);
  if (m->endModel() != coal::BVH_OK) throw std::runtime_error("Coal could not build the BVH");
  return m;
}

PYBIND11_MODULE(_core, mod) {
  py::class_<Mesh, std::shared_ptr<Mesh>>(mod, "Mesh");
  mod.def("mesh", &make_mesh);

  py::class_<Moving>(mod, "Moving")
      .def(py::init([](int kind, std::shared_ptr<Mesh> g, std::shared_ptr<Mesh> fine, const Verts &local, double dev) {
        return Moving{kind, g, fine, local, dev};
      }), py::arg("kind"), py::arg("geom"), py::arg("fine").none(true), py::arg("local"), py::arg("dev"));
  py::class_<Static>(mod, "Static")
      .def(py::init([](std::shared_ptr<Mesh> g, std::vector<std::uint8_t> seat, double dev) {
        return Static{g, std::move(seat), dev};
      }));
  py::class_<SelfBody>(mod, "SelfBody")
      .def(py::init([](std::shared_ptr<Mesh> g, std::shared_ptr<Mesh> hull, std::shared_ptr<Mesh> coarse,
                       const Verts &hullv, double dev, double cdev) {
        return SelfBody{g, hull, coarse, hullv, dev, cdev};
      }), py::arg("geom"), py::arg("hull"), py::arg("coarse").none(true), py::arg("hullv"), py::arg("dev"),
           py::arg("cdev"));

  py::class_<Model>(mod, "Model")
      .def(py::init<>())
#define F(n) .def_readwrite(#n, &Model::n)
      F(mount) F(fixed) F(axes) F(flange_z) F(deck_z_m) F(fork_crank) F(q_lo) F(q_hi) F(t_tcp) F(moving) F(statics)
      F(links);
#undef F

  py::class_<Contact>(mod, "Contact")
      .def(py::init([](std::vector<std::pair<Q, Q>> legs, std::vector<Q> anchors, double near_deg, bool leg_anchor,
                       bool handoff) { return Contact{std::move(legs), std::move(anchors), near_deg, leg_anchor,
                                                      handoff}; }));
  py::class_<Ctx>(mod, "Ctx")
      .def(py::init<>())
#define F(n) .def_readwrite(#n, &Ctx::n)
      F(tool) F(wafer) F(contact_ok) F(absent) F(own) F(structure) F(tf) F(lo) F(hi) F(rule) F(scoped) F(contacts)
      F(near_limit) F(wx0) F(wx1) F(wy0) F(wy1) F(roof_z) F(deck_z) F(arm_walls) F(arm_deck) F(joint_margin)
      F(allowed) F(floors) F(prune);
#undef F

  auto rows = [](const std::vector<Pair> &ps) {
    py::list out;
    for (const Pair &p : ps) out.append(py::make_tuple(p.a, p.kind, p.b, p.face, p.dist, p.rule, p.status, p.bound));
    return out;
  };
  mod.def("sample_path", &sample_path);
  mod.def("check_pose", [rows](const Model &M, const Ctx &c, const Q &q) {
    Pose p = check_pose(M, c, q);
    return py::make_tuple(rows(p.pairs), p.jm);
  });
  mod.def("check_path", [rows](const Model &M, const Ctx &c, const std::vector<Q> &path, double step, int threads) {
    PathAgg a;
    size_t n;
    {
      py::gil_scoped_release release;
      std::vector<Q> s = sample_path(M, path, c.tool, step);
      n = s.size();
      a = check_path(M, c, s, threads, c.prune);
    }
    return py::make_tuple(rows(a.pairs), a.jm, a.worst_jm, n);
  });
  // one plain Coal distance query, for the engine-only benchmark against python-fcl
  mod.def("distance", [](const std::shared_ptr<Mesh> &a, const Mat4 &ta, const std::shared_ptr<Mesh> &b,
                         const Mat4 &tb) {
    coal::DistanceResult res;
    return mesh_distance(a.get(), tf_of(ta), b.get(), tf_of(tb), res);
  });
  mod.def("pose_ok", &pose_ok);
  mod.def("edge_ok", &edge_ok);
  mod.def("rrt_connect", [](const Model &M, const Ctx &c, const Q &a, const Q &b,
                            const std::array<std::uint32_t, 624> &state, int index, int iters, double step) {
    py::gil_scoped_release release;
    return rrt_connect(M, c, a, b, PyRandom{state, index}, iters, step);
  });
}
