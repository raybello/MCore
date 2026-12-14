// FW-MOT (MCORE-52) · MIT. Uniform-grid correction LUT (FW-MOT-R03).
#include "uniform_lut.h"

#include <cmath>

namespace mcore {

void UniformLut::begin() { n_points_ = 0; }

bool UniformLut::add_point(float raw_mm, float true_mm) {
  if (n_points_ >= kMaxPoints || !std::isfinite(raw_mm) || !std::isfinite(true_mm)) return false;
  px_[n_points_] = raw_mm;
  py_[n_points_] = (true_mm - raw_mm) * 1e3f;
  n_points_++;
  return true;
}

bool UniformLut::commit(float step_mm) {
  if (n_points_ < 2 || !(step_mm > 0.0f)) return false;
  // sort the pairs by raw position in place (insertion sort: O(n) for the usual already-sorted upload, no stack array)
  for (int i = 1; i < n_points_; i++) {
    const float x = px_[i], y = py_[i];
    int j = i - 1;
    for (; j >= 0 && px_[j] > x; j--) {
      px_[j + 1] = px_[j];
      py_[j + 1] = py_[j];
    }
    px_[j + 1] = x;
    py_[j + 1] = y;
  }
  const float lo = px_[0], hi = px_[n_points_ - 1];
  if (!(hi > lo)) return false;
  const int n = static_cast<int>(std::floor((hi - lo) / step_mm + 1e-4f)) + 1;
  if (n < 2 || n > kMaxEntries) return false;
  int k = 0;
  for (int i = 0; i < n; i++) {
    const float x = lo + step_mm * static_cast<float>(i);
    while (k < n_points_ - 2 && px_[k + 1] < x) k++;
    const float xa = px_[k], xb = px_[k + 1];
    const float w = xb > xa ? std::fmin(1.0f, std::fmax(0.0f, (x - xa) / (xb - xa))) : 0.0f;
    table_[i] = py_[k] + w * (py_[k + 1] - py_[k]);
  }
  x0_ = lo;
  step_ = step_mm;
  n_ = n;
  return true;
}

float UniformLut::correction_um(float x) const {
  if (n_ < 2) return 0.0f;
  float f = (x - x0_) / step_;
  if (f <= 0.0f) return table_[0];
  if (f >= static_cast<float>(n_ - 1)) return table_[n_ - 1];
  const int i = static_cast<int>(f);
  const float w = f - static_cast<float>(i);
  return table_[i] + w * (table_[i + 1] - table_[i]);
}

bool UniformLut::load(float x0_mm, float step_mm, const float* c, int n) {
  if (n < 2 || n > kMaxEntries || !(step_mm > 0.0f)) return false;
  for (int i = 0; i < n; i++) table_[i] = c[i];
  x0_ = x0_mm;
  step_ = step_mm;
  n_ = n;
  return true;
}

}  // namespace mcore
