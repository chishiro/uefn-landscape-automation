# Offline 3D build preview

`preview-3d` writes a single HTML file that can be opened locally without a network connection. It embeds a decimated version of the build heightmap in world centimeters and the build's object records. The page draws a shaded terrain surface and simple boxes for objects.

Drag with the mouse to orbit around the vertical axis and tilt the view. Use the mouse wheel to zoom. The preview is intentionally small and portable: it is a software renderer, has no textures, and uses a decimated grid rather than every source height sample.

This is not a game-engine renderer and is not a UEFN preview. It does not reproduce UEFN materials, collision, lighting, foliage, or runtime behavior. Nothing in this preview is verified in UEFN; inspect generated files before any manual import.
