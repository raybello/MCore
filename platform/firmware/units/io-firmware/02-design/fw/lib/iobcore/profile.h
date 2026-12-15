// Heater profile runner (FW-IO-R02, CUR-HOT-R02): steps of [target degC, ramp s, soak s] -> setpoint trajectory
// with a ramp feedforward term. Plane: MCORE-53 (FW-IO).
#pragma once

namespace iob {

struct ProfileStep {
  float target_c;
  float ramp_s;   // 0 = step change
  float soak_s;
};

class Profile {
 public:
  static constexpr int kMaxSteps = 16;
  // Returns false if a step is invalid (target above `max_c`, negative times) or there are too many steps.
  bool load(const ProfileStep* steps, int n, float max_c);
  void start(float start_c);
  void stop() { running_ = false; }
  // Advances by dt and returns the setpoint; `slope` gets the setpoint slope in degC/s (for feedforward).
  float step(float dt, float& slope);
  bool running() const { return running_; }
  bool done() const { return done_; }
  int index() const { return idx_; }
  float elapsed() const { return t_; }

 private:
  ProfileStep s_[kMaxSteps];
  int n_ = 0, idx_ = 0;
  float from_ = 0, t_ = 0, t_step_ = 0;
  bool running_ = false, done_ = false;
};

}  // namespace iob
