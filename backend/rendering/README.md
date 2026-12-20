# Blender character and animatic renderer

Anime AI's first 3D render stage consumes a storyboard manifest and produces an H.264 MP4 preview. It currently supports procedural placeholder characters and optional imported character models.

## Run a render

1. Start the Anime AI backend and save a project.
2. Request `POST /api/v1/projects/{project_id}/render` or fetch the render manifest.
3. Install Blender on the backend render machine.
4. Run from the repository root:

```bash
blender -b --python backend/rendering/blender_animatic.py -- manifest.json output/preview.mp4
```

The script writes `output/preview.blend` and `output/preview.mp4`. Android does not need Blender; it polls the backend render-job endpoint.

## Optional reusable character models

The backend looks for a model file named after each saved character ID inside `ANIME_AI_MODEL_DIR` (default: `anime_ai_models/`):

- `<character-id>.glb`
- `<character-id>.gltf`
- `<character-id>.fbx`

The model file must be a valid Blender-importable asset. GLB/GLTF and FBX importers must be available in the Blender installation. The manifest contains only the model filename, not an arbitrary filesystem path. The renderer resolves that filename inside the configured model directory and falls back to a procedural proxy if the file is absent, unsupported, or cannot be imported.

Imported model objects are grouped under a character root for placement and receive restrained root motion. If an armature is present, common humanoid arm/head bone names receive subtle pose keyframes. Bone naming differs between rigs, so this is a compatibility starter, not a universal retargeting system. Existing animation clips and custom rig conventions are not yet automatically retargeted.

## Uploading a model to a saved character

The backend exposes `PUT /api/v1/characters/{character_id}/model?format=glb` (also `gltf` or `fbx`). Send the raw model bytes as the request body with `Content-Type: application/octet-stream`. The upload endpoint checks the file signature, enforces a 100 MB limit, and stores it under the character ID in `ANIME_AI_MODEL_DIR`. A later render manifest automatically references the uploaded file.

Example:

```bash
curl -X PUT 'http://localhost:8000/api/v1/characters/CHARACTER_ID/model?format=glb' \
  -H 'Content-Type: application/octet-stream' \
  --data-binary '@original-character.glb'
```

Only upload original or appropriately licensed models. Signature validation is a basic format check, not a malware scan or a guarantee that Blender can load the file.

## Preview contents and limitations

- 1920x1080 at 24 FPS by default (unless a manifest overrides the settings).
- Storyboard frame ranges and wide, medium, and close-up camera presets.
- Broad scene motion cues (`idle`, `look`, `gesture`, `walk`, `run`, `jump`, `celebrate`) inferred from scene descriptions and passed into proxy/imported-character keyframes.
- Cinematic studio environment with a raised circular stage, luminous perimeter accent, deep-blue backdrop, world fill, and key/fill/rim area lighting.
- Proxy humanoids when no model asset is available.
- Optional imported GLB/GLTF/FBX models with basic root and armature motion.

Motion cues currently drive simple procedural keyframes; they are not full-body motion capture, choreography, or universal rig retargeting. This is still an early animatic renderer, not a finished anime production pipeline. It does not generate a 3D model from a text prompt or a 2D reference image. Facial animation, lip sync, dialogue audio, advanced motion retargeting, physics, compositing, and a durable render queue remain future work. CI installs Blender and FFmpeg, downloads the BoneDry-generated GLB from the compatibility job, imports it as the first character in a two-character 640x360, 12 FPS, 3-second preview, checks the MP4 duration, and uploads the result as the `anime-ai-preview-render` workflow artifact. Use original or appropriately licensed character models.

## Experimental BoneDry animation adapter

Anime AI now has an isolated compatibility probe for the open-source [BoneDry](https://github.com/wrong-nebula/bonedry) engine. It uses the published `bonedry-3d` WebAssembly package to generate an original procedural biped walk-cycle GLB, then asks Blender to import it and verify that an armature and animation data are present.

Run from the repository root after installing Node.js 18+ and the package:

```bash
npm install --no-save bonedry-3d@0.2.0
node backend/rendering/bonedry_generate.mjs output/bonedry
blender --background --python backend/rendering/verify_bonedry_glb.py -- output/bonedry/anime-ai-bonedry-walk.glb
```

This is deliberately a separate proof-of-compatibility path. It does not replace the current renderer or automatically retarget arbitrary uploaded character models. CI runs the probe and uploads the generated GLB/contact-sheet artifacts. Production integration remains conditional on the Blender import test passing and on reviewing the generated animation visually.


BoneDry GLB clips are preserved when imported into the Blender renderer. Active Actions are moved into NLA strips and repeated across the render timeline, while existing NLA tracks are left intact. This prevents a short authored walk cycle from playing only once during a longer render. The renderer can still animate the imported character root for broad shot staging. Static imported rigs continue to receive Anime AI's procedural pose cues. This is clip looping and preservation, not full motion retargeting or clip blending.


## Story-driven environments

Storyboard generation classifies each scene from its location and visual description as `forest`, `city`, `desert`, `fantasy`, or the default `studio`. The render manifest carries this environment type to Blender. Blender builds lightweight low-poly set dressing (tree silhouettes, city blocks, dune forms, or fantasy crystals) and keyframes visibility so only the environment assigned to the current shot is rendered. These are procedural background placeholders, not finished environment assets; detailed terrain, foliage, architecture, weather, and per-scene lighting remain future upgrades.


Environment set dressing now includes dedicated ground planes and layered landmarks: forest undergrowth, city building/window silhouettes with road markings, desert dunes and rocks, and fantasy crystals with floating orbs. These are procedural low-poly staging elements intended for preview composition; they are not final art assets.


Proxy walk and run cycles now sample motion every two frames and add a small torso sway alongside the alternating arm/leg swing. This improves motion continuity in low-frame-rate previews; it remains procedural placeholder animation rather than captured or production character motion.


The proxy pose layer adds readable torso and head accents for look, gesture, guard, celebrate, jump, evade, walk, and run cues. These are restrained keyframed pose silhouettes layered over the simple limb motion; they are not facial expressions, detailed hand acting, or production choreography.
