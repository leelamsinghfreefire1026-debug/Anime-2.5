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
