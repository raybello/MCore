// SW-ORC native twin checker (MCORE-54): C++ / Coal port of mcore_orc.twin's hot loop.
//
// Ported one to one from 02-design/orc/mcore_orc: validator.sample_path, validator.Twin.placed_moving / _check_pose /
// check_path / pose_ok, kinematics.fk_frames / flange / tcp, selfcol.SelfCheck._check and planner.rrt_connect.
// Python stays the source of the configuration: the rule table, the named allowances and all meshes are built from
// the live `Twin` object by checker.py and passed in. The Python checker remains the reference.
//
// Seat contact: when a moving body is in contact (d <= 0) with a static body, the designed-seat excuse applies only if
// EVERY contacting triangle is a seat face (Python does the same since MCORE-249; before it looked at one of them).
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
#include <atomic>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <thread>
#include <unordered_map>
#include <utility>
#include <vector>

namespace py = pybind11;
using Mat4 = Eigen::Matrix4d;
using Vec3 = Eigen::Vector3d;
using Verts = Eigen::Matrix<double, Eigen::Dynamic, 3, Eigen::RowMajor>;
using Faces = Eigen::Matrix<std::int64_t, Eigen::Dynamic, 3, Eigen::RowMajor>;
using Planes = Eigen::Matrix<double, Eigen::Dynamic, 4, Eigen::RowMajor>;  // n.x + d <= 0 inside (Qhull)
using Q = std::array<double, 6>;
using Mesh = coal::BVHModel<coal::OBBRSS>;

static const double PI = 3.14159265358979323846;
static const double D2R = PI / 180;
static const double INF = std::numeric_limits<double>::infinity();

// Python round(x, n): correctly rounded on the exact binary value (glibc and Apple libc print the same way).
// Fast path: away from a decimal tie, round(x * 10^n) / 10^n is that same double (IEEE division is correctly
// rounded, and x * 10^n is within 1e-7 of its exact value for |x| < 1e9); near a tie, the exact decimal route.
static double pyround(double x, int n) {
  if (!std::isfinite(x)) return x;
  static const double P[] = {1.0, 10.0, 100.0, 1000.0, 10000.0};
  if (n >= 0 && n <= 4 && std::abs(x) < 1e9) {
    double y = x * P[n], f = y - std::floor(y);
    if (std::abs(f - 0.5) > 1e-6) {
      double r = std::floor(y + 0.5);
      return r == 0.0 ? std::copysign(0.0, x) : r / P[n];
    }
  }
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
  std::shared_ptr<Mesh> geom, fine, hull;
  Verts local;
  double dev;
  Planes planes;  // the convex hull used as a lower bound (a link's geom, a tool's hull); empty = none
};
struct Static {
  std::shared_ptr<Mesh> geom;
  std::vector<std::uint8_t> seat;  // per face: 0 none, 1 wafer seat, 2 fork seat too (MCORE-266, fork_seat_faces)
  double dev;
  Verts reps;  // one vertex per connected component, bench mm at articulation 0
  // A1 (MCORE-266, Twin.part_arrays): each part with its own tessellation bound (dev = their maximum); empty when
  // every part has dev
  std::vector<std::pair<std::shared_ptr<Mesh>, double>> parts;
};
struct SelfBody {
  std::shared_ptr<Mesh> geom, hull, coarse;
  Verts hullv;
  double dev = 0, cdev = 0;  // rigorous one-sided Hausdorff bounds (calcs/arm_link_hausdorff.py)
  Planes planes;  // of hull
  std::shared_ptr<Mesh> full;  // L1b: the full-resolution vendor mesh (deviation 0), null without the vendor cache
};

// L1b (MCORE-266, selfcol.REFINE_MM): an exact link distance below this on the decimated mesh is re-measured on the
// full-resolution vendor mesh. Same in Python (selfcol.refine_pair, Twin._vendor_distance).
static const double REFINE_MM = 30.0;

// MCORE-266 Step 0b (validator.inside_hull): Coal's mesh distance is surface to surface, so a body wholly inside a
// convex hull reads a positive hull distance. True if any point (bench frame, after `pm` if given) lies inside the
// hull `P` placed at `m`; the hull bound is then 0 and the exact models decide.
static bool inside_hull(const Planes &P, const Mat4 &m, const Verts &pts, const Mat4 *pm = nullptr) {
  if (P.rows() == 0 || pts.rows() == 0) return false;
  const Eigen::Matrix3d Rt = m.block<3, 3>(0, 0).transpose();
  const Vec3 t = m.block<3, 1>(0, 3);
  for (Eigen::Index k = 0; k < pts.rows(); ++k) {
    Vec3 w = pts.row(k).transpose();
    if (pm) w = pm->block<3, 3>(0, 0) * w + pm->block<3, 1>(0, 3);
    const Vec3 l = Rt * (w - t);
    bool in = true;
    for (Eigen::Index f = 0; f < P.rows() && in; ++f)
      in = P(f, 0) * l[0] + P(f, 1) * l[1] + P(f, 2) * l[2] + P(f, 3) <= 1e-9;
    if (in) return true;
  }
  return false;
}

struct Model {
  Mat4 mount;
  std::array<Mat4, 6> fixed;
  std::array<Vec3, 6> axes;
  double flange_z, deck_z_m, fork_crank;
  Eigen::Matrix3d r_fp = Eigen::Matrix3d::Identity();  // flange -> ARM-WEE paddle frame (kinematics.R_FLANGE_PADDLE)
  double tilt_cos_plan = -2.0;  // planner: cos(paddle tilt bound - plan margin) with a wafer; -2 = no bound
  // planner tracking buffer [deg] added to rules.joint_margin_deg (Twin.JOINT_PLAN_MARGIN_DEG; MCORE-268)
  double joint_plan_margin = 0.0;
  // planner margin [mm] on every rule (twin.yaml rules.plan_margin_mm, set from Twin.PLAN_MARGIN; MCORE-266 /
  // MCORE-273): NaN until the Python side sets it, so the planner never runs on a stale built-in value
  double plan_margin = std::numeric_limits<double>::quiet_NaN();
  // the planner's margin on the arm self check (MCORE-266, SW-ORC Q18): NaN = plan_margin. In plan mode the static
  // margin carries the tracking displacement, but the self pairs' need is per pair (the lever at the closest point)
  // and the whole-path check applies it; the RRT keeps the plain plan margin on self pairs
  double self_plan_margin = std::numeric_limits<double>::quiet_NaN();
  double refine_extra = 0.0;  // A1: per-part refinement only below rule + this (Twin.refine_extra)
  // the planner's per-pair self margin (Twin.self_margin_table), N_SELF x N_SELF in SELF_NAMES order; empty = the scalar
  std::vector<double> self_margins;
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
  std::vector<std::uint8_t> absent, own, structure, cradle;
  std::vector<std::vector<std::uint8_t>> cradle_seating;  // [moving][static]: designed fit at park
  bool has_cradle = false;
  Q park{}, park_exit{};
  Vec3 exit_flange = Vec3::Zero();
  double cradle_zone_mm = 0, cradle_fit_floor = 0, cradle_zone_floor = 0;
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
    // the paddle frame is rigid on the flange (MCORE-266 Step 0b; it was drawn level at the TCP)
    Mat4 mp = Mat4::Identity();
    mp.block<3, 3>(0, 0) = f.block<3, 3>(0, 0) * M.r_fp;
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

enum CradleZone { CZ_NONE = 0, CZ_APPROACH = 1, CZ_FIT = 2 };

static int cradle_zone_of(const Model &M, const Ctx &c, const Q &q, const std::array<Mat4, 7> &fr, bool &at_park) {
  at_park = false;
  if (!c.has_cradle) return CZ_NONE;
  double md = 0;
  for (int i = 0; i < 6; ++i) md = std::max(md, std::abs(q[i] - c.park[i]));
  if (md <= 0.5) {
    at_park = true;
    return CZ_FIT;
  }
  if (on_leg(q, c.park, c.park_exit, 0.05)) return CZ_FIT;
  if (std::abs(q[0] - c.park[0]) > 15.0) return CZ_NONE;
  Vec3 fl_mm = flange_of(M, fr).block<3, 1>(0, 3) * 1000.0;
  return (fl_mm - c.exit_flange).norm() <= c.cradle_zone_mm ? CZ_APPROACH : CZ_NONE;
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

// A1: a static distance less the body's largest part deviation, re-measured per part with each part's own bound
// below REFINE_MM (Twin.static_part_refine). Never below `dc`.
static double static_part_refine(const Mesh *g, const coal::Transform3s &tf, const Static &sb,
                                 const coal::Transform3s &stf, double dc, double extra) {
  if (!(dc > 0.0 && dc < REFINE_MM) || sb.parts.empty()) return dc;
  double best = INF;
  for (const auto &pp : sb.parts) {
    coal::DistanceResult r;
    best = std::min(best, mesh_distance(g, tf, pp.first.get(), stf, r, INF) - pp.second - extra);
  }
  return std::max(dc, best);
}

// The link's vendor distance to a static body (less both deviations), re-measured on the full mesh below REFINE_MM,
// then per static part (Twin._vendor_distance).
template <typename I>
static double refine_vendor(const SelfBody &vb, const coal::Transform3s &tf, const Static &sb,
                            const coal::Transform3s &stf, double dv, I &b2) {
  if (!vb.full || dv >= REFINE_MM) return static_part_refine(vb.geom.get(), tf, sb, stf, dv, vb.dev);
  coal::DistanceResult r;
  double d = mesh_distance(vb.full.get(), tf, sb.geom.get(), stf, r, INF) - sb.dev;
  b2 = static_cast<I>(r.b2);
  return static_part_refine(vb.full.get(), tf, sb, stf, d, 0.0);
}

// A self pair's exact distance on the full meshes where either body is a link with one (selfcol.refine_pair).
static double refine_self(const Mesh *fa, const Mesh *ga, double da, const coal::Transform3s &ta, const Mesh *fb,
                          const Mesh *gb, double db, const coal::Transform3s &tb, double dc) {
  if (dc >= REFINE_MM || (!fa && !fb)) return dc;
  coal::DistanceResult r;
  double d = mesh_distance(fa ? fa : ga, ta, fb ? fb : gb, tb, r, INF);
  return d <= 0 ? std::min(d, 0.0) : d - (fa ? 0.0 : da) - (fb ? 0.0 : db);
}

// ---------------------------------------------------------------- arm self-collision (selfcol.SelfCheck._check)
// `use_table`: the planner's per-pair margins (Model.self_margins) replace `margin` (pose_ok only). Near pairs
// (links i and i+2: selfcol.NEAR_PAIRS) are contact only, with no margin (coordinator 2026-12-22, N2).
static bool self_check(const Model &M, const Ctx &c, const Q &q_deg, const std::array<Mat4, 7> &fr,
                       const std::vector<Placed> &placed, double margin, bool first_failure, std::vector<Pair> *out,
                       const Best *best = nullptr, bool use_table = false) {
  struct Obj {
    const Mesh *geom = nullptr, *hull = nullptr, *coarse = nullptr, *full = nullptr;
    coal::Transform3s tf;
    Vec3 lo, hi;
    double dev = 0, cdev = 0;
    const Planes *planes = nullptr;
    Mat4 m = Mat4::Identity();
    Verts rep;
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
    o[i] = {s.geom.get(), s.hull.get(), s.coarse.get(), s.full.get(), tf_of(m), w.lo, w.hi, s.dev, s.cdev, &s.planes,
            m, w.w.topRows(1)};
  }
  for (const Placed &p : placed) {
    if (p.body < 6) continue;
    const Moving &b = M.moving[p.body];
    World w = world(b.local, p.m);
    o[N_LINKS + p.body - 6] = {b.geom.get(), b.hull ? b.hull.get() : b.geom.get(), nullptr, nullptr, tf_of(p.m), w.lo,
                               w.hi, b.dev, 0,
                               b.hull ? &b.planes : nullptr, p.m, w.w.topRows(1)};
  }
  bool all_ok = true;
  coal::DistanceResult res;
  auto one = [&](int a, int b) -> bool {  // false = stop
    const Obj &A = o[a], &B = o[b];
    bool near = a < N_LINKS && b < N_LINKS && b - a == 2;
    double base = near ? 0.0 : 5.0;  // NEAR_RULE_MM, SELF_RULE_MM
    const double m_ab = near ? 0.0
                             : (use_table && M.self_margins.size() == N_SELF * N_SELF ? M.self_margins[a * N_SELF + b]
                                                                                       : margin);
    double rule = base + m_ab;
    auto emit = [&](double d, int status, bool bound) {
      if (out) out->push_back({a, SELF, b, -1, pyround(d, 2), base, status, bound});
    };
    // bound rows are reported less both deviations: lower bounds of the exact value (MCORE-266)
    double gd = box_gap(A.lo, A.hi, B.lo, B.hi);
    if (gd > rule + A.dev + B.dev + 1.0) return emit(gd - A.dev - B.dev, OK, true), true;
    bool allowed = std::find(c.allowed.begin(), c.allowed.end(), std::make_pair(a, b)) != c.allowed.end();
    if (allowed) return emit(gd - A.dev - B.dev, OK, true), true;
    // Each stage only has to run far enough to answer its own question: "clear of the rule?" and, on a path,
    // "below this pair's best so far?" (best == nullptr and out != nullptr: a full report, never cut short).
    double u = upper(best, a, SELF, b, 0.0);
    bool cut = c.prune && (best || !out);
    auto stage = [&](double devs) { return cut ? std::max(out ? u + devs : -INF, rule + devs + 1e-9) : INF; };
    double limit = stage(A.dev + B.dev);
    double hd = mesh_distance(A.hull, A.tf, B.hull, B.tf, res, limit);
    if (hd > 0 && ((A.planes && inside_hull(*A.planes, A.m, B.rep)) || (B.planes && inside_hull(*B.planes, B.m, A.rep))))
      hd = 0.0;  // one hull inside the other: no bound (MCORE-266 0b)
    if (limit < INF && hd >= limit) return true;  // clear of the rule, and no new minimum
    if (hd > rule + A.dev + B.dev) return emit(hd - A.dev - B.dev, OK, true), true;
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
    dc = refine_self(A.full, A.geom, A.dev, A.tf, B.full, B.geom, B.dev, B.tf, dc);  // L1b
    int status = dc <= 0 ? RED : (dc < rule ? AMBER : OK);
    if (near && dc > 0) status = OK;  // contact only
    auto fl = c.floors.find({a, b});
    if (fl != c.floors.end() && status == AMBER && dc >= fl->second + m_ab) status = OK;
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
  bool seated = false;
};

// Returns the lowest seat level over the contacts: 0 = a non-seat triangle, 1 = wafer seat, 2 = fork seat (Static.seat).
static int all_contacts_are_seat(const Mesh *a, const coal::Transform3s &ta, const Static &sb,
                                 const coal::Transform3s &tb, int &face, bool every) {
  // every = false: the seat answer is not used, one contact is enough to name the part
  coal::CollisionRequest req(coal::CONTACT, every ? sb.seat.size() : 1);
  coal::CollisionResult res;
  coal::collide(a, ta, sb.geom.get(), tb, req, res);
  if (!res.numContacts()) return face >= 0 ? sb.seat[face] : 0;
  int all = 2;
  for (size_t i = 0; i < res.numContacts(); ++i) {
    int b2 = res.getContact(i).b2;
    int lv = b2 >= 0 && b2 < static_cast<int>(sb.seat.size()) ? sb.seat[b2] : 0;
    if (i == 0 || (all && !lv)) face = b2;  // report a non-seat triangle if there is one
    all = std::min(all, lv);
  }
  return all;
}

// MCORE-271: a link's distance to a static body once its check hull (point-model icospheres + vendor-mesh vertices,
// mcore_orc/twin/linkmodel.py) failed the rule: the point model and the vendor mesh are both measured; at the park
// cradle the vendor mesh alone decides (SW-ORC-R37 exact floor), elsewhere the smaller of the two. Returns the
// distance minus deviations; `face` = the static triangle of the deciding model. Same as Twin.link_value.
static double link_value(const Moving &body, const SelfBody &vb, const coal::Transform3s &tf, const Static &sb,
                         const coal::Transform3s &stf, bool is_cradle, int &face) {
  coal::DistanceResult rs, rv;
  double ds = mesh_distance(body.fine.get(), tf, sb.geom.get(), stf, rs, INF) - sb.dev;
  ds = static_part_refine(body.fine.get(), tf, sb, stf, ds, 0.0);  // A1
  double dv = mesh_distance(vb.geom.get(), tf, sb.geom.get(), stf, rv, INF) - vb.dev - sb.dev;
  dv = refine_vendor(vb, tf, sb, stf, dv, rv.b2);
  if (is_cradle || dv <= ds) {
    face = rv.b2;
    return dv;
  }
  face = rs.b2;
  return ds;
}

static Pose check_pose(const Model &M, const Ctx &c, const Q &q, const Best *best = nullptr) {
  Pose res;
  res.jm = joint_margin(M, q);
  std::array<Mat4, 7> fr = fk(M, to_rad(q));
  bool at_park = false;
  int czone = cradle_zone_of(M, c, q, fr, at_park);
  res.seated = (czone == CZ_FIT && at_park);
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
      bool is_cradle = c.has_cradle && c.cradle[i];
      if (is_cradle) {
        if (czone == CZ_FIT) {
          if (c.cradle_seating[p.body][i]) continue;
          rule = c.cradle_fit_floor;
        } else if (czone == CZ_APPROACH) {
          rule = c.cradle_zone_floor;
        }
      }
      if (!c.scoped[p.body][i].empty() && excused(c, c.scoped[p.body][i], q)) continue;
      if (gap > rule + 25.0) {  // the box gap less both deviations: a lower bound of the exact value (MCORE-266)
        const double bdev = M.statics[i].dev + (body.kind == LINK ? M.links[p.body + 1].dev : body.dev);
        res.pairs.push_back({p.body, STATIC, i, -1, pyround(gap - bdev, 2), rule, OK, true});
        continue;
      }
      const Static &sb = M.statics[i];
      coal::Transform3s stf = tf_of(c.tf[i]);
      if (body.kind == LINK) {  // MCORE-271: check hull, then point model and vendor mesh (Twin._link_pair)
        const SelfBody &vb = M.links[p.body + 1];
        double U = is_cradle ? INF : upper(best, p.body, STATIC, i, 0.0);
        double lim = std::max(U, rule) + sb.dev + vb.dev;
        if (U < INF && gap >= lim) continue;
        int nf = static_cast<int>(sb.seat.size());
        double dh = mesh_distance(body.geom.get(), tf, sb.geom.get(), stf, dres, lim);
        if (dh > 0 && inside_hull(body.planes, p.m, sb.reps, &c.tf[i])) dh = 0.0;  // MCORE-266 0b
        double dc = dh - sb.dev - vb.dev;
        int face = dres.b2 >= 0 && dres.b2 < nf ? dres.b2 : -1;
        if (dc < rule) {
          int f2 = -1;
          dc = link_value(body, vb, tf, sb, stf, is_cradle, f2);
          face = f2 >= 0 && f2 < nf ? f2 : -1;
        }
        if (dc >= U) continue;
        if (dc <= 0) {
          dc = std::min(dc, 0.0);
          if (best) {
            auto it = best->find({p.body, STATIC, i});
            // only a recorded value below 0 is surely a contact; 0.00 may be a near miss rounded (MCORE-168)
          if (it != best->end() && it->second < 0 && it->second <= pyround(dc, 2)) continue;
          }
          all_contacts_are_seat(body.fine.get(), tf, sb, stf, face, false);
        }
        int status = dc <= 0 && rule > -1e8 ? RED : (dc < rule ? AMBER : OK);
        res.pairs.push_back({p.body, STATIC, i, face, pyround(dc, 2), rule, status, false});
        continue;
      }
      bool seat_body = p.body == 11 || p.body == 10 || p.body == 9;  // wafer, fork-tines, fork-neck
      bool in_tool = p.body == 7 || p.body == 8;                     // tool-none, tool-docking
      // A designed-seat excuse depends on which triangle is closest, not only on the distance: never prune those.
      bool excusable = c.own[i] && c.contact_ok && body.kind != LINK && (seat_body || (c.contact_ok == 2 && in_tool));
      double u = (excusable || is_cradle) ? INF : upper(best, p.body, STATIC, i, sb.dev + body.dev);
      // For a link the hull value is also what decides whether the point model is used, so keep that exact too.
      double first = body.fine ? std::max(u, rule + sb.dev) : u;
      if (gap >= first) continue;
      double d = mesh_distance(body.geom.get(), tf, sb.geom.get(), stf, dres, first);
      if (body.fine && d - sb.dev < rule) d = mesh_distance(body.fine.get(), tf, sb.geom.get(), stf, dres, u);
      if (d >= u) continue;
      int nf = static_cast<int>(sb.seat.size());
      int face = dres.b2 >= 0 && dres.b2 < nf ? dres.b2 : -1;
      int seat = face >= 0 ? sb.seat[face] : 0;
      double dc = d - sb.dev - body.dev;
      if (d > 0 && body.kind != LINK && dc < rule + M.refine_extra)  // A1: each part with its own deviation
        dc = static_part_refine(body.fine ? body.fine.get() : body.geom.get(), tf, sb, stf, dc, body.dev);
      if (dc < rule && body.kind == LINK && is_cradle) {
        const SelfBody &vb = M.links[p.body + 1];
        coal::DistanceResult vres;
        double vd = mesh_distance(vb.geom.get(), tf, sb.geom.get(), stf, vres, INF);
        dc = refine_vendor(vb, tf, sb, stf, vd - vb.dev - sb.dev, vres.b2);
        d = dc + sb.dev;
        if (vres.b2 >= 0 && vres.b2 < nf) face = vres.b2;
      }
      if (d <= 0) {
        dc = std::min(dc, 0.0);
        // already recorded this deep: naming the triangle again cannot change the path result
        if (!excusable && best) {
          auto it = best->find({p.body, STATIC, i});
          if (it != best->end() && it->second <= pyround(dc, 2)) continue;
        }
        seat = all_contacts_are_seat(body.fine ? body.fine.get() : body.geom.get(), tf, sb, stf, face, excusable);
      }
      if (excusable && seat && seat_body)
        rule = (p.body == 11 || seat >= 2) ? -INF : 0.0;  // the wafer; the fork only on its fork-seat faces
      else if (excusable && c.contact_ok == 2 && in_tool)
        rule = -INF;
      int status = dc <= 0 && rule > -1e8 ? RED : (dc < rule ? AMBER : OK);
      res.pairs.push_back({p.body, STATIC, i, face, pyround(dc, 2), rule, status, false});
    }
    const double vdev = body.kind == LINK ? M.links[p.body + 1].dev : 0.0;  // MCORE-271: true link surface
    double dw = std::min({w.lo[0] - c.wx0, c.wx1 - w.hi[0], w.lo[1] - c.wy0, c.wy1 - w.hi[1], c.roof_z - w.hi[2]}) - vdev;
    res.pairs.push_back({p.body, WALLS, 0, -1, pyround(dw, 2), c.arm_walls,
                         dw >= c.arm_walls ? OK : (dw <= 0 ? RED : AMBER), false});
    if (body.kind == LINK && p.body != 0) {
      double dd = w.lo[2] - c.deck_z - vdev;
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
  int worst = -1, worst_idx = -1;
  bool worst_seated = false;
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
  void pose(const Pose &c, int idx = -1) {
    jm = std::min(jm, c.jm);
    for (const Pair &p : c.pairs) add(p);
    if (c.status > worst) worst = c.status, worst_jm = c.jm, worst_idx = idx, worst_seated = c.seated;
  }
};

static PathAgg check_path(const Model &M, const Ctx &c, const std::vector<Q> &samples, int threads, bool prune) {
  int n = static_cast<int>(samples.size());
  int t = std::max(1, std::min(threads, n));
  std::vector<PathAgg> parts(t);
  auto run = [&](int k) {  // contiguous chunks, merged in order: same result as one thread
    for (int i = n * k / t; i < n * (k + 1) / t; ++i) parts[k].pose(check_pose(M, c, samples[i], prune ? &parts[k].best : nullptr), i);
  };
  std::vector<std::thread> pool;
  for (int k = 1; k < t; ++k) pool.emplace_back(run, k);
  run(0);
  for (auto &th : pool) th.join();
  PathAgg out = std::move(parts[0]);
  for (int k = 1; k < t; ++k) {
    out.jm = std::min(out.jm, parts[k].jm);
    for (const Pair &p : parts[k].pairs) out.add(p);
    if (parts[k].worst > out.worst)
      out.worst = parts[k].worst, out.worst_jm = parts[k].worst_jm, out.worst_idx = parts[k].worst_idx,
      out.worst_seated = parts[k].worst_seated;
  }
  return out;
}

// ---------------------------------------------------------------- check_path, pair by pair (the default)
//
// The same rows as check_pose() over every sample merged by PathAgg, computed one pair at a time over the whole path
// (each pair's early-exit bound is its own minimum so far, exactly as above), so pairs can run on several threads
// with no loss of early exit. Every distance query goes through an Oracle, which answers from the memo when the same
// query (pair, stage, articulation, sample pose) was asked in an earlier call: an exact distance, or a lower bound
// ("not below this limit") that answers only a query whose limit is at or below it, i.e. one Coal would also have
// answered "not below the limit". Every exact distance comes from Coal. Results are therefore identical.
// (A motion bound, distance at the last sample minus the largest rigid displacement since, was measured and dropped:
// it answered 10,285 of 585,000 queries, all cheap ones, and saved 0.1 s of 22 s on the corpus.)

struct QKey {  // a sample pose in integer millidegrees (samples are rounded to 0.001 deg; other poses are not memoised)
  std::array<std::int32_t, 6> k;
  bool operator==(const QKey &o) const { return k == o.k; }
};
struct QKeyHash {
  size_t operator()(const QKey &q) const {
    std::uint64_t h = 1469598103934665603ULL;
    for (std::int32_t v : q.k) h = (h ^ static_cast<std::uint32_t>(v)) * 1099511628211ULL;
    return static_cast<size_t>(h);
  }
};
static bool qkey(const Q &q, QKey &out) {
  for (int i = 0; i < 6; ++i) {
    double r = std::nearbyint(q[i] * 1000.0);
    if (std::abs(r) > 2e9 || r / 1000.0 != q[i]) return false;
    out.k[i] = static_cast<std::int32_t>(r);
  }
  return true;
}

struct MemoVal {
  double v;  // exact distance, or a lower bound when !exact
  int b2;
  bool exact;
};
using PoseMap = std::unordered_map<QKey, MemoVal, QKeyHash>;
struct PairCode {  // one query stream: pair, stage, and the static body's articulation transform
  int kind, a, b, stage;
  std::uint64_t tf;
  bool operator==(const PairCode &o) const {
    return kind == o.kind && a == o.a && b == o.b && stage == o.stage && tf == o.tf;
  }
};
struct PairCodeHash {
  size_t operator()(const PairCode &c) const {
    std::uint64_t h = static_cast<std::uint64_t>(c.kind) * 0x9E3779B97F4A7C15ULL ^ (static_cast<std::uint64_t>(c.a) << 40) ^
                      (static_cast<std::uint64_t>(c.b) << 20) ^ static_cast<std::uint64_t>(c.stage) ^ c.tf;
    h ^= h >> 31;
    return static_cast<size_t>(h * 0xBF58476D1CE4E5B9ULL);
  }
};

struct Stats {
  std::atomic<std::uint64_t> coal{0}, memo_exact{0}, memo_bound{0};
};

struct Memo {
  std::mutex call;  // one check_path at a time per memo (calls may come from several Python threads, GIL released)
  std::mutex m;
  std::unordered_map<PairCode, std::unique_ptr<PoseMap>, PairCodeHash> maps;
  std::atomic<size_t> entries{0};
  size_t cap = 3000000;  // about 200 MB; then it starts again empty (as the Python pose cache does at 50,000 poses)
  bool enabled = true;
  Stats stats;
  PoseMap *get(const PairCode &c) {
    std::lock_guard<std::mutex> g(m);
    auto &p = maps[c];
    if (!p) p = std::make_unique<PoseMap>();
    return p.get();
  }
  void trim() {
    if (entries.load() <= cap) return;
    std::lock_guard<std::mutex> g(m);
    maps.clear();
    entries = 0;
  }
  void clear() {
    std::lock_guard<std::mutex> g(m);
    maps.clear();
    entries = 0;
  }
};

struct Oracle {
  PoseMap *memo = nullptr;
  // Distance from mesh a to mesh b, Coal semantics: a value below `limit` is exact; otherwise the true distance is at
  // least that value and at least `limit`.
  double query(const QKey *qk, const Mesh *a, const coal::Transform3s &ta, const Mesh *b, const coal::Transform3s &tb,
               double limit, int &b2, Stats &st, std::atomic<size_t> &entries) {
    double lb = -INF;
    PoseMap::iterator it;
    bool found = false;
    if (memo && qk) {
      it = memo->find(*qk);
      if (it != memo->end()) {
        found = true;
        if (it->second.exact) {
          ++st.memo_exact;
          b2 = it->second.b2;
          return it->second.v;
        }
        lb = it->second.v;
      }
    }
    if (lb >= limit) {
      ++st.memo_bound;
      return lb;
    }
    ++st.coal;
    coal::DistanceResult res;
    double d = mesh_distance(a, ta, b, tb, res, limit);
    b2 = res.b2;
    bool exact = d < limit;
    if (memo && qk) {
      if (!found) {
        memo->emplace(*qk, MemoVal{exact ? d : limit, exact ? b2 : -1, exact});
        ++entries;
      } else if (exact) {
        it->second = MemoVal{d, b2, true};
      } else {
        it->second.v = std::max(it->second.v, limit);
      }
    }
    return d;
  }
};

// The final row of one pair over the path (PathAgg::add for one key), and where it was first reported.
struct PairOut {
  bool have = false;
  Pair row{};
  double best = INF;  // smallest reported distance (the early-exit bound)
  int first_s = -1, ordinal = 0;
  double first_slack = 0;
  void add(const Pair &p, int s, std::vector<std::uint8_t> &status_at) {
    best = std::min(best, p.dist);
    status_at[s] = std::max(status_at[s], static_cast<std::uint8_t>(p.status));
    if (!have) {
      have = true, row = p, first_s = s;
      first_slack = p.dist - (p.rule > -1e9 ? p.rule : 0);
      return;
    }
    if (p.status > row.status || (p.status == row.status && p.dist < row.dist)) row = p;
  }
};

struct Sample {
  Q q;
  QKey key;
  bool keyed;
  double jm;
  int czone = CZ_NONE;
  bool seated = false;
  std::vector<Placed> placed;
  std::vector<Vec3> lo, hi;                 // world box of each placed moving body
  std::array<Mat4, N_SELF> sm;              // self-check bodies: links, then tool slots
  std::array<Vec3, N_SELF> slo, shi;
};

enum Stage { GEOM = 0, FINE = 1, HULL = 2, COARSE = 3, EXACT = 4, VENDOR = 5 };

static std::uint64_t mat_hash(const Mat4 &m) {
  std::uint64_t h = 1469598103934665603ULL;
  const unsigned char *p = reinterpret_cast<const unsigned char *>(m.data());
  for (size_t i = 0; i < sizeof(double) * 16; ++i) h = (h ^ p[i]) * 1099511628211ULL;
  return h;
}

template <class F>
static void parallel_for(int n, int threads, F &&f) {  // dynamic: each thread takes the next index; f(index, thread)
  std::atomic<int> next{0};
  auto run = [&](int tid) {
    for (int i = next++; i < n; i = next++) f(i, tid);
  };
  std::vector<std::thread> pool;
  for (int k = 1; k < threads; ++k) pool.emplace_back(run, k);
  run(0);
  for (auto &th : pool) th.join();
}

struct PathOut {
  std::vector<Pair> pairs;  // in Python's insertion order
  double jm = 180, worst_jm = 180;
  int worst = 0, worst_idx = -1;
  bool worst_seated = false;
};

static PathOut check_path_pairs(const Model &M, const Ctx &c, const std::vector<Q> &qs, int threads, Memo *memo) {
  const int n = static_cast<int>(qs.size()), ns = static_cast<int>(M.statics.size());
  const bool use_memo = memo && memo->enabled;
  Stats local_stats;
  Stats &st = memo ? memo->stats : local_stats;
  std::atomic<size_t> no_entries{0};
  std::atomic<size_t> &entries = memo ? memo->entries : no_entries;
  threads = std::max(1, std::min(threads, n / 8 + 1));

  // per sample: forward kinematics, placed bodies and their world boxes (the self-check bodies too)
  std::vector<Sample> S(n);
  parallel_for((n + 63) / 64, threads, [&](int blk, int) {
    Mat4 off = Mat4::Identity();
    off(2, 3) = M.deck_z_m;
    for (int s = blk * 64; s < std::min(n, blk * 64 + 64); ++s) {
      Sample &x = S[s];
      x.q = qs[s];
      x.keyed = use_memo && qkey(x.q, x.key);
      x.jm = joint_margin(M, x.q);
      std::array<Mat4, 7> fr = fk(M, to_rad(x.q));
      bool at_park = false;
      x.czone = cradle_zone_of(M, c, x.q, fr, at_park);
      x.seated = (x.czone == CZ_FIT && at_park);
      x.placed = placed_moving(M, fr, c.tool, c.wafer);
      for (const Placed &p : x.placed) {
        World w = world(M.moving[p.body].local, p.m);
        x.lo.push_back(w.lo), x.hi.push_back(w.hi);
      }
      for (int i = 0; i < N_LINKS; ++i) {
        Mat4 m = off * fr[i];
        m.block<3, 1>(0, 3) *= 1000.0;
        World w = world(M.links[i].hullv, m);
        x.sm[i] = m, x.slo[i] = w.lo, x.shi[i] = w.hi;
      }
      for (size_t k = 0; k < x.placed.size(); ++k)
        if (x.placed[k].body >= 6) {
          int t = N_LINKS + x.placed[k].body - 6;
          x.sm[t] = x.placed[k].m, x.slo[t] = x.lo[k], x.shi[t] = x.hi[k];
        }
    }
  });
  const std::vector<Placed> &P0 = S[0].placed;  // the same bodies at every sample (tool and wafer are per path)
  const int np = static_cast<int>(P0.size());
  std::array<bool, N_SELF> present{};
  for (int i = 0; i < N_LINKS; ++i) present[i] = true;
  for (const Placed &p : P0)
    if (p.body >= 6) present[N_LINKS + p.body - 6] = true;

  // the pairs, with their position in check_pose's emission order
  struct Job {
    int kind, p, i;  // STATIC: placed index p, static i; WALLS / DECK: placed p; SELF: a = p, b = i
    int ordinal;
  };
  std::vector<Job> jobs;
  const int per_body = ns + 2;
  for (int p = 0; p < np; ++p) {
    int body = P0[p].body;
    for (int i = 0; i < ns; ++i)
      if (!c.absent[i] && !std::isnan(c.rule[body][i])) jobs.push_back({STATIC, p, i, p * per_body + i});
    jobs.push_back({WALLS, p, 0, p * per_body + ns});
    if (M.moving[body].kind == LINK && body != 0) jobs.push_back({DECK, p, 0, p * per_body + ns + 1});
  }
  int ord = np * per_body;
  std::vector<Job> self_jobs;
  for (int a = 0; a < N_LINKS; ++a)
    for (int b = a + 2; b < N_LINKS; ++b) self_jobs.push_back({SELF, a, b, ord++});
  for (int t = N_LINKS; t < N_SELF; ++t) {
    if (!present[t]) continue;
    for (int ln = 0; ln < N_LINKS; ++ln) {
      if (t < N_LINKS + 3 && ln == 6) continue;
      self_jobs.push_back({SELF, ln, t, ord++});
    }
  }
  // the expensive pairs first, so the dynamic schedule ends evenly
  jobs.insert(jobs.begin(), self_jobs.begin(), self_jobs.end());

  std::vector<std::uint64_t> tfh(ns);
  for (int i = 0; i < ns; ++i) tfh[i] = mat_hash(c.tf[i]);
  std::vector<PairOut> outs(jobs.size());
  std::vector<std::vector<std::uint8_t>> status_parts(threads, std::vector<std::uint8_t>(n, 0));

  parallel_for(static_cast<int>(jobs.size()), threads, [&](int j, int tid) {
    std::vector<std::uint8_t> &status_at = status_parts[tid];
    const Job &J = jobs[j];
    PairOut &O = outs[j];
    O.ordinal = J.ordinal;
    if (J.kind == WALLS || J.kind == DECK) {
      int body = P0[J.p].body;
      const double vdev = M.moving[body].kind == LINK ? M.links[body + 1].dev : 0.0;  // MCORE-271
      for (int s = 0; s < n; ++s) {
        const Vec3 &lo = S[s].lo[J.p], &hi = S[s].hi[J.p];
        if (J.kind == WALLS) {
          double dw = std::min({lo[0] - c.wx0, c.wx1 - hi[0], lo[1] - c.wy0, c.wy1 - hi[1], c.roof_z - hi[2]}) - vdev;
          O.add({body, WALLS, 0, -1, pyround(dw, 2), c.arm_walls, dw >= c.arm_walls ? OK : (dw <= 0 ? RED : AMBER),
                 false}, s, status_at);
        } else {
          double dd = lo[2] - c.deck_z - vdev;
          O.add({body, DECK, 0, -1, pyround(dd, 2), c.arm_deck, dd >= c.arm_deck ? OK : (dd <= 0 ? RED : AMBER),
                 false}, s, status_at);
        }
      }
      return;
    }
    if (J.kind == STATIC) {
      const int body = P0[J.p].body, i = J.i;
      const Moving &mb = M.moving[body];
      const Static &sb = M.statics[i];
      const double rule0 = c.rule[body][i];
      const std::vector<int> &scoped = c.scoped[body][i];
      const coal::Transform3s stf = tf_of(c.tf[i]);
      const bool seat_body = body == 11 || body == 10 || body == 9, in_tool = body == 7 || body == 8;
      const bool excusable = c.own[i] && c.contact_ok && mb.kind != LINK && (seat_body || (c.contact_ok == 2 && in_tool));
      const bool is_cradle = c.has_cradle && c.cradle[i];
      const bool is_seating = is_cradle && c.cradle_seating[body][i];
      const int nf = static_cast<int>(sb.seat.size());
      Oracle og, ofi, ohu, ove;
      if (use_memo) {
        og.memo = memo->get({STATIC, body, i, GEOM, tfh[i]});
        if (mb.fine) ofi.memo = memo->get({STATIC, body, i, FINE, tfh[i]});
        if (mb.hull) ohu.memo = memo->get({STATIC, body, i, HULL, tfh[i]});
        if (mb.kind == LINK) ove.memo = memo->get({STATIC, body, i, VENDOR, tfh[i]});
      }
      for (int s = 0; s < n; ++s) {
        const Sample &x = S[s];
        const Vec3 &lo = x.lo[J.p], &hi = x.hi[J.p];
        double gap = box_gap(lo, hi, c.lo[i], c.hi[i]);
        if (c.structure[i] && gap > c.near_limit + 25.0) continue;
        double rule = rule0;
        if (is_cradle) {
          if (x.czone == CZ_FIT) {
            if (is_seating) continue;
            rule = c.cradle_fit_floor;
          } else if (x.czone == CZ_APPROACH) {
            rule = c.cradle_zone_floor;
          }
        }
        if (!scoped.empty() && excused(c, scoped, x.q)) continue;
        if (gap > rule + 25.0) {  // the box gap less both deviations: a lower bound of the exact value (MCORE-266)
          const double bdev = sb.dev + (mb.kind == LINK ? M.links[body + 1].dev : mb.dev);
          O.add({body, STATIC, i, -1, pyround(gap - bdev, 2), rule, OK, true}, s, status_at);
          continue;
        }
        const Mat4 &m = x.placed[J.p].m;
        if (mb.kind == LINK) {  // MCORE-271: check hull, then point model and vendor mesh (Twin._link_pair)
          const SelfBody &vb = M.links[body + 1];
          const double U = (is_cradle || !O.have) ? INF : O.best + 0.005;
          const double lim = std::max(U, rule) + sb.dev + vb.dev;
          if (U < INF && gap >= lim) continue;
          coal::Transform3s tf = tf_of(m);
          const QKey *qk = x.keyed ? &x.key : nullptr;
          int b2 = -1;
          double dh = og.query(qk, mb.geom.get(), tf, sb.geom.get(), stf, lim, b2, st, entries);
          if (dh > 0 && inside_hull(mb.planes, m, sb.reps, &c.tf[i])) dh = 0.0;  // MCORE-266 0b
          double dc = dh - sb.dev - vb.dev;
          int face = b2 >= 0 && b2 < nf ? b2 : -1;
          if (dc < rule) {
            int fb = -1, vb2 = -1;
            double ds = ofi.query(qk, mb.fine.get(), tf, sb.geom.get(), stf, INF, fb, st, entries) - sb.dev;
            ds = static_part_refine(mb.fine.get(), tf, sb, stf, ds, 0.0);  // A1
            double dv = ove.query(qk, vb.geom.get(), tf, sb.geom.get(), stf, INF, vb2, st, entries) - vb.dev - sb.dev;
            dv = refine_vendor(vb, tf, sb, stf, dv, vb2);
            if (is_cradle || dv <= ds) {
              dc = dv;
              face = vb2 >= 0 && vb2 < nf ? vb2 : -1;
            } else {
              dc = ds;
              face = fb >= 0 && fb < nf ? fb : -1;
            }
          }
          if (dc >= U) continue;
          if (dc <= 0) {
            dc = std::min(dc, 0.0);
            // already recorded this deep, as a contact: a row at the same rounded depth that is not red (dc a hair
            // above 0, shown as 0.00) does not cover a contact (rule-0 keep-out boxes, MCORE-168; Python never skips)
            if (O.have && O.row.status == RED && O.best <= pyround(dc, 2)) continue;
            all_contacts_are_seat(mb.fine.get(), tf, sb, stf, face, false);
          }
          int status = dc <= 0 && rule > -1e8 ? RED : (dc < rule ? AMBER : OK);
          O.add({body, STATIC, i, face, pyround(dc, 2), rule, status, false}, s, status_at);
          continue;
        }
        double u = (excusable || is_cradle || !O.have) ? INF : O.best + 0.005 + sb.dev + mb.dev;
        double first = mb.fine ? std::max(u, rule + sb.dev) : u;
        if (gap >= first) continue;
        coal::Transform3s tf = tf_of(m);
        const QKey *qk = x.keyed ? &x.key : nullptr;
        int b2 = -1;
        if (mb.hull && first < INF) {
          double dh = ohu.query(qk, mb.hull.get(), tf, sb.geom.get(), stf, first, b2, st, entries);
          if (dh >= first && !inside_hull(mb.planes, m, sb.reps, &c.tf[i])) continue;
        }
        double d = og.query(qk, mb.geom.get(), tf, sb.geom.get(), stf, first, b2, st, entries);
        if (mb.fine && d - sb.dev < rule) d = ofi.query(qk, mb.fine.get(), tf, sb.geom.get(), stf, u, b2, st, entries);
        if (d >= u) continue;
        int face = b2 >= 0 && b2 < nf ? b2 : -1;
        int seat = face >= 0 ? sb.seat[face] : 0;
        double dc = d - sb.dev - mb.dev;
        if (d > 0 && mb.kind != LINK && dc < rule + M.refine_extra)  // A1: each part with its own deviation
          dc = static_part_refine(mb.fine ? mb.fine.get() : mb.geom.get(), tf, sb, stf, dc, mb.dev);
        if (dc < rule && mb.kind == LINK && is_cradle) {
          const SelfBody &vb = M.links[body + 1];
          int vb2 = -1;
          double vd = ove.query(qk, vb.geom.get(), tf, sb.geom.get(), stf, INF, vb2, st, entries);
          dc = refine_vendor(vb, tf, sb, stf, vd - vb.dev - sb.dev, vb2);
          d = dc + sb.dev;
          if (vb2 >= 0 && vb2 < nf) face = vb2;
        }
        if (d <= 0) {
          dc = std::min(dc, 0.0);
          if (!excusable && O.have && O.row.status == RED && O.best <= pyround(dc, 2)) continue;  // recorded red this deep
          seat = all_contacts_are_seat(mb.fine ? mb.fine.get() : mb.geom.get(), tf, sb, stf, face, excusable);
        }
        if (excusable && seat && seat_body) rule = (body == 11 || seat >= 2) ? -INF : 0.0;
        else if (excusable && c.contact_ok == 2 && in_tool) rule = -INF;
        int status = dc <= 0 && rule > -1e8 ? RED : (dc < rule ? AMBER : OK);
        O.add({body, STATIC, i, face, pyround(dc, 2), rule, status, false}, s, status_at);
      }
      return;
    }
    // SELF: selfcol.SelfCheck._check for one pair (a, b), the path version of self_check() above
    const int a = J.p, b = J.i;
    const bool near = a < N_LINKS && b < N_LINKS && b - a == 2;
    const double base = near ? 0.0 : 5.0, rule = base;  // margin 0 on a path
    struct Geo {
      const Mesh *geom, *hull, *coarse;
      double dev, cdev;
      const Planes *planes;
      Verts rep;  // one hull vertex, body frame
      const Mesh *full;
    };
    auto geo = [&](int k) -> Geo {
      if (k < N_LINKS) {
        const SelfBody &sb = M.links[k];
        return {sb.geom.get(), sb.hull.get(), sb.coarse.get(), sb.dev, sb.cdev, &sb.planes, sb.hullv.topRows(1),
                sb.full.get()};
      }
      const Moving &mb = M.moving[k - N_LINKS + 6];
      return {mb.geom.get(), mb.hull ? mb.hull.get() : mb.geom.get(), nullptr, mb.dev, 0.0,
              mb.hull ? &mb.planes : nullptr, mb.local.topRows(1), nullptr};
    };
    const Geo A = geo(a), B = geo(b);
    const bool allowed = std::find(c.allowed.begin(), c.allowed.end(), std::make_pair(a, b)) != c.allowed.end();
    auto fl = c.floors.find({a, b});
    Oracle oh, oc, oe;
    if (use_memo) {
      oh.memo = memo->get({SELF, a, b, HULL, 0});
      if (A.coarse || B.coarse) oc.memo = memo->get({SELF, a, b, COARSE, 0});
      oe.memo = memo->get({SELF, a, b, EXACT, 0});
    }
    for (int s = 0; s < n; ++s) {
      const Sample &x = S[s];
      auto emit = [&](double d, int status, bool bound) { O.add({a, SELF, b, -1, pyround(d, 2), base, status, bound}, s, status_at); };
      double gd = box_gap(x.slo[a], x.shi[a], x.slo[b], x.shi[b]);
      if (gd > rule + A.dev + B.dev + 1.0 || allowed) {
        emit(gd - A.dev - B.dev, OK, true);
        continue;
      }
      double u = O.have ? O.best + 0.005 : INF;
      bool cut = c.prune;
      auto stage = [&](double devs) { return cut ? std::max(u + devs, rule + devs + 1e-9) : INF; };
      const Mat4 &ma = x.sm[a], &mbm = x.sm[b];
      coal::Transform3s ta = tf_of(ma), tb = tf_of(mbm);
      const QKey *qk = x.keyed ? &x.key : nullptr;
      int b2 = -1;
      double limit = stage(A.dev + B.dev);
      double hd = oh.query(qk, A.hull, ta, B.hull, tb, limit, b2, st, entries);
      if (hd > 0) {
        if ((A.planes && inside_hull(*A.planes, ma, B.rep, &mbm)) || (B.planes && inside_hull(*B.planes, mbm, A.rep, &ma)))
          hd = 0.0;  // one hull inside the other: no bound (MCORE-266 0b)
      }
      if (limit < INF && hd >= limit) continue;
      if (hd > rule + A.dev + B.dev) {
        emit(hd - A.dev - B.dev, OK, true);
        continue;
      }
      if (A.coarse || B.coarse) {
        double cda = A.coarse ? A.cdev : A.dev, cdb = B.coarse ? B.cdev : B.dev;
        limit = stage(cda + cdb);
        double cd = oc.query(qk, A.coarse ? A.coarse : A.geom, ta, B.coarse ? B.coarse : B.geom, tb, limit, b2, st,
                             entries);
        if (limit < INF && cd >= limit) continue;
        if (cd - cda - cdb > rule) {
          emit(cd - cda - cdb, OK, true);
          continue;
        }
      }
      double exact = u + A.dev + B.dev;
      if (gd >= exact) continue;
      double d = oe.query(qk, A.geom, ta, B.geom, tb, exact, b2, st, entries);
      if (d >= exact) continue;
      double dc = d <= 0 ? std::min(d, 0.0) : d - A.dev - B.dev;
      dc = refine_self(A.full, A.geom, A.dev, ta, B.full, B.geom, B.dev, tb, dc);  // L1b
      int status = dc <= 0 ? RED : (dc < rule ? AMBER : OK);
      if (near && dc > 0) status = OK;
      if (fl != c.floors.end() && status == AMBER && dc >= fl->second) status = OK;
      emit(dc, status, false);
    }
  });

  // merge: per-sample verdicts (pairs and the joint margin), then the rows in Python's insertion order
  PathOut out;
  int worst = -1;
  for (int s = 0; s < n; ++s) {
    int stt = S[s].jm < c.joint_margin ? AMBER : OK;
    for (auto &part : status_parts) stt = std::max(stt, static_cast<int>(part[s]));
    out.jm = std::min(out.jm, S[s].jm);
    if (stt > worst) worst = stt, out.worst = stt, out.worst_jm = S[s].jm, out.worst_idx = s, out.worst_seated = S[s].seated;
  }
  std::vector<const PairOut *> rows;
  for (const PairOut &o : outs)
    if (o.have) rows.push_back(&o);
  std::sort(rows.begin(), rows.end(), [](const PairOut *x, const PairOut *y) {
    if (x->first_s != y->first_s) return x->first_s < y->first_s;
    if (x->first_slack != y->first_slack) return x->first_slack < y->first_slack;
    return x->ordinal < y->ordinal;
  });
  for (const PairOut *o : rows) out.pairs.push_back(o->row);
  return out;
}

// ---------------------------------------------------------------- planner (pose_ok, edge check, RRT-Connect)
static bool closer_than(const Mesh *a, const coal::Transform3s &ta, const Mesh *b, const coal::Transform3s &tb,
                        double limit, bool prune) {
  coal::DistanceResult res;
  return mesh_distance(a, ta, b, tb, res, prune ? limit : INF) < limit;
}


// `c.rule` / `c.scoped` here are built without a hand-off segment (the planner never plans one).
static bool pose_ok(const Model &M, const Ctx &c, const Q &q) {
  if (std::isnan(M.plan_margin)) throw std::runtime_error("Model.plan_margin not set (twin.yaml rules.plan_margin_mm)");
  const double PLAN_MARGIN = M.plan_margin;
  if (joint_margin(M, q) < c.joint_margin + M.joint_plan_margin) return false;
  std::array<Mat4, 7> fr = fk(M, to_rad(q));
  if (c.wafer && c.tool == 0 && M.tilt_cos_plan > -1.5) {  // paddle tilt bound with a wafer (Twin.pose_ok, MCORE-266)
    if ((flange_of(M, fr).block<3, 3>(0, 0) * M.r_fp)(2, 2) < M.tilt_cos_plan) return false;
  }
  bool at_park = false;
  int czone = cradle_zone_of(M, c, q, fr, at_park);
  std::vector<Placed> placed = placed_moving(M, fr, c.tool, c.wafer);
  const double SELF_MARGIN = std::isnan(M.self_plan_margin) ? PLAN_MARGIN : M.self_plan_margin;
  if (!self_check(M, c, q, fr, placed, SELF_MARGIN, true, nullptr, nullptr, true)) return false;
  const int ns = static_cast<int>(M.statics.size());
  for (const Placed &p : placed) {
    const Moving &body = M.moving[p.body];
    World w = world(body.local, p.m);
    const double vdev = body.kind == LINK ? M.links[p.body + 1].dev : 0.0;  // MCORE-271: true link surface
    if (std::min({w.lo[0] - c.wx0, c.wx1 - w.hi[0], w.lo[1] - c.wy0, c.wy1 - w.hi[1], c.roof_z - w.hi[2]}) - vdev <
        c.arm_walls + PLAN_MARGIN)
      return false;
    if (body.kind == LINK && p.body != 0 && w.lo[2] - c.deck_z - vdev < c.arm_deck + PLAN_MARGIN) return false;
    coal::Transform3s tf = tf_of(p.m);
    for (int i = 0; i < ns; ++i) {
      if (c.absent[i]) continue;
      double gap = box_gap(w.lo, w.hi, c.lo[i], c.hi[i]);
      if (c.structure[i] && gap > c.near_limit + PLAN_MARGIN + 1.0) continue;
      double rule = c.rule[p.body][i];
      if (std::isnan(rule)) continue;
      bool is_cradle = c.has_cradle && c.cradle[i];
      if (is_cradle) {
        if (czone == CZ_FIT) {
          if (c.cradle_seating[p.body][i]) continue;
          rule = c.cradle_fit_floor;
        } else if (czone == CZ_APPROACH) {
          rule = c.cradle_zone_floor;
        }
      }
      if (!c.scoped[p.body][i].empty() && excused(c, c.scoped[p.body][i], q)) continue;
      rule += PLAN_MARGIN;
      if (gap > rule + 1.0 + vdev) continue;
      const Static &sb = M.statics[i];
      coal::Transform3s stf = tf_of(c.tf[i]);
      if (body.kind == LINK) {  // MCORE-271: check hull, then point model and vendor mesh (Twin.pose_ok)
        const SelfBody &vb = M.links[p.body + 1];
        if (!closer_than(body.geom.get(), tf, sb.geom.get(), stf, rule + sb.dev + vb.dev, c.prune) &&
            !inside_hull(body.planes, p.m, sb.reps, &c.tf[i])) continue;
        int f = -1;
        if (link_value(body, vb, tf, sb, stf, is_cradle, f) < rule) return false;
        continue;
      }
      // the moving body's own tessellation bound counts too (the ARM-WEE fork mesh, finding F3; 0 for the rest)
      double lim = rule + sb.dev + body.dev;
      if (body.hull && !closer_than(body.hull.get(), tf, sb.geom.get(), stf, lim, c.prune) &&
          !inside_hull(body.planes, p.m, sb.reps, &c.tf[i])) continue;
      if (!closer_than(body.geom.get(), tf, sb.geom.get(), stf, lim, c.prune)) continue;
      if (body.fine && !closer_than(body.fine.get(), tf, sb.geom.get(), stf, rule + sb.dev, c.prune)) continue;
      if (body.kind == LINK && is_cradle) {
        const SelfBody &vb = M.links[p.body + 1];
        if (!closer_than(vb.geom.get(), tf, sb.geom.get(), stf, rule + sb.dev + vb.dev, c.prune)) continue;
      }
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
    lo[j] = M.q_lo[j] / D2R + c.joint_margin + M.joint_plan_margin;  // ICD-03 joint-margin rule + planner buffer
    hi[j] = M.q_hi[j] / D2R - c.joint_margin - M.joint_plan_margin;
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
      .def(py::init([](int kind, std::shared_ptr<Mesh> g, std::shared_ptr<Mesh> fine, const Verts &local, double dev,
                       std::shared_ptr<Mesh> hull, const Planes &planes) {
        return Moving{kind, g, fine, hull, local, dev, planes};
      }), py::arg("kind"), py::arg("geom"), py::arg("fine").none(true), py::arg("local"), py::arg("dev"),
           py::arg("hull").none(true) = nullptr, py::arg("planes") = Planes(0, 4));
  py::class_<Static>(mod, "Static")
      .def(py::init([](std::shared_ptr<Mesh> g, std::vector<std::uint8_t> seat, double dev, const Verts &reps,
                       std::vector<std::pair<std::shared_ptr<Mesh>, double>> parts) {
        return Static{g, std::move(seat), dev, reps, std::move(parts)};
      }), py::arg("geom"), py::arg("seat"), py::arg("dev"), py::arg("reps") = Verts(0, 3),
          py::arg("parts") = std::vector<std::pair<std::shared_ptr<Mesh>, double>>());
  py::class_<SelfBody>(mod, "SelfBody")
      .def(py::init([](std::shared_ptr<Mesh> g, std::shared_ptr<Mesh> hull, std::shared_ptr<Mesh> coarse,
                       const Verts &hullv, double dev, double cdev, const Planes &planes, std::shared_ptr<Mesh> full) {
        return SelfBody{g, hull, coarse, hullv, dev, cdev, planes, full};
      }), py::arg("geom"), py::arg("hull"), py::arg("coarse").none(true), py::arg("hullv"), py::arg("dev"),
           py::arg("cdev"), py::arg("planes") = Planes(0, 4), py::arg("full").none(true) = nullptr);

  py::class_<Model>(mod, "Model")
      .def(py::init<>())
#define F(n) .def_readwrite(#n, &Model::n)
      F(mount) F(fixed) F(axes) F(flange_z) F(deck_z_m) F(fork_crank) F(r_fp) F(tilt_cos_plan) F(joint_plan_margin) F(plan_margin) F(self_plan_margin) F(refine_extra) F(self_margins) F(q_lo) F(q_hi) F(t_tcp) F(moving) F(statics)
      F(links);
#undef F

  py::class_<Contact>(mod, "Contact")
      .def(py::init([](std::vector<std::pair<Q, Q>> legs, std::vector<Q> anchors, double near_deg, bool leg_anchor,
                       bool handoff) { return Contact{std::move(legs), std::move(anchors), near_deg, leg_anchor,
                                                      handoff}; }));
  py::class_<Ctx>(mod, "Ctx")
      .def(py::init<>())
#define F(n) .def_readwrite(#n, &Ctx::n)
      F(tool) F(wafer) F(contact_ok) F(absent) F(own) F(structure) F(cradle) F(cradle_seating) F(has_cradle) F(park)
      F(park_exit) F(exit_flange) F(cradle_zone_mm) F(cradle_fit_floor) F(cradle_zone_floor) F(tf) F(lo) F(hi) F(rule)
      F(scoped) F(contacts) F(near_limit) F(wx0) F(wx1) F(wy0) F(wy1) F(roof_z) F(deck_z) F(arm_walls) F(arm_deck)
      F(joint_margin) F(allowed) F(floors) F(prune);
#undef F

  auto rows = [](const std::vector<Pair> &ps) {
    py::list out;
    for (const Pair &p : ps) out.append(py::make_tuple(p.a, p.kind, p.b, p.face, p.dist, p.rule, p.status, p.bound));
    return out;
  };
  py::class_<Memo, std::shared_ptr<Memo>>(mod, "Memo")
      .def(py::init([](size_t cap, bool enabled) {
        auto m = std::make_shared<Memo>();
        m->cap = cap, m->enabled = enabled;
        return m;
      }), py::arg("cap") = 3000000, py::arg("enabled") = true)
      .def("clear", [](Memo &m) {
        std::lock_guard<std::mutex> g(m.call);
        m.clear();
      })
      .def_property_readonly("entries", [](const Memo &m) { return m.entries.load(); })
      .def("stats", [](const Memo &m) {
        py::dict d;
        d["coal"] = m.stats.coal.load(), d["memo_exact"] = m.stats.memo_exact.load();
        d["memo_bound"] = m.stats.memo_bound.load();
        d["entries"] = m.entries.load();
        return d;
      });

  mod.def("sample_path", &sample_path);
  mod.def("check_pose", [rows](const Model &M, const Ctx &c, const Q &q) {
    Pose p;
    {
      py::gil_scoped_release release;
      p = check_pose(M, c, q);
    }
    return py::make_tuple(rows(p.pairs), p.jm, p.seated);
  });
  // prune=False: the straight port, pose by pose. prune=True: pair by pair (check_path_pairs) on `threads` threads,
  // with the memo (None: none).
  mod.def("check_path", [rows](const Model &M, const Ctx &c, const std::vector<Q> &path, double step, int threads,
                               std::shared_ptr<Memo> memo) {
    std::vector<Pair> pairs;
    double jm, worst_jm;
    bool worst_seated = false;
    size_t n;
    {
      py::gil_scoped_release release;
      std::unique_lock<std::mutex> one;
      if (memo) one = std::unique_lock<std::mutex>(memo->call);
      std::vector<Q> s = sample_path(M, path, c.tool, step);
      n = s.size();
      if (c.prune) {
        PathOut o = check_path_pairs(M, c, s, threads, memo.get());
        pairs = std::move(o.pairs), jm = o.jm, worst_jm = o.worst_jm, worst_seated = o.worst_seated;
        if (memo) memo->trim();
      } else {
        PathAgg a = check_path(M, c, s, threads, false);
        pairs = std::move(a.pairs), jm = a.jm, worst_jm = a.worst_jm, worst_seated = a.worst_seated;
      }
    }
    return py::make_tuple(rows(pairs), jm, worst_jm, n, worst_seated);
  }, py::arg("model"), py::arg("ctx"), py::arg("path"), py::arg("step"), py::arg("threads"),
     py::arg("memo").none(true) = nullptr);
  // the pose-by-pose path check with early exit (PR #82 as first measured), for the benchmark and the tests
  mod.def("check_path_by_pose", [rows](const Model &M, const Ctx &c, const std::vector<Q> &path, double step,
                                       int threads) {
    PathAgg a;
    size_t n;
    {
      py::gil_scoped_release release;
      std::vector<Q> s = sample_path(M, path, c.tool, step);
      n = s.size();
      a = check_path(M, c, s, threads, c.prune);
    }
    return py::make_tuple(rows(a.pairs), a.jm, a.worst_jm, n, a.worst_seated);
  });
  mod.def("cradle_mask", [](const Model &M, const std::vector<Q> &samples, bool has_box, const Vec3 &lo, const Vec3 &hi,
                            double near_mm, const Q &park, const Q &park_exit, const Vec3 &exit_flange, double zone_mm) {
    std::vector<bool> out(samples.size(), false);
    {
      py::gil_scoped_release release;
      for (size_t s = 0; s < samples.size(); ++s) {
        const Q &q = samples[s];
        double md = 0;
        for (int i = 0; i < 6; ++i) md = std::max(md, std::abs(q[i] - park[i]));
        if (md <= 0.5 || on_leg(q, park, park_exit, 0.05)) {
          out[s] = true;
          continue;
        }
        std::array<Mat4, 7> fr = fk(M, to_rad(q));
        if (std::abs(q[0] - park[0]) <= 15.0) {
          Vec3 fl_mm = flange_of(M, fr).block<3, 1>(0, 3) * 1000.0;
          if ((fl_mm - exit_flange).norm() <= zone_mm) {
            out[s] = true;
            continue;
          }
        }
        if (!has_box) continue;
        std::vector<Placed> placed = placed_moving(M, fr, 0, true);
        // Also check docking tool (body 8) at flange frame (placed[6].m)
        placed.push_back({8, placed[6].m});
        for (const Placed &p : placed) {
          World w = world(M.moving[p.body].local, p.m);
          if (box_gap(w.lo, w.hi, lo, hi) <= near_mm) {
            out[s] = true;
            break;
          }
        }
      }
    }
    return out;
  });
  mod.def("check_samples", [rows](const Model &M, const Ctx &c, const std::vector<Q> &s, int threads,
                                  std::shared_ptr<Memo> memo) {
    std::vector<Pair> pairs;
    double jm = 180.0, worst_jm = 180.0;
    int worst_status = 0, worst_idx = -1;
    if (!s.empty()) {
      py::gil_scoped_release release;
      std::unique_lock<std::mutex> one;
      if (memo) one = std::unique_lock<std::mutex>(memo->call);
      if (c.prune) {
        PathOut o = check_path_pairs(M, c, s, threads, memo.get());
        pairs = std::move(o.pairs), jm = o.jm, worst_jm = o.worst_jm, worst_status = o.worst, worst_idx = o.worst_idx;
        if (memo) memo->trim();
      } else {
        PathAgg a = check_path(M, c, s, threads, false);
        pairs = std::move(a.pairs), jm = a.jm, worst_jm = a.worst_jm, worst_status = a.worst, worst_idx = a.worst_idx;
      }
    }
    return py::make_tuple(rows(pairs), jm, worst_jm, worst_status, worst_idx);
  }, py::arg("model"), py::arg("ctx"), py::arg("samples"), py::arg("threads"),
     py::arg("memo").none(true) = nullptr);
  mod.def("check_samples_by_pose", [rows](const Model &M, const Ctx &c, const std::vector<Q> &s, int threads) {
    PathAgg a;
    if (!s.empty()) {
      py::gil_scoped_release release;
      a = check_path(M, c, s, threads, c.prune);
    }
    return py::make_tuple(rows(a.pairs), a.jm, a.worst_jm, a.worst, a.worst_idx);
  });
  // one plain Coal distance query, for the engine-only benchmark against python-fcl
  mod.def("distance", [](const std::shared_ptr<Mesh> &a, const Mat4 &ta, const std::shared_ptr<Mesh> &b,
                         const Mat4 &tb) {
    coal::DistanceResult res;
    return mesh_distance(a.get(), tf_of(ta), b.get(), tf_of(tb), res);
  });
  mod.def("pose_ok", &pose_ok, py::call_guard<py::gil_scoped_release>());
  mod.def("edge_ok", &edge_ok, py::call_guard<py::gil_scoped_release>());
  mod.def("rrt_connect", [](const Model &M, const Ctx &c, const Q &a, const Q &b,
                            const std::array<std::uint32_t, 624> &state, int index, int iters, double step) {
    py::gil_scoped_release release;
    return rrt_connect(M, c, a, b, PyRandom{state, index}, iters, step);
  });
}
