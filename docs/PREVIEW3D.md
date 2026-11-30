# Offline 3D build preview

`preview-3d` writes a single HTML file that can be opened locally without a network connection. It embeds a decimated version of the build heightmap in world centimeters and the build's object records. The page draws a shaded terrain surface and simple boxes for objects.

Drag with the mouse to orbit around the vertical axis and tilt the view. Use the mouse wheel to zoom. The preview is intentionally small and portable: it is a software renderer, has no textures, and uses a decimated grid rather than every source height sample.

This is not a game-engine renderer and is not a UEFN preview. It does not reproduce UEFN materials, collision, lighting, foliage, or runtime behavior. Nothing in this preview is verified in UEFN; inspect generated files before any manual import.

## Selection and movement

Click an object box to select it; the side panel shows its id, kind and position. Arrow keys move the selected object in X/Y by 100 cm. Hold Shift for 1000 cm. PageUp and PageDown change Z by the same step.

## Undo, redo and export

Ctrl+Z undoes the most recent object or height stroke and Ctrl+Shift+Z redoes it. Each history is bounded to 100 entries. Export edited world downloads world_edited.json with the WorldRecord version, frame and complete object records.

## Height brush

Hold Shift and drag over the terrain to raise the brush area; use `+` and `-` while the pointer is over the terrain for one-cell strokes. `[` and `]` change the radius (default 3 decimated cells), while `,` and `.` change the step (default 50 cm). Export height edits downloads `height_edits.json`, schema version 1, containing the decimated dimensions, full-resolution dimensions, nearest-sample row/column mapping, and sparse `{row, column, delta_cm}` entries. The browser download uses a Blob and the page has no network dependency.

## Validation and limits

## Diff overlay

Call `build_diff_preview(diff, width, height)` and pass its JSON-serialisable
scene as `diff_overlay` to `build_preview_html`. Added, updated, removed and
conflict records use fixed colours and marker shapes; conflicts are drawn last
and retain their reason text. Coordinates are mapped to the overlay canvas, and
non-finite positions are rejected. The default `diff_overlay=None` path remains
unchanged. No visual check was performed here; this feature is offline-only and
is not verified in UEFN.

The CLI option `--diff-plan PATH` reads a local JSON plan. It accepts the
`added`, `updated`, `removed`, and `conflicts` preview keys, or the `add`,
`update`, and `remove` keys written by `infra_plan.diff_plans`.

Run validate-world-edit --edited world_edited.json to validate the document structure, or add --build-dir BUILD to validate object constraints against the build heightmap. --sea-level-sample can override the sea-level sample.

The brush edits the decimated grid and `apply-height-edits` spreads each changed cell to the full-resolution block represented by its nearest-sample mapping. This is a coarse edit, not a sculpt. Objects are not moved by height edits. The export is a document, not a build; the CLI re-validates placed objects against the edited heightmap, but the result is not verified in UEFN.

## Writing an edited document back

## Feature panel

Builds with `features.json` show mountain and lake features in the preview panel. Their centre, radius and amount can be edited and exported as `feature_edits.json` with schema version 1. The bounded history makes feature edits undoable. Only these values are editable: features cannot be added or removed. `apply-feature-writeback` recomputes the heightmap using the same feature code as `build-world` and validates objects offline; it is not verified in UEFN.

Use `writeback-edit` with the build directory, exported document, a new output
directory, and the sea-level sample. This writes object placements and the
write-back reports only; heightmap edits are not supported. Added and removed
IDs are rejected, while fixed and protected objects remain unchanged and are
reported as rejected. Revalidation is offline only: nothing is verified in
UEFN.
