# 02 · Design

**Produce:**
* `design.md` — concept, chosen solution, and a section per requirement ID showing how it is met (numbers, not adjectives).
* `cad/` — native CAD (FreeCAD/Fusion/STEP) or KiCad project; exported STEP for every made part.
* `calcs/` — every calculation (stiffness, thermal, tolerance stack, power, timing) as a notebook or markdown with sources.
* `bom.csv` — every part with its legal fab route (00-program/fab-routes.yaml) and size; gate_check rejects parts that exceed the route envelope.
* For code units: architecture, module boundaries, interfaces (ICD-06) and test strategy in `design.md`. Implementation goes in `04-build/src/` only after the review gate.

**Gate (agent may pass):** design.md traces every requirement; bom.csv valid; calcs committed.
