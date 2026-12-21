# Plane wiki updates for PGM-REQ catch-up #4 (PR #114)

Plane: [MCORE-61](https://plane.raybello.com/voltpak/browse/MCORE-61/) (PGM-REQ). Already posted by the agent on 2026-12-21 (the Safety page's solvent bullet is now out of date: see `safety-solvent.html`):
`MCore · Safety` and `MCore · Process` (the Process page shows the process-flow image twice by mistake: delete the second copy, the one after the DOE paragraph).

For the PM to post (each page update echoes the whole page back, so these were not posted from the agent session): **prepend** the HTML section in each file to the top of the named page, and add the Start-here source note.

* `interfaces.html` → prepend to **MCore · Interfaces** (page `https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/pages/5040fefe-d9a4-45aa-be12-4cedae164630`)
* `arm-station.html` → prepend to **MCore · Arm station** (page `https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/pages/07190098-531f-4d64-9b8b-239ea28408a5`)
* `electronics.html` → prepend to **MCore · Electronics** (page `https://plane.raybello.com/voltpak/projects/0d9b3b81-2fe0-437f-85ee-b8d6bede4d3c/pages/af518113-e875-4495-99c3-2dd35f2b9cfd`)
* `safety-solvent.html` → replace the "Solvent limit" bullet on **MCore · Safety** (page `3cc8355d-9e3d-4eff-ae8e-bdf4693215bf`); replace `SHA` in the image URL with the merge commit
* **MCore wiki · Start here** (page `6ac639e0-15bb-46ad-b293-4c66f5af20f7`): at the start of the first `Source:` line insert
  `PGM-REQ catch-up #4: <a href="https://github.com/raybello/MCore/pull/114">PR #114</a> @ <merge sha>, 2026-12-21 (ICD-06/09, FMEA, ARM-ATC placement); `

After the merge, replace `fff6100` in the image URLs and source lines with the merge commit SHA.
