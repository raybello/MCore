"""Render the ICD-06 link registry against registered board and firmware units."""
from html import escape
from pathlib import Path
import re
import yaml

root = Path(__file__).resolve().parents[1]
units = {u["id"]: u["name"] for u in yaml.safe_load((root / "00-program/units.yaml").read_text())["units"]}
spec = (root / "00-program/interfaces/ICD-06-device-protocols.md").read_text()
pairs = dict(re.findall(r"(FW-[A-Z]+) on (ELC-[A-Z]+)", spec))
rows = []
for line in spec.split("### 6.1 ", 1)[1].split("### ", 1)[0].splitlines():
    if line.startswith("|"):
        device, link, protocol, owner = map(str.strip, line.strip("|").split("|"))
        if owner in pairs:
            board = pairs[owner]
            rows.append((device, f"{link} · {protocol}", f"{board} → {owner}", units[owner]))
if {r[2].split()[-1] for r in rows} != {k for k in units if k.startswith("FW-")}:
    raise ValueError("Incomplete ICD-06 firmware mapping")
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {100*len(rows)}" font-family="sans-serif" font-size="19">']
for i, (device, protocol, path, name) in enumerate(rows):
    svg.append(f'<g transform="translate(0 {100*i})"><rect width="960" height="94" rx="10" fill="#12314a"/>')
    for x, y, value in [(22,36,device),(22,70,protocol),(590,36,path),(590,70,name)]:
        svg.append(f'<text x="{x}" y="{y}" fill="{"white" if y==36 else "#91e4df"}">{escape(value)}</text>')
    svg.append('</g>')
(root / "docs/generated/controllers.svg").write_text("\n".join(svg + ["</svg>"]))
