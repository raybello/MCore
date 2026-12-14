// FW-MOT (MCORE-52) host tests, MIT. FW-MOT-R03 (LUT), R09 (encoder integrity), R10 (homing phase), R14 (calib files).
#include <unity.h>

#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>

#include "mcore/math/calib_file.h"
#include "mcore/math/linear_encoder.h"
#include "mcore/math/uniform_lut.h"

using namespace mcore;

void setUp() {}
void tearDown() {}

static int32_t wrap(int64_t c) { return static_cast<int32_t>(((c % kMt6835Cpr) + kMt6835Cpr) % kMt6835Cpr); }

void test_crc8_matches_reference_vectors() {
  // reference: bitwise CRC-8/0x07 over the 3 frame bytes, computed independently byte by byte
  auto ref = [](uint32_t a, uint8_t st) {
    uint8_t b[3] = {uint8_t(a >> 13), uint8_t(a >> 5), uint8_t(((a & 0x1F) << 3) | (st & 7))};
    uint8_t c = 0;
    for (uint8_t x : b) {
      for (int i = 7; i >= 0; i--) {
        bool fb = ((c >> 7) & 1) ^ ((x >> i) & 1);
        c = uint8_t(c << 1);
        if (fb) c ^= 0x07;
      }
    }
    return c;
  };
  const uint32_t angles[] = {0, 1, 0x1FFFFF, 0x0ABCDE, 0x155555, 123456};
  for (uint32_t a : angles)
    for (uint8_t st = 0; st < 8; st++) TEST_ASSERT_EQUAL_HEX8(ref(a, st), mt6835_crc8(a, st));
  TEST_ASSERT_EQUAL_HEX8(0x00, mt6835_crc8(0, 0));
}

void test_unwrap_over_full_travel_both_directions() {
  // 53 mm of travel = 8.8 periods, 1 µm steps forward then back; counts stay exact (R03, calc C2)
  LinearEncoderTrack t;
  const int64_t start = 12345;
  int64_t truth = start;
  t.update(wrap(truth), 0);
  const int32_t step = t.mm_to_counts(0.001f);
  for (int i = 0; i < 53000; i++) {
    truth += step;
    TEST_ASSERT_EQUAL(int(LinearEncoderTrack::Sample::Ok), int(t.update(wrap(truth), 0)));
  }
  TEST_ASSERT_EQUAL_INT32(static_cast<int32_t>(truth), t.counts());
  for (int i = 0; i < 53000; i++) {
    truth -= step;
    t.update(wrap(truth), 0);
  }
  TEST_ASSERT_EQUAL_INT32(static_cast<int32_t>(start), t.counts());
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 6.0f, t.counts_to_mm(kMt6835Cpr));
}

void test_bad_samples_held_then_fault_after_three() {
  LinearEncoderTrack t;
  t.update(1000, 0);
  t.update(2000, 0);
  // one CRC error: held, counts unchanged even though the garbage raw differs
  TEST_ASSERT_EQUAL(int(LinearEncoderTrack::Sample::HeldBadCrc), int(t.update(900000, kMt6835CrcError)));
  TEST_ASSERT_EQUAL_INT32(2000, t.counts());
  TEST_ASSERT_EQUAL(int(LinearEncoderTrack::Sample::HeldWeakField), int(t.update(3000, kMt6835StatusWeakField)));
  TEST_ASSERT_EQUAL(int(LinearEncoderTrack::Sample::Ok), int(t.update(3000, 0)));  // run reset
  TEST_ASSERT_EQUAL_INT32(3000, t.counts());
  t.update(5, kMt6835CrcError);
  t.update(5, kMt6835CrcError);
  TEST_ASSERT_EQUAL(int(LinearEncoderTrack::Sample::Fault), int(t.update(5, kMt6835CrcError)));
  TEST_ASSERT_EQUAL(int(Fault::EncoderCrc), int(t.fault()));
  TEST_ASSERT_EQUAL_UINT32(4, t.crc_errors());
  TEST_ASSERT_EQUAL_UINT32(1, t.weak_field_errors());
  TEST_ASSERT_EQUAL_INT32(3000, t.counts());
  LinearEncoderTrack w;
  w.update(10, 0);
  for (int i = 0; i < 3; i++) w.update(10, kMt6835StatusWeakField);
  TEST_ASSERT_EQUAL(int(Fault::EncoderWeakField), int(w.fault()));
}

void test_crc_self_test() {
  TEST_ASSERT_TRUE(crc_self_test_passed(1000, 0));
  TEST_ASSERT_TRUE(crc_self_test_passed(1000, 900));
  TEST_ASSERT_FALSE(crc_self_test_passed(1000, 996));  // chip that always returns CRC 0: ~255/256 fail
  TEST_ASSERT_FALSE(crc_self_test_passed(0, 0));
}

void test_home_phase_selects_same_count_under_stall_scatter() {
  // R10 / calc C9: commissioned phase = stall phase + π; later stalls scatter by up to ±1.5 mm (= ±CPR/4) and
  // must give the same home count.
  const int32_t stall0 = -9 * kMt6835Cpr + 777777;
  const int32_t phase = home_phase_from_stall(stall0);
  const int32_t home0 = home_counts_from_stall(stall0, phase);
  TEST_ASSERT_EQUAL_INT32(stall0 + kMt6835Cpr / 2, home0);
  const int32_t quarter = kMt6835Cpr / 4;
  for (int32_t d = -quarter; d <= quarter; d += quarter / 50)
    TEST_ASSERT_EQUAL_INT32(home0, home_counts_from_stall(stall0 + d, phase));
}

static float glass_error_um(float x) {
  // synthetic error of the magnet strip vs. glass scale, ≈ 54 µm p-p (PRS-CXY EF): 6 mm magnet period, a slow bow,
  // a scale slope, and magnet-to-magnet scatter (each 3 mm magnet shifted by its own ±2 µm, smoothed by the field)
  static const float shift[] = {1.3f, -0.7f, 2.0f, -1.9f, 0.4f, -1.1f, 1.7f, 0.2f, -2.0f, 0.9f, -0.3f, 1.5f,
                                -1.4f, 0.6f, 1.9f, -0.8f, 0.1f, -1.6f, 1.1f, 2.0f, -0.5f};
  const float u = (x + 31.5f) / 3.0f;
  const int i = static_cast<int>(std::floor(u));
  const float w = 0.5f - 0.5f * std::cos(3.14159265f * (u - i));
  const float scatter = shift[i % 21] * (1 - w) + shift[(i + 1) % 21] * w;
  return 20.0f * std::sin(6.2831853f * x / 6.0f) + 7.0f * std::sin(6.2831853f * x / 56.0f) + 0.3f * x + scatter;
}

void test_lut_residual_below_0p3um() {
  // R03 verification T: synthetic error curve with magnet scatter → residual ≤ 0.3 µm p-p after the 0.1 mm grid.
  // Measurement noise of the glass-scale points is not filtered by the LUT (it passes 1:1, see the next test).
  UniformLut lut;
  lut.begin();
  for (int i = 0; i <= 1120; i++) {  // host sends (raw, true) pairs every 0.05 mm over -28..28 mm
    const float raw = -28.0f + 0.05f * static_cast<float>(i);
    TEST_ASSERT_TRUE(lut.add_point(raw, raw + 1e-3f * glass_error_um(raw)));
  }
  TEST_ASSERT_TRUE(lut.commit(0.1f));
  TEST_ASSERT_EQUAL(561, lut.size());  // calc C4
  float lo = 1e9f, hi = -1e9f;
  for (float x = -27.9f; x <= 27.9f; x += 0.013f) {
    const float r = lut.correction_um(x) - glass_error_um(x);
    lo = std::fmin(lo, r);
    hi = std::fmax(hi, r);
  }
  char msg[64];
  std::snprintf(msg, sizeof(msg), "LUT residual %.3f um p-p", hi - lo);
  TEST_MESSAGE(msg);
  TEST_ASSERT_TRUE_MESSAGE(hi - lo <= 0.3f, msg);
}

void test_lut_passes_point_noise_one_to_one() {
  UniformLut lut;
  lut.begin();
  std::mt19937 rng(42);
  std::normal_distribution<float> noise(0.0f, 0.05f);  // 50 nm rms point noise
  for (int i = 0; i <= 1120; i++) {
    const float raw = -28.0f + 0.05f * static_cast<float>(i);
    lut.add_point(raw, raw + 1e-3f * noise(rng));
  }
  TEST_ASSERT_TRUE(lut.commit(0.1f));
  double ss = 0;
  for (int i = 0; i < lut.size(); i++) ss += double(lut.data()[i]) * lut.data()[i];
  const float rms = static_cast<float>(std::sqrt(ss / lut.size()));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.05f, rms);
}

void test_lut_unsorted_input_and_clamping() {
  UniformLut lut;
  lut.begin();
  lut.add_point(1.0f, 1.0f + 1e-3f * 2.0f);
  lut.add_point(0.0f, 0.0f);
  lut.add_point(0.5f, 0.5f + 1e-3f * 1.0f);
  TEST_ASSERT_TRUE(lut.commit(0.25f));
  TEST_ASSERT_EQUAL(5, lut.size());
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.5f, lut.correction_um(0.25f));  // µm; float32 of (true − raw) at 1 mm
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 2.0f, lut.correction_um(5.0f));   // held beyond the measured span
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.0f, lut.correction_um(-5.0f));
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 1.0f + 2e-3f, lut.apply(1.0f));
  UniformLut one;
  one.begin();
  one.add_point(0, 0);
  TEST_ASSERT_FALSE(one.commit(0.1f));
}

void test_calib_file_round_trip_and_corruption() {
  float lut[561];
  for (int i = 0; i < 561; i++) lut[i] = 0.01f * i;
  CalibHeader h = calib_header(CalibKind::LutX, "v1.0.7-mcore.1");
  h.scale_serial = 4711;
  h.t0_c = 20.5f;
  h.date_unix = 1797206400u;
  h.grid_min = -28.0f;
  h.grid_step = 0.1f;
  auto bytes = calib_encode(h, lut, 561);
  TEST_ASSERT_EQUAL(64 + 561 * 4 + 4, (int)bytes.size());  // 2.3 KiB per axis (calc C4)
  CalibHeader back;
  std::vector<float> payload;
  TEST_ASSERT_TRUE(calib_decode(bytes.data(), bytes.size(), CalibKind::LutX, &back, &payload));
  TEST_ASSERT_EQUAL_UINT32(4711, back.scale_serial);
  TEST_ASSERT_EQUAL_STRING("v1.0.7-mcore.1", back.fw_version);
  TEST_ASSERT_EQUAL(561, (int)payload.size());
  TEST_ASSERT_EQUAL_FLOAT(5.6f, payload[560]);
  TEST_ASSERT_FALSE(calib_decode(bytes.data(), bytes.size(), CalibKind::LutY, nullptr, nullptr));  // wrong kind
  for (size_t pos : {size_t(0), size_t(20), size_t(100), bytes.size() - 1}) {  // flip one byte anywhere (R14)
    auto bad = bytes;
    bad[pos] ^= 0x01;
    TEST_ASSERT_FALSE(calib_decode(bad.data(), bad.size(), CalibKind::LutX, nullptr, nullptr));
  }
  TEST_ASSERT_FALSE(calib_decode(bytes.data(), bytes.size() - 1, CalibKind::LutX, nullptr, nullptr));
  // CRC-32/IEEE check value
  const char* nine = "123456789";
  TEST_ASSERT_EQUAL_HEX32(0xCBF43926u, crc32(reinterpret_cast<const uint8_t*>(nine), 9));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_crc8_matches_reference_vectors);
  RUN_TEST(test_unwrap_over_full_travel_both_directions);
  RUN_TEST(test_bad_samples_held_then_fault_after_three);
  RUN_TEST(test_crc_self_test);
  RUN_TEST(test_home_phase_selects_same_count_under_stall_scatter);
  RUN_TEST(test_lut_residual_below_0p3um);
  RUN_TEST(test_lut_passes_point_noise_one_to_one);
  RUN_TEST(test_lut_unsorted_input_and_clamping);
  RUN_TEST(test_calib_file_round_trip_and_corruption);
  return UNITY_END();
}
