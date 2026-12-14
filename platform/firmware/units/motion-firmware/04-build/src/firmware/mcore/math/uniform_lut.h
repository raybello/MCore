// FW-MOT (MCORE-52) · MIT. Glass-scale correction table for a coarse axis (FW-MOT-R03; design D7, calc C4).
// Uniform grid (default 0.1 mm) of corrections [µm] over the raw position range, linear interpolation, O(1) lookup in
// the servo loop, fixed capacity (no heap use after build). Built from host-supplied (raw mm, true mm) pairs
// (`M120 J P Q`), resampled onto the grid by piecewise-linear interpolation between the sorted pairs; outside the
// measured span the end corrections are held. Replaces upstream LookupTable::init_interpolating so the code is pure
// C++ and host-testable.
#pragma once
#include <cstdint>

namespace mcore {

class UniformLut {
 public:
  static constexpr int kMaxEntries = 1024;  // 56 mm at 0.1 mm needs 561 (calc C4)
  static constexpr int kMaxPoints = 2048;   // calibration pairs held until commit

  // Calibration pairs
  void begin();
  bool add_point(float raw_mm, float true_mm);
  int point_count() const { return n_points_; }
  // Resample the pairs onto [min raw, max raw] at `step_mm`; needs ≥ 2 pairs with distinct raw values.
  bool commit(float step_mm = 0.1f);

  bool valid() const { return n_ > 1; }
  void clear() { n_ = 0; }
  float correction_um(float raw_mm) const;  // 0 when !valid()
  float apply(float raw_mm) const { return raw_mm + 1e-3f * correction_um(raw_mm); }

  // Direct access for persistence (calib_file)
  int size() const { return n_; }
  float x0() const { return x0_; }
  float step() const { return step_; }
  const float* data() const { return table_; }
  bool load(float x0_mm, float step_mm, const float* corrections_um, int n);

 private:
  float table_[kMaxEntries] = {};
  int n_ = 0;
  float x0_ = 0.0f, step_ = 0.1f;
  float px_[kMaxPoints] = {}, py_[kMaxPoints] = {};  // raw mm, correction µm
  int n_points_ = 0;
};

}  // namespace mcore
