// FW-MOT (MCORE-52) host tests, MIT. FW-MOT-R11 (coarse dual loop on a simulated plant), R04 (force loop on a
// spring model), R05 (fault latch).
#include <unity.h>

#include <cmath>
#include <cstdio>
#include <random>

#include "mcore/math/coarse_loop.h"
#include "mcore/math/fault_latch.h"
#include "mcore/math/force_loop.h"

using namespace mcore;

void setUp() {}
void tearDown() {}

// ---- Coarse axis plant (calc C3): field → nut (open-loop stepper, ±1 µm microstep non-linearity) → backlash →
// carriage with an axial mode; linear encoder with 25 nm rms noise and 2.86 nm LSB (calc C2). 30 kHz servo pass.
struct CoarsePlant {
  float g;                 // rad per mm
  float backlash_mm;       // total play
  float mode_hz, zeta;     // axial mode
  float drive = 0, x = 0, v = 0;
  std::mt19937 rng{7};
  std::normal_distribution<float> noise{0.0f, 25e-6f};
  void step(float field, float dt) {
    const float nut = field / g + 1e-3f * std::sin(4.0f * field);  // microstep error ±1 µm, 4 per electrical turn
    if (nut - drive > 0.5f * backlash_mm) drive = nut - 0.5f * backlash_mm;
    if (nut - drive < -0.5f * backlash_mm) drive = nut + 0.5f * backlash_mm;
    const float w = 6.2831853f * mode_hz;
    // semi-implicit Euler, 10 sub-steps per servo pass
    for (int i = 0; i < 10; i++) {
      const float h = dt / 10;
      v += (w * w * (drive - x) - 2 * zeta * w * v) * h;
      x += v * h;
    }
  }
  float measure() {
    const float lsb = 6.0f / (1 << 21);
    return std::round((x + noise(rng)) / lsb) * lsb;
  }
};

// trapezoid profile (upstream defaults: F 10 mm/s, acceleration 500 mm/s²)
static float profile(float t, float dist, float vmax = 10.0f, float acc = 500.0f) {
  const float s = dist < 0 ? -1.0f : 1.0f;
  const float d = std::fabs(dist), ta = vmax / acc, da = 0.5f * acc * ta * ta;
  const float tc = (d - 2 * da) / vmax, T = 2 * ta + tc;
  if (t <= 0) return 0;
  if (t < ta) return s * 0.5f * acc * t * t;
  if (t < ta + tc) return s * (da + vmax * (t - ta));
  if (t < T) return s * (d - 0.5f * acc * (T - t) * (T - t));
  return s * d;
}

struct MoveResult {
  float settle_ms;  // time after the profile ends until |e| ≤ 2 µm for good
  float max_err_um;
  Fault fault;
};

static MoveResult run_move(CoarseLoop& loop, CoarsePlant& p, float from, float dist, float tail_s = 0.5f) {
  const float dt = 1.0f / 30000.0f;
  const float T = 2 * 0.02f + (std::fabs(dist) - 2 * 0.1f) / 10.0f;
  float last_bad = 0, max_e = 0, field = 0;
  for (float t = 0; t < T + tail_s; t += dt) {
    const float target = from + profile(t, dist);
    field = loop.update(target, p.measure(), dt);
    p.step(field, dt);
    const float e = std::fabs(target - p.x) * 1e3f;
    max_e = std::fmax(max_e, e);
    if (e > 2.0f) last_bad = t;
  }
  return {std::fmax(0.0f, (last_bad - T) * 1e3f), max_e, loop.fault()};
}

void test_coarse_settles_within_300ms_with_backlash() {
  // R11: 10 mm at 10 mm/s, settle to ±2 µm ≤ 300 ms, with 20 µm backlash (PRS-CXY budget, UNVERIFIED) and the
  // lowest axial mode of the PRS-CXY estimate (198 Hz); damping ζ = 0.2 assumed (UNVERIFIED, measured in 05).
  const float dampings[] = {0.2f, 0.1f};
  for (float zeta : dampings) {
    CoarseLoop loop;
    CoarsePlant p{loop.gain_rad_per_mm(), 0.020f, 198.0f, zeta};
    loop.engage(p.measure(), 0.0f);
    MoveResult fwd = run_move(loop, p, 0.0f, 10.0f);
    MoveResult back = run_move(loop, p, 10.0f, -10.0f);  // reversal through the backlash
    char msg[160];
    std::snprintf(msg, sizeof(msg), "zeta %.2f: settle fwd %.1f ms, back %.1f ms; max following error %.1f / %.1f um",
                  zeta, fwd.settle_ms, back.settle_ms, fwd.max_err_um, back.max_err_um);
    TEST_MESSAGE(msg);
    TEST_ASSERT_EQUAL_MESSAGE(int(Fault::None), int(loop.fault()), msg);
    TEST_ASSERT_TRUE_MESSAGE(fwd.settle_ms <= 300.0f && back.settle_ms <= 300.0f, msg);
    TEST_ASSERT_TRUE_MESSAGE(std::fabs(p.x - 0.0f) < 0.002f, msg);
  }
}

void test_coarse_low_damping_needs_lower_gain() {
  // Finding (build-log): with the design gain (79 rad/(µm·s), 40 Hz crossover) the loop is unstable if the 198 Hz
  // axial mode has ζ ≲ 0.05, because |L| at the mode ≈ (40/198)·Q. `M128 K` lowers the gain: at K = 20 (10 Hz
  // crossover, τ = 16 ms) the same plant is stable and still settles far inside 300 ms.
  const float dampings[] = {0.05f, 0.02f};
  for (float zeta : dampings) {
    {
      CoarseLoop hot;
      CoarsePlant p{hot.gain_rad_per_mm(), 0.020f, 198.0f, zeta};
      hot.engage(p.measure(), 0.0f);
      run_move(hot, p, 0.0f, 10.0f);
      TEST_ASSERT_EQUAL(int(Fault::FollowingError), int(hot.fault()));  // documents the instability
    }
    CoarseLoopParams prm;
    prm.ki_rad_per_um_s = 20.0f;
    CoarseLoop loop(prm);
    CoarsePlant p{loop.gain_rad_per_mm(), 0.020f, 198.0f, zeta};
    loop.engage(p.measure(), 0.0f);
    MoveResult fwd = run_move(loop, p, 0.0f, 10.0f);
    MoveResult back = run_move(loop, p, 10.0f, -10.0f);
    char msg[128];
    std::snprintf(msg, sizeof(msg), "K 20, zeta %.2f: settle fwd %.1f ms, back %.1f ms", zeta, fwd.settle_ms,
                  back.settle_ms);
    TEST_MESSAGE(msg);
    TEST_ASSERT_EQUAL_MESSAGE(int(Fault::None), int(loop.fault()), msg);
    TEST_ASSERT_TRUE_MESSAGE(fwd.settle_ms <= 300.0f && back.settle_ms <= 300.0f, msg);
  }
}

void test_coarse_engage_keeps_field_and_freeze_window() {
  CoarseLoop loop;
  loop.engage(5.0f, 1.234f);
  // at the engaged position the commanded field is exactly the field it had: no jump on M17
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.234f, loop.update(5.0f, 5.0f, 1e-4f));
  // inside ±0.25 µm the integrator is frozen
  loop.update(5.0f, 5.0f - 0.0002f, 1e-3f);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, loop.theta_c());
  TEST_ASSERT_TRUE(loop.in_position());
  loop.update(5.0f, 5.0f - 0.001f, 1e-3f);  // 1 µm error: 79 rad/(µm·s) · 1 µm · 1 ms
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.079f, loop.theta_c());
}

void test_coarse_blocked_axis_latches_following_error() {
  CoarseLoop loop;
  loop.engage(0.0f, 0.0f);
  // carriage blocked at 0 while the target is 0.1 mm away: theta_c grows to 4π → FollowingError (code 12)
  for (int i = 0; i < 30000 && loop.fault() == Fault::None; i++) loop.update(0.1f, 0.0f, 1.0f / 30000);
  TEST_ASSERT_EQUAL(int(Fault::FollowingError), int(loop.fault()));
}

void test_same_direction_approach() {
  float via;
  TEST_ASSERT_TRUE(approach_via_point(10.0f, 2.0f, 0.05f, &via));
  TEST_ASSERT_EQUAL_FLOAT(1.95f, via);
  TEST_ASSERT_FALSE(approach_via_point(2.0f, 10.0f, 0.05f, &via));
  TEST_ASSERT_FALSE(approach_via_point(2.0f, 2.0f, 0.05f, &via));
}

// ---- Force loop on a spring (calc C6): fine stage Z follows dz with a 100 Hz first-order lag (position loop
// bandwidth ≥ 100 Hz, UNVERIFIED); contact at z_s, F = k·(z_s − z) when pressed; 4 kHz tick, one sample per tick
// with one tick of latency (design §3.4).
struct ForceSim {
  float k;          // N/m
  float z = 0.0f;   // mm, stage Z (= dz, the planner part is constant)
  float surface;    // mm
  float force() const { return z < surface ? k * (surface - z) : 0.0f; }  // N/m · mm = mN
  void step(float dz_cmd, float dt) { z += (dz_cmd - z) * (1.0f - std::exp(-6.2831853f * 100.0f * dt)); }
};

void test_force_loop_regulates_and_tracks_ramp() {
  const float ks[] = {50.0f, 200.0f};  // PRS-T1S-R03 range of M100 K
  for (float k : ks) {
    ForceLoop f;
    ForceSetpoint sp;
    sp.force_mN = 1.0f;
    sp.limit_mN = 5.0f;
    sp.k_N_per_m = k;
    TEST_ASSERT_TRUE(f.enable(sp));
    ForceSim sim{k, 0.0f, -0.004f};  // surface 4 µm below the start
    const float dt = 1.0f / 4000.0f;
    float sample = sim.force(), worst_after = 0;
    for (int i = 0; i < 8000; i++) {  // 2 s; surface ramps 1 µm/s after 1 s (0.2 mrad slope at 5 mm/s, calc C6)
      const float t = i * dt;
      if (t > 1.0f) sim.surface -= 1e-3f * dt;
      f.tick(sample, true, dt);
      sample = sim.force();  // read now, used next tick
      sim.step(f.dz_mm(), dt);
      if (t > 0.5f) worst_after = std::fmax(worst_after, std::fabs(sim.force() - sp.force_mN));
    }
    char msg[96];
    std::snprintf(msg, sizeof(msg), "k %.0f N/m: worst |F - S| after 0.5 s = %.4f mN", k, worst_after);
    TEST_MESSAGE(msg);
    TEST_ASSERT_EQUAL(int(Fault::None), int(f.fault()));
    TEST_ASSERT_TRUE_MESSAGE(worst_after < 0.1f, msg);  // ±10 % of 1 mN (PRS-T1S-R02)
  }
}

void test_force_limit_trips_and_retracts() {
  ForceLoop f;
  ForceSetpoint sp;
  sp.force_mN = 1.0f;
  sp.limit_mN = 3.0f;
  sp.k_N_per_m = 100.0f;
  TEST_ASSERT_TRUE(f.enable(sp));
  f.take_dz(-0.1f);
  f.tick(3.5f, true, 0.00025f);
  TEST_ASSERT_EQUAL(int(Fault::ForceLimit), int(f.fault()));
  for (int i = 0; i < 4000; i++) f.tick(0.0f, true, 0.00025f);  // 1 s: 0.2 mm at 10 mm/s takes 20 ms
  TEST_ASSERT_EQUAL(int(ForceLoop::State::Retracted), int(f.state()));
  TEST_ASSERT_FLOAT_WITHIN(1e-5f, 0.1f, f.dz_mm());
  // dz runaway (no contact) trips too
  ForceLoop g;
  TEST_ASSERT_TRUE(g.enable(sp));
  for (int i = 0; i < 40000 && g.fault() == Fault::None; i++) g.tick(0.0f, true, 0.00025f);
  TEST_ASSERT_EQUAL(int(Fault::ForceLimit), int(g.fault()));
  TEST_ASSERT_TRUE(g.dz_mm() < -0.25f);
  // bad set-points are refused
  ForceSetpoint bad = sp;
  bad.limit_mN = 0.5f;
  TEST_ASSERT_FALSE(g.enable(bad));
}

void test_fault_latch_first_wins_and_clear_needs_enable() {
  FaultLatch l;
  TEST_ASSERT_TRUE(l.ok());
  TEST_ASSERT_TRUE(l.latch(Fault::EnableLost));
  TEST_ASSERT_FALSE(l.latch(Fault::EncoderCrc));
  TEST_ASSERT_EQUAL(int(Fault::EnableLost), int(l.take_report()));
  TEST_ASSERT_EQUAL(int(Fault::None), int(l.take_report()));  // reported once
  TEST_ASSERT_FALSE(l.clear(false));
  TEST_ASSERT_EQUAL(int(Fault::EnableLost), int(l.active()));
  TEST_ASSERT_TRUE(l.clear(true));
  TEST_ASSERT_TRUE(l.ok());
  TEST_ASSERT_TRUE(l.latch(Fault::SoftLimit));
  TEST_ASSERT_EQUAL(int(Fault::SoftLimit), int(l.take_report()));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_coarse_settles_within_300ms_with_backlash);
  RUN_TEST(test_coarse_low_damping_needs_lower_gain);
  RUN_TEST(test_coarse_engage_keeps_field_and_freeze_window);
  RUN_TEST(test_coarse_blocked_axis_latches_following_error);
  RUN_TEST(test_same_direction_approach);
  RUN_TEST(test_force_loop_regulates_and_tracks_ramp);
  RUN_TEST(test_force_limit_trips_and_retracts);
  RUN_TEST(test_fault_latch_first_wins_and_clear_needs_enable);
  return UNITY_END();
}
