# Phase status closeout

Statuses below use only the repository history, documentation, and the closeout test run. No UEFN-dependent item is marked verified.

| phase | status | verification | PR numbers from merge history | remaining items |
|---:|---|---|---|---|
| 1 | implemented | tested | #8 (baseline), #4 (diagnostics) | none offline; UEFN not verified |
| 2 | implemented | tested, measured | #12, #14, #15 | erosion is not required without a measurement |
| 3 | implemented | tested | #10, #11, #16, #17, #31 | UEFN not verified |
| 4 | implemented | tested, measured | #18 | UEFN not verified |
| 5 | implemented | tested, not verified in UEFN | #19 | Water Tools excluded; UEFN not verified |
| 6 | implemented | tested, not verified in UEFN | #20 | UEFN not verified |
| 7 | implemented | tested, not verified in UEFN | #21, #22 | UEFN not verified |
| 8 | implemented | tested | #23 | UEFN not verified |
| 9 | implemented | tested, not verified in UEFN | #24 | UEFN import remains user work |
| 10 | implemented | tested, measured | #25 | none offline |
| 11 | implemented | tested, not verified in UEFN | #27 | UEFN editor verification deferred |
| 12 | partial | tested, measured, not verified | #28, #35, #46 | NumPy vectorisation is not done (NumPy not importable here); the 4096 benchmark is not done |
| 13 | implemented | tested | #29 | none offline |
| 14 | partial | tested, not verified | #30, #34 | wheel build is not verified (pip hangs in this environment) |
| 15 | implemented | tested | #32, #33 | none offline |
| 16 | implemented | tested, measured, not verified in UEFN | #36, #37, #41 | blocky cave mesh is smoothed; roads and bridges are geometry only; lakes are flat tops |
| 17 | implemented | tested, not verified in UEFN | #38, #39, #40, #47, #48 | preview edits (objects, height brush, features) and write-back exist; page-side terrain editing beyond the brush is not implemented |
| 18 | partial | tested, not verified in UEFN | #44, #45 | static export validation and weightmap intermediates exist; UEFN import check is deferred to the user |

PR-to-phase mapping: rows 1–12 were matched against PR titles in the merge history. Rows 13–18 use the mapping recorded in earlier PROGRESS entries and have not been re-checked against the original goal text. PR #26 (history, waterfalls, thermal erosion), #41 (world-config save and verify), and #43 (token-efficiency roadmap entry) are cited in other rows but are not assigned to a phase row here.
