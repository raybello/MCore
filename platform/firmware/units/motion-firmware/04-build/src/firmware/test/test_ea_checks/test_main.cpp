// FW-MOT (MCORE-52) host tests, MIT. FW-MOT-R05 for Rev A + EA rev A adapter (MCORE_REVA_EA, MCORE-101):
// boot probe of the SAFETY_OK_LOGIC node, motion gate and fault-output level (mcore/math/ea_checks.h).
#include <unity.h>

#include "mcore/math/ea_checks.h"

using namespace mcore;

void setUp() {}
void tearDown() {}

// All four (pull-down, pull-up) read combinations map to one probe result.
static void test_probe_truth_table() {
  TEST_ASSERT_TRUE(classify_sok_probe(false, false) == SokProbe::SafetyOkAbsent);   // R5 and/or R8 fitted, opto off
  TEST_ASSERT_TRUE(classify_sok_probe(true, true) == SokProbe::SafetyOkPresent);    // opto on
  TEST_ASSERT_TRUE(classify_sok_probe(false, true) == SokProbe::NodeFloating);      // R5 and R8 both open, opto off
  TEST_ASSERT_TRUE(classify_sok_probe(true, false) == SokProbe::Implausible);
}

static void test_probe_blocks_only_faulty_nodes() {
  TEST_ASSERT_FALSE(probe_blocks_motion(SokProbe::SafetyOkAbsent));
  TEST_ASSERT_FALSE(probe_blocks_motion(SokProbe::SafetyOkPresent));
  TEST_ASSERT_TRUE(probe_blocks_motion(SokProbe::NodeFloating));
  TEST_ASSERT_TRUE(probe_blocks_motion(SokProbe::Implausible));
}

// GPIO26 low while motion is commanded → refused (and the caller latches fault 1), whatever else is true.
static void test_motion_needs_all_three() {
  for (int m = 0; m < 8; m++) {
    const bool latch_ok = m & 1, probe_ok = m & 2, enable_high = m & 4;
    TEST_ASSERT_EQUAL(m == 7, motion_permitted(latch_ok, probe_ok, enable_high));
  }
  TEST_ASSERT_FALSE(motion_permitted(true, true, false));  // the named case: enable lost, edge not latched yet
}

// GPIO27 high (contact closed = healthy) only with no fault and a passed probe.
static void test_fault_out_level() {
  TEST_ASSERT_TRUE(fault_out_level(true, true));
  TEST_ASSERT_FALSE(fault_out_level(false, true));
  TEST_ASSERT_FALSE(fault_out_level(true, false));
  TEST_ASSERT_FALSE(fault_out_level(false, false));
}

// Probe → motion: a board with R5 and R8 both open stays refused even after 24 V SAFETY-OK appears (power cycle needed).
static void test_pulldowns_open_sequence() {
  const SokProbe p = classify_sok_probe(false, true);
  const bool probe_ok = !probe_blocks_motion(p);
  TEST_ASSERT_FALSE(motion_permitted(true, probe_ok, true));
  TEST_ASSERT_FALSE(fault_out_level(true, probe_ok));
}

static_assert(classify_sok_probe(false, false) == SokProbe::SafetyOkAbsent, "constexpr");
static_assert(!motion_permitted(true, true, false), "constexpr");

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_probe_truth_table);
  RUN_TEST(test_probe_blocks_only_faulty_nodes);
  RUN_TEST(test_motion_needs_all_three);
  RUN_TEST(test_fault_out_level);
  RUN_TEST(test_pulldowns_open_sequence);
  return UNITY_END();
}
