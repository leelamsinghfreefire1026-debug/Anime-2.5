# Anime 2.5 — Android 2D Anime Workflow

This project is a free, browser-based 2D animation compositor. It does not call a paid AI video generator and it does not create character artwork automatically.

## Open the studio

Open [studio/android-cinematic-anime.html](./android-cinematic-anime.html) from the repository on an Android phone. For the best experience, download the HTML file and open it in Chrome. Keep the page open while exporting.

## Artwork you need

Prepare three image files:
- One background image (wide landscape, ideally 16:9).
- Character A transparent PNG sprite sheet.
- Character B transparent PNG sprite sheet.

A sprite sheet is a grid of individual drawings. Every cell must have the same width and height. Use transparent backgrounds for characters and keep the character's feet / pivot point in a consistent place in every cell.

Recommended layout, from top row to bottom row:
1. Idle loop
2. Run or dash loop
3. Attack loop
4. Hit / recoil loop
5. Recovery loop

The current first-character starter sheet is arranged as 4 columns × 5 rows. The studio defaults to 4 columns × 5 rows for both characters; adjust the values if your sheet differs. Both characters can use different grid dimensions. If your artwork uses a different layout, change the corresponding columns, rows and action-row values in the studio. Row numbers start at 0.

## Animate and export

1. Import the background and both sprite sheets.
2. Set each character's columns and rows to match the actual image.
3. Set the idle, move, attack and hit row numbers to match your artwork.
4. Choose an action sequence and tune animation rate, camera push and effects.
5. Preview the scene, then export WebM. Keep Chrome open until the download starts.
6. Add audio later in a separate editor if needed.

## Quality expectations

The studio plays actual frames from your sprite sheets and choreographs camera movement, action timing, impact accents and effects. It cannot invent missing drawings. For convincing anime motion, use enough distinct, cleanly drawn poses in each action row (especially anticipation, contact, follow-through and recovery). A sheet containing one repeated drawing will still look static.

## Current limitations

- 2D only; no 3D pipeline.
- No audio track; add audio separately.
- WebM export depends on Android Chrome's MediaRecorder support.
- This is an animation compositor, not a drawing app or generative video model.
