# Offline 3D build preview

`preview-3d` writes a single HTML file that can be opened locally without a network connection. It embeds a decimated version of the build heightmap in world centimeters and the build's object records. The page draws a shaded terrain surface and simple boxes for objects.

Drag with the mouse to orbit around the vertical axis and tilt the view. Use the mouse wheel to zoom. The preview is intentionally small and portable: it is a software renderer, has no textures, and uses a decimated grid rather than every source height sample.

This is not a game-engine renderer and is not a UEFN preview. It does not reproduce UEFN materials, collision, lighting, foliage, or runtime behavior. Nothing in this preview is verified in UEFN; inspect generated files before any manual import.

## Selection and movement

Click an object box to select it; the side panel shows its id, kind and position. Arrow keys move the selected object in X/Y by 100 cm. Hold Shift for 1000 cm. PageUp and PageDown change Z by the same step.

## Undo, redo and export

Ctrl+Z undoes object position edits and Ctrl+Shift+Z redoes them. The in-page history is bounded to 100 entries. Export edited world downloads world_edited.json with the WorldRecord version, frame and complete object records.

## Validation and limits

Run validate-world-edit --edited world_edited.json to validate the document structure, or add --build-dir BUILD to validate object constraints against the build heightmap. --sea-level-sample can override the sea-level sample.

The page edits positions only; heights are from the decimated grid used for display. The export is a document, not a build. Applying an edit to the heightmap is not implemented.

## Writing an edited document back

Use `writeback-edit` with the build directory, exported document, a new output
directory, and the sea-level sample. This writes object placements and the
write-back reports only; heightmap edits are not supported. Added and removed
IDs are rejected, while fixed and protected objects remain unchanged and are
reported as rejected. Revalidation is offline only: nothing is verified in
UEFN.
