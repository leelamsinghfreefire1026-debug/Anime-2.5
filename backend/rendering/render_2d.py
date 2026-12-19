"""Render a storyboard manifest as a lightweight 2D cutout animation.

Usage:
  python backend/rendering/render_2d.py manifest.json output.mp4

The renderer uses layered Pillow drawings and FFmpeg. It creates silent MP4 only.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


PALETTES = {
    "studio": ((35, 42, 65), (90, 110, 145), (80, 100, 125)),
    "forest": ((35, 75, 65), (110, 155, 105), (45, 95, 65)),
    "city": ((35, 45, 75), (100, 120, 165), (65, 75, 105)),
    "desert": ((170, 115, 65), (240, 195, 125), (205, 150, 85)),
    "fantasy": ((55, 40, 95), (145, 105, 190), (95, 75, 145)),
}


def shot_palette(environment):
    """Return stable sky, horizon and ground colors for a scene."""
    return PALETTES.get(environment, PALETTES["studio"])


def motion_offset(action, progress, intensity="subtle"):
    """Return a small deterministic 2D pose offset for a shot."""
    amplitude = {"subtle": 5, "moderate": 13, "energetic": 22}.get(intensity, 5)
    wave = math.sin(progress * math.tau)
    if action == "jump":
        return 0, -abs(wave) * amplitude * 2
    if action in {"walk", "run"}:
        return wave * amplitude, 0
    if action in {"gesture", "celebrate"}:
        return 0, wave * amplitude
    if action == "look":
        return wave * amplitude * 0.25, 0
    return 0, wave * amplitude * 0.15


def draw_background(draw, width, height, environment, frame_progress):
    sky, horizon, ground = shot_palette(environment)
    draw.rectangle((0, 0, width, height), fill=sky)
    draw.rectangle((0, int(height * 0.66), width, height), fill=ground)
    draw.ellipse((int(width * .72), int(height * .10), int(width * .84), int(height * .28)),
                 fill=(255, 224, 150))
    draw.rectangle((0, int(height * .60), width, int(height * .68)), fill=horizon)
    if environment == "forest":
        for i in range(9):
            x = int(width * (i + .5) / 9)
            draw.rectangle((x - 8, int(height*.38), x + 8, int(height*.68)), fill=(65, 55, 45))
            draw.ellipse((x - 48, int(height*.25), x + 48, int(height*.55)), fill=(35, 105, 70))
    elif environment == "city":
        for i in range(8):
            x = int(width * i / 8)
            top = int(height * (.30 + (i % 3) * .07))
            draw.rectangle((x, top, x + width//10, int(height*.67)), fill=(45, 55, 85))
            for wy in range(top + 18, int(height*.62), 28):
                draw.rectangle((x + 10, wy, x + 19, wy + 12), fill=(235, 205, 130))
    elif environment == "desert":
        for i in range(4):
            y = int(height * (.58 + i*.045))
            draw.arc((-width*.2 + i*70, y-100, width*.8+i*90, y+130), 190, 350,
                     fill=(230, 180, 105), width=8)
    elif environment == "fantasy":
        for i in range(5):
            x = int(width * (i + 1) / 6)
            draw.polygon([(x, int(height*.42)), (x-35, int(height*.67)),
                          (x+35, int(height*.67))], fill=(155, 125, 225))


def expression_for(action, requested=None):
    """Choose a readable, deterministic face expression for each action."""
    allowed = {"neutral", "happy", "surprised", "determined", "confident", "angry"}
    if requested in allowed:
        return requested
    return {
        "celebrate": "happy",
        "jump": "surprised",
        "run": "determined",
        "walk": "confident",
        "gesture": "confident",
    }.get(action, "neutral")


def draw_face(draw, x, y, head, expression):
    """Draw simple anime-inspired eyes, brows and a readable mouth."""
    eye_y = y - head * 1.02
    eye_gap = head * 0.34
    eye_w = max(2, int(head * 0.13))
    eye_h = max(3, int(head * (0.19 if expression == "surprised" else 0.13)))
    brow_y = eye_y - head * 0.20
    for side in (-1, 1):
        ex = x + side * eye_gap
        draw.ellipse((ex-eye_w, eye_y-eye_h, ex+eye_w, eye_y+eye_h), fill=(35, 30, 35))
        brow_drop = head * (0.04 if expression == "angry" else 0)
        draw.line((ex-eye_w*1.5, brow_y+brow_drop, ex+eye_w*1.5, brow_y-brow_drop),
                  fill=(55, 35, 35), width=max(1, int(head*0.07)))
    mouth_y = y - head * 0.48
    mouth_w = max(3, int(head * 0.24))
    if expression == "surprised":
        draw.ellipse((x-mouth_w*.45, mouth_y-head*.10, x+mouth_w*.45, mouth_y+head*.13),
                     outline=(115, 45, 50), width=max(1, int(head*.07)))
    elif expression == "happy":
        draw.arc((x-mouth_w, mouth_y-head*.12, x+mouth_w, mouth_y+head*.20),
                 10, 170, fill=(115, 45, 50), width=max(1, int(head*.08)))
    elif expression in {"angry", "determined"}:
        draw.line((x-mouth_w, mouth_y+head*.03, x+mouth_w, mouth_y-head*.01),
                  fill=(115, 45, 50), width=max(1, int(head*.07)))
    else:
        draw.line((x-mouth_w*.65, mouth_y, x+mouth_w*.65, mouth_y),
                  fill=(115, 45, 50), width=max(1, int(head*.06)))


def draw_character(draw, x, y, scale, color, accent, action, progress, intensity, expression):
    ox, oy = motion_offset(action, progress, intensity)
    x += int(ox * scale)
    y += int(oy * scale)
    head = int(34 * scale)
    body = int(105 * scale)
    # Hair, face, jacket and trousers are separate cutout layers.
    draw.ellipse((x-head, y-head*2, x+head, y), fill=(45, 35, 40))
    draw.ellipse((x-head*.82, y-head*1.85, x+head*.82, y-head*.12), fill=(232, 185, 150))
    draw_face(draw, x, y, head, expression)
    draw.rounded_rectangle((x-42*scale, y+8*scale, x+42*scale, y+body),
                           radius=int(15*scale), fill=color)
    draw.rectangle((x-31*scale, y+body, x+31*scale, y+body+95*scale), fill=(45, 55, 85))
    swing = math.sin(progress * math.tau) * (18 if action in {"walk", "run"} else 5)
    arm_raise = action in {"gesture", "celebrate"}
    for side in (-1, 1):
        shoulder_x = x + side*35*scale
        shoulder_y = y + 25*scale
        hand_y = y + (5 if arm_raise and side == 1 else 95)*scale
        hand_x = shoulder_x + side*(45 + swing)*scale
        if arm_raise and side == 1:
            hand_y = y - 65*scale
        draw.line((shoulder_x, shoulder_y, hand_x, hand_y), fill=accent, width=max(5, int(17*scale)))
        draw.ellipse((hand_x-9*scale, hand_y-9*scale, hand_x+9*scale, hand_y+9*scale), fill=(232,185,150))
    leg_swing = swing if action in {"walk", "run"} else 0
    for side in (-1, 1):
        hip_x = x + side*18*scale
        hip_y = y + (body+92)*scale
        foot_x = hip_x + side*leg_swing*scale
        foot_y = hip_y + 85*scale
        draw.line((hip_x, hip_y, foot_x, foot_y), fill=(45,55,85), width=max(6, int(22*scale)))
        draw.line((foot_x, foot_y, foot_x+side*24*scale, foot_y), fill=(30,30,40), width=max(5, int(18*scale)))


def render(manifest_path, output_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    fps = int(manifest.get("fps", 24))
    resolution = manifest.get("resolution", {})
    width = int(resolution.get("width", 1920))
    height = int(resolution.get("height", 1080))
    scale = float(os.getenv("ANIME_AI_2D_RENDER_SCALE", "1"))
    width, height = max(320, int(width*scale)), max(180, int(height*scale))
    shots = manifest.get("shots", [])
    if not shots:
        raise ValueError("Manifest must contain at least one shot")
    characters = manifest.get("characters", []) or [{"name": "Hero"}]
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to export the silent MP4")
    with tempfile.TemporaryDirectory(prefix="anime25-2d-") as temp:
        frame_index = 0
        for shot in shots:
            count = max(1, int(shot.get("duration_frames", 1)))
            action = shot.get("animation_action", "idle")
            intensity = shot.get("motion_intensity", "subtle")
            environment = shot.get("environment_type", "studio")
            for local_frame in range(count):
                progress = local_frame / max(1, count - 1)
                frame = Image.new("RGB", (width, height))
                draw = ImageDraw.Draw(frame)
                draw_background(draw, width, height, environment, progress)
                count_chars = min(len(characters), 4)
                spacing = width / (count_chars + 1)
                for index, character in enumerate(characters[:4]):
                    cx = int(spacing * (index + 1))
                    cy = int(height * .38)
                    color = (65 + (index*31)%100, 105 + (index*23)%100, 175)
                    accent = (225, 190, 145)
                    draw_character(draw, cx, cy, min(width/1920, height/1080),
                                   color, accent, action, progress, intensity,
                                   expression_for(action, character.get("expression", shot.get("expression"))))
                    name = str(character.get("name", f"Character {index+1}"))
                    draw.text((cx-70, int(height*.82)), name[:24], fill=(255,255,255))
                frame.save(Path(temp) / f"frame-{frame_index:06d}.png")
                frame_index += 1
        command = [ffmpeg, "-y", "-framerate", str(fps), "-i",
                   str(Path(temp) / "frame-%06d.png"), "-c:v", "libx264",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path)]
        subprocess.run(command, check=True, capture_output=True, text=True)
    return {"output": str(output_path), "frames": frame_index, "fps": fps,
            "width": width, "height": height, "audio": False}


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) != 2:
        raise SystemExit("Usage: render_2d.py <manifest.json> <output.mp4>")
    print(json.dumps(render(args[0], args[1])))
