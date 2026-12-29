"""Check a capsule theme and simulate its display conditions without a device."""

import argparse
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from build_capsule_theme import FONTS
from build_photo_theme import LOCK
from capsule_layout import INK
from capsule_preview import expr, sample
from capsule_styles import STYLES
from PIL import Image, ImageFont


def check_centered(root, height, avoid_lock_icon):
    scale = min(1, height / 2400)
    offset = max(120, 270 - height // 16) if avoid_lock_icon else 0
    date_offset = offset + 10 if avoid_lock_icon else 0
    assert root.find("Image[@src='lc_bar.png']") is None
    for node, (cy, size) in zip(
        root.findall("DateTime"), [(246, 256), (246, 256), (411, 104), (510, 68)]
    ):
        assert node.get("align") == node.get("alignV") == "center"
        assert node.get("x") == "540" and int(node.get("size")) == round(size * scale)
        extra = date_offset if cy == 510 else offset
        assert node.get("y") == f"#screen_height*{cy / 2400 + extra / height:.8f}"
        if avoid_lock_icon and cy == 246:
            # Measured icon envelope ends around y=235; allow for taller digits.
            assert cy * height / 2400 + extra - int(node.get("size")) * 0.4 >= 260
    for node in root:
        if "#battery_level" in node.get("visibility", ""):
            top = f"#screen_height*{618 / 2400 + date_offset / height:.8f}"
            if node.tag == "Image":
                top += f"-{int(node.get('h')) // 2}"
            assert node.get("y") == top


def check_bounds(manifest, height, fonts):
    """Check approximate glyph bounds, including long English weekday and 12 h marker."""
    for stress in (False, True):
        boxes = []
        for item in sample(manifest, 1, stress, height):
            x, y = item["x"], item["y"]
            if "src" in item:
                if not item["src"].startswith(("lc_grain", "lc_b")):
                    continue
                box = (x, y, x + item["w"], y + item["h"])
            else:
                if item["text"].endswith("%"):
                    continue  # Contained within the capsule.
                font = ImageFont.truetype(BytesIO(fonts[item["bold"]]), item["size"])
                a, b, c, d = font.getbbox(item["text"])
                left = x - item["anchor"] * (c - a)
                box = (left, y - (d - b) / 2, left + (c - a), y + (d - b) / 2)
            l, t, r, b = box
            assert l >= 0 and r <= 1080 and t >= 250 and b <= height - 300, (height, item, box)
            for x0, y0, x1, y1 in boxes:
                assert r <= x0 or l >= x1 or b <= y0 or t >= y1, (height, item, box, boxes)
            boxes.append(box)


def audit(out, legacy_row=False, avoid_lock_icon=False, style=None, count=3):
    assert count >= 1
    nchecks = 0
    with ZipFile(out) as z, ZipFile(BytesIO(z.read(LOCK))) as lock:
        assert len(set(lock.namelist())) == len(lock.namelist())
        assert all(lock.getinfo("advance/" + name).file_size > 0 for name in FONTS)
        if style:
            fonts = [lock.read("advance/lc_heavy.otf"), lock.read("advance/lc_bold.otf")]
        names = [n for n in lock.namelist() if n.endswith("manifest.xml")]
        assert len(names) == 12
        for file in names:
            root = ET.fromstring(lock.read(file))
            assert b"shadow" not in lock.read(file)
            formats = ["HH", "hh", "mm"] if style == "B" else ["HH:mm", "hh:mm"]
            date = ["EEEE", "yyyy年M月d日"]
            expected = date + formats if style == "C" else formats + date
            assert [n.get("format") for n in root.findall("DateTime")] == expected
            if style in (None, "S"):
                assert root.find("Image[@src='lc_grain.png']") is not None
            ratio = file.split("/")[-2] if file.count("/") > 1 else "20x9"
            h, w = map(int, ratio.split("x"))
            if style:
                check_bounds(lock.read(file), round(1080 * h / w), fonts)
            if style and style != "S":
                for n in root.findall("DateTime"):
                    y = expr(n.get("y"))({"screen_height": round(1080 * h / w)})
                    assert y - int(n.get("size")) * 0.42 >= 255
            elif not legacy_row:
                check_centered(root, round(1080 * h / w), avoid_lock_icon or style == "S")
            for n in root:
                for attr in ("src", "typeface"):
                    if attr in n.attrib:
                        assert "advance/" + n.get(attr) in lock.namelist()
            frames = [root.find("Wallpaper").get("src")] + [
                v.get("src") for v in root.findall("Image") if v.get("src").startswith("lcphoto")
            ]
            assert len(frames) == len(set(frames)) == count
            for f in frames:
                raw = lock.read("advance/" + f)
                with Image.open(BytesIO(raw)) as im:
                    assert im.size == (1080, round(1080 * h / w))
                    im.verify()
            context = {"lc_album": 0}
            wake = root.find("ExternalCommands/Trigger[@action='resume']/VariableCommand")
            assert (wake is not None) == (count > 1)
            if wake is not None:
                nxt = expr(wake.get("expression"))
            for idx in [0, *range(1, count + 1), 1]:
                if idx and wake is not None:
                    context["lc_album"] = nxt(context)
                    assert context["lc_album"] == idx
                show = [
                    v.get("src")
                    for v in root.findall("Image")
                    if v.get("src").startswith("lcphoto") and expr(v.get("visibility"))(context)
                ]
                assert show == ([] if idx <= 1 else [frames[idx - 1]])
                for leap in (0, 1):
                    context["month_lunar_leap"] = leap
                    dates = [
                        n
                        for n in root.findall("Text")
                        if "@lc_month_text" in n.get("textExp", "")
                        and expr(n.get("visibility"))(context)
                    ]
                    assert len(dates) == 1
                    if not style:
                        assert dates[0].get("color") == (INK if idx == 3 else "#FFFFFF")
                    size = int(dates[0].get("size"))
                    width = size * (4 + leap)
                    x = int(dates[0].get("x"))
                    left = (
                        x - {"left": 0, "center": width / 2, "right": width}[dates[0].get("align")]
                    )
                    assert 0 <= left and left + width <= 1080
            power = expr(root.find("Var[@name='lc_power']").get("expression"))
            layers = [
                (n, expr(n.get("visibility")))
                for n in root
                if "#battery_level" in n.get("visibility", "")
            ]
            for state in range(4):
                for level in range(102):
                    c = {"battery_state": state, "battery_level": level}
                    c["lc_power"] = power(c)
                    active = [n for n, f in layers if f(c)]
                    if not 1 <= level <= 100:
                        assert not active
                        continue
                    mode = 3 if state == 3 else 2 if state == 1 else 1 if level < 20 else 0
                    assert c["lc_power"] == mode
                    assert len(active) == (4 if mode else 3)
                    bg, fill, *markers, t = active
                    assert 0 <= int(bg.get("x")) <= 1080 - int(bg.get("w"))
                    assert int(t.get("x")) == int(bg.get("x")) + int(bg.get("w")) // 2 + (
                        131 if mode else 51
                    )
                    assert bg.get("src").startswith("lc_b" + str(mode) + "w")
                    assert fill.get("src") == f"lc_fill{mode}.png"
                    assert expr(fill.get("w"))(c) == max(1, round(level * 0.6))
                    if mode:
                        assert markers[0].get("src") == f"lc_mark{mode}.png"
                    assert t.tag == "Text" and t.get("textExp") == "int(#battery_level)+'%'"
                    assert int(t.get("size")) == round(68 * min(1, round(1080 * h / w) / 2400))
                    nchecks += 1
    print(
        len(names),
        "layouts,",
        nchecks,
        "power combinations passed. All album, font, image references and leap branches passed.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme", type=Path)
    parser.add_argument("--count", type=int, default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--style", choices=list(STYLES))
    mode.add_argument(
        "--avoid-lock-icon", action="store_true", help="Check the MT2110 icon clearance preset"
    )
    mode.add_argument(
        "--legacy-row",
        action="store_true",
        help="Skip centered layout checks for the original side-by-side preset",
    )
    if not __debug__:
        parser.error("Run without -O so assertions are enabled")
    args = parser.parse_args()
    audit(args.theme, args.legacy_row, args.avoid_lock_icon, args.style, args.count)
