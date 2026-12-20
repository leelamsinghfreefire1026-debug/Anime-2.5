"""Verify that Blender imports BoneDry's generated animated GLB."""
import sys
from pathlib import Path
import bpy

if len(sys.argv) < 2:
    raise SystemExit("Expected GLB path after --")
glb_path = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
if not glb_path.is_file():
    raise SystemExit(f"GLB not found: {glb_path}")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(glb_path))

objects = list(bpy.context.scene.objects)
armatures = [obj for obj in objects if obj.type == "ARMATURE"]
animated_objects = [obj for obj in objects if obj.animation_data and (
    obj.animation_data.action or (obj.animation_data.nla_tracks and len(obj.animation_data.nla_tracks) > 0)
)]
actions = list(bpy.data.actions)

print(f"ANIME_AI_BONEDRY_IMPORTED_OBJECTS:{len(objects)}")
print(f"ANIME_AI_BONEDRY_ARMATURES:{len(armatures)}")
print(f"ANIME_AI_BONEDRY_ACTIONS:{len(actions)}")
print(f"ANIME_AI_BONEDRY_ANIMATED_OBJECTS:{len(animated_objects)}")

if not objects:
    raise SystemExit("Blender imported no objects from BoneDry GLB")
if not armatures:
    raise SystemExit("BoneDry GLB did not import an armature")
if not actions and not animated_objects:
    raise SystemExit("BoneDry GLB did not import animation data")

scene = bpy.context.scene
scene.frame_set(max(1, scene.frame_end // 2))
print("ANIME_AI_BONEDRY_GLTF_IMPORT_OK")
