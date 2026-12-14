// FW-MOT (MCORE-52) host test, MIT. Baseline for FW-MOT-R16: the unmodified upstream G-code tokenizer accepts the
// ICD-06 M100-M128 syntax (flag words without a value read as 0) and rejects malformed lines with one reply.
#include <unity.h>

#include <string>
#include <vector>

#include "command_parser/command_parser.h"

namespace {
struct Recorder : ICommandProcessor {
  std::vector<std::string> replies;
  std::vector<std::string> commands;
  void send_reply(const char* s) override { replies.emplace_back(s); }
  bool can_process_command(const GCodeCommand&) override { return true; }
  void process_command(const GCodeCommand& c, std::string& r) override {
    commands.push_back(c.get_command());
    r = "ok\n";
  }
};

void feed(CommandParser& p, const char* s) {
  for (; *s; ++s) p.add_input_character(*s);
  p.update();
}
}  // namespace

void setUp() {}
void tearDown() {}

void test_flag_words_read_as_zero() {
  GCodeCommand c;
  TEST_ASSERT_EQUAL(int(GCodeCommand::EParseStatus::OK), int(c.from_command_str("M120 J1 C S N4711 T20.5")));
  TEST_ASSERT_EQUAL_STRING("M120", c.get_command().c_str());
  TEST_ASSERT_TRUE(c.has_word('C'));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, c.get_value('C'));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, c.get_value('J'));
  TEST_ASSERT_EQUAL_FLOAT(4711.0f, c.get_value('N'));
  TEST_ASSERT_EQUAL_FLOAT(20.5f, c.get_value('T'));
  TEST_ASSERT_FALSE(c.has_word('P'));
}

void test_negative_and_small_values() {
  GCodeCommand c;
  c.from_command_str("M126 X-25.5 U25.5 Y-0.00005 V1e-3");
  TEST_ASSERT_EQUAL_FLOAT(-25.5f, c.get_value('X'));
  TEST_ASSERT_EQUAL_FLOAT(-0.00005f, c.get_value('Y'));
  TEST_ASSERT_EQUAL_FLOAT(0.001f, c.get_value('V'));
}

void test_one_reply_per_line_including_errors() {
  Recorder r;
  CommandParser p;
  p.set_command_processor(&r);
  feed(p, "M121\n");
  feed(p, "m121\n");       // lower case -> malformed
  feed(p, "G1 X1 y2\n");   // lower-case word -> invalid parameter
  feed(p, "M110 R200 P E\r\n");
  TEST_ASSERT_EQUAL(4, (int)r.replies.size());
  TEST_ASSERT_EQUAL_STRING("ok\n", r.replies[0].c_str());
  TEST_ASSERT_EQUAL_STRING("error: malformed command\n", r.replies[1].c_str());
  TEST_ASSERT_EQUAL_STRING("error: invalid parameter\n", r.replies[2].c_str());
  TEST_ASSERT_EQUAL_STRING("ok\n", r.replies[3].c_str());
  TEST_ASSERT_EQUAL(2, (int)r.commands.size());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_flag_words_read_as_zero);
  RUN_TEST(test_negative_and_small_values);
  RUN_TEST(test_one_reply_per_line_including_errors);
  return UNITY_END();
}
