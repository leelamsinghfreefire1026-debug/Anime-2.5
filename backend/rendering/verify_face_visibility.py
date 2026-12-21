"""Audit whether proxy facial features are in-frame and camera-visible in a saved Blender scene.

This is a geometric visibility probe, not an artistic-quality verdict. It samples
representative frames and ray-casts from the active camera to both eyes and mouth.
"""
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def projected_in_frame(scene, camera, obj):
    point = world_to_camera_view(scene, camera, obj.matrix_world.translation)
    return point.z > 0 and 0.0 <= point.x <= 1.0 and 0.0 <= point.y <= 1.0


def camera_ray_hits_object(scene, camera, obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    origin = camera.matrix_world.translation
    target = obj.matrix_world.translation
    direction = target - origin
    distance = direction.length
    if distance <= 0:
        return False, "zero camera distance"
    direction.normalize()
    hit, _location, _normal, _face_index, hit_obj, _matrix = scene.ray_cast(
        depsgraph, origin, direction, distance=distance + 0.02
    )
    if not hit or hit_obj is None:
        return False, "ray missed scene geometry"
    if hit_obj.name != obj.name:
        return False, f"occluded by {hit_obj.name}"
    return True, "visible"


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1:
        raise SystemExit("Expected: -- <saved-scene.blend>")
    blend_path = Path(args[0]).resolve()
    if not blend_path.is_file():
        raise SystemExit(f"Blend file not found: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    camera = scene.camera
    if camera is None:
        raise SystemExit("FACE_AUDIT_FAIL: scene has no active camera")

    eye_names = [
        obj.name for obj in scene.objects
        if "_face_eye_white_" in obj.name
    ]
    prefixes = sorted({
        name.rsplit("_face_eye_white_", 1)[0] for name in eye_names
    })
    if not prefixes:
        raise SystemExit("FACE_AUDIT_FAIL: no proxy eye objects found")

    sample_frames = sorted({
        scene.frame_start,
        (scene.frame_start + scene.frame_end) // 2,
        scene.frame_end,
    })
    checked = 0
    failures = []
    for frame in sample_frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        framed_characters = 0
        for prefix in prefixes:
            feature_names = [
                f"{prefix}_face_eye_white_-1",
                f"{prefix}_face_eye_white_1",
                f"{prefix}_face_mouth",
            ]
            features = [scene.objects.get(name) for name in feature_names]
            if any(obj is None for obj in features):
                failures.append(f"frame {frame}: {prefix}: missing eye or mouth object")
                continue
            if not all(projected_in_frame(scene, camera, obj) for obj in features):
                continue
            framed_characters += 1
            for obj in features:
                visible, reason = camera_ray_hits_object(scene, camera, obj)
                checked += 1
                if not visible:
                    failures.append(f"frame {frame}: {obj.name}: {reason}")
        if framed_characters == 0:
            print(f"FACE_AUDIT_NOT_FRAMED:frame={frame}")
        else:
            print(f"FACE_AUDIT_FRAMED:frame={frame}:characters={framed_characters}")

    if checked == 0:
        raise SystemExit("FACE_AUDIT_FAIL: no complete face was inside the camera frame")
    if failures:
        for failure in failures:
            print("FACE_AUDIT_OCCLUDED:" + failure)
        raise SystemExit(f"FACE_AUDIT_FAIL: {len(failures)} visibility issue(s) across {checked} probes")

    print(f"FACE_AUDIT_OK: {checked} eye/mouth visibility probes across {len(sample_frames)} frames")


if __name__ == "__main__":
    main()
