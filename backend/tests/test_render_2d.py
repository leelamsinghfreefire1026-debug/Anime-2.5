from rendering.render_2d import expression_for, motion_offset, shot_palette


def test_2d_renderer_maps_scene_environments_to_distinct_palettes():
    assert shot_palette("forest") != shot_palette("city")
    assert shot_palette("desert") != shot_palette("fantasy")
    assert shot_palette("unknown") == shot_palette("studio")


def test_2d_renderer_produces_action_dependent_motion_offsets():
    assert motion_offset("idle", 0.25) != motion_offset("idle", 0.75)
    assert motion_offset("walk", 0.25, "energetic") != (0, 0)
    assert motion_offset("jump", 0.5, "energetic")[1] < 0



def test_2d_renderer_selects_action_appropriate_expressions():
    assert expression_for("celebrate") == "happy"
    assert expression_for("jump") == "surprised"
    assert expression_for("run") == "determined"
    assert expression_for("idle") == "neutral"
    assert expression_for("idle", "angry") == "angry"
    assert expression_for("idle", "unknown") == "neutral"



def test_character_manifest_colors_accept_hex_and_rgb_values():
    from rendering.render_2d import color_value

    assert color_value("#12aBef", (0, 0, 0)) == (18, 171, 239)
    assert color_value([12, 34, 56], (0, 0, 0)) == (12, 34, 56)
    assert color_value([256, 0, 0], (1, 2, 3)) == (1, 2, 3)
    assert color_value("invalid", (1, 2, 3)) == (1, 2, 3)



def test_walk_and_run_have_distinct_cycle_motion():
    from rendering.render_2d import motion_offset

    walk_start = motion_offset("walk", 0.25, "moderate")
    walk_end = motion_offset("walk", 0.75, "moderate")
    run_start = motion_offset("run", 0.25, "moderate")
    assert walk_start != walk_end
    assert run_start != walk_start
    assert run_start != walk_end



def test_fight_actions_have_distinct_screen_motion():
    from rendering.render_2d import motion_offset

    assert motion_offset("dash", 0.25, "energetic") != motion_offset("idle", 0.25, "energetic")
    assert motion_offset("evade", 0.25, "energetic") != motion_offset("dash", 0.25, "energetic")
    assert motion_offset("strike", 0.5, "energetic") != (0, 0)


def test_cinematic_effects_and_camera_motion_preserve_frame_size():
    from PIL import Image
    from rendering.render_2d import apply_camera_motion, draw_cinematic_effects

    frame = Image.new("RGB", (320, 180), (30, 40, 60))
    effected = draw_cinematic_effects(frame.copy(), {"cinematic_effect": "clash"}, 0.1)
    moved = apply_camera_motion(effected, {"camera_motion": "shake"}, 0.25)
    assert effected.size == (320, 180)
    assert moved.size == (320, 180)
    assert list(effected.getdata()) != list(frame.getdata())



def test_directional_fight_poses_point_toward_opponent():
    from rendering.render_2d import arm_pose, leg_pose

    right_facing_strike = arm_pose("strike", 1, 1, 0.5)
    left_facing_strike = arm_pose("strike", -1, -1, 0.5)
    assert right_facing_strike[2] > 0
    assert left_facing_strike[2] < 0
    assert arm_pose("evade", 1, 1, 0.5)[3] < 0
    assert leg_pose("strike", 1, 1, 0.5)[2] > 0
    assert leg_pose("strike", -1, -1, 0.5)[2] < 0

def test_fighters_can_have_independent_actions_and_positions():
    from rendering.render_2d import character_action, character_position_x

    shot_action = "clash"
    assert character_action({"animation_action": "evade"}, shot_action) == "evade"
    assert character_action({"shot_actions": {"2": "strike"}}, shot_action, 2) == "strike"
    assert character_action({"shot_actions": {"2": "invalid"}}, shot_action, 2) == shot_action
    assert character_action({"animation_action": "invalid"}, shot_action) == "clash"
    assert character_action({}, shot_action) == "clash"
    assert character_position_x({"position_x": 0.3}, 0, 2) == 0.3
    assert character_position_x({"position_x": 4}, 0, 2) == 0.92
    assert character_position_x({"position_x": "bad"}, 0, 2) == 1 / 3



def test_character_render_scale_improves_small_previews_and_respects_full_hd():
    from rendering.render_2d import character_render_scale

    assert character_render_scale(960, 540) == 0.72
    assert character_render_scale(1920, 1080) == 1.0
    assert character_render_scale(960, 540, {"render_scale": 1.2}) == 0.864
    assert character_render_scale(960, 540, {"render_scale": "bad"}) == 0.72


def test_ninja_headband_draws_configurable_plate_without_changing_canvas():
    from PIL import Image, ImageDraw
    from rendering.render_2d import draw_headband

    image = Image.new("RGB", (160, 120), (20, 20, 20))
    draw_headband(ImageDraw.Draw(image), 80, 75, 28, (55, 65, 85), "metal_plate")
    assert image.size == (160, 120)
    assert len(set(image.getdata())) > 1
    plain = Image.new("RGB", (160, 120), (20, 20, 20))
    draw_headband(ImageDraw.Draw(plain), 80, 75, 28, (55, 65, 85), "plain")
    assert len(set(plain.getdata())) > 1
    untouched = Image.new("RGB", (160, 120), (20, 20, 20))
    draw_headband(ImageDraw.Draw(untouched), 80, 75, 28, (55, 65, 85), "unknown")
    assert len(set(untouched.getdata())) == 1



def test_character_specific_face_markings_and_costume_details_render():
    from PIL import Image, ImageDraw
    from rendering.render_2d import draw_face_markings, draw_costume_details

    face = Image.new("RGB", (120, 100), (232, 185, 150))
    draw_face_markings(ImageDraw.Draw(face), 60, 65, 24, "whisker")
    assert len(set(face.getdata())) > 1

    cloak = Image.new("RGB", (120, 150), (65, 105, 175))
    draw_costume_details(ImageDraw.Draw(cloak), 60, 25, 1.0, "akatsuki")
    assert len(set(cloak.getdata())) > 1

    untouched = Image.new("RGB", (120, 150), (65, 105, 175))
    draw_costume_details(ImageDraw.Draw(untouched), 60, 25, 1.0, "standard")
    assert len(set(untouched.getdata())) == 1



def test_anime_face_uses_configurable_eye_color_and_highlights():
    from PIL import Image, ImageDraw
    from rendering.render_2d import draw_face

    image = Image.new("RGB", (120, 100), (232, 185, 150))
    draw_face(ImageDraw.Draw(image), 60, 65, 24, "determined", (180, 35, 55))
    assert len(set(image.getdata())) > 5


def test_ninja_outfit_adds_costume_seams_and_hardware():
    from PIL import Image, ImageDraw
    from rendering.render_2d import draw_ninja_outfit

    image = Image.new("RGB", (140, 220), (235, 120, 30))
    draw_ninja_outfit(ImageDraw.Draw(image), 70, 10, 1.0)
    assert len(set(image.getdata())) > 3



def test_character_render_scale_allows_larger_cinematic_framing():
    from rendering.render_2d import character_render_scale

    scale = character_render_scale(960, 540, {"render_scale": 1.5})
    assert scale > character_render_scale(960, 540, {"render_scale": 1.0})
    assert scale <= 1.6


def test_sprite_sheet_draws_selected_transparent_frame(tmp_path):
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    sheet = Image.new("RGBA", (20, 10), (0, 0, 0, 0))
    for x in range(10):
        for y in range(10):
            sheet.putpixel((x, y), (255, 0, 0, 255))
            sheet.putpixel((x + 10, y), (0, 0, 255, 255))
    sheet_path = tmp_path / "fighter.png"
    sheet.save(sheet_path)
    frame = Image.new("RGB", (100, 100), (10, 10, 10))
    character = {
        "sprite_sheet": {"path": "fighter.png", "frame_width": 10,
                         "frame_height": 10, "frame_count": 2},
        "sprite_height_ratio": 0.5,
    }
    assert draw_sprite_sheet(frame, tmp_path, character, 50, 80, 0.75)
    assert frame.getpixel((50, 75)) == (0, 0, 255)
    assert frame.getpixel((50, 29)) == (10, 10, 10)


def test_sprite_sheet_missing_asset_fails_clearly(tmp_path):
    import pytest
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    with pytest.raises(FileNotFoundError, match="Sprite sheet not found"):
        draw_sprite_sheet(Image.new("RGB", (100, 100)), tmp_path,
                          {"sprite_sheet": {"path": "missing.png"}}, 50, 80, 0.5)


def test_sprite_sheet_prefers_action_specific_sheet_and_falls_back(tmp_path):
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    Image.new("RGBA", (10, 10), (255, 0, 0, 255)).save(tmp_path / "default.png")
    Image.new("RGBA", (10, 10), (0, 0, 255, 255)).save(tmp_path / "strike.png")
    character = {
        "sprite_sheet": {"path": "default.png"},
        "sprite_sheets": {"strike": {"path": "strike.png"}},
        "sprite_height_ratio": 0.5,
    }
    frame = Image.new("RGB", (100, 100), (0, 0, 0))
    assert draw_sprite_sheet(frame, tmp_path, character, 50, 80, 0.5, "strike")
    assert frame.getpixel((50, 60)) == (0, 0, 255)

    frame = Image.new("RGB", (100, 100), (0, 0, 0))
    assert draw_sprite_sheet(frame, tmp_path, character, 50, 80, 0.5, "evade")
    assert frame.getpixel((50, 60)) == (255, 0, 0)


def test_sprite_sheet_rejects_paths_outside_manifest_directory(tmp_path):
    import pytest
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    outside = tmp_path.parent / "outside.png"
    Image.new("RGBA", (10, 10), (255, 0, 0, 255)).save(outside)
    with pytest.raises(ValueError, match="inside the manifest directory"):
        draw_sprite_sheet(
            Image.new("RGB", (100, 100)),
            tmp_path,
            {"sprite_sheet": {"path": "../outside.png"}},
            50, 80, 0.5,
        )


def test_sprite_sheet_rejects_invalid_frame_count(tmp_path):
    import pytest
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    Image.new("RGBA", (20, 10), (255, 0, 0, 255)).save(tmp_path / "sheet.png")
    character = {"sprite_sheet": {"path": "sheet.png", "frame_width": 10,
                                  "frame_height": 10, "frame_count": 3}}
    with pytest.raises(ValueError, match="frame_count"):
        draw_sprite_sheet(Image.new("RGB", (100, 100)), tmp_path,
                          character, 50, 80, 0.5)


def test_sprite_sheet_requires_transparent_artwork(tmp_path):
    import pytest
    from PIL import Image
    from rendering.render_2d import draw_sprite_sheet

    Image.new("RGB", (10, 10), (255, 0, 0)).save(tmp_path / "opaque.png")
    with pytest.raises(ValueError, match="transparency"):
        draw_sprite_sheet(Image.new("RGB", (100, 100)), tmp_path,
                          {"sprite_sheet": {"path": "opaque.png"}}, 50, 80, 0.5)
