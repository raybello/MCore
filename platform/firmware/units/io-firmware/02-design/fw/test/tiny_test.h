// Minimal test harness for the FW-IO host tests (FW-IO-R19): no dependency, runs with plain c++ in CI.
// Plane: MCORE-53 (FW-IO).
#pragma once
#include <math.h>
#include <stdio.h>
#include <string.h>

namespace tt {
struct Case { const char* name; void (*fn)(); Case* next; };
inline Case*& head() { static Case* h = nullptr; return h; }
inline int& failures() { static int f = 0; return f; }
inline int& checks() { static int c = 0; return c; }
struct Reg { Reg(Case* c) { c->next = head(); head() = c; } };
}  // namespace tt

#define TEST(name)                                                   \
  static void name();                                                \
  static tt::Case name##_case{#name, name, nullptr};                 \
  static tt::Reg name##_reg(&name##_case);                           \
  static void name()

#define CHECK(cond)                                                                        \
  do {                                                                                     \
    ++tt::checks();                                                                        \
    if (!(cond)) { ++tt::failures(); printf("  FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); } \
  } while (0)

#define CHECK_NEAR(a, b, tol)                                                                          \
  do {                                                                                                 \
    ++tt::checks();                                                                                    \
    double _a = (a), _b = (b);                                                                         \
    if (!(fabs(_a - _b) <= (tol))) {                                                                   \
      ++tt::failures();                                                                                \
      printf("  FAIL %s:%d: %s = %g, expected %g +- %g\n", __FILE__, __LINE__, #a, _a, _b, (double)(tol)); \
    }                                                                                                  \
  } while (0)

inline int tt_run_all(const char* filter) {
  int n = 0, failed_cases = 0;
  // registration order is reversed; collect and run in file order
  tt::Case* list[512];
  int k = 0;
  for (tt::Case* c = tt::head(); c && k < 512; c = c->next) list[k++] = c;
  for (int i = k - 1; i >= 0; --i) {
    if (filter && !strstr(list[i]->name, filter)) continue;
    int before = tt::failures();
    list[i]->fn();
    ++n;
    bool ok = tt::failures() == before;
    failed_cases += !ok;
    printf("%s %s\n", ok ? "PASS" : "FAIL", list[i]->name);
  }
  printf("\n%d tests, %d checks, %d failed tests, %d failed checks\n", n, tt::checks(), failed_cases, tt::failures());
  return tt::failures() ? 1 : 0;
}
