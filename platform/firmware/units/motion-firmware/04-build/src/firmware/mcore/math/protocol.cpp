// FW-MOT (MCORE-52) · MIT. M100–M128 command table and async line formatting (ICD-06 §6.2, FW-MOT-R16).
#include "protocol.h"

#include <cmath>
#include <cstdio>
#include <cstring>

namespace mcore {

namespace {
std::string err(const char* fmt, const char* a = "") {
  char b[160];
  std::snprintf(b, sizeof(b), fmt, a);
  return std::string("error: ") + b;
}

bool is_int_in(float v, int lo, int hi) {
  return std::isfinite(v) && v == std::floor(v) && v >= static_cast<float>(lo) && v <= static_cast<float>(hi);
}

float word_or_nan(const GCodeCommand& c, char w) { return c.has_word(w) ? c.get_value(w) : NAN; }
}  // namespace

int format_telemetry(char* buf, int size, Board board, uint8_t fields, const TelemetrySample& s) {
  int n = std::snprintf(buf, size, "#T t=%lu", static_cast<unsigned long>(s.t_us));
  auto add = [&](const char* fmt, float v) {
    if (n < size) n += std::snprintf(buf + n, size - n, fmt, static_cast<double>(v));
  };
  if (fields & kFieldPos) {
    add(" x=%.6f", s.pos[0]);
    add(" y=%.6f", s.pos[1]);
    add(board == Board::A ? " z=%.6f" : " a=%.4f", s.pos[2]);
  }
  if ((fields & kFieldForce) && board == Board::A && s.force_valid) add(" f=%.4f", s.force_mN);
  if (fields & kFieldErr) {
    add(" ex=%.4f", s.err_um[0]);
    add(" ey=%.4f", s.err_um[1]);
    add(board == Board::A ? " ez=%.4f" : " ea=%.4f", s.err_um[2]);
  }
  if (n < size - 1) {
    buf[n++] = '\n';
    buf[n] = '\0';
  }
  return n < size ? n : size - 1;
}

std::string format_fault(Fault f) {
  char b[64];
  std::snprintf(b, sizeof(b), "!F code=%u msg=%s\n", static_cast<unsigned>(f), fault_text(f));
  return b;
}

bool McodeHandler::is_mcore_code(const std::string& c) {
  return c == "M100" || c == "M101" || c == "M110" || c == "M111" ||
         (c.size() == 4 && c.compare(0, 3, "M12") == 0 && c[3] >= '0' && c[3] <= '8');
}

std::string McodeHandler::handle(const GCodeCommand& cmd) {
  std::string r = run(cmd);
  if (r == "busy") return "busy\n";  // ICD-06 framing: the host retries the same command
  if (r.compare(0, 6, "error:") == 0) return r + "\n";
  return r + "ok\n";
}

std::string McodeHandler::run(const GCodeCommand& c) {
  const std::string& code = c.get_command();
  const bool a = board_ == Board::A;
  auto only = [&](Board b) -> std::string {
    return board_ == b ? std::string() : err("%s not on this board", code.c_str());
  };
  auto axis = [&](int* j) -> std::string {  // J0 = X, J1 = Y (board B linear axes)
    if (!c.has_word('J') || !is_int_in(c.get_value('J'), 0, 1)) return err("%s needs J0 or J1", code.c_str());
    *j = static_cast<int>(c.get_value('J'));
    return "";
  };
  std::string e;

  if (code == "M100") {
    if (!(e = only(Board::A)).empty()) return e;
    if (!c.has_word('S') || !c.has_word('L') || !c.has_word('K')) return err("M100 needs S<mN> L<mN> K<N/m>");
    ForceSetpoint sp;
    sp.force_mN = c.get_value('S');
    sp.limit_mN = c.get_value('L');
    sp.k_N_per_m = c.get_value('K');
    if (!(sp.force_mN > 0) || !(sp.limit_mN > sp.force_mN) || !(sp.k_N_per_m > 0))
      return err("M100 needs S > 0, L > S, K > 0");
    return be_.force_enable(sp);
  }
  if (code == "M101") {
    if (!(e = only(Board::A)).empty()) return e;
    return be_.force_disable();
  }
  if (code == "M110") {
    if (!c.has_word('R') || !(c.get_value('R') >= 1.0f) || !(c.get_value('R') <= 1000.0f))
      return err("M110 needs R<Hz> in 1..1000");
    uint8_t f = (c.has_word('P') ? kFieldPos : 0) | (c.has_word('F') ? kFieldForce : 0) | (c.has_word('E') ? kFieldErr : 0);
    if (f == 0) f = kFieldPos | kFieldErr | (a ? kFieldForce : 0);
    return be_.telemetry_start(c.get_value('R'), f);
  }
  if (code == "M111") return be_.telemetry_stop();
  if (code == "M120") {
    int j;
    if (!(e = only(Board::B)).empty() || !(e = axis(&j)).empty()) return e;
    if (c.has_word('B')) return be_.lut_begin(j);
    if (c.has_word('P') || c.has_word('Q')) {
      if (!c.has_word('P') || !c.has_word('Q')) return err("M120 point needs P<raw mm> and Q<true mm>");
      return be_.lut_add(j, c.get_value('P'), c.get_value('Q'));
    }
    if (c.has_word('C')) {
      const float n = c.get_value('N', 0), d = c.get_value('D', 0);
      if (!(n >= 0) || !(d >= 0)) return err("M120 N and D must be >= 0");
      return be_.lut_commit(j, c.has_word('S'), static_cast<uint32_t>(n), c.get_value('T', NAN),
                            static_cast<uint32_t>(d));
    }
    return be_.lut_report(j);
  }
  if (code == "M121") return be_.status_report();
  if (code == "M122") {
    int j;
    if (!(e = only(Board::B)).empty() || !(e = axis(&j)).empty()) return e;
    const float n = c.get_value('N', 16);
    if (!is_int_in(n, 1, 1000)) return err("M122 N must be 1..1000");
    return be_.raw_position(j, static_cast<int>(n));
  }
  if (code == "M123") {
    int j;
    if (!(e = only(Board::B)).empty() || !(e = axis(&j)).empty()) return e;
    return be_.home_phase(j, c.has_word('S'));
  }
  if (code == "M124") {
    if (!(e = only(Board::B)).empty()) return e;
    if (!c.has_word('S') || !is_int_in(c.get_value('S'), 0, 1)) return err("M124 needs S0 or S1");
    return be_.theta_attach(c.get_value('S') == 1.0f);
  }
  if (code == "M125") {
    if (!(e = only(Board::A)).empty()) return e;
    if (c.has_word('Q') && !(std::fabs(c.get_value('Q')) <= 180.0f)) return err("M125 Q must be -180..180 deg");
    return be_.workspace_yaw(c.has_word('Q'), c.get_value('Q', 0), c.has_word('S'));
  }
  if (code == "M126") {
    float v[4] = {NAN, NAN, NAN, NAN};
    bool set;
    if (a) {
      if (c.has_word('X') || c.has_word('U') || c.has_word('Y') || c.has_word('V')) return err("M126 on board A takes L H");
      v[0] = word_or_nan(c, 'L');
      v[1] = word_or_nan(c, 'H');
      set = c.has_word('L') || c.has_word('H');
      for (int i = 0; i < 2; i++)
        if (!std::isnan(v[i]) && !(v[i] >= 0.0f && v[i] <= 83.0f)) return err("M126 guard must be within 0..83 deg");
    } else {
      if (c.has_word('L') || c.has_word('H')) return err("M126 on board B takes X U Y V");
      v[0] = word_or_nan(c, 'X');
      v[1] = word_or_nan(c, 'U');
      v[2] = word_or_nan(c, 'Y');
      v[3] = word_or_nan(c, 'V');
      set = c.has_word('X') || c.has_word('U') || c.has_word('Y') || c.has_word('V');
      for (float x : v)  // hard stops at ±26.5 mm (PRS-CXY-R01): a soft limit must stay inside them
        if (!std::isnan(x) && !(std::fabs(x) < 26.5f)) return err("M126 limits must be inside the ±26.5 mm hard stops");
    }
    return be_.soft_limits(set, v, c.has_word('S'));
  }
  if (code == "M127") {
    if (!c.has_word('J') || !is_int_in(c.get_value('J'), 0, 2)) return err("M127 needs J0..J2");
    const bool set = c.has_word('A');
    if (set && !(c.get_value('A') > 0.0f && c.get_value('A') <= 1.0f)) return err("M127 A must be in (0, 1]");
    return be_.amplitude(static_cast<int>(c.get_value('J')), set, c.get_value('A', 0), c.has_word('S'));
  }
  if (code == "M128") {
    if (!(e = only(Board::B)).empty()) return e;
    const float k = word_or_nan(c, 'K'), w = word_or_nan(c, 'W');
    if (!std::isnan(k) && !(k > 0.0f && k <= 1000.0f)) return err("M128 K must be in (0, 1000] rad/(um s)");
    if (!std::isnan(w) && !(w >= 0.0f && w <= 100.0f)) return err("M128 W must be 0..100 um");
    int d = -1;
    if (c.has_word('D')) {
      if (!is_int_in(c.get_value('D'), 0, 1)) return err("M128 D must be 0 or 1");
      d = static_cast<int>(c.get_value('D'));
    }
    return be_.coarse_params(!std::isnan(k) || !std::isnan(w) || d >= 0, k, w, d, c.has_word('S'));
  }
  return err("unknown machine command");
}

}  // namespace mcore
