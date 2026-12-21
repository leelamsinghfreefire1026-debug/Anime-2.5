# Character sprite assets

The 30-second 2D fight renderer supports transparent PNG sprite sheets. The generated Naruto and Itachi sheets are packaged separately for upload.

## Expected files

- `assets/characters/naruto.png`
- `assets/characters/itachi.png`

Both are 1536 × 1024 RGBA PNGs, arranged as 4 columns × 2 rows. Each frame is 384 × 512 pixels, ordered left-to-right, top row then bottom row.

## Manifest configuration

Add these fields to each character in the fight manifest:

```json
{
  "sprite_sheet": "assets/characters/naruto.png",
  "sprite_frame_width": 384,
  "sprite_frame_height": 512,
  "sprite_frame_count": 8,
  "sprite_columns": 4,
  "sprite_height_ratio": 0.82
}
```

Use the Itachi path for the Itachi character. The renderer falls back to vector placeholders if an asset path is missing, so the PNGs must be present in the repository before the preview uses them.

## Asset quality note

The artwork was generated with a checkerboard preview background. Light neutral checkerboard pixels were converted to transparency. Inspect edge pixels before final production use; some pale highlights may also have become transparent.
