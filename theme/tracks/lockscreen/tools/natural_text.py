"""Select text positions and contrast treatments without painting the wallpaper."""
from copy import deepcopy
from itertools import product

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter

from smart_colors import DARK, LIGHT, ROWS, luminance


def plan(image):
    # Evaluate the same five regions as the shaded album. Work at 1/3 scale,
    # sampling the actual encoded crop, including JPEG edges.
    w = 360
    sample = image.resize((w, round(w * image.height / image.width)), Image.Resampling.BOX)
    luma = luminance(sample)
    h = len(luma)
    palette = {"rows": {}}
    for role in ("clock", "solar", "index", "lunar", "label"):
        base, left, right, height = ROWS[role]
        candidates = {
            "clock": (.094, .097, .101, .105, .109, .113, .117),
            "solar": (.177, .183, .188, .194, .201, .208, .214, .22, .226, .232),
            "index": (.235, .243, .251, .259, .267, .275),
            "lunar": (.692, .71, .728, .746, .764, .782, .79, .798),
            "label": (.718,),
        }[role]
        if role == "index":
            base = palette["rows"]["solar"][0] + .043
            candidates = [y for y in candidates if y >= base - .005]
        if role == "label":
            base = round(palette["rows"]["lunar"][0] - .064, 3)
            candidates = (base, round(base-.008, 3), round(base-.016, 3))
        choices = []
        for y in candidates:
            if role == "clock" and y*h-height/6 < 30:
                continue
            if role == "solar" and (y - palette["rows"]["clock"][0])*h < 42:
                continue
            region = luma[round(y*h-height/6):round(y*h+height/6), left//3:right//3]
            # Keep breathing room around the digits at sharp changes in tone.
            if role == "clock":
                halo = luma[round(y*h-height/6)-4:round(y*h+height/6)+4, left//3:right//3]
            # Penalize busy edges (e.g. printed labels) and position jumps.
            texture = float(np.abs(np.diff(region, axis=1)).mean())
            for ink in (LIGHT, DARK):
                fg = float(luminance(ImageColor.getrgb(ink)))
                contrast = (np.maximum(fg, region)+.05)/(np.minimum(fg, region)+.05)
                loss = np.maximum(0, 4.5-contrast)/4.5
                score = (float(loss.mean()) + .45*float((contrast < 3).mean())
                         + min(.4, 6*texture) + 1.75*abs(y-base))
                if role == "clock":
                    score += .55*float(halo.std())
                edge = float((contrast < 4.5).mean()) > .015 or texture > .035
                choices.append((score, y, ink, edge))
        _, y, palette[role], edge = min(choices)
        palette["rows"][role] = (y, edge)
    return palette


def effect(palette, role, size):
    y, edge = palette["rows"][role]
    reverse = "#10151C" if palette[role] == LIGHT else "#FFFFFF"
    width = (2 if size > 100 else 1) if edge else 0
    radius = 5 if size > 100 else 3
    return y, reverse, width, radius


def layers(node, palette, role):
    """Use Text shadow and, where needed, four offset copies of live text."""
    y, reverse, width, radius = effect(palette, role, int(node.get("size")))
    node.set("y", f"#screen_height*{y}")
    if width:
        for dx, dy in product((-width, width), repeat=2):
            back = deepcopy(node)
            back.set("x", str(int(node.get("x")) + dx))
            back.set("y", f"{node.get('y')}{dy:+d}")
            back.set("color", reverse)
            yield back
    node.set("shadow", f"{radius}.0|0|1|{reverse}")
    yield node


def draw_sample(out, text, font, palette, role, size):
    # Preview only. Match the layer offsets, approximate the native shadow.
    y, reverse, width, radius = effect(palette, role, size)
    scale = out.width/1080
    left, top, right, bottom = font.getbbox(text)
    x = (out.width-left-right)/2
    y = out.height*y - (top+bottom)/2
    draw = ImageDraw.Draw(out)
    if width:
        for dx, dy in product((-width*scale, width*scale), repeat=2):
            draw.text((x+dx, y+dy), text, reverse, font)
    mask = Image.new("L", out.size)
    ImageDraw.Draw(mask).text((x, y+scale), text, 255, font)
    out.paste(reverse, (0, 0, *out.size), mask.filter(ImageFilter.GaussianBlur(radius*scale)))
    draw.text((x, y), text, palette[role], font)
