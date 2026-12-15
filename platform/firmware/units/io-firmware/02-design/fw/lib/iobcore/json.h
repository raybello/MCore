// Minimal JSON for the ICD-06 JSON-lines protocol (FW-IO-R01, R21): no heap, fixed node pool, one line <= 1024 B.
// Parser: RFC 8259 subset (objects, arrays, numbers, strings with \" \\ \/ \n \t escapes, true/false/null).
// Writer: append-only into a caller buffer; returns false on overflow. Plane: MCORE-53 (FW-IO).
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace iob {

constexpr int kMaxLine = 1024;  // ICD-06 §6.3
constexpr int kMaxNodes = 96;

enum class JType : uint8_t { Null, Bool, Num, Str, Arr, Obj };

struct JNode {
  JType type = JType::Null;
  int16_t first = -1;   // first child (Arr/Obj)
  int16_t next = -1;    // next sibling
  int16_t key = -1;     // offset of the key string in the doc buffer (object members), -1 otherwise
  int16_t str = -1;     // offset of the decoded string (Str)
  double num = 0;
  bool b = false;
};

class JsonDoc {
 public:
  // Parses `line` (length n). Returns false on a syntax error or when the pools overflow.
  bool parse(const char* line, int n);
  int root() const { return 0; }
  const JNode& node(int i) const { return nodes_[i]; }
  // Object member lookup; -1 if absent or `obj` is not an object.
  int get(int obj, const char* key) const;
  const char* str(int i) const { return (i >= 0 && nodes_[i].type == JType::Str) ? buf_ + nodes_[i].str : nullptr; }
  bool num(int i, double& out) const;
  bool integer(int i, long& out) const;
  bool boolean(int i, bool& out) const;
  int child(int i, int k) const;   // k-th element of an array (or member of an object)
  int size(int i) const;

 private:
  int value(int depth);
  int alloc(JType t);
  int string_into();   // decodes a string at p_ into buf_, returns its offset or -1
  void ws();
  const char* p_ = nullptr;
  const char* end_ = nullptr;
  JNode nodes_[kMaxNodes];
  int n_ = 0;
  char buf_[kMaxLine + 8];
  int bn_ = 0;
};

class JsonWriter {
 public:
  JsonWriter(char* buf, int cap) : b_(buf), cap_(cap) { b_[0] = 0; }
  JsonWriter& raw(const char* s);
  JsonWriter& str(const char* s);      // quoted + escaped
  JsonWriter& num(double v);           // %.6g, integers without exponent
  JsonWriter& integer(long v);
  JsonWriter& boolean(bool v) { return raw(v ? "true" : "false"); }
  JsonWriter& key(const char* k);      // writes "k": with a comma if needed
  JsonWriter& open_obj();
  JsonWriter& close_obj();
  JsonWriter& open_arr();
  JsonWriter& close_arr();
  JsonWriter& sep();                    // comma before an array element when needed
  bool ok() const { return ok_; }
  int len() const { return n_; }
  const char* c_str() const { return b_; }

 private:
  void put(char c);
  char* b_;
  int cap_;
  int n_ = 0;
  bool ok_ = true;
  bool need_comma_ = false;
};

}  // namespace iob
