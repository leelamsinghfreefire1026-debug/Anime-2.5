from app.memory_store import get_project


def infer_animation_action(scene: dict) -> tuple[str, str]:
    """Choose a broad, safe animation cue from the scene description."""
    text = " ".join(str(scene.get(key, "")) for key in ("action", "visual_prompt")).lower()
    cues = (
        (("jump", "leap", "hop"), "jump", "energetic"),
        (("dodge", "sidestep", "evade", "duck away"), "evade", "energetic"),
        (("guard", "brace", "defensive stance", "shield"), "guard", "moderate"),
        (("run", "running", "sprint", "rush"), "run", "energetic"),
        (("walk", "walking", "stroll", "approach", "leave"), "walk", "moderate"),
        (("wave", "gesture", "point", "explain", "present"), "gesture", "moderate"),
        (("look", "gaze", "notice", "discover", "watch", "turn toward"), "look", "subtle"),
        (("celebrate", "cheer", "rejoice", "dance"), "celebrate", "energetic"),
    )
    for keywords, action, intensity in cues:
        if any(keyword in text for keyword in keywords):
            return action, intensity
    return "idle", "subtle"



def infer_environment(scene: dict) -> str:
    """Infer a broad environment from scene location and description."""
    text = " ".join(str(scene.get(key, "")) for key in ("location", "action", "visual_prompt")).lower()
    cues = (
        (("forest", "woods", "jungle", "grove", "tree"), "forest"),
        (("city", "street", "urban", "town", "building", "rooftop"), "city"),
        (("desert", "dune", "sand", "canyon", "oasis"), "desert"),
        (("fantasy", "magical", "crystal", "enchanted", "floating island", "wizard"), "fantasy"),
    )
    for keywords, environment in cues:
        if any(keyword in text for keyword in keywords):
            return environment
    return "studio"


def build_storyboard(project_id: str) -> dict | None:
    project = get_project(project_id)
    if project is None:
        return None

    shots = []
    shot_number = 1
    character_notes = "; ".join(
        f'{c["name"]}: {c["appearance"]}; clothing: {c["clothing"]}'
        for c in project["characters"]
    )
    shot_types = (
        ("establishing", "Wide establishing shot; slowly reveal the location."),
        ("medium", "Medium tracking shot; show the main scene action clearly."),
        ("close_up", "Close-up reaction shot; emphasize the character's emotion."),
    )
    for scene in project["scenes"]:
        scene_number = int(scene.get("number", 1))
        animation_action, motion_intensity = infer_animation_action(scene)
        for shot_type, camera in shot_types:
            visual = (
                f'{scene.get("visual_prompt", scene.get("action", ""))} '
                f'Location: {scene.get("location", "story location")}. '
                f'Character continuity: {character_notes or "Use the saved story designs."} '
                f'Animation style: {project["animation_style"]}. '
                "Keep designs, clothing, proportions and lighting continuity consistent."
            )
            shots.append({
                "shot_number": shot_number,
                "scene_number": scene_number,
                "shot_type": shot_type,
                "camera_direction": camera,
                "visual_prompt": visual,
                "animation_action": animation_action,
                "motion_intensity": motion_intensity,
                "environment_type": infer_environment(scene),
                "dialogue": scene.get("dialogue", "") if shot_type == "close_up" else "",
            })
            shot_number += 1
    return {"project_id": project_id, "shots": shots}
