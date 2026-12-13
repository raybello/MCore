# MCore

A desktop cell that turns a 4-inch oxidised silicon wafer with a thin metal film into a working,
tested circuit: micron-scale scribing, spin etching, epoxy dispense, pick-and-place, cure and
probe-card testing, with a reBot arm moving wafers and tools between stations inside an
850 × 1000 mm enclosure.

* **Start here:** [`plan.md`](plan.md) — scope, requirements, every station's spec, schedule, gates and workflow.
* **Agents:** [`AGENTS.md`](AGENTS.md).
* **Tracking:** Plane project MCORE.
* **Status:** `python3 tools/unit.py status`

## Layout
| Path | What |
|---|---|
| `00-program/` | requirements, ICDs, decisions (ADRs), BOM, risks, gates, unit registry |
| `stations/` | precision (main), arm, wafer I/O, coat, wet, cure, feeder |
| `platform/` | frame and enclosure, electronics, firmware, software, process, safety |
| `gtm/` | docs, pricing, launch |
| `templates/unit/` | stage templates used by the tools |
| `tools/` | `scaffold.py`, `gate_check.py`, `unit.py` |

Every unit moves through `01-requirements → 02-design → 03-review (human) → 04-build → 05-verification → 06-release (human)`; the tools refuse out-of-order work.

## Setup
```
pip install -r tools/requirements.txt
git config core.hooksPath .githooks
python3 tools/gate_check.py
```
