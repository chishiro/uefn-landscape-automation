# Incremental world updates

`update-world` compares the old and new 16-bit sample grids exactly. A cell is
changed when its integer sample differs; no threshold is applied. The changed
cells form a world-XY edit rectangle using the configured `Frame` origin and
unit.

An object is affected when its XY footprint rectangle intersects that edit
rectangle expanded by `margin_cm`. Dependencies are then followed transitively:
an object depending on an affected object is affected as well. Fixed objects
are included in `fixed_affected_ids`, validated again, and never moved.

The dry run computes and prints an `UpdatePlan` without writing files or
changing records. A real update writes a new 16-bit heightmap, object record,
and update reports into a new output directory. Unaffected records are reused
without recomputation.

Undo and redo are not implemented, and there is no versioned history beyond
the update report. Importing the update into UEFN remains a manual step and is
not verified in UEFN.

## Edited placement write-back

`writeback-edit --build-dir BUILD --edited world_edited.json --output-dir OUT
--sea-level-sample N` writes edited object placements into a new build
directory. It changes placements and object fields only; it never edits the
heightmap. Added or removed object IDs are rejected. Fixed and protected
objects are kept in their original records and reported as rejected. The
result is revalidated offline and includes `update_report.json` and
`update_report.md`. Nothing is verified in UEFN; inspect the generated files
before any manual import.
