# Compare saved worlds (offline)

Use `compare-worlds` after generating or editing a **separate candidate build**. It is read-only and uses the decoded 16-bit PNG samples, not PNG byte equality. It does not apply or undo changes. Keep both builds quiescent (no simultaneous writer); an unfinished batch-edit journal is rejected.

```sh
uefn-landscape compare-worlds --before outputs/baseline --after outputs/candidate --max-changed-samples 2000 --max-abs-delta-cm 300 --max-changed-objects 10 --limit 20
```

The same command is available through `python src/landscape_tool.py`. The limits are optional, inclusive, and are examples, not universal recommendations. Exit 0 means the comparison's checks passed; exit 1 means a failed check or invalid input. JSON includes changed/raised/lowered samples, absolute maximum height delta in samples and cm, mean absolute delta over all samples, inclusive changed bounds `[min_col,min_row,max_col,max_row]` (or null), revisions, PNG hashes, and added/removed/updated object counts with bounded ID lists. `--limit` is 0–50 per category. Revision is informational; independent builds may both have revision 0.

The baseline's `fixed` and `protected` ObjectRecords cannot be removed or changed without a failed audit. Changes to the baseline protected terrain XY columns or to their footprint definition also fail. XY follows the saved offline Frame (`origin_xy_cm`, `unit_cm`), consistent with batch terrain editing. The report warns if this spacing differs from the Landscape XY scale. No resampling is performed; differing dimensions or coordinate transforms are refused. Z uses `scale_xyz_cm[2] / 128` cm per sample. A protection region's Z range is intentionally not used for terrain column protection.

This is an audit of saved heightmaps and WorldRecord objects, not an ownership check for PCG plans, a complete world validator, a concurrent snapshot mechanism, an import authorization, or a guarantee of UEFN alignment. Continue to use the existing constraints, package verification, and human editor checks. Both PNGs are decoded in memory; time and peak memory at 4096×4096 have not been measured. No UEFN connection is made.
