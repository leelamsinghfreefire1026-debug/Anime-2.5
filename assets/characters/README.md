# Character sprite assets

Transparent PNG sprite sheets for the 30-second 2D fight are prepared in the downloadable asset package. They are not yet stored in this repository, so the current preview still uses the built-in vector placeholders.

## Sheet layout

- Canvas: 1536 × 1024 pixels
- Grid: 4 columns × 2 rows
- Each frame: 384 × 512 pixels
- Frames: 8 per character
- Format: RGBA PNG with transparent background

## Renderer configuration

The renderer expects a nested `sprite_sheet` object on each character. The `path` is resolved relative to the directory containing the JSON manifest. Example:

```json
{
  "sprite_sheet": {
    "path": "assets/characters/naruto.png",
    "frame_width": 384,
    "frame_height": 512,
    "frame_count": 8
  },
  "sprite_height_ratio": 0.82
}
```

Use `assets/characters/itachi.png` for Itachi. In the GitHub Actions workflow, copy the repository's character assets into `output/assets/characters/` before rendering, then use the same relative paths in the generated manifest.

The renderer selects frames sequentially across each shot's action progress. These eight poses are a pose library, not a fully animated frame-by-frame character sequence; additional in-between frames and action-specific sheets will be needed for smoother motion.

## Integration status

- [x] Generate Naruto and Itachi 8-pose sheets
- [x] Confirm RGBA transparency and 4 × 2 layout
- [x] Document the renderer's actual configuration schema
- [ ] Add the PNGs to the repository
- [ ] Configure the fight manifest and workflow to use them
- [ ] Render and visually inspect the new preview
