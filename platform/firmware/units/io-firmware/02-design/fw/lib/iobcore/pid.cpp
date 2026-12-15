// Plane: MCORE-53 (FW-IO). See pid.h.
#include "pid.h"

#include <math.h>

namespace iob {

void Pid::reset(float pv, float out) {
  pv_prev_ = pv;
  d_ = 0;
  i_ = out;
  init_ = true;
}

float Pid::step(float sp, float pv, float ff, float dt) {
  if (!init_) reset(pv);
  float e = sp - pv;
  float p = g_.kp * e;
  // derivative on measurement, first-order filtered
  float dpv = (pv - pv_prev_) / (dt > 0 ? dt : 1e-3f);
  pv_prev_ = pv;
  if (g_.td_s > 0) {
    float a = dt / (g_.tf_s + dt);
    d_ += a * (-g_.kp * g_.td_s * dpv - d_);
  } else {
    d_ = 0;
  }
  float u_unsat = p + i_ + d_ + ff;
  float u = u_unsat < lo_ ? lo_ : (u_unsat > hi_ ? hi_ : u_unsat);
  // conditional integration: integrate only when not pushing further into saturation
  if (g_.ti_s > 0) {
    float di = g_.kp * e * dt / g_.ti_s;
    bool sat_hi = u_unsat >= hi_ && di > 0;
    bool sat_lo = u_unsat <= lo_ && di < 0;
    bool in_band = g_.i_band <= 0 || fabsf(e) <= g_.i_band;
    if (!sat_hi && !sat_lo && in_band) i_ += di;
    // keep the integral inside the actuator range (minus feedforward) to bound recovery time
    float imax = hi_ - ff, imin = lo_ - ff;
    if (i_ > imax) i_ = imax;
    if (i_ < imin) i_ = imin;
  } else {
    i_ = 0;
  }
  return u;
}

void RelayAutotune::start(float sp, float hyst, float lo, float hi, int cycles, float timeout_s) {
  sp_ = sp; hyst_ = hyst; lo_ = lo; hi_ = hi; cycles_ = cycles < 2 ? 2 : cycles; timeout_ = timeout_s;
  t_ = 0; n_rise_ = 0; high_ = true; pmax_ = -1e9f; pmin_ = 1e9f; amp_sum_ = 0; amp_n_ = 0;
  t_last_rise_ = -1; per_sum_ = 0; per_n_ = 0; ku_ = pu_ = 0; res_ = PidGains{};
  st_ = State::Running;
}

float RelayAutotune::step(float pv, float dt) {
  if (st_ != State::Running) return lo_;
  t_ += dt;
  if (t_ > timeout_) { st_ = State::Failed; return lo_; }
  if (pv > pmax_) pmax_ = pv;
  if (pv < pmin_) pmin_ = pv;
  if (high_ && pv > sp_ + hyst_) {
    high_ = false;  // switch off at the upper crossing: one rising crossing per period
    if (t_last_rise_ >= 0) { per_sum_ += t_ - t_last_rise_; ++per_n_; }
    t_last_rise_ = t_;
    if (n_rise_ >= 1) { amp_sum_ += (pmax_ - pmin_) * 0.5f; ++amp_n_; }
    pmax_ = -1e9f; pmin_ = 1e9f;
    if (++n_rise_ > cycles_) {
      float a = amp_sum_ / (amp_n_ > 0 ? amp_n_ : 1);
      pu_ = per_sum_ / (per_n_ > 0 ? per_n_ : 1);
      if (a <= 0 || pu_ <= 0) { st_ = State::Failed; return lo_; }
      ku_ = 4.0f * (hi_ - lo_) / (3.14159265f * a);
      res_.kp = ku_ / 3.2f;
      res_.ti_s = 2.2f * pu_;
      res_.td_s = 0;
      st_ = State::Done;
      return lo_;
    }
  } else if (!high_ && pv < sp_ - hyst_) {
    high_ = true;
  }
  return high_ ? hi_ : lo_;
}

}  // namespace iob
