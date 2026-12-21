"""Render a storyboard manifest as a simple 3D proxy animatic with Blender.

Run inside Blender:
  blender -b --python backend/rendering/blender_animatic.py -- manifest.json output.mp4

This intentionally uses primitive proxy characters, not production rigs or likenesses.
"""
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def arguments():
    values = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(values) != 2:
        raise SystemExit("Expected: -- <manifest.json> <output.mp4>")
    return Path(values[0]), Path(values[1])


def material(name, color, metallic=0.0, roughness=0.65):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    principled = mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (*color, 1.0)
    principled.inputs["Metallic"].default_value = metallic
    principled.inputs["Roughness"].default_value = roughness
    return mat


def add_character(name, x, body_mat, accent_mat):
    """Build a readable low-poly humanoid proxy from separate animated parts."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.38, depth=1.05, location=(x, 0, 1.32))
    body = bpy.context.object
    body.name = name + "_proxy_torso"
    body.data.materials.append(body_mat)
    bevel = body.modifiers.new("Rounded torso edges", "BEVEL")
    bevel.width = 0.13
    bevel.segments = 4
    body.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.34, location=(x, 0, 2.12))
    head = bpy.context.object
    head.name = name + "_proxy_head"
    head.scale = (0.9, 0.9, 1.08)
    head.data.materials.append(accent_mat)
    bpy.ops.object.shade_smooth()

    limbs = []

    def make_pivot(label, location):
        pivot = bpy.data.objects.new(f"{name}_proxy_{label}_pivot", None)
        bpy.context.scene.collection.objects.link(pivot)
        pivot.empty_display_type = "SPHERE"
        pivot.empty_display_size = 0.08
        pivot.location = location
        return pivot

    def parent_keep_transform(obj, parent):
        world_matrix = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = world_matrix

    for side in (-1, 1):
        arm_pivot = make_pivot(f"arm_{side}", (x + side * 0.38, 0, 1.72))
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.12, depth=0.88,
            location=(x + side * 0.60, 0, 1.72),
            rotation=(0, math.radians(90), math.radians(side * 8)))
        arm = bpy.context.object
        arm.name = f"{name}_proxy_arm_{side}"
        arm.data.materials.append(body_mat)
        arm_bevel = arm.modifiers.new("Soft arm edges", "BEVEL")
        arm_bevel.width = 0.07
        arm_bevel.segments = 3
        parent_keep_transform(arm, arm_pivot)
        limbs.append(arm_pivot)

        leg_pivot = make_pivot(f"leg_{side}", (x + side * 0.20, 0, 0.88))
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.14, depth=0.82,
            location=(x + side * 0.20, 0, 0.48))
        leg = bpy.context.object
        leg.name = f"{name}_proxy_leg_{side}"
        leg.data.materials.append(body_mat)
        leg_bevel = leg.modifiers.new("Soft leg edges", "BEVEL")
        leg_bevel.width = 0.06
        leg_bevel.segments = 3
        parent_keep_transform(leg, leg_pivot)
        limbs.append(leg_pivot)

    # Stylized anime-inspired face. A dedicated forward-facing face plate
    # makes the features readable even when the head proxy is viewed at distance.
    eye_white = material(name + " eye whites", (0.98, 0.99, 1.0), roughness=0.24)
    iris_mat = material(name + " iris", (0.04, 0.30, 0.82), metallic=0.04, roughness=0.24)
    pupil_mat = material(name + " pupils", (0.008, 0.012, 0.025), roughness=0.2)
    hair_mat = material(name + " hair", (0.025, 0.035, 0.075), roughness=0.42)
    brow_mat = material(name + " eyebrows", (0.035, 0.025, 0.035), roughness=0.45)
    mouth_mat = material(name + " mouth", (0.32, 0.045, 0.075), roughness=0.4)

    def head_detail(label, radius, location, scale, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=location)
        detail = bpy.context.object
        detail.name = f"{name}_face_{label}"
        detail.scale = scale
        detail.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        parent_keep_transform(detail, head)
        return detail

    # The plate sits just in front of the head's forward (-Y) surface.
    head_detail("face_plate", 0.25, (x, -0.305, 2.12), (0.96, 0.16, 1.12), accent_mat)
    for side in (-1, 1):
        head_detail(f"eye_white_{side}", 0.060, (x + side * 0.105, -0.435, 2.17), (1.0, 0.55, 1.0), eye_white)
        head_detail(f"iris_{side}", 0.040, (x + side * 0.105, -0.475, 2.17), (1.0, 0.55, 1.0), iris_mat)
        head_detail(f"pupil_{side}", 0.023, (x + side * 0.105, -0.505, 2.17), (1.0, 0.55, 1.0), pupil_mat)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + side * 0.105, -0.455, 2.255))
        brow = bpy.context.object
        brow.name = f"{name}_face_brow_{side}"
        brow.dimensions = (0.14, 0.035, 0.025)
        brow.rotation_euler.y = math.radians(-side * 7)
        brow.data.materials.append(brow_mat)
        parent_keep_transform(brow, head)

    head_detail("nose", 0.022, (x, -0.455, 2.105), (0.75, 0.55, 1.0), accent_mat)
    head_detail("mouth", 0.028, (x, -0.452, 2.045), (1.7, 0.35, 0.38), mouth_mat)

    # Hair is kept above the eye line; side locks frame rather than cover the face.
    head_detail("hair_cap", 0.34, (x, 0.015, 2.50), (1.02, 0.98, 0.38), hair_mat)
    head_detail("hair_fringe", 0.16, (x - 0.035, -0.20, 2.37), (1.35, 0.32, 0.28), hair_mat)
    head_detail("side_hair_left", 0.13, (x - 0.285, -0.015, 2.13), (0.50, 0.75, 1.15), hair_mat)
    head_detail("side_hair_right", 0.13, (x + 0.285, -0.015, 2.13), (0.50, 0.75, 1.15), hair_mat)

    # Small costume accents add separation between torso, waist and footwear.
    belt_mat = material(name + " costume trim", (0.92, 0.62, 0.18), metallic=0.18, roughness=0.42)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.025, major_segments=32, minor_segments=8, location=(x, 0, 1.02))
    belt = bpy.context.object
    belt.name = f"{name}_costume_belt"
    belt.data.materials.append(belt_mat)
    parent_keep_transform(belt, body)

    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.16,
            location=(x + side * 0.20, -0.07, 0.12))
        shoe = bpy.context.object
        shoe.name = f"{name}_costume_shoe_{side}"
        shoe.scale = (1.0, 1.5, 0.62)
        shoe.data.materials.append(belt_mat)
        bpy.ops.object.shade_smooth()
        # Keep shoes attached to their corresponding animated leg pivot.
        leg_pivot = next(p for p in limbs if f"leg_{side}_pivot" in p.name)
        parent_keep_transform(shoe, leg_pivot)

    return body, head, limbs



def loop_imported_actions(imported_objects, frame_start, frame_end):
    """Move imported Actions into looping NLA strips for the full render timeline.

    GLB actions commonly contain only one short cycle. Leaving them as active
    Actions plays them once; NLA repeat keeps the authored motion alive across
    longer shots without rewriting the rig's animation curves.
    """
    for obj in imported_objects:
        animation_data = obj.animation_data
        if animation_data is None or animation_data.action is None:
            continue
        if animation_data.nla_tracks and len(animation_data.nla_tracks) > 0:
            continue
        action = animation_data.action
        action_start, action_end = action.frame_range
        clip_length = float(action_end - action_start)
        if clip_length <= 0:
            continue
        track = animation_data.nla_tracks.new()
        track.name = f"{action.name}_loop"
        strip = track.strips.new(action.name, int(action_start), action)
        strip.blend_type = "REPLACE"
        strip.extrapolation = "NOTHING"
        strip.repeat = max(1.0, (float(frame_end - frame_start + 1) / clip_length))
        animation_data.action = None


def import_character_model(name, filename, x):
    """Import an optional GLB/GLTF/FBX model and return its root and armatures.

    Model files are resolved only by basename inside ANIME_AI_MODEL_DIR.
    Missing or unsupported files return None so the proxy remains available.
    """
    import os

    model_root = Path(os.getenv("ANIME_AI_MODEL_DIR", "anime_ai_models")).resolve()
    model_path = (model_root / Path(filename).name).resolve()
    if model_path.parent != model_root or not model_path.is_file():
        print(f"ANIME_AI_MODEL_FALLBACK:{name}:model file not found")
        return None
    suffix = model_path.suffix.lower()
    before = set(bpy.data.objects)
    try:
        if suffix in {".glb", ".gltf"}:
            bpy.ops.import_scene.gltf(filepath=str(model_path))
        elif suffix == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(model_path))
        else:
            print(f"ANIME_AI_MODEL_FALLBACK:{name}:unsupported format")
            return None
    except Exception as exc:
        print(f"ANIME_AI_MODEL_FALLBACK:{name}:import failed: {exc}")
        return None

    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        return None
    root = bpy.data.objects.new(f"{name}_model_root", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (x, 0, 0)
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    has_imported_animation = any(
        obj.animation_data
        and (
            obj.animation_data.action is not None
            or (obj.animation_data.nla_tracks and len(obj.animation_data.nla_tracks) > 0)
        )
        for obj in imported
    )
    if has_imported_animation:
        loop_imported_actions(imported, bpy.context.scene.frame_start, bpy.context.scene.frame_end)
    for obj in imported:
        world_matrix = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = world_matrix
    return root, armatures, has_imported_animation


def animate_imported_character(root, armatures, start, midpoint, end, phase, base_x, action="idle", preserve_imported_animation=False):
    """Apply stage motion and avoid overwriting animation embedded in an imported rig."""
    root.location.z = 0
    root.location.x = base_x
    root.rotation_euler.z = 0
    root.keyframe_insert(data_path="location", frame=start)
    root.keyframe_insert(data_path="rotation_euler", frame=start)
    if action == "jump":
        root.location.z = 0.32
    elif action in {"walk", "run"}:
        root.location.x = base_x + (0.16 if action == "walk" else 0.28)
    elif action == "evade":
        root.location.x = base_x + (0.32 if phase % 2 == 0 else -0.32)
        root.rotation_euler.z = math.radians(12 if phase % 2 == 0 else -12)
    else:
        root.location.z = 0.05
    root.rotation_euler.z = math.radians(5 if phase % 2 else -5)
    root.keyframe_insert(data_path="location", frame=midpoint)
    root.keyframe_insert(data_path="rotation_euler", frame=midpoint)
    root.location.z = 0
    root.location.x = base_x
    root.rotation_euler.z = 0
    root.keyframe_insert(data_path="location", frame=end)
    root.keyframe_insert(data_path="rotation_euler", frame=end)

    # BoneDry and other animated GLB/FBX files may already contain a rig action.
    # Keep that authored clip intact; only add pose keyframes for static imported rigs.
    if preserve_imported_animation:
        return

    for armature in armatures:
        for bone in armature.pose.bones:
            label = bone.name.lower().replace(" ", "_")
            if any(token in label for token in ("upperarm", "upper_arm", "arm.l", "arm.r")):
                bone.rotation_mode = "XYZ"
                bone.keyframe_insert(data_path="rotation_euler", frame=start)
                if action == "gesture":
                    bone.rotation_euler.y += math.radians(28)
                elif action == "celebrate":
                    bone.rotation_euler.y += math.radians(38)
                elif action == "guard":
                    bone.rotation_euler.y += math.radians(48 if phase % 2 == 0 else -48)
                elif action in {"walk", "run"}:
                    bone.rotation_euler.y += math.radians(18 if action == "walk" else 28) * (-1 if phase % 2 else 1)
                bone.keyframe_insert(data_path="rotation_euler", frame=midpoint)
                bone.rotation_euler.y = 0
                bone.keyframe_insert(data_path="rotation_euler", frame=end)
            elif any(token in label for token in ("head", "neck")):
                bone.rotation_mode = "XYZ"
                bone.keyframe_insert(data_path="rotation_euler", frame=start)
                if action == "look":
                    bone.rotation_euler.z = math.radians(14)
                bone.keyframe_insert(data_path="rotation_euler", frame=midpoint)
                bone.rotation_euler.z = 0
                bone.keyframe_insert(data_path="rotation_euler", frame=end)


def animate_proxy_cycle(body, limbs, start, end, action, phase):
    """Add repeating, phase-offset walk/run cycles across a complete shot."""
    if action not in {"walk", "run"} or end <= start:
        return
    period = 24 if action == "walk" else 12
    amplitude = math.radians(18 if action == "walk" else 30)
    bob = 0.035 if action == "walk" else 0.065
    # Two-frame sampling keeps the cycle smooth at the preview frame rates.
    frames = list(range(start, end + 1, 2))
    if not frames or frames[-1] != end:
        frames.append(end)

    for frame in frames:
        angle = ((frame - start) / period) * (2 * math.pi) + (phase * math.pi)
        body.location.z = 1.32 + bob * (0.5 - 0.5 * math.cos(angle * 2))
        body.rotation_euler.x = math.radians(2.5 if action == "walk" else 4.0) * math.sin(angle)
        body.keyframe_insert(data_path="location", frame=frame)
        body.keyframe_insert(data_path="rotation_euler", frame=frame)
        for part in limbs:
            label = part.name.lower()
            if "arm" in label or "leg" in label:
                direction = -1 if "arm" in label else 1
                side = -1 if "_-1_" in label or label.endswith("_-1") else 1
                part.rotation_euler.y = amplitude * math.sin(angle) * direction * side
                part.keyframe_insert(data_path="rotation_euler", frame=frame)

def animate_camera_shot(camera, preset, start, end, target_x=0.0):
    """Create eased camera moves with a stable subject target for each shot."""
    target = (target_x, 0, 1.25)
    if preset == "wide_dolly_in":
        camera.location = (target_x, -12.5, 5.1)
        camera.data.lens = 38
        end_location = (target_x, -9.8, 4.0)
        end_lens = 42
    elif preset == "close_up_push_in":
        camera.location = (target_x, -6.2, 2.65)
        camera.data.lens = 52
        end_location = (target_x, -4.9, 2.35)
        end_lens = 62
        target = (target_x, 0, 1.65)
    elif preset == "orbit":
        camera.location = (target_x - 3.8, -8.5, 3.6)
        camera.data.lens = 48
        end_location = (target_x + 3.8, -8.5, 3.6)
        end_lens = 48
    else:  # medium_tracking
        camera.location = (target_x - 0.7, -8.5, 3.4)
        camera.data.lens = 45
        end_location = (target_x + 0.7, -7.6, 3.15)
        end_lens = 48

    aim_camera(camera, target)
    camera.keyframe_insert(data_path="location", frame=start)
    camera.keyframe_insert(data_path="rotation_euler", frame=start)
    camera.data.keyframe_insert(data_path="lens", frame=start)
    camera.location = end_location
    camera.data.lens = end_lens
    aim_camera(camera, target)
    camera.keyframe_insert(data_path="location", frame=end)
    camera.keyframe_insert(data_path="rotation_euler", frame=end)
    camera.data.keyframe_insert(data_path="lens", frame=end)


def aim_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_environment_set(environment_type):
    """Build a stylized environment with a ground plane and layered set dressing."""
    palette = {
        "forest": ((0.035, 0.16, 0.09), (0.12, 0.34, 0.16), (0.025, 0.09, 0.055)),
        "city": ((0.10, 0.14, 0.23), (0.28, 0.36, 0.52), (0.035, 0.045, 0.07)),
        "desert": ((0.48, 0.25, 0.09), (0.82, 0.57, 0.27), (0.42, 0.25, 0.12)),
        "fantasy": ((0.12, 0.07, 0.27), (0.28, 0.18, 0.58), (0.055, 0.035, 0.13)),
    }
    if environment_type == "studio":
        return []
    base_color, accent_color, ground_color = palette[environment_type]
    base = material(environment_type.title() + " environment", base_color, roughness=0.9)
    accent = material(environment_type.title() + " accents", accent_color, roughness=0.72)
    ground_mat = material(environment_type.title() + " ground", ground_color, roughness=0.96)
    created = []
    def remember(label):
        obj = bpy.context.object
        obj.name = label
        created.append(obj)
        return obj

    # A dedicated ground plane replaces the dark studio floor during this shot.
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.075))
    ground = remember(environment_type.title() + " ground plane")
    ground.data.materials.append(ground_mat)

    for index, x in enumerate((-7.0, -4.5, 4.5, 7.0)):
        if environment_type == "forest":
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.22, depth=2.4, location=(x, 3.2, 1.1))
            remember("Forest tree trunk " + str(index)).data.materials.append(base)
            bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.15, radius2=0.12, depth=2.5, location=(x, 3.2, 2.8))
            remember("Forest canopy " + str(index)).data.materials.append(accent)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.62, location=(x + 0.8, 2.4, 0.45))
            bush = remember("Forest undergrowth " + str(index))
            bush.scale = (1.25, 0.8, 0.7)
            bush.data.materials.append(accent)
        elif environment_type == "city":
            height = 2.8 + (index % 2) * 1.8
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 3.8, height / 2))
            building = remember("City silhouette " + str(index))
            building.dimensions = (1.7, 1.2, height)
            building.data.materials.append(base if index % 2 else accent)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            # Simple window bands make the distant skyline read as a city.
            for level in range(1, 3):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 3.17, level * 0.72))
                window = remember("City window band " + str(index) + "_" + str(level))
                window.dimensions = (1.25, 0.035, 0.10)
                window.data.materials.append(accent)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        elif environment_type == "desert":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(x, 4.0, 0.45))
            dune = remember("Desert dune form " + str(index))
            dune.scale = (2.5, 1.1, 0.65)
            dune.data.materials.append(base if index % 2 else accent)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.32, location=(x - 0.7, 1.8, 0.18))
            rock = remember("Desert rock " + str(index))
            rock.scale = (1.4, 0.8, 0.55)
            rock.data.materials.append(base)
        elif environment_type == "fantasy":
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.65, radius2=0.0, depth=2.8, location=(x, 3.3, 1.3), rotation=(0, math.radians(12), math.radians(index * 17)))
            crystal = remember("Fantasy crystal " + str(index))
            crystal.data.materials.append(accent if index % 2 else base)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.48, location=(x + 0.55, 3.0, 2.1))
            orb = remember("Fantasy floating orb " + str(index))
            orb.data.materials.append(accent)

    if environment_type == "city":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 5.0, -0.045))
        road = remember("City road")
        road.dimensions = (3.2, 200, 0.035)
        road.data.materials.append(base)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        for index in range(8):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -12 + index * 4, -0.022))
            marking = remember("City road marking " + str(index))
            marking.dimensions = (0.10, 1.5, 0.012)
            marking.data.materials.append(accent)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return created

def add_environment_light(environment_type):
    """Add a soft, color-tinted fill light for the active story environment."""
    colors = {
        "forest": (0.42, 0.82, 0.48),
        "city": (0.34, 0.52, 1.0),
        "desert": (1.0, 0.62, 0.30),
        "fantasy": (0.62, 0.38, 1.0),
    }
    bpy.ops.object.light_add(type="AREA", location=(0, 2.5, 5.5))
    light = bpy.context.object
    light.name = environment_type.title() + " atmosphere light"
    light.data.energy = 520
    light.data.color = colors[environment_type]
    light.data.shape = "DISK"
    light.data.size = 7
    aim_camera(light, (0, 0, 1.0))
    return light

def key_studio_floor_visibility(floor, shots):
    """Hide the studio floor for outdoor/fantasy scenes so their ground planes show."""
    floor.hide_render = True
    floor.keyframe_insert(data_path="hide_render", frame=0)
    for shot in shots:
        floor.hide_render = shot.get("environment_type", "studio") != "studio"
        floor.keyframe_insert(data_path="hide_render", frame=int(shot["start_frame"]))

def key_environment_visibility(environment_objects, shots):
    """Show each environment only during shots assigned to that environment."""
    for environment, objects in environment_objects.items():
        for obj in objects:
            obj.hide_render = True
            obj.keyframe_insert(data_path="hide_render", frame=0)
            for shot in shots:
                if shot.get("environment_type", "studio") != environment:
                    continue
                start = int(shot["start_frame"])
                end = int(shot["end_frame"])
                obj.hide_render = False
                obj.keyframe_insert(data_path="hide_render", frame=start)
                obj.hide_render = True
                obj.keyframe_insert(data_path="hide_render", frame=end + 1)

def main():
    manifest_path, output_path = arguments()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shots = manifest.get("shots", [])
    if not shots:
        raise SystemExit("Manifest contains no shots.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    fps = int(manifest.get("fps", 24))
    resolution = manifest.get("resolution", {})
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.resolution_x = int(resolution.get("width", 1920))
    scene.render.resolution_y = int(resolution.get("height", 1080))
    scene.render.resolution_percentage = max(10, min(100, int(os.getenv('ANIME_AI_RENDER_SCALE', '100'))))
    scene.frame_start = 0
    scene.frame_end = int(manifest.get("total_frames", shots[-1]["end_frame"] + 1)) - 1
    # Blender 5 removed FFMPEG from ImageFormatSettings.file_format.
    # Render PNG frames and assemble the MP4 with FFmpeg for compatibility.
    frame_dir = output_path.parent / (output_path.stem + "_frames")
    frame_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(frame_dir / "frame_")
    scene.render.film_transparent = False

    if scene.world is None:
        scene.world = bpy.data.worlds.new("Anime AI cinematic world")
    scene.world.color = (0.035, 0.045, 0.08)
    scene.world.use_nodes = True
    world_background = scene.world.node_tree.nodes.get("Background")
    if world_background:
        world_background.inputs["Color"].default_value = (0.055, 0.075, 0.13, 1)
        world_background.inputs["Strength"].default_value = 0.28

    floor_mat = material("Midnight stage", (0.035, 0.055, 0.09), roughness=0.82)
    platform_mat = material("Raised stage platform", (0.055, 0.085, 0.15), metallic=0.22, roughness=0.48)
    backdrop_mat = material("Deep blue studio backdrop", (0.012, 0.022, 0.055), roughness=0.9)
    ring_mat = material("Cyan stage accent", (0.02, 0.48, 0.78), metallic=0.35, roughness=0.3)
    ring_shader = ring_mat.node_tree.nodes.get("Principled BSDF")
    if ring_shader and "Emission Color" in ring_shader.inputs:
        ring_shader.inputs["Emission Color"].default_value = (0.01, 0.22, 0.65, 1)
        ring_shader.inputs["Emission Strength"].default_value = 1.8

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = "Cinematic studio floor"
    floor.data.materials.append(floor_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=3.6, depth=0.18, location=(0, 0, -0.12))
    platform = bpy.context.object
    platform.name = "Raised circular stage"
    platform.data.materials.append(platform_mat)
    platform_bevel = platform.modifiers.new("Soft platform rim", "BEVEL")
    platform_bevel.width = 0.08
    platform_bevel.segments = 3
    platform.modifiers.new("Platform weighted normals", "WEIGHTED_NORMAL")

    bpy.ops.mesh.primitive_torus_add(major_radius=3.38, minor_radius=0.025, major_segments=96, minor_segments=8, location=(0, 0, -0.015))
    accent_ring = bpy.context.object
    accent_ring.name = "Luminous stage perimeter"
    accent_ring.data.materials.append(ring_mat)

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 8, 50), rotation=(math.radians(90), 0, 0))
    backdrop = bpy.context.object
    backdrop.name = "Infinite studio backdrop"
    backdrop.data.materials.append(backdrop_mat)

    environment_objects = {
        environment: add_environment_set(environment)
        for environment in ("forest", "city", "desert", "fantasy")
    }
    for environment in environment_objects:
        environment_objects[environment].append(add_environment_light(environment))
    key_environment_visibility(environment_objects, shots)
    key_studio_floor_visibility(floor, shots)

    body_mats = [
        material("Character blue", (0.12, 0.38, 0.82), metallic=0.12),
        material("Character amber", (0.92, 0.42, 0.12), metallic=0.08),
        material("Character teal", (0.08, 0.62, 0.52), metallic=0.08),
    ]
    accent = material("Warm face proxy", (0.88, 0.67, 0.48))

    characters = manifest.get("characters", [])
    proxies = []
    imported_characters = []
    for index, character in enumerate(characters[:8]):
        x = (index - (min(len(characters), 8) - 1) / 2) * 1.5
        name = character.get("name", f"Character {index + 1}")
        imported = import_character_model(name, character["model_asset"], x) if character.get("model_asset") else None
        if imported:
            imported_characters.append(imported)
        else:
            proxies.append(add_character(name, x, body_mats[index % len(body_mats)], accent))

    bpy.ops.object.camera_add(location=(0, -9, 4.2))
    camera = bpy.context.object
    camera.data.lens = 42
    scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(0, -4, 8))
    key = bpy.context.object
    key.data.energy = 1800
    key.data.shape = "DISK"
    key.data.size = 7
    aim_camera(key, (0, 0, 1))

    bpy.ops.object.light_add(type="AREA", location=(4, 3, 5))
    rim = bpy.context.object
    rim.data.energy = 1100
    rim.data.color = (0.32, 0.52, 1.0)
    rim.data.size = 5
    aim_camera(rim, (0, 0, 1))

    bpy.ops.object.light_add(type="AREA", location=(-4, -1.5, 3.5))
    fill = bpy.context.object
    fill.name = "Soft warm fill"
    fill.data.energy = 650
    fill.data.color = (1.0, 0.72, 0.48)
    fill.data.size = 5
    aim_camera(fill, (0, 0, 1.2))

    for shot_index, shot in enumerate(shots):
        start = int(shot["start_frame"])
        end = int(shot["end_frame"])
        midpoint = (start + end) // 2
        preset = shot.get("camera_preset", "medium_tracking")
        focus_x = 0.0
        if preset == "close_up_push_in" and characters:
            focus_x = -0.75 if len(characters) > 1 else 0.0
        animate_camera_shot(camera, preset, start, end, focus_x)

        motion_action = shot.get("animation_action", "idle")
        for imported_index, (root, armatures, has_imported_animation) in enumerate(imported_characters):
            animate_imported_character(
                root, armatures, start, midpoint, end,
                shot_index + imported_index,
                (imported_index - (len(imported_characters) - 1) / 2) * 1.5,
                motion_action,
                preserve_imported_animation=has_imported_animation,
            )

        for char_index, (body, head, limbs) in enumerate(proxies):
            base_x = (char_index - (len(proxies) - 1) / 2) * 1.5
            body.location.x = base_x
            body.location.z = 1.32
            body.rotation_euler = (0, 0, 0)
            body.keyframe_insert(data_path="location", frame=start)
            body.keyframe_insert(data_path="rotation_euler", frame=start)
            if motion_action == "jump":
                body.location.z = 1.82
            elif motion_action in {"walk", "run"}:
                body.location.x = base_x + (0.18 if motion_action == "walk" else 0.32)
                body.rotation_euler.x = math.radians(-5 if motion_action == "walk" else -8)
            elif motion_action == "evade":
                body.location.x = base_x + (0.34 if (shot_index + char_index) % 2 == 0 else -0.34)
                body.rotation_euler.x = math.radians(-9)
            elif motion_action in {"gesture", "celebrate"}:
                body.rotation_euler.x = math.radians(-4)
            elif motion_action == "guard":
                body.rotation_euler.x = math.radians(8)
            else:
                body.location.z = 1.38
            body.rotation_euler.z = math.radians(10 if (shot_index + char_index) % 2 else -10)
            body.keyframe_insert(data_path="location", frame=midpoint)
            body.keyframe_insert(data_path="rotation_euler", frame=midpoint)
            body.location.x = base_x
            body.location.z = 1.32
            body.rotation_euler = (0, 0, 0)
            body.keyframe_insert(data_path="location", frame=end)
            body.keyframe_insert(data_path="rotation_euler", frame=end)

            head.location.x = base_x
            head.location.z = 2.12
            head.rotation_euler = (0, 0, 0)
            head.keyframe_insert(data_path="location", frame=start)
            head.keyframe_insert(data_path="rotation_euler", frame=start)
            if motion_action == "jump":
                head.location.z = 2.62
                head.rotation_euler.x = math.radians(-8)
            elif motion_action == "look":
                head.rotation_euler.z = math.radians(14)
                head.rotation_euler.x = math.radians(-3)
            elif motion_action == "gesture":
                head.rotation_euler.x = math.radians(-5)
            elif motion_action == "celebrate":
                head.rotation_euler.x = math.radians(-10)
            elif motion_action == "guard":
                head.rotation_euler.x = math.radians(7)
            elif motion_action == "evade":
                head.rotation_euler.z = math.radians(-12 if (shot_index + char_index) % 2 == 0 else 12)
                head.rotation_euler.x = math.radians(6)
            head.keyframe_insert(data_path="location", frame=midpoint)
            head.keyframe_insert(data_path="rotation_euler", frame=midpoint)
            head.location.z = 2.12
            head.rotation_euler = (0, 0, 0)
            head.keyframe_insert(data_path="location", frame=end)
            head.keyframe_insert(data_path="rotation_euler", frame=end)

            for part_index, part in enumerate(limbs):
                part.keyframe_insert(data_path="location", frame=start)
                part.rotation_euler.y = 0
                part.keyframe_insert(data_path="rotation_euler", frame=start)
                if "arm" in part.name:
                    if motion_action == "gesture":
                        swing = math.radians(30)
                    elif motion_action == "celebrate":
                        swing = math.radians(42)
                    elif motion_action == "guard":
                        swing = math.radians(48)
                    elif motion_action in {"walk", "run"}:
                        swing = math.radians(18 if motion_action == "walk" else 28)
                    else:
                        swing = math.radians(7)
                    part.rotation_euler.y = swing * (-1 if part_index % 2 else 1)
                    part.keyframe_insert(data_path="rotation_euler", frame=midpoint)
                    part.rotation_euler.y = 0
                    part.keyframe_insert(data_path="rotation_euler", frame=end)
                elif "leg" in part.name:
                    step = math.radians(18 if motion_action == "walk" else 30 if motion_action == "run" else 22 if motion_action == "evade" else 8)
                    part.rotation_euler.y = step * (-1 if part_index % 2 else 1)
                    part.keyframe_insert(data_path="rotation_euler", frame=midpoint)
                    part.rotation_euler.y = 0
                    part.keyframe_insert(data_path="rotation_euler", frame=end)

            animate_proxy_cycle(body, limbs, start, end, motion_action, char_index + shot_index)

    # Blender 5 uses layered Actions and no longer exposes Action.fcurves.
    # Keyframes use Blender's default Bezier interpolation, so no legacy
    # F-Curve traversal is needed here.

    scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path.with_suffix(".blend")))
    bpy.ops.render.render(animation=True)
    import subprocess
    frame_pattern = str(frame_dir / "frame_%04d.png")
    command = [
        "ffmpeg", "-y", "-framerate", str(fps), "-i", frame_pattern,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(output_path),
    ]
    subprocess.run(command, check=True)
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg did not produce a non-empty MP4: {output_path}")
    print(f"ANIME_AI_RENDER_OK:{output_path}")


if __name__ == "__main__":
    main()
