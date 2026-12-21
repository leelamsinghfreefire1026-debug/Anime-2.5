# Anime 2.5 2D cutout renderer

The experimental 2D renderer consumes the same storyboard manifest as the Blender preview renderer. It draws layered character cutouts and environment backdrops with Pillow, then uses FFmpeg to export a **silent MP4**.

Run from the repository root:

```bash
python backend/rendering/render_2d.py manifest.json output/animation-2d.mp4
```

Install backend dependencies first. The renderer uses the manifest FPS, resolution, shots, environments, motion cues, and character names. For a faster preview, set `ANIME_AI_2D_RENDER_SCALE=0.25`.

This is an initial procedural cutout renderer, not a finished anime generator. Characters use reusable simple shapes; appearance text is not yet converted into detailed character art, and facial acting, detailed hand animation, scene-specific assets, rigging, and advanced camera work are not implemented. It creates animation frames and exports video only. Voice, music, and sound effects remain outside Anime 2.5 and can be combined later in CapCut.
