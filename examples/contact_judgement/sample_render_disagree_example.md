# Render `DISAGREE` example

`DISAGREE` means both enabled methods produced a measured verdict, but the
verdicts differ. For example, if AABB reports `PENETRATION` and the recorded
render visible-bottom estimate reports `CONTACT`, the combined result is
`DISAGREE`; it is not silently resolved in favor of either method.

Read the independent `aabb` and `render` results first, including their base Z
and difference. Then review the transcribed PNG estimate and its optional
notes/image evidence. The PNG is not analyzed by the tool, and the estimate
should be re-read or corrected by a person or agent if the disagreement needs
resolution.

If visual review accepts the apparent burial or disagreement, record it as a
visual-check-accepted exception in the evidence or notes. Do not change a
measurement value merely to remove `DISAGREE`.
