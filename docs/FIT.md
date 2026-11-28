# Best-fit contact and bounded collision resolution

`best_fit_base_height` samples the existing object footprint and asks the supplied ground query for each sample height. It searches only from the lowest to the highest sampled height. Among heights meeting the per-object minimum contact ratio, it chooses the smallest maximum vertical error (with penetration and float as tie-breakers). If no candidate meets the ratio, it returns the best bounded candidate and `feasible: false`.

`resolve_collisions_xy` repeatedly finds the first overlapping pair using the same axis-aligned bounds and overlap convention as the constraint engine. It moves the object with the smaller input index among movable objects, along the axis with the smaller overlap, by overlap depth plus `step_cm`. Fixed records and records marked `protected` are never moved. The function copies records and never mutates its input.

The resolver is bounded by `max_iterations`. It stops early when no overlap remains. At the cap it reports `resolved: false` and the IDs still involved in overlaps; reaching the cap is never reported as success. These fitting and resolution policies are design choices for this offline tool, not measured UEFN behaviour.
