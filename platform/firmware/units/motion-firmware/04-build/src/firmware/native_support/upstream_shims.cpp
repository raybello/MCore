// FW-MOT (MCORE-52) host-test support, MIT.
// Upstream declares `virtual int IKinematicModel::get_joint_count()` but never defines it (kinematic_model_base.cpp
// at 552f773 only includes the header). The firmware links because no object needs the base vtable there; the host
// build emits it for the base constructor, so the definition is supplied here for tests only.
#include "kinematic_models/kinematic_model_base.h"

int IKinematicModel::get_joint_count() { return 3; }
