set -eu
python3 tools/render.py assembly platform/frame-enclosure/units/cell-stand/02-design/cad/export/FRM-STD.step --unit FRM-STD -o docs/generated/units/FRM-STD.png
python3 tools/controller_map.py
