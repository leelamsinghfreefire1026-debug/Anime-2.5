# Anime AI Architecture

## First vertical slice

- **Mobile:** Expo + React Native + TypeScript.
- **API:** Python + FastAPI.
- **Health/status:** simple endpoints used to verify that the backend is reachable.
- **Future rendering workers:** isolated services for 2D/3D generation and video assembly.

## Planned generation flow

1. Convert a user idea into a structured story and scene list.
2. Create reusable character profiles and visual references.
3. Turn scenes into shot-level prompts and timing.
4. Route each shot to a selected 2D or 3D generation provider.
5. Assemble approved clips, dialogue, music and sound effects.
6. Export a preview and final video.

## Character consistency

A character record should eventually store a stable ID, appearance description, outfit per timeline, voice profile reference, and approved reference images. Each scene should refer to character IDs instead of redefining the character from scratch.

## Important implementation boundary

The current repository contains an app shell and a status API only. No generative model, rendering worker, voice provider, database, or MP4 export pipeline is integrated yet. Those will be added as separate testable milestones.
