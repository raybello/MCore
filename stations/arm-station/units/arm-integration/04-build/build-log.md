# ARM-INT · Build log

| Date | Who | What | Deviation from design | Evidence |
|---|---|---|---|---|
| 2026-12-14 | agent:claude-prs-dck | PRS dock teach points change for the **side slide-in** (owner decision on PR #65 option 2; [MCORE-27](https://plane.raybello.com/voltpak/browse/MCORE-27/)): ARM-INT teaches (plate offsets from the seat, Fz) A = (−34, −100, 40) approach, B = (−34, 0, 40), C = (−34, 0, 4.5) slide start, D = (0, 0, 4.5) slide end, T = seat; undock adds the 3° rock about the ball 2–3 line, then D → C → B → A | Supersedes the vertical dock path of `02-design/design.md` 4.4 / the ARM-ATC check. ARM-INT model unchanged (B601-DM URDF, 200 mm riser): **pass at 2 mm steps, J4 ≥ 11.5°** at (−34, *, 40), own ≥ 30.6 mm, walls 91 mm | PRS-DCK `04-build/verification/side_slide_arm_check_output.txt` |
