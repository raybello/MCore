# 03 · Design review (human gate)

**Produce:** `review.md` — reviewer, date, what was reviewed (commit SHA), findings table
(finding, severity, resolution, commit). Agents may run a pre-review and record its findings here.

**Gate (human only):** the owner sets `approved_by` to their id in `GATE.md`. Nothing is ordered,
printed or milled before this gate passes. CODEOWNERS enforces the owner's review on this file.
