# Documentation recommendations

Priorities reflect the risk of a reader acting on stale or misleading information. S is a focused edit, M a tooling change, and L a cross-team project.

| Priority | Problem | Proposed change | Effort | Owner | RL training |
| --- | --- | --- | --- | --- | --- |
| 1 | Training results can outlive the configuration that produced them. | Include the run ID, source commit and evaluation scenario on every result page. Link superseded Isaac experiments from Decisions. | S | RL maintainers | Yes |
| 2 | A valid diagram can become unreadable as nodes accumulate. | Test rendered SVG bounds and open the viewer on narrow and wide screens in browser CI. | M | Docs maintainers | Yes, shared checks |
| 3 | Readers can confuse a target with verified performance. | Generate a requirement-to-evidence table from verification records, with links to the applicable gate. | L | Program and unit owners | Yes, evaluation evidence |
| 4 | External references can drift independently of the build. | Schedule a rate-limited URL audit and route persistent failures to page owners. | M | Infrastructure | No |
