// Plane: MCORE-53 (FW-IO). See json.h.
#include "json.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace iob {

bool JsonDoc::parse(const char* line, int n) {
  if (n > kMaxLine) return false;
  p_ = line;
  end_ = line + n;
  n_ = 0;
  bn_ = 0;
  ws();
  if (p_ >= end_ || *p_ != '{') return false;
  if (value(0) != 0) return false;
  ws();
  return p_ == end_;
}

void JsonDoc::ws() {
  while (p_ < end_ && (*p_ == ' ' || *p_ == '\t' || *p_ == '\r' || *p_ == '\n')) ++p_;
}

int JsonDoc::alloc(JType t) {
  if (n_ >= kMaxNodes) return -1;
  nodes_[n_] = JNode{};
  nodes_[n_].type = t;
  return n_++;
}

int JsonDoc::string_into() {
  if (p_ >= end_ || *p_ != '"') return -1;
  ++p_;
  int start = bn_;
  while (p_ < end_ && *p_ != '"') {
    char c = *p_++;
    if (c == '\\') {
      if (p_ >= end_) return -1;
      char e = *p_++;
      switch (e) {
        case '"': c = '"'; break;
        case '\\': c = '\\'; break;
        case '/': c = '/'; break;
        case 'n': c = '\n'; break;
        case 't': c = '\t'; break;
        case 'r': c = '\r'; break;
        default: return -1;  // \u and \b \f are not used by ICD-06
      }
    } else if (static_cast<unsigned char>(c) < 0x20) {
      return -1;
    }
    if (bn_ >= kMaxLine) return -1;
    buf_[bn_++] = c;
  }
  if (p_ >= end_) return -1;
  ++p_;  // closing quote
  buf_[bn_++] = 0;
  return start;
}

int JsonDoc::value(int depth) {
  if (depth > 8) return -1;
  ws();
  if (p_ >= end_) return -1;
  char c = *p_;
  if (c == '{' || c == '[') {
    bool obj = c == '{';
    int me = alloc(obj ? JType::Obj : JType::Arr);
    if (me < 0) return -1;
    ++p_;
    ws();
    int prev = -1;
    if (p_ < end_ && *p_ == (obj ? '}' : ']')) {
      ++p_;
      return me;
    }
    for (;;) {
      int key = -1;
      if (obj) {
        ws();
        key = string_into();
        if (key < 0) return -1;
        ws();
        if (p_ >= end_ || *p_ != ':') return -1;
        ++p_;
      }
      int ch = value(depth + 1);
      if (ch < 0) return -1;
      nodes_[ch].key = static_cast<int16_t>(key);
      if (prev < 0) nodes_[me].first = static_cast<int16_t>(ch);
      else nodes_[prev].next = static_cast<int16_t>(ch);
      prev = ch;
      ws();
      if (p_ >= end_) return -1;
      if (*p_ == ',') { ++p_; continue; }
      if (*p_ == (obj ? '}' : ']')) { ++p_; return me; }
      return -1;
    }
  }
  if (c == '"') {
    int me = alloc(JType::Str);
    if (me < 0) return -1;
    int s = string_into();
    if (s < 0) return -1;
    nodes_[me].str = static_cast<int16_t>(s);
    return me;
  }
  auto lit = [&](const char* w) {
    size_t l = strlen(w);
    if (static_cast<size_t>(end_ - p_) >= l && memcmp(p_, w, l) == 0) { p_ += l; return true; }
    return false;
  };
  if (lit("true") || lit("false")) {
    int me = alloc(JType::Bool);
    if (me < 0) return -1;
    nodes_[me].b = p_[-1] == 'e' && p_[-2] == 'u';
    return me;
  }
  if (lit("null")) return alloc(JType::Null);
  if (c == '-' || (c >= '0' && c <= '9')) {
    char tmp[40];
    int k = 0;
    while (p_ < end_ && k < 39 && strchr("+-0123456789.eE", *p_)) tmp[k++] = *p_++;
    tmp[k] = 0;
    char* e = nullptr;
    double v = strtod(tmp, &e);
    if (e != tmp + k || !isfinite(v)) return -1;
    int me = alloc(JType::Num);
    if (me < 0) return -1;
    nodes_[me].num = v;
    return me;
  }
  return -1;
}

int JsonDoc::get(int obj, const char* key) const {
  if (obj < 0 || nodes_[obj].type != JType::Obj) return -1;
  for (int c = nodes_[obj].first; c >= 0; c = nodes_[c].next)
    if (nodes_[c].key >= 0 && strcmp(buf_ + nodes_[c].key, key) == 0) return c;
  return -1;
}

bool JsonDoc::num(int i, double& out) const {
  if (i < 0 || nodes_[i].type != JType::Num) return false;
  out = nodes_[i].num;
  return true;
}

bool JsonDoc::integer(int i, long& out) const {
  double d;
  if (!num(i, d) || d != floor(d) || fabs(d) > 2147483647.0) return false;
  out = static_cast<long>(d);
  return true;
}

bool JsonDoc::boolean(int i, bool& out) const {
  if (i < 0 || nodes_[i].type != JType::Bool) return false;
  out = nodes_[i].b;
  return true;
}

int JsonDoc::child(int i, int k) const {
  if (i < 0 || (nodes_[i].type != JType::Arr && nodes_[i].type != JType::Obj)) return -1;
  int c = nodes_[i].first;
  while (c >= 0 && k-- > 0) c = nodes_[c].next;
  return c;
}

int JsonDoc::size(int i) const {
  int n = 0;
  if (i < 0 || (nodes_[i].type != JType::Arr && nodes_[i].type != JType::Obj)) return 0;
  for (int c = nodes_[i].first; c >= 0; c = nodes_[c].next) ++n;
  return n;
}

// ---------------- writer ----------------
void JsonWriter::put(char c) {
  if (n_ + 1 >= cap_) { ok_ = false; return; }
  b_[n_++] = c;
  b_[n_] = 0;
}

JsonWriter& JsonWriter::raw(const char* s) {
  sep();
  while (*s) put(*s++);
  need_comma_ = true;
  return *this;
}

JsonWriter& JsonWriter::str(const char* s) {
  sep();
  put('"');
  for (; *s; ++s) {
    char c = *s;
    if (c == '"' || c == '\\') { put('\\'); put(c); }
    else if (c == '\n') { put('\\'); put('n'); }
    else if (static_cast<unsigned char>(c) < 0x20) put(' ');
    else put(c);
  }
  put('"');
  need_comma_ = true;
  return *this;
}

JsonWriter& JsonWriter::num(double v) {
  char t[32];
  if (!isfinite(v)) return raw("null");
  if (v == floor(v) && fabs(v) < 1e15) snprintf(t, sizeof t, "%.0f", v);
  else snprintf(t, sizeof t, "%.6g", v);
  return raw(t);
}

JsonWriter& JsonWriter::integer(long v) {
  char t[24];
  snprintf(t, sizeof t, "%ld", v);
  return raw(t);
}

JsonWriter& JsonWriter::sep() {
  if (need_comma_) put(',');
  need_comma_ = false;
  return *this;
}

JsonWriter& JsonWriter::key(const char* k) {
  str(k);
  put(':');
  need_comma_ = false;
  return *this;
}

JsonWriter& JsonWriter::open_obj() { sep(); put('{'); need_comma_ = false; return *this; }
JsonWriter& JsonWriter::close_obj() { put('}'); need_comma_ = true; return *this; }
JsonWriter& JsonWriter::open_arr() { sep(); put('['); need_comma_ = false; return *this; }
JsonWriter& JsonWriter::close_arr() { put(']'); need_comma_ = true; return *this; }

}  // namespace iob
