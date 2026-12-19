from app.storyboard_service import infer_animation_action, infer_environment


def test_scene_motion_classifier_maps_common_story_actions():
    assert infer_animation_action({"action": "Mira runs across the bridge."}) == ("run", "energetic")
    assert infer_animation_action({"action": "Mira waves to her friends."}) == ("gesture", "moderate")
    assert infer_animation_action({"action": "Mira notices a glowing doorway."}) == ("look", "subtle")
    assert infer_animation_action({"action": "The group celebrates their success."}) == ("celebrate", "energetic")


def test_scene_motion_classifier_defaults_to_safe_idle_motion():
    assert infer_animation_action({"action": "A quiet view of the mountain."}) == ("idle", "subtle")


def test_scene_motion_classifier_maps_non_graphic_fantasy_fight_cues():
    assert infer_animation_action({"action": "The hero dodges aside from a magical energy effect."}) == ("evade", "energetic")
    assert infer_animation_action({"action": "The hero raises a defensive guard."}) == ("guard", "moderate")



def test_scene_environment_classifier_maps_common_locations():
    assert infer_environment({"location": "Ancient forest clearing"}) == "forest"
    assert infer_environment({"location": "Neon city rooftop"}) == "city"
    assert infer_environment({"visual_prompt": "Golden dunes under the sun"}) == "desert"
    assert infer_environment({"action": "A magical crystal portal appears"}) == "fantasy"
    assert infer_environment({"location": "Quiet indoor room"}) == "studio"
