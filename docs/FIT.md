# Best-fit contact and bounded collision resolution

`best_fit_base_height` samples the existing object footprint and asks the supplied ground query for each sample height. It searches only from the lowest to the highest sampled height. Among heights meeting the per-object minimum contact ratio, it chooses the smallest maximum vertical error (with penetration and float as tie-breakers). If no candidate meets the ratio, it returns the best bounded candidate and `feasible: false`.

`resolve_collisions_xy` repeatedly finds the first overlapping pair using the same axis-aligned bounds and overlap convention as the constraint engine. It moves the object with the smaller input index among movable objects, along the axis with the smaller overlap, by overlap depth plus `step_cm`. Fixed records and records marked `protected` are never moved. The function copies records and never mutates its input.

The resolver is bounded by `max_iterations`. It stops early when no overlap remains. At the cap it reports `resolved: false` and the IDs still involved in overlaps; reaching the cap is never reported as success. These fitting and resolution policies are design choices for this offline tool, not measured UEFN behaviour.

## Foundations and re-validation

`foundation_plan` samples an object footprint, records the highest and lowest
ground heights, and returns `none` on flat ground. On a slope it returns a
foundation whose top is the highest sample and whose depth is the drop plus a
one-centimetre minimum. When the sampled slope exceeds the configured limit,
downhill footprint sides receive arithmetic retaining-wall records containing
side, length and height in centimetres. This is a plan only; it does not edit
terrain or place anything in UEFN.

`revalidate_loop` detects ground, protected-region and collision violations,
applies the existing bounded XY resolver and `correct_object` to movable
records, then detects again. It stops on success, no-change stall, or the
configured round cap. Fixed and protected records are never moved, and a
result is passed only when the final detection has no violations.
