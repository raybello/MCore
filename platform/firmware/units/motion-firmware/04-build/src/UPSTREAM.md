# FW-MOT · Vendored upstream firmware (FW-MOT-R08)

| Item | Value |
|---|---|
| Upstream repository | https://github.com/0x23/MicroManipulatorStepper |
| Commit | `552f7736624c7be0ac82356c27acfd9accd08e51` ("Update README.md", 2026-11-14) — firmware `v1.0.7` (`src/version.h`) |
| Imported path | `firmware/MotionControllerRP/` → `vendor/MotionControllerRP/` (64 files, 772 KiB), byte-identical |
| Licence | MIT, "Copyright (c) 2025 Github User '0x23'"; upstream `LICENSE` kept verbatim as `vendor/LICENSE-upstream`; every upstream source header kept verbatim |
| Import date | 2026-12-14, by agent:claude-fw-mot ([MCORE-52](https://plane.raybello.com/voltpak/browse/MCORE-52/)) |
| Method | vendored copy (owner decision Q4, `02-design/fork-plan.md` §2); nothing is ever pushed upstream |

## Rules
* Files under `vendor/` are **never edited**. `python3 upstream_manifest.py --check` (run in CI) fails if any byte
  differs from the manifest below.
* MCore changes live outside `vendor/`: new code in `firmware/mcore/`, and the only edits to upstream files as
  patches in `firmware/patches/`, applied at build time into `firmware/.pio/gen/src` (`firmware/scripts/assemble_src.py`).
  The size of the upstream change is `cat firmware/patches/*.patch | diffstat` (budget ≤ 150 changed lines,
  fork-plan.md §3).
* Re-sync to a newer upstream only with `sync_upstream.sh <sha>`, in its own PR.

## Sync log
| Date | From | To | By | Notes |
|---|---|---|---|---|
| 2026-12-14 | — | `552f773` | agent:claude-fw-mot | initial import; `pio run -e pico` reproduces the upstream build (RAM 25 960 B, flash 127 936 B; `02-design/calcs/upstream_build_check.md` had 128 032 B with upstream's unpinned flags/paths) |

## Manifest
<!-- MANIFEST:BEGIN -->
| File (under `vendor/`) | sha256 |
|---|---|
| `LICENSE-upstream` | `98f8b354b9dff41ea4b2e5523b6e5ad1644899ee8d10d6ef92d80be350815765` |
| `MotionControllerRP/.gitignore` | `67cca8c6c85c4698d0b5592a07a40ef2c16e9270cbe2773c6798944272525125` |
| `MotionControllerRP/.vscode/extensions.json` | `913d379558f6a8b0f08778a4f80b4ef0dd2e30b26b451adcd39b307763a9ff53` |
| `MotionControllerRP/.vscode/settings.json` | `cb0f7d53b52c4d3b0c88c632b199c0471bab850c78735941d1df91c489a0f654` |
| `MotionControllerRP/Rp2350-Pico_Pinout.png` | `594df1ae11c7b2939af854318370b935e37b86548ccadc63681201361c198036` |
| `MotionControllerRP/include/README` | `347170baf5c3013f398bc0f83fa43903acaab07248acd231663644535d229f88` |
| `MotionControllerRP/include/usb_strings.h` | `c10950613285a646884e4da36ac3abc49fee28db2cbe88f6a375328995cafd4e` |
| `MotionControllerRP/lib/README` | `bb872e3005f9eb9c4bdaa38bd69dc935a4455e6c6982efb2d45161deb44f99f9` |
| `MotionControllerRP/platformio.ini` | `35d4b716ebed73d29c253ba20c0e714e1dfdc408327905f36d4bd3317c3f2aeb` |
| `MotionControllerRP/src/command_parser/command_parser.cpp` | `88b855d9e0f157f1e763d30e5022fc77e6d8b2217b2d025b9f97285ac025afbc` |
| `MotionControllerRP/src/command_parser/command_parser.h` | `daea7ba6cdcf4e4056aedaf633a7f6453abe3a2cf67061e0bdac8a92c8b72db1` |
| `MotionControllerRP/src/demo_gcode_generator.cpp` | `64fbeaf2d29e66952bce87d5b34246be4e7c45e01f2f529c371094dfaefbcdfa` |
| `MotionControllerRP/src/demo_gcode_generator.h` | `2b05be20c077addf88ee4a4f0de97a751dc260285d5fb095712c67577099143e` |
| `MotionControllerRP/src/hardware/MT6701_encoder.cpp` | `a7b6e75e1e7520fd573908d0197a2ca9852e94d688424b400d33cd59127f06e3` |
| `MotionControllerRP/src/hardware/MT6701_encoder.h` | `a7adb2baa1987bec1f813b81396dcd44d8909f607f06ab3825a47a9f336dda2a` |
| `MotionControllerRP/src/hardware/MT6835_encoder.cpp` | `aae798125abf685faabb29c29f4834d20b93dab5b1bc0256f9a3dfe1fc8c59ad` |
| `MotionControllerRP/src/hardware/MT6835_encoder.h` | `02c79f8feb0aba59803dfd6a7f7eed09a6897b83fc1b80bff9546fb7e75907bb` |
| `MotionControllerRP/src/hardware/TB6612_motor_driver.cpp` | `fd6c885af0b5081d0214aa04bdcbde8d2abe19576d3645b7ca700cea5830ba7a` |
| `MotionControllerRP/src/hardware/TB6612_motor_driver.h` | `b31d3cd628f7e0f5876c2234598a99c71b11271331c8a5dba4a4a6d745c859d6` |
| `MotionControllerRP/src/hardware/spi_interface.cpp` | `1521e40dacd55b5423f90f24ccf8a0580ba247b181ec504a699e0e4f64fd11bf` |
| `MotionControllerRP/src/hardware/spi_interface.h` | `2b4e9ba293d49ed76538a011d1eae85f93b0a8fbffe4be43da456a5f4c82c655` |
| `MotionControllerRP/src/hw_config.h` | `e97a105aaade5c70014a2f85f85e8042f858ae7b04bb96590fb17649973064db` |
| `MotionControllerRP/src/kinematic_models/kinematic_model_base.cpp` | `01fd784ecc5b6fb652b3b29cfb4df20e1192127dbc481fe6ef6dbafe42caa602` |
| `MotionControllerRP/src/kinematic_models/kinematic_model_base.h` | `b5b7353df951bd38929ccd75262eef9cf052e7815d0108da7602c88eb3f1e75f` |
| `MotionControllerRP/src/kinematic_models/kinematic_model_delta3d.cpp` | `03ead9a75f300c9034efd74d3e85f6643784b8462094fbf2ea83bb8a1f8eec53` |
| `MotionControllerRP/src/kinematic_models/kinematic_model_delta3d.h` | `f6e1fc71ee21a73d44d39de90fbd2ebd079f6cc495f7be578bfe6121c392027a` |
| `MotionControllerRP/src/main.cpp` | `6643be2180af4d2e22361c722b401ed64f2bc1361fb8450d16e0dca189aa8eb7` |
| `MotionControllerRP/src/main.h` | `01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b` |
| `MotionControllerRP/src/motion_control/motion_controller.cpp` | `3c7d2f231e4d28f9a6862849f5ae3135f6fed34ce2882cfae8edc5af55970fc5` |
| `MotionControllerRP/src/motion_control/motion_controller.h` | `41d0d3d1a668255e0291890f1351e0ffef80892529edb53e6747d79714840671` |
| `MotionControllerRP/src/motion_control/path_planner.cpp` | `9e52de6111fb5e5a19e3c335279118a0eeba6847ef2d7e270bddea994b3fed63` |
| `MotionControllerRP/src/motion_control/path_planner.h` | `d44ec1b044a3cc261dda00971607668a0e44a3f7fa7e2028a279fd08b436adfa` |
| `MotionControllerRP/src/motion_control/path_segment.cpp` | `c53940b325f9e1082267d729e504c5f9b10bc6205da05f4583c7ae6093fbe6c7` |
| `MotionControllerRP/src/motion_control/path_segment.h` | `31c4389b654838d1dd8ac21a9a74f24c7b8ede7e4d1791cdea084687aa507fe8` |
| `MotionControllerRP/src/robot.cpp` | `341189759f79da8fc5e134876c8332f2616817ee060a7fb1adea1ee518fe0d2e` |
| `MotionControllerRP/src/robot.h` | `9506c730c721f32b610878b629e46151c4bed8f043ea0e73005f080bdd2992ee` |
| `MotionControllerRP/src/robot_joint/robot_joint.cpp` | `98f48cb81a71a229f4bc1d13793d669d3beb49e208ed9b0539b59e10be783d29` |
| `MotionControllerRP/src/robot_joint/robot_joint.h` | `0ade0ceaabc1b3fd14dcc1d66fcd00cd82f6531799d298df0d316d5054af5f80` |
| `MotionControllerRP/src/robot_joint/robot_joint_interface.h` | `f516711ecccee4fe09817e6e7243fa009550dc025dfd73d1467e695b5bb3aa4f` |
| `MotionControllerRP/src/robot_tool/pwm_tool.cpp` | `e4abdcab55c4ef661f97407e4afe814aaf3a4568441c542b5c83eb16ec069ea5` |
| `MotionControllerRP/src/robot_tool/pwm_tool.h` | `de23f1a453351219c6cbbba46d3a10fe46d3ac99e9423b4573c49c61fe86e991` |
| `MotionControllerRP/src/robot_tool/robot_tool_interface.h` | `c1c4c2c9e638a34361db2e723281bf77a9678e969ebdb8477e74dca1dd5f61df` |
| `MotionControllerRP/src/servo_control/actuator_calibration.cpp` | `d003c650c1598501ad0516c99c0ae0220afaa901bccc29de35d6abc7fdec6c90` |
| `MotionControllerRP/src/servo_control/actuator_calibration.h` | `1405fe6b7c2e70ffe4f279b20283c73b926887242e6d259b28c3e1c7b75ba084` |
| `MotionControllerRP/src/servo_control/homing_controller.cpp` | `2dfdad2f4eea4cd1d00d686f23f82cb8a311a3057e958a19b337b6d64d972da6` |
| `MotionControllerRP/src/servo_control/homing_controller.h` | `514bea61f83b800065a37ed0b6c6b44bc960c09eace9b895368a9be209b24727` |
| `MotionControllerRP/src/servo_control/pid.cpp` | `680345feeccb2dc71ac0e6294f04c6630f0f997947d364fd4fd34649d4e0f9d0` |
| `MotionControllerRP/src/servo_control/pid.h` | `fd8166e3d5d83d9b24eff3484412f0014e761bacbd6fda66331885e237fea3ad` |
| `MotionControllerRP/src/servo_control/servo_controller.cpp` | `72b1ba12eb750844ab8eadb6b5a290ada58c716cc2cb575f87c7989d08ea3632` |
| `MotionControllerRP/src/servo_control/servo_controller.h` | `d91a204c1787926109ffad67da8dccf623082fffa859dae7490e6d928f7a62e2` |
| `MotionControllerRP/src/utilities/fp_math.h` | `0388ad6f3fe7f22eec91e6289351625459f8461aa7208f75e000a7d95692d8b6` |
| `MotionControllerRP/src/utilities/frequency_counter.h` | `a9b3ab2fb00547f9bb1404da238c2d94c6a6887be8543e4d87f27aa50c46edb5` |
| `MotionControllerRP/src/utilities/logging.cpp` | `7ee688129f8aad5e3ba0b16af635e5d5fb15d559484a677c153a27c52ab79ce4` |
| `MotionControllerRP/src/utilities/logging.h` | `38f893f734204b7999f2fa9e9ff74d77bd3cce2ec602eca1fd661c353e3cd537` |
| `MotionControllerRP/src/utilities/lookup_table.cpp` | `8e0b24cefbf521bfc54577e7a837c4b7e64447844a5783480b4f0bc15d6d992a` |
| `MotionControllerRP/src/utilities/lookup_table.h` | `ebfa36f625da2ec961b73be5095f28eb4c25f2135938f3d84608b15cfcba9d59` |
| `MotionControllerRP/src/utilities/math3d.h` | `7c1115f9cee5c78cfe9ece21f3756bc1f66266b84a9dc77c0b4249e7d881bf1c` |
| `MotionControllerRP/src/utilities/math_constants.h` | `88bf6ccaf4576d7e34ddb7f06e39f55085ba89d9bae684c2303046d85efc14a4` |
| `MotionControllerRP/src/utilities/ringbuffer.h` | `fc808f6f179a1e102d37616a96278602454a76b13116d53b6e54547708b96cd0` |
| `MotionControllerRP/src/utilities/utilities.cpp` | `565f805401e4bf3228f65a796360c134d64e5d64e799bfc297aed570c5d675a6` |
| `MotionControllerRP/src/utilities/utilities.h` | `fd99377dd2f6cf17c014b04a4b9373da799c98c7a0cda16679dbbdde031627cb` |
| `MotionControllerRP/src/utilities/waveforms.cpp` | `f0bac0f2d39793784ba41d5d4f3358771cbef86c16f63d2bd2a4260d7e72b6af` |
| `MotionControllerRP/src/utilities/waveforms.h` | `c22ac026228a1e01d0ec39d23e58447a5a574688e4bd1406b12ec6971097f382` |
| `MotionControllerRP/src/version.h` | `18ba5e95956f91a6e6ae97df2ae81aa90ffefca88bbba97931c834b135fb296d` |
| `MotionControllerRP/test/README` | `aba0a4b9df0b0d2e17eb6b17c327aa764f9d2d4f6fb7620a6e2436689a333962` |
<!-- MANIFEST:END -->
