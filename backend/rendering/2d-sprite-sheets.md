# 2D sprite-sheet asset format

The 2D renderer accepts original transparent PNG sprite sheets. Artwork is supplied as an asset; the renderer does not invent character drawings when a sheet is missing.

## Sheet layout

- Use a PNG with a transparent background (RGBA or indexed PNG transparency).
- Arrange animation frames left-to-right, then top-to-bottom in a regular grid.
- Every cell must use the same frame_width and frame_height.
- Keep the character centered consistently in each cell and leave transparent padding to avoid clipping.
- frame_count must be between 1 and the number of complete grid cells.
- sprite_height_ratio controls rendered character height relative to video height.

## Manifest configuration

Paths are relative to the manifest file and cannot point outside its directory. A character may define a default sprite_sheet and action-specific sprite_sheets overrides. Each sheet config supports path, frame_width, frame_height and frame_count. For example, configure the default idle sheet at assets/fighter-idle.png and overrides for dash and strike at assets/fighter-dash.png and assets/fighter-strike.png, with consistent 256 by 384 cells.

Action-specific sheets take priority. If an action has no override, the default sheet is used. If no default sheet is configured, the renderer uses its procedural placeholder character.

For the Naruto-vs-Itachi short, the planned action set is look, dash, strike, evade and clash. Use original character artwork; do not use extracted frames or official copyrighted production art.
