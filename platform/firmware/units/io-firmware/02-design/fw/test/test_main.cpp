// FW-IO host test runner (FW-IO-R19): ./iob_tests [name-filter]. Plane: MCORE-53 (FW-IO).
#include "tiny_test.h"

int main(int argc, char** argv) { return tt_run_all(argc > 1 ? argv[1] : nullptr); }
