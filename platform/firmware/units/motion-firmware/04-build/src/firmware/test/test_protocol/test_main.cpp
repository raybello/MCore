// FW-MOT (MCORE-52) host tests, MIT. FW-MOT-R16 (ICD-06 M100–M128 parsing, one reply per command, async line
// format), R06 (telemetry line), R05/R09 (fault line), R12 (limit argument checks).
#include <unity.h>

#include <algorithm>
#include <cmath>
#include <cstring>
#include <random>
#include <string>
#include <vector>

#include "command_parser/command_parser.h"
#include "mcore/math/protocol.h"

using namespace mcore;

namespace {
struct FakeBackend : IMcoreBackend {
  std::vector<std::string> calls;
  std::string next;  // reply of the next call ("" = ok)
  std::string rec(const std::string& c) {
    calls.push_back(c);
    std::string r = next;
    next.clear();
    return r;
  }
  static std::string f(float v) {
    char b[32];
    std::snprintf(b, sizeof(b), "%g", static_cast<double>(v));
    return b;
  }
  std::string force_enable(const ForceSetpoint& s) override {
    return rec("force " + f(s.force_mN) + " " + f(s.limit_mN) + " " + f(s.k_N_per_m));
  }
  std::string force_disable() override { return rec("force off"); }
  std::string telemetry_start(float r, uint8_t fl) override { return rec("tel " + f(r) + " " + std::to_string(fl)); }
  std::string telemetry_stop() override { return rec("tel off"); }
  std::string lut_begin(int a) override { return rec("lut begin " + std::to_string(a)); }
  std::string lut_add(int a, float r, float t) override { return rec("lut add " + std::to_string(a) + " " + f(r) + " " + f(t)); }
  std::string lut_commit(int a, bool s, uint32_t n, float t, uint32_t d) override {
    return rec("lut commit " + std::to_string(a) + " " + std::to_string(s) + " " + std::to_string(n) + " " +
               (std::isnan(t) ? std::string("nan") : f(t)) + " " + std::to_string(d));
  }
  std::string lut_report(int a) override { return rec("lut report " + std::to_string(a)); }
  std::string status_report() override { return rec("status"); }
  std::string raw_position(int a, int n) override { return rec("raw " + std::to_string(a) + " " + std::to_string(n)); }
  std::string home_phase(int a, bool c) override { return rec("phase " + std::to_string(a) + " " + std::to_string(c)); }
  std::string theta_attach(bool a) override { return rec("theta " + std::to_string(a)); }
  std::string workspace_yaw(bool s, float y, bool v) override {
    return rec("yaw " + std::to_string(s) + " " + f(y) + " " + std::to_string(v));
  }
  std::string soft_limits(bool s, const float v[4], bool save) override {
    std::string r = "limits " + std::to_string(s);
    for (int i = 0; i < 4; i++) r += " " + (std::isnan(v[i]) ? std::string("nan") : f(v[i]));
    return rec(r + " " + std::to_string(save));
  }
  std::string amplitude(int j, bool s, float a, bool v) override {
    return rec("amp " + std::to_string(j) + " " + std::to_string(s) + " " + f(a) + " " + std::to_string(v));
  }
  std::string coarse_params(bool s, float k, float w, int d, bool v) override {
    return rec("coarse " + std::to_string(s) + " " + (std::isnan(k) ? std::string("nan") : f(k)) + " " +
               (std::isnan(w) ? std::string("nan") : f(w)) + " " + std::to_string(d) + " " + std::to_string(v));
  }
};

std::string run(McodeHandler& h, const char* line) {
  GCodeCommand c;
  TEST_ASSERT_EQUAL(int(GCodeCommand::EParseStatus::OK), int(c.from_command_str(line)));
  TEST_ASSERT_TRUE_MESSAGE(McodeHandler::is_mcore_code(c.get_command()), line);
  return h.handle(c);
}

void expect_ok(McodeHandler& h, FakeBackend& b, const char* line, const char* call) {
  const size_t n = b.calls.size();
  TEST_ASSERT_EQUAL_STRING_MESSAGE("ok\n", run(h, line).c_str(), line);
  TEST_ASSERT_EQUAL_MESSAGE(n + 1, b.calls.size(), line);
  TEST_ASSERT_EQUAL_STRING_MESSAGE(call, b.calls.back().c_str(), line);
}

void expect_error(McodeHandler& h, FakeBackend& b, const char* line) {
  const size_t n = b.calls.size();
  const std::string r = run(h, line);
  TEST_ASSERT_TRUE_MESSAGE(r.compare(0, 7, "error: ") == 0, line);
  TEST_ASSERT_EQUAL_MESSAGE('\n', r.back(), line);
  TEST_ASSERT_EQUAL_MESSAGE(1, (int)std::count(r.begin(), r.end(), '\n'), line);  // exactly one line
  TEST_ASSERT_EQUAL_MESSAGE(n, b.calls.size(), line);                            // backend not called
}
}  // namespace

void setUp() {}
void tearDown() {}

void test_code_set_outside_upstream() {
  const char* ours[] = {"M100", "M101", "M110", "M111", "M120", "M121", "M122", "M123", "M124", "M125", "M126", "M127", "M128"};
  for (const char* c : ours) TEST_ASSERT_TRUE(McodeHandler::is_mcore_code(c));
  const char* not_ours[] = {"M3", "M17", "M18", "M50", "M57", "M59", "M204", "M102", "M112", "M129", "M1200", "G1"};
  for (const char* c : not_ours) TEST_ASSERT_FALSE_MESSAGE(McodeHandler::is_mcore_code(c), c);
}

void test_board_a_commands() {
  FakeBackend b;
  McodeHandler h(Board::A, b);
  expect_ok(h, b, "M100 S1.5 L5 K120", "force 1.5 5 120");
  expect_ok(h, b, "M101", "force off");
  expect_ok(h, b, "M110 R200 P E", "tel 200 5");
  expect_ok(h, b, "M110 R1000", "tel 1000 7");  // no field words: all fields
  expect_ok(h, b, "M111", "tel off");
  expect_ok(h, b, "M121", "status");
  expect_ok(h, b, "M125 Q12.5 S", "yaw 1 12.5 1");
  expect_ok(h, b, "M125", "yaw 0 0 0");
  expect_ok(h, b, "M126 L5 H78 S", "limits 1 5 78 nan nan 1");
  expect_ok(h, b, "M126", "limits 0 nan nan nan nan 0");
  expect_ok(h, b, "M127 J2 A0.4 S", "amp 2 1 0.4 1");
  expect_ok(h, b, "M127 J0", "amp 0 0 0 0");
  expect_error(h, b, "M100 S1 L5");        // K missing
  expect_error(h, b, "M100 S2 L1 K100");   // L <= S
  expect_error(h, b, "M100 S-1 L5 K100");
  expect_error(h, b, "M110 R0");
  expect_error(h, b, "M110 R2000");
  expect_error(h, b, "M110");
  expect_error(h, b, "M125 Q190");
  expect_error(h, b, "M126 L-1");
  expect_error(h, b, "M126 X-20");         // board-B words on board A
  expect_error(h, b, "M127 J3 A0.4");
  expect_error(h, b, "M127 J0 A1.2");
  expect_error(h, b, "M127 J0 A0");
  for (const char* l : {"M120 J0 B", "M122 J0", "M123 J0 S", "M124 S1", "M128 K10"}) expect_error(h, b, l);
}

void test_board_b_commands() {
  FakeBackend b;
  McodeHandler h(Board::B, b);
  expect_ok(h, b, "M120 J0 B", "lut begin 0");
  expect_ok(h, b, "M120 J1 P-12.003 Q-12", "lut add 1 -12.003 -12");
  expect_ok(h, b, "M120 J0 C S N4711 T20.5 D1797206400", "lut commit 0 1 4711 20.5 1797206400");
  expect_ok(h, b, "M120 J0 C", "lut commit 0 0 0 nan 0");
  expect_ok(h, b, "M120 J1", "lut report 1");
  expect_ok(h, b, "M122 J1", "raw 1 16");
  expect_ok(h, b, "M122 J0 N100", "raw 0 100");
  expect_ok(h, b, "M123 J1 S", "phase 1 1");
  expect_ok(h, b, "M123 J0", "phase 0 0");
  expect_ok(h, b, "M124 S1", "theta 1");
  expect_ok(h, b, "M124 S0", "theta 0");
  expect_ok(h, b, "M126 X-25 U25.5 S", "limits 1 -25 25.5 nan nan 1");
  expect_ok(h, b, "M128 K20 W0.5 D1 S", "coarse 1 20 0.5 1 1");
  expect_ok(h, b, "M128", "coarse 0 nan nan -1 0");
  expect_ok(h, b, "M110 R200 F", "tel 200 2");
  expect_error(h, b, "M120 B");            // J missing
  expect_error(h, b, "M120 J2 B");
  expect_error(h, b, "M120 J0 P1");        // Q missing
  expect_error(h, b, "M122 J0 N0");
  expect_error(h, b, "M122 J0 N1.5");
  expect_error(h, b, "M124 S2");
  expect_error(h, b, "M124");
  expect_error(h, b, "M126 X-26.5");       // on the hard stop
  expect_error(h, b, "M126 U27");
  expect_error(h, b, "M126 L5");           // board-A words on board B
  expect_error(h, b, "M128 K0");
  expect_error(h, b, "M128 D2");
  expect_error(h, b, "M128 W-1");
  for (const char* l : {"M100 S1 L5 K100", "M101", "M125 Q1"}) expect_error(h, b, l);
}

void test_backend_errors_and_report_lines_framed() {
  FakeBackend b;
  McodeHandler h(Board::B, b);
  b.next = "enable=1 fault=0 crc=0,0,-1\n";
  TEST_ASSERT_EQUAL_STRING("enable=1 fault=0 crc=0,0,-1\nok\n", run(h, "M121").c_str());
  b.next = "busy";
  TEST_ASSERT_EQUAL_STRING("busy\n", run(h, "M120 J0 C").c_str());
  b.next = "error: not calibrated";
  TEST_ASSERT_EQUAL_STRING("error: not calibrated\n", run(h, "M122 J0").c_str());
}

void test_fuzz_every_line_gets_exactly_one_reply() {
  // R16 verification: random M1xx lines through the upstream line parser + handler; each produces one reply that
  // ends in "ok\n" or is a single "error: …\n" line.
  FakeBackend b;
  McodeHandler ha(Board::A, b), hb(Board::B, b);
  std::mt19937 rng(1234);
  const char* codes[] = {"M100", "M101", "M110", "M111", "M120", "M121", "M122", "M123", "M124", "M125", "M126", "M127", "M128"};
  const char letters[] = "ABCDEFHJKLNPQRSTUVWXYZ";
  for (int i = 0; i < 20000; i++) {
    std::string line = codes[rng() % 13];
    const int words = rng() % 6;
    for (int w = 0; w < words; w++) {
      line += ' ';
      line += letters[rng() % (sizeof(letters) - 1)];
      if (rng() % 4) line += std::to_string(static_cast<int>(rng() % 4000) - 2000) + (rng() % 2 ? ".5" : "");
    }
    GCodeCommand c;
    TEST_ASSERT_EQUAL(int(GCodeCommand::EParseStatus::OK), int(c.from_command_str(line.c_str())));
    const std::string r = (i % 2 ? ha : hb).handle(c);
    const bool ok = r.size() >= 3 && r.compare(r.size() - 3, 3, "ok\n") == 0;
    const bool error = r.compare(0, 7, "error: ") == 0 && std::count(r.begin(), r.end(), '\n') == 1;
    TEST_ASSERT_TRUE_MESSAGE(ok != error, line.c_str());
  }
}

void test_telemetry_and_fault_lines() {
  char buf[160];
  TelemetrySample s;
  s.t_us = 123456;
  s.pos[0] = 1.25f;
  s.pos[1] = -0.5f;
  s.pos[2] = 3.0f;
  s.err_um[0] = 0.1f;
  s.err_um[1] = -0.2f;
  s.err_um[2] = 0.05f;
  s.force_mN = 1.0f;
  s.force_valid = true;
  int n = format_telemetry(buf, sizeof(buf), Board::A, kFieldPos | kFieldForce | kFieldErr, s);
  TEST_ASSERT_EQUAL_STRING(
      "#T t=123456 x=1.250000 y=-0.500000 z=3.000000 f=1.0000 ex=0.1000 ey=-0.2000 ez=0.0500\n", buf);
  TEST_ASSERT_EQUAL((int)std::strlen(buf), n);
  TEST_ASSERT_TRUE(n <= 107);  // calc C7 longest line
  format_telemetry(buf, sizeof(buf), Board::B, kFieldPos | kFieldForce, s);
  TEST_ASSERT_EQUAL_STRING("#T t=123456 x=1.250000 y=-0.500000 a=3.0000\n", buf);  // no force on B
  format_telemetry(buf, sizeof(buf), Board::B, kFieldErr, s);
  TEST_ASSERT_EQUAL_STRING("#T t=123456 ex=0.1000 ey=-0.2000 ea=0.0500\n", buf);
  TEST_ASSERT_EQUAL_STRING("!F code=1 msg=enable lost\n", format_fault(Fault::EnableLost).c_str());
  TEST_ASSERT_EQUAL_STRING("!F code=50 msg=vm undervoltage\n", format_fault(Fault::VmUndervoltage).c_str());
  // small buffer: truncated but always NUL-terminated
  char tiny[16];
  format_telemetry(tiny, sizeof(tiny), Board::A, kFieldPos, s);
  TEST_ASSERT_EQUAL(15, (int)std::strlen(tiny));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_code_set_outside_upstream);
  RUN_TEST(test_board_a_commands);
  RUN_TEST(test_board_b_commands);
  RUN_TEST(test_backend_errors_and_report_lines_framed);
  RUN_TEST(test_fuzz_every_line_gets_exactly_one_reply);
  RUN_TEST(test_telemetry_and_fault_lines);
  return UNITY_END();
}
