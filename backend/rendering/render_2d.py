"""Render a storyboard manifest as a lightweight 2D cutout animation.

Usage:
  python backend/rendering/render_2d.py manifest.json output.mp4

The renderer uses layered Pillow drawings, optional transparent sprite sheets, and FFmpeg. It creates silent MP4 only.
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
    """Return deterministic screen-space movement for acting and fight shots."""
    amplitude = {"subtle": 5, "moderate": 13, "energetic": 22}.get(intensity, 5)
    wave = math.sin(progress * math.tau)
    if action == "jump":
        return 0, -abs(wave) * amplitude * 2
    if action in {"walk", "run"}:
        stride = 1.45 if action == "run" else 1.0
        return math.sin(progress * math.tau * stride) * amplitude, 0
    if action == "dash":
        return (progress * 2 - 1) * amplitude * 2.8, -abs(wave) * amplitude * 0.35
    if action == "evade":
        return wave * amplitude * 2.2, -abs(wave) * amplitude * 0.8
    if action in {"strike", "clash"}:
        burst = math.sin(progress * math.pi)
        return (1 if action == "strike" else 0) * burst * amplitude * 1.5, -burst * amplitude * 0.25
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


def draw_face(draw, x, y, head, expression, eye_color=(65, 105, 165)):
    """Draw simple anime-inspired eyes, brows and a readable mouth."""
    eye_y = y - head * 1.02
    eye_gap = head * 0.34
    eye_w = max(2, int(head * 0.13))
    eye_h = max(3, int(head * (0.19 if expression == "surprised" else 0.13)))
    brow_y = eye_y - head * 0.20
    for side in (-1, 1):
        ex = x + side * eye_gap
        draw.ellipse((ex-eye_w, eye_y-eye_h, ex+eye_w, eye_y+eye_h), fill=(245, 240, 225))
        iris_r = max(1, int(head * 0.075))
        draw.ellipse((ex-iris_r, eye_y-iris_r, ex+iris_r, eye_y+iris_r), fill=eye_color)
        pupil_r = max(1, int(head * 0.035))
        draw.ellipse((ex-pupil_r, eye_y-pupil_r, ex+pupil_r, eye_y+pupil_r), fill=(22, 24, 32))
        glint = max(1, int(head * 0.025))
        draw.ellipse((ex-glint, eye_y-eye_h*.48-glint, ex+glint, eye_y-eye_h*.48+glint), fill=(255, 255, 255))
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



def draw_cinematic_effects(frame, shot, progress):
    """Composite lightweight 2D anime action effects over a rendered frame."""
    effect = shot.get("cinematic_effect", "none")
    if effect not in {"speed_lines", "impact", "chakra", "clash"}:
        return frame
    width, height = frame.size
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    fx = ImageDraw.Draw(overlay)
    if effect in {"speed_lines", "clash"}:
        line_count = 22 if effect == "clash" else 14
        for index in range(line_count):
            y = int(height * (index + 0.5) / line_count)
            start_x = int((index * 97 + progress * width * 0.7) % width)
            length = int(width * (0.12 + (index % 4) * 0.035))
            fx.line((start_x, y, min(width, start_x + length), y - int(height * 0.08)),
                    fill=(225, 238, 255, 105), width=max(1, width // 420))
    if effect in {"impact", "clash"}:
        cx, cy = int(width * 0.5), int(height * 0.47)
        radius = int(min(width, height) * (0.08 + 0.10 * abs(math.sin(progress * math.pi))))
        fx.ellipse((cx-radius, cy-radius, cx+radius, cy+radius),
                   outline=(255, 244, 205, 220), width=max(3, width // 110))
        for angle in range(0, 360, 45):
            radians = math.radians(angle)
            inner, outer = radius * 1.1, radius * 1.8
            fx.line((cx+math.cos(radians)*inner, cy+math.sin(radians)*inner,
                     cx+math.cos(radians)*outer, cy+math.sin(radians)*outer),
                    fill=(255, 220, 145, 205), width=max(2, width // 180))
    if effect == "chakra":
        cx, cy = int(width * 0.5), int(height * 0.48)
        radius = int(min(width, height) * (0.12 + 0.025 * math.sin(progress * math.tau)))
        fx.ellipse((cx-radius, cy-radius, cx+radius, cy+radius),
                   outline=(90, 175, 255, 185), width=max(4, width // 100))
        fx.ellipse((cx-radius*0.72, cy-radius*0.72, cx+radius*0.72, cy+radius*0.72),
                   outline=(175, 220, 255, 145), width=max(2, width // 180))
    if effect in {"impact", "clash"} and progress < 0.18:
        flash = int(115 * (1 - progress / 0.18))
        fx.rectangle((0, 0, width, height), fill=(255, 255, 255, flash))
    frame = frame.convert("RGBA")
    frame.alpha_composite(overlay)
    return frame.convert("RGB")


def apply_camera_motion(frame, shot, progress):
    """Apply a restrained 2D push-in or impact shake without changing output size."""
    motion = shot.get("camera_motion", "static")
    if motion == "static":
        return frame
    width, height = frame.size
    zoom = 1.0 + (0.075 * progress if motion == "push_in" else 0.025)
    if motion == "shake":
        zoom = 1.045
    scaled = frame.resize((int(width * zoom), int(height * zoom)), Image.Resampling.LANCZOS)
    sw, sh = scaled.size
    center_x = sw / 2
    center_y = sh / 2
    if motion == "shake":
        center_x += math.sin(progress * math.tau * 5) * width * 0.012
        center_y += math.cos(progress * math.tau * 4) * height * 0.009
    left = max(0, min(sw - width, int(center_x - width / 2)))
    top = max(0, min(sh - height, int(center_y - height / 2)))
    return scaled.crop((left, top, left + width, top + height))

def color_value(value, fallback):
    """Accept a #RRGGBB string or a three-channel RGB list from a character manifest."""
    try:
        if isinstance(value, str) and len(value) == 7 and value.startswith("#"):
            return tuple(int(value[index:index+2], 16) for index in (1, 3, 5))
        if isinstance(value, (list, tuple)) and len(value) == 3:
            channels = tuple(int(channel) for channel in value)
            if all(0 <= channel <= 255 for channel in channels):
                return channels
    except (TypeError, ValueError):
        pass
    return fallback


def draw_hair(draw, x, y, head, style, color, scale):
    """Draw a simple per-character hair silhouette behind and beside the face."""
    left, right = x-head, x+head
    top = y-head*2
    draw.ellipse((left, top, right, y-head*.12), fill=color)
    if style == "long":
        draw.polygon([(left+head*.08, y-head*1.35), (left-head*.12, y+head*.72),
                      (left+head*.38, y+head*.55), (left+head*.48, y-head*.9)], fill=color)
        draw.polygon([(right-head*.08, y-head*1.35), (right+head*.12, y+head*.72),
                      (right-head*.38, y+head*.55), (right-head*.48, y-head*.9)], fill=color)
    elif style == "spiky":
        locks = [(-0.88, -0.02, -0.18), (-0.62, -0.34, -0.05),
                 (-0.34, -0.18, 0.08), (-0.04, -0.48, 0.16),
                 (0.28, -0.28, 0.12), (0.58, -0.40, 0.02),
                 (0.82, -0.06, 0.18)]
        for center, tip_y, lean in locks:
            px = x + center * head
            draw.polygon([(px-head*.30, top+head*.72),
                          (px+lean*head, top+tip_y*head),
                          (px+head*.30, top+head*.78)], fill=color)
        draw.arc((left-head*.05, top+head*.45, right+head*.05, y-head*.08),
                 8, 172, fill=tuple(max(0, channel-28) for channel in color),
                 width=max(1, int(head*.09)))
    elif style == "ponytail":
        draw.ellipse((right-head*.12, y-head*.65, right+head*.72, y+head*.82), fill=color)
        draw.ellipse((x-head*.48, top+head*.55, x+head*.48, y-head*.72), fill=color)


def arm_pose(action, side, facing, progress):
    """Return elbow and hand offsets for directional anime fight poses."""
    if action in {"strike", "clash"}:
        if side == facing:
            return facing*34, -12, facing*82, -5
        return -facing*8, 38, -facing*30, 62
    if action == "evade":
        if side == facing:
            return facing*8, -32, facing*30, -62
        return facing*22, 20, facing*45, 55
    if action == "dash":
        return -facing*(20 + 5*math.sin(progress*math.tau)), 18, -facing*48, 4
    return None


def leg_pose(action, side, facing, progress):
    """Return knee and foot offsets for directional fight stances."""
    if action in {"strike", "clash"}:
        if side == facing:
            return facing*35, 38, facing*55, 80
        return -facing*22, 35, -facing*48, 75
    if action == "evade":
        return side*25, 18, side*36, 42
    if action == "dash":
        phase = math.sin(progress*math.tau*2.0)*side
        lift = abs(math.cos(progress*math.tau*2.0))
        return phase*34, 34, phase*52, 72-lift*24
    return None


def draw_face_markings(draw, x, y, head, style=None):
    """Draw optional character-specific cheek markings."""
    if style != "whisker":
        return
    for side in (-1, 1):
        for row in range(3):
            yy = y - head * (0.66 - row * 0.22)
            start_x = x + side * head * 0.48
            end_x = x + side * head * 0.88
            draw.line((start_x, yy, end_x, yy - head * 0.07),
                      fill=(105, 55, 48), width=max(1, int(head * 0.055)))


def draw_ninja_outfit(draw, x, y, scale, style="orange"):
    """Add layered seams, folds and small costume hardware to a ninja outfit."""
    dark = (115, 48, 28) if style == "orange" else (30, 30, 42)
    light = (255, 178, 88) if style == "orange" else (112, 105, 125)
    draw.polygon([(x-39*scale, y+18*scale), (x-18*scale, y+24*scale),
                  (x-24*scale, y+94*scale), (x-40*scale, y+83*scale)], fill=dark)
    draw.line((x+24*scale, y+27*scale, x+34*scale, y+82*scale),
              fill=light, width=max(1, int(3*scale)))
    draw.line((x-14*scale, y+48*scale, x+12*scale, y+48*scale),
              fill=light, width=max(1, int(2*scale)))
    belt_y = y+100*scale
    draw.rectangle((x-34*scale, belt_y, x+34*scale, belt_y+9*scale), fill=(38, 39, 48))
    draw.rounded_rectangle((x-5*scale, belt_y-1*scale, x+5*scale, belt_y+10*scale),
                           radius=max(1, int(2*scale)), fill=(190, 165, 105))
    draw.rounded_rectangle((x+23*scale, belt_y+5*scale, x+38*scale, belt_y+23*scale),
                           radius=max(1, int(3*scale)), fill=(74, 58, 48))
    for side in (-1, 1):
        lx=x+side*18*scale
        draw.line((lx-8*scale, y+151*scale, lx+8*scale, y+151*scale),
                  fill=(185, 185, 190), width=max(1, int(3*scale)))
        draw.line((lx-8*scale, y+166*scale, lx+8*scale, y+166*scale),
                  fill=(185, 185, 190), width=max(1, int(3*scale)))


def draw_costume_details(draw, x, y, scale, style=None):
    """Draw a layered dark cloak with a high collar and cloud-like red emblems."""
    if style != "akatsuki":
        return
    left, right = x - 47 * scale, x + 47 * scale
    top, bottom = y + 5 * scale, y + 108 * scale
    draw.polygon([(left, top+8*scale), (x-18*scale, top+22*scale),
                  (x, top+14*scale), (x+18*scale, top+22*scale),
                  (right, top+8*scale), (right+8*scale, bottom),
                  (left-8*scale, bottom)], fill=(23, 22, 31), outline=(125, 38, 58))
    draw.line((left+5*scale, top+12*scale, left+2*scale, bottom-5*scale),
              fill=(155, 42, 62), width=max(2, int(3*scale)))
    draw.line((right-5*scale, top+12*scale, right-2*scale, bottom-5*scale),
              fill=(155, 42, 62), width=max(2, int(3*scale)))
    draw.line((x, top+19*scale, x, bottom-3*scale),
              fill=(85, 78, 91), width=max(1, int(2*scale)))
    draw.polygon([(x-20*scale, top), (x-8*scale, top+27*scale),
                  (x, top+18*scale), (x+8*scale, top+27*scale),
                  (x+20*scale, top)], fill=(42, 39, 51), outline=(155, 42, 62))
    emblem_y = y + 65 * scale
    draw.arc((x-16*scale, emblem_y-9*scale, x+13*scale, emblem_y+11*scale),
             185, 355, fill=(205, 55, 76), width=max(3, int(4*scale)))
    draw.ellipse((x-3*scale, emblem_y-5*scale, x+7*scale, emblem_y+5*scale),
                 outline=(205, 55, 76), width=max(2, int(3*scale)))


def draw_headband(draw, x, y, head, color, style="metal_plate"):
    """Draw a compact ninja-style forehead band with a simple engraved plate."""
    if style not in {"metal_plate", "plain"}:
        return
    band_y = y - head * 1.48
    half_width = head * 0.82
    band_height = max(3, int(head * 0.20))
    outline = (28, 28, 38)
    draw.rounded_rectangle((x-half_width, band_y, x+half_width, band_y+band_height), radius=max(1, int(head*0.06)), fill=color, outline=outline, width=max(1, int(head*0.045)))
    if style == "metal_plate":
        plate_w, plate_h = head*0.62, head*0.34
        plate_box = (x-plate_w/2, band_y-band_height*0.22, x+plate_w/2, band_y+band_height*1.22)
        draw.rounded_rectangle(plate_box, radius=max(1, int(head*.07)), fill=(170, 181, 190), outline=outline, width=max(1, int(head*.055)))
        draw.line((x-plate_w*.34, band_y+band_height*.05, x+plate_w*.34, band_y+band_height*.05), fill=(225, 232, 236), width=max(1, int(head*.035)))
        mark = max(2, int(head*.10))
        draw.arc((x-mark, band_y, x+mark, band_y+band_height), 35, 300, fill=(65, 72, 82), width=max(1, int(head*.045)))


def draw_character(draw, x, y, scale, color, accent, action, progress, intensity, expression,
                   hair_style="short", hair_color=(45, 35, 40), pants_color=(45, 55, 85),
                   outfit_accent=(235, 210, 160), facing=1,
                   headband_style=None, headband_color=(45, 48, 58),
                   face_markings=None, costume_style=None, eye_color=(65, 105, 165)):
    ox, oy = motion_offset(action, progress, intensity)
    x += int(ox * scale)
    y += int(oy * scale)
    head = int(34 * scale)
    body = int(105 * scale)
    # Hair, face, jacket and trousers are separate cutout layers.
    draw_hair(draw, x, y, head, hair_style, hair_color, scale)
    draw.ellipse((x-head*.82, y-head*1.85, x+head*.82, y-head*.12), fill=(232, 185, 150))
    draw_face(draw, x, y, head, expression, color_value(eye_color, (65, 105, 165)))
    draw_face_markings(draw, x, y, head, face_markings)
    if headband_style:
        draw_headband(draw, x, y, head, headband_color, headband_style)
    draw.rounded_rectangle((x-42*scale, y+8*scale, x+42*scale, y+body),
                           radius=int(15*scale), fill=color)
    draw_costume_details(draw, x, y, scale, costume_style)
    draw_ninja_outfit(draw, x, y, scale, "dark" if costume_style == "akatsuki" else "orange")
    draw.polygon([(x-19*scale, y+12*scale), (x, y+42*scale),
                  (x+19*scale, y+12*scale)], fill=outfit_accent)
    draw.line((x, y+43*scale, x, y+body-8*scale), fill=outfit_accent,
              width=max(1, int(3*scale)))
    draw.rectangle((x-31*scale, y+body, x+31*scale, y+body+95*scale), fill=pants_color)
    cycle = progress * math.tau
    moving = action in {"walk", "run", "dash"}
    speed = 2.0 if action == "dash" else (1.0 if action == "walk" else 1.45)
    stride = math.sin(cycle * speed) if moving else 0
    bend = abs(math.cos(cycle * speed)) if moving else 0
    arm_raise = action in {"gesture", "celebrate"}
    for side in (-1, 1):
        shoulder_x = x + side*35*scale
        shoulder_y = y + 25*scale
        special_arm = arm_pose(action, side, facing, progress)
        if special_arm:
            elbow_dx, elbow_dy, hand_dx, hand_dy = special_arm
            elbow_x = shoulder_x + elbow_dx*scale
            elbow_y = shoulder_y + elbow_dy*scale
            hand_x = shoulder_x + hand_dx*scale
            hand_y = shoulder_y + hand_dy*scale
        elif moving:
            arm_swing = -stride * side * (24 if action == "run" else 16)
            elbow_x = shoulder_x + side*24*scale + arm_swing*scale*.55
            elbow_y = shoulder_y + (22 if action == "run" else 30)*scale
            hand_x = shoulder_x + side*39*scale + arm_swing*scale
            hand_y = shoulder_y + (48 if action == "run" else 58)*scale
        elif arm_raise and side == 1:
            elbow_x, elbow_y = shoulder_x + 10*scale, y - 28*scale
            hand_x, hand_y = shoulder_x + 20*scale, y - 72*scale
        elif action == "jump":
            elbow_x, elbow_y = shoulder_x + side*17*scale, shoulder_y - 28*scale
            hand_x, hand_y = shoulder_x + side*29*scale, shoulder_y - 55*scale
        else:
            elbow_x, elbow_y = shoulder_x + side*37*scale, shoulder_y + 42*scale
            hand_x, hand_y = shoulder_x + side*45*scale, shoulder_y + 86*scale
        draw.line((shoulder_x, shoulder_y, elbow_x, elbow_y), fill=accent,
                  width=max(5, int(15*scale)))
        draw.line((elbow_x, elbow_y, hand_x, hand_y), fill=accent,
                  width=max(5, int(13*scale)))
        draw.ellipse((hand_x-9*scale, hand_y-9*scale, hand_x+9*scale, hand_y+9*scale),
                     fill=(232,185,150))
    for side in (-1, 1):
        hip_x = x + side*18*scale
        hip_y = y + (body+92)*scale
        special_leg = leg_pose(action, side, facing, progress)
        if special_leg:
            knee_dx, knee_dy, foot_dx, foot_dy = special_leg
            knee_x = hip_x + knee_dx*scale
            knee_y = hip_y + knee_dy*scale
            foot_x = hip_x + foot_dx*scale
            foot_y = hip_y + foot_dy*scale
        elif moving:
            leg_phase = stride * side
            knee_x = hip_x + leg_phase*34*scale
            knee_y = hip_y + (35 + bend*8)*scale
            foot_x = hip_x + leg_phase*53*scale
            foot_y = hip_y + (75 - bend*18)*scale
        elif action == "jump":
            knee_x = hip_x + side*17*scale
            knee_y = hip_y + 25*scale
            foot_x = hip_x + side*31*scale
            foot_y = hip_y + 55*scale
        else:
            knee_x = hip_x + side*3*scale
            knee_y = hip_y + 43*scale
            foot_x = hip_x + side*5*scale
            foot_y = hip_y + 85*scale
        draw.line((hip_x, hip_y, knee_x, knee_y), fill=pants_color,
                  width=max(6, int(21*scale)))
        draw.line((knee_x, knee_y, foot_x, foot_y), fill=pants_color,
                  width=max(6, int(19*scale)))
        draw.line((foot_x, foot_y, foot_x+side*24*scale, foot_y),
                  fill=(30,30,40), width=max(5, int(18*scale)))


def character_action(character, shot_action, shot_number=None):
    """Resolve a fighter's per-shot action, then its default, then the shot action."""
    allowed = {"idle", "walk", "run", "jump", "gesture", "celebrate",
               "look", "dash", "evade", "strike", "clash"}
    shot_actions = character.get("shot_actions", {})
    action = shot_actions.get(str(shot_number), character.get("animation_action", shot_action))
    return action if action in allowed else shot_action


def character_position_x(character, index, count):
    """Return a normalized horizontal position, with a safe default formation."""
    default = (index + 1) / (count + 1)
    try:
        value = float(character.get("position_x", default))
    except (TypeError, ValueError):
        return default
    return min(0.92, max(0.08, value))


def character_render_scale(width, height, character=None):
    """Keep fighters readable in smaller previews without enlarging full-HD renders."""
    base = min(width / 1920, height / 1080)
    preview_floor = min(0.82, height / 750)
    try:
        multiplier = float((character or {}).get("render_scale", 1.0))
    except (TypeError, ValueError):
        multiplier = 1.0
    multiplier = min(2.0, max(0.85, multiplier))
    return max(base, preview_floor) * multiplier


def draw_sprite_sheet(frame, manifest_dir, character, center_x, bottom_y, progress, action=None):
    """Draw a transparent action-specific sprite sheet, falling back to the character default."""
    config = character.get("sprite_sheets", {}).get(action) if isinstance(character.get("sprite_sheets"), dict) and action else None
    if not isinstance(config, dict):
        config = character.get("sprite_sheet")
    if not isinstance(config, dict) or not config.get("path"):
        return False
    manifest_root = Path(manifest_dir).resolve()
    asset_path = (manifest_root / str(config["path"])).resolve()
    try:
        asset_path.relative_to(manifest_root)
    except ValueError as exc:
        raise ValueError("Sprite sheet path must stay inside the manifest directory") from exc
    if not asset_path.is_file():
        raise FileNotFoundError(f"Sprite sheet not found: {asset_path}")
    with Image.open(asset_path) as source:
        if source.mode not in {"RGBA", "LA"} and "transparency" not in source.info:
            raise ValueError("Sprite sheet must contain transparency")
        sheet = source.convert("RGBA")
    try:
        frame_width = int(config.get("frame_width", sheet.width))
        frame_height = int(config.get("frame_height", sheet.height))
        requested_count = int(config.get("frame_count", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("Sprite frame dimensions and frame_count must be integers") from exc
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError("Sprite frame dimensions must be positive")
    columns = sheet.width // frame_width
    rows = sheet.height // frame_height
    if columns < 1 or rows < 1:
        raise ValueError("Sprite frame dimensions exceed the sprite sheet")
    available = columns * rows
    frame_count = requested_count or available
    if frame_count < 1 or frame_count > available:
        raise ValueError(f"Sprite frame_count must be between 1 and {available}")
    frame_index = min(frame_count - 1, int(progress * frame_count))
    left = (frame_index % columns) * frame_width
    top = (frame_index // columns) * frame_height
    sprite = sheet.crop((left, top, left + frame_width, top + frame_height))
    target_height = max(1, int(frame.height * float(character.get("sprite_height_ratio", 0.66))))
    target_width = max(1, int(sprite.width * target_height / sprite.height))
    sprite = sprite.resize((target_width, target_height), Image.Resampling.LANCZOS)
    x = int(center_x - target_width / 2)
    y = int(bottom_y - target_height)
    frame.paste(sprite, (x, y), sprite)
    return True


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
                    cx = int(width * character_position_x(character, index, count_chars))
                    cy = int(height * .29)
                    character_motion = character_action(character, action, shot.get("shot_number"))
                    color = (65 + (index*31)%100, 105 + (index*23)%100, 175)
                    accent = (225, 190, 145)
                    has_sprite = draw_sprite_sheet(
                        frame, Path(manifest_path).parent, character, cx,
                        int(height * 0.82), progress, character_motion
                    )
                    if not has_sprite:
                        draw_character(
                            draw, cx, cy, character_render_scale(width, height, character),
                        color_value(character.get("outfit_color"), color),
                        accent, character_motion, progress, intensity,
                        expression_for(action, character.get("expression", shot.get("expression"))),
                        hair_style=character.get("hair_style", "short")
                            if character.get("hair_style") in {"short", "long", "spiky", "ponytail"} else "short",
                        hair_color=color_value(character.get("hair_color"), (45, 35, 40)),
                        pants_color=color_value(character.get("pants_color"), (45, 55, 85)),
                        outfit_accent=color_value(character.get("outfit_accent"), (235, 210, 160)),
                        headband_style=character.get("headband_style"),
                        headband_color=color_value(character.get("headband_color"), (45, 48, 58)),
                        face_markings=character.get("face_markings"),
                        costume_style=character.get("costume_style"),
                        eye_color=character.get("eye_color", (65, 105, 165)),
                            facing=int(character.get("facing", 1 if index == 0 else -1)) if str(character.get("facing", 1 if index == 0 else -1)) in {"-1", "1"} else (1 if index == 0 else -1),
                        )
                    name = str(character.get("name", f"Character {index+1}"))
                    draw.text((cx-70, int(height*.91)), name[:24], fill=(255,255,255))
                frame = draw_cinematic_effects(frame, shot, progress)
                frame = apply_camera_motion(frame, shot, progress)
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
