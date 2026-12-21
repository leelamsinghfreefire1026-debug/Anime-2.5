import ast
from pathlib import Path


def test_blender_renderer_script_parses_and_contains_humanoid_proxy():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    ast.parse(source)
    assert "def add_character(" in source
    assert "_proxy_arm_" in source
    assert "_proxy_leg_" in source
    assert 'shot.get("animation_action", "idle")' in source
    assert 'motion_action == "jump"' in source
    assert 'motion_action == "gesture"' in source
    assert 'bpy.ops.render.render(animation=True)' in source


def test_imported_character_animation_preserves_stage_position():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "phase, base_x, action=\"idle\"" in source
    assert "root.location.x = base_x" in source
    assert "base_x + (0.16 if action == \"walk\" else 0.28)" in source


def test_proxy_limbs_use_shoulder_and_hip_pivots():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "def make_pivot(label, location):" in source
    assert 'make_pivot(f"arm_{side}"' in source
    assert 'make_pivot(f"leg_{side}"' in source
    assert "parent_keep_transform(arm, arm_pivot)" in source
    assert "parent_keep_transform(leg, leg_pivot)" in source


def test_renderer_contains_evade_and_guard_motion_cues():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert 'action == "evade"' in source
    assert 'action == "guard"' in source
    assert 'motion_action == "evade"' in source
    assert 'motion_action == "guard"' in source
    assert 'body.rotation_euler.x = math.radians(8)' in source
    assert 'head.rotation_euler.x = math.radians(-10)' in source
    assert 'head.rotation_euler = (0, 0, 0)' in source


def test_proxy_walk_and_run_use_repeating_cycle_keyframes():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "def animate_proxy_cycle(" in source
    assert 'action not in {"walk", "run"}' in source
    assert "period = 24 if action == \"walk\" else 12" in source
    assert "math.sin(angle)" in source
    assert "range(start, end + 1, 2)" in source
    assert 'body.rotation_euler.x = math.radians(2.5 if action == "walk" else 4.0)' in source
    assert 'body.keyframe_insert(data_path="rotation_euler", frame=frame)' in source
    assert "animate_proxy_cycle(body, limbs, start, end, motion_action" in source


def test_imported_animation_is_preserved_instead_of_overwritten():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "has_imported_animation = any(" in source
    assert "preserve_imported_animation=False" in source
    assert "if preserve_imported_animation:" in source
    assert "avoid overwriting animation embedded in an imported rig" in source



def test_imported_actions_are_repeated_with_nla_strips():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "def loop_imported_actions(" in source
    assert "animation_data.nla_tracks.new()" in source
    assert "strip.repeat = max(1.0," in source
    assert "animation_data.action = None" in source
    assert "loop_imported_actions(imported, bpy.context.scene.frame_start, bpy.context.scene.frame_end)" in source



def test_cinematic_camera_presets_have_eased_move_keyframes():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "def animate_camera_shot(" in source
    assert 'preset == "wide_dolly_in"' in source
    assert 'preset == "close_up_push_in"' in source
    assert 'preset == "orbit"' in source
    assert 'camera.data.keyframe_insert(data_path="lens", frame=start)' in source
    assert 'camera.data.keyframe_insert(data_path="lens", frame=end)' in source
    assert "animate_camera_shot(camera, preset, start, end, focus_x)" in source


def test_saved_scene_verifier_checks_camera_and_bonedry_animation():
    script = Path(__file__).resolve().parents[1] / "rendering" / "verify_animatic_scene.py"
    source = script.read_text(encoding="utf-8")
    ast.parse(source)
    assert "scene.camera" in source
    assert "camera.animation_data" in source
    assert "obj.type == \"ARMATURE\"" in source
    assert "animation_data.nla_tracks" in source
    assert "ANIME_AI_SCENE_INTEGRATION_OK" in source
    assert "story-driven environment objects" in source
    assert "animated_environment_objects" in source


def test_renderer_builds_cinematic_stage_and_three_point_lighting():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert "Raised circular stage" in source
    assert "Luminous stage perimeter" in source
    assert "Infinite studio backdrop" in source
    assert "Soft warm fill" in source
    assert 'world_background.inputs["Strength"].default_value = 0.28' in source



def test_renderer_builds_story_driven_environment_sets():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    ast.parse(source)
    assert "def add_environment_set(environment_type):" in source
    assert 'for environment in ("forest", "city", "desert", "fantasy")' in source
    assert "def key_environment_visibility(environment_objects, shots):" in source
    assert 'shot.get("environment_type", "studio")' in source
    assert "Forest canopy" in source
    assert "City silhouette" in source
    assert "Desert dune form" in source
    assert "Fantasy crystal" in source
    assert "ground plane" in source
    assert "Forest undergrowth" in source
    assert "City road marking" in source
    assert "Desert rock" in source
    assert "Fantasy floating orb" in source
    assert "def key_studio_floor_visibility(" in source
    assert "key_studio_floor_visibility(floor, shots)" in source
    assert "def add_environment_light(environment_type):" in source
    assert "atmosphere light" in source
    assert "environment_objects[environment].append(add_environment_light(environment))" in source



def test_proxy_character_has_parented_anime_face_hair_and_costume_details():
    script = Path(__file__).resolve().parents[1] / "rendering" / "blender_animatic.py"
    source = script.read_text(encoding="utf-8")
    assert 'head_detail(f"eye_white_{side}"' in source
    assert 'head_detail(f"iris_{side}"' in source
    assert 'head_detail(f"pupil_{side}"' in source
    assert 'head_detail("hair_cap"' in source
    assert 'head_detail("hair_fringe"' in source
    assert "parent_keep_transform(detail, head)" in source
    assert "costume_belt" in source
    assert "costume_shoe_" in source



def test_face_visibility_audit_script_parses_and_checks_camera_occlusion():
    script = Path(__file__).resolve().parents[1] / "rendering" / "verify_face_visibility.py"
    source = script.read_text(encoding="utf-8")
    ast.parse(source)
    assert "world_to_camera_view" in source
    assert "scene.ray_cast(" in source
    assert "_face_eye_white_" in source
    assert "_face_mouth" in source
    assert "FACE_AUDIT_FAIL" in source
    assert "FACE_AUDIT_OK" in source
