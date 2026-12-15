// PID with anti-windup, derivative on measurement and feedforward; relay auto-tune (FW-IO-R02).
// Plane: MCORE-53 (FW-IO). Tuning basis: calcs/fw_io_calcs.py (C) on the CUR-HOT plant.
#pragma once

namespace iob {

struct PidGains {
  float kp = 0.0f;     // output per unit error
  float ti_s = 0.0f;   // integral time; <= 0 disables the integral
  float td_s = 0.0f;   // derivative time; 0 disables
  float tf_s = 1.0f;   // derivative filter time constant
  float i_band = 0.0f; // integrate only while |error| <= i_band (0 = always); stops wind-up on large steps
};

class Pid {
 public:
  void set_gains(const PidGains& g) { g_ = g; }
  const PidGains& gains() const { return g_; }
  void set_limits(float lo, float hi) { lo_ = lo; hi_ = hi; }
  void reset(float pv, float out = 0.0f);
  // One step: setpoint, process value, feedforward (added before the clamp), dt in s. Returns the clamped output.
  float step(float sp, float pv, float ff, float dt);
  float integral() const { return i_; }

 private:
  PidGains g_;
  float lo_ = 0.0f, hi_ = 1.0f;
  float i_ = 0.0f;
  float d_ = 0.0f;
  float pv_prev_ = 0.0f;
  bool init_ = false;
};

// Relay (Astrom-Hagglund) auto-tune: the output toggles between `lo` and `hi` when the process value crosses
// sp -/+ hyst. After `cycles` full periods it estimates Ku = 4 (hi-lo) / (pi a) and Pu, then gives Tyreus-Luyben
// PI gains (kp = Ku / 3.2, Ti = 2.2 Pu), which are conservative for the lag-dominant hotplate.
class RelayAutotune {
 public:
  enum class State { Idle, Running, Done, Failed };
  void start(float sp, float hyst, float lo, float hi, int cycles, float timeout_s);
  // Returns the output to apply. Call at a fixed rate.
  float step(float pv, float dt);
  State state() const { return st_; }
  PidGains result() const { return res_; }
  float ku() const { return ku_; }
  float pu() const { return pu_; }
  void abort() { st_ = State::Idle; }

 private:
  State st_ = State::Idle;
  float sp_ = 0, hyst_ = 0, lo_ = 0, hi_ = 1, timeout_ = 0, t_ = 0;
  int cycles_ = 3, n_rise_ = 0;
  bool high_ = true;
  float pmax_ = -1e9f, pmin_ = 1e9f, amp_sum_ = 0, t_last_rise_ = -1, per_sum_ = 0;
  int per_n_ = 0, amp_n_ = 0;
  float ku_ = 0, pu_ = 0;
  PidGains res_;
};

}  // namespace iob
