"""Verify camera animation and imported BoneDry NLA clips in a saved render scene."""
import sys
from pathlib import Path
import bpy

if len(sys.argv) < 2:
    raise SystemExit("Expected .blend path after --")
blend_path = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if not blend_path.is_file():
    raise SystemExit(f"Blend file not found: {blend_path}")

bpy.ops.wm.open_mainfile(filepath=str(blend_path))
scene = bpy.context.scene
camera = scene.camera
if camera is None or camera.animation_data is None:
    raise SystemExit("Rendered scene has no animated camera")
if camera.animation_data.action is None and not camera.animation_data.nla_tracks:
    raise SystemExit("Camera has no saved animation action or NLA track")

armatures = [obj for obj in scene.objects if obj.type == "ARMATURE"]
if not armatures:
    raise SystemExit("Rendered scene contains no imported character armature")

looping_strips = []
for armature in armatures:
    animation_data = armature.animation_data
    if animation_data is None:
        continue
    for track in animation_data.nla_tracks:
        for strip in track.strips:
            looping_strips.append((armature.name, strip.name, float(strip.repeat)))

if not looping_strips:
    raise SystemExit("Imported BoneDry armature has no preserved NLA animation strip")
if any(repeat < 1.0 for _, _, repeat in looping_strips):
    raise SystemExit(f"Found invalid NLA repeat values: {looping_strips}")

environment_objects = [
    obj for obj in scene.objects
    if obj.name.startswith(("Forest ", "City "))
]
if not environment_objects:
    raise SystemExit("Rendered scene contains no story-driven environment objects")
animated_environment_objects = [
    obj for obj in environment_objects
    if obj.animation_data is not None
    and (obj.animation_data.action is not None or obj.animation_data.nla_tracks)
]
if not animated_environment_objects:
    raise SystemExit("Story environment visibility is not animated")

print(f"ANIME_AI_CAMERA_ANIMATION_OK:{camera.name}")
print(f"ANIME_AI_ENVIRONMENT_OBJECTS:{len(environment_objects)}")
print(f"ANIME_AI_BONEDRY_NLA_STRIPS:{looping_strips}")
print("ANIME_AI_SCENE_INTEGRATION_OK")
