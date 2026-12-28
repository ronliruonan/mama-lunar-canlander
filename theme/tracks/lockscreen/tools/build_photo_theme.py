#!/usr/bin/env python3
"""Make a local ColorOS test theme from a portrait or a wake-to-cycle photo album."""
import argparse
from copy import deepcopy
from datetime import datetime
from functools import lru_cache
import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = Path(__file__).resolve().parents[1]
TEMPLATE = BASE / "exports/农历锁屏交互优化_6.theme"
TEMPLATE_SHA = "d0aabce92e041283842df620c6c0f717d0c9fca954ce2677a3c8ee874e0499f7"
LOCK = "lockscreen/lockstyle"
PREVIEWS = ("preview_lock.png", "thumbnail.png")
# Center positions are fractions of screen height. Text sizes use 1080 design pixels.
CLOCK = (0.117, 174, "#17263B")
SOLAR = (0.188, 54, "#263C56")
LABEL = (0.718, 54, "#C8E8FF")
LUNAR = (0.782, 146, "#FFFFFF")
PORTRAIT = (CLOCK, SOLAR, LABEL, LUNAR)
ALBUM = ((0.117, 174, "#FFFFFF"), (0.188, 54, "#FFFFFF"),
         (0.718, 54, "#FFF2D4"), LUNAR)


def xml(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def frame_name(ratio, index):
    return f"lcphoto{index}r{ratio}.jpg"


def layout(count=1, ratio="20x9", palettes=None):
    root = ET.parse(BASE / "inputs/lunar-date-only.xml").getroot()
    natural = palettes and "rows" in palettes[0]
    if natural:
        from natural_text import layers as text_layers
    clock, solar, label, lunar = ALBUM if count > 1 else PORTRAIT
    if count > 1:
        if palettes and ratio != "20x9":
            root.find("Wallpaper").set("src", f"default_lock_wallpaper_{ratio}.png")
        # Keep the cursor local to this lockscreen. A cold start without resume
        # still has a valid photo, and the first resume selects frame one.
        cursor = ET.Element("Var", name="lc_album", type="number", persist="true")
        commands = ET.Element("ExternalCommands")
        wake = ET.SubElement(commands, "Trigger", action="resume")
        ET.SubElement(wake, "VariableCommand", name="lc_album", persist="true",
                      expression=f"ifelse(ge(#lc_album,{count}),1,#lc_album+1)")
        # Keep the original static Wallpaper even if events or pictures fail.
        # Explicit Image references avoid Wallpaper's dynamic suffix lookup.
        pos = list(root).index(root.find("Wallpaper")) + 1
        layers = [cursor, commands]
        for index in range(2, count + 1):
            layers.append(ET.Element("Image", src=frame_name(ratio, index),
                                     x="0", y="0", w="#screen_width", h="#screen_height",
                                     visibility=f"eq(#lc_album,{index})"))
        root[pos:pos] = layers
    for node in root.findall("DateTime") + root.findall("Text"):
        x = 540
        if node.tag == "DateTime":
            is_clock = node.get("format") in ("HH:mm", "hh:mm")
            spec, role = (clock, "clock") if is_clock else (solar, "solar")
        elif "#ampm" in node.get("textExp", ""):
            spec, x, role = (clock[0], 42, clock[2]), 858, "clock"
        elif node.get("text") == "农历":
            spec, role = label, "label"
        elif "@lc_month_text" in node.get("textExp", ""):
            spec, role = lunar, "lunar"
        else:
            raise ValueError("Unknown layout element")
        y, size, color = spec
        node.attrib.update(x=str(x), y=f"#screen_height*{y}", size=str(size),
                           color=color, align="center")
        if palettes:
            inks = [palette[role] for palette in palettes]
            if len(set(inks)) == 1 and not natural:
                node.set("color", inks[0])
                continue
            # Use the same visibility expressions as the verified photo layers.
            # Preserve the system clock branches, including AM/PM in 12h mode.
            original = node.get("visibility")
            copies = []
            for i, ink in enumerate(inks, 1):
                copy = deepcopy(node)
                show = "le(#lc_album,1)" if i == 1 else f"eq(#lc_album,{i})"
                copy.set("visibility", f"{show}*{original}" if original else show)
                copy.set("color", ink)
                copies.extend(text_layers(copy, palettes[i-1], role) if natural else [copy])
            pos = list(root).index(node)
            root[pos:pos+1] = copies
    if count > 1:
        # The indicator separates wake-event failures from bitmap load failures.
        # A dash identifies the initial state before any resume event.
        for i in range(count + 1):
            indicator = ET.Element("Text", x="540", y="#screen_height*0.235", size="36",
                          align="center", alignV="center",
                          color=palettes[max(i-1, 0)]["index"] if palettes else "#FFFFFF",
                          text=f"{i or '–'} / {count}", visibility=f"eq(#lc_album,{i})")
            root.extend(text_layers(indicator, palettes[max(i-1, 0)], "index") if natural else [indicator])
        ET.indent(root)
    return xml(root)


def metadata(raw, title, count=1):
    root = ET.fromstring(raw)
    # A stable local project ID per title, separate from the original rice theme.
    group = "album/" if count > 1 else "portrait/"
    uid = uuid.uuid5(uuid.UUID(root.findtext("UUID")), group + title).hex.upper()
    modified = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S")
    fields = dict(Summary=title, UUID=uid, PackageName=uid, VersionName="1.0.0",
                  VersionCode="1", LastModifyTime=modified,
                  Description="照片大字农历锁屏，上滑解锁。脚本生成的本地实验包，建议仅混搭锁屏。")
    if count > 1:
        fields["Description"] = f"{count} 张照片亮屏顺序轮换，大字农历，上滑解锁。本地实验包，建议仅混搭锁屏。"
    for key, value in fields.items():
        root.find(key).text = value
    return xml(root)


def portrait(photo, size):
    """White-backed central portrait with text-safe areas above and below."""
    w, h = size
    # Tuned for a centered headshot with margins above the head and below the chin.
    ph = max(round(0.68 * h), min(round(w * photo.height / photo.width), round(0.84 * h)))
    image = Image.new("RGB", size, "white")
    scaled = ImageOps.fit(photo, (w, ph), Image.Resampling.LANCZOS, centering=(0.5, 0.25))
    top = round(h * 0.19)
    image.paste(scaled, (0, top))
    # Smooth transitions. Opaque before the photo ends even on the tallest display.
    def fade(y):
        t = max(0, min(1, y))
        return round(255 * t * t * (3 - 2 * t))

    shade_start = min(0.63, 0.19 + 0.56 * ph/h)
    for color, values in [
        ("white", [fade((0.245 - y/h) / 0.055) for y in range(h)]),
        ("#101C2E", [fade((y/h - shade_start) / (0.76 - shade_start)) for y in range(h)]),
    ]:
        mask = Image.frombytes("L", (1, h), bytes(values)).resize(size)
        image.paste(color, (0, 0, w, h), mask)
    return image


def album_photo(photo, size):
    """Full-bleed photo with smooth shading behind the two blocks of text."""
    image = ImageOps.fit(photo, size, Image.Resampling.LANCZOS)
    def smooth(t):
        t = min(1, max(0, t))
        return t * t * (3 - 2 * t)

    def shade(y):
        top = 0.68 * smooth((0.375 - y) / 0.205)
        bottom = 0.72 * smooth((y - 0.51) / 0.205)
        return round(255 * (top + bottom))

    h = image.height
    # Soften incidental text in the photo behind the clock and date.
    band = image.crop((0, 0, image.width, round(0.32 * h)))
    alpha = bytes(round(255 * smooth((0.29 - y/h) / 0.085)) for y in range(band.height))
    blur_mask = Image.frombytes("L", (1, band.height), alpha).resize(band.size)
    image.paste(band.filter(ImageFilter.GaussianBlur(image.width / 75)), (0, 0), blur_mask)
    mask = Image.frombytes("L", (1, h), bytes(shade(y/h) for y in range(h)))
    image.paste("#081321", (0, 0, *size), mask.resize(size))
    return image


def preview(image, style=PORTRAIT, indicator=None, palette=None):
    # Only the store thumbnail and mockups use a fixed sample. No text in wallpapers.
    out = image.copy()
    natural = palette and "rows" in palette
    if natural:
        from natural_text import draw_sample
    draw = ImageDraw.Draw(out)
    roles = ("clock", "solar", "label", "lunar")
    for spec, role, text in zip(style, roles, ("10:30", "2026年10月29日 星期四", "农历", "九月二十")):
        y, size, color = spec
        if palette:
            color = palette[role]
        face = "HelveticaNeue.ttc" if spec == style[0] else "STHeiti Medium.ttc"
        font = ImageFont.truetype("/System/Library/Fonts/" + face,
                                  round(size * out.width / 1080), index=10 if spec == style[0] else 1)
        if natural:
            draw_sample(out, text, font, palette, role, size)
            continue
        x1, y1, x2, y2 = draw.textbbox((0, 0), text, font=font)
        draw.text(((out.width-x1-x2)/2, out.height*y-(y1+y2)/2), text, color, font)
    if indicator:
        font = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", round(out.width/30))
        ink = palette["index"] if palette else "#FFFFFF"
        if natural:
            draw_sample(out, indicator, font, palette, "index", 36)
        else:
            draw.text((out.width/2, out.height*0.235), indicator, ink, font, anchor="mm")
    return out


def encoded(image, fmt):
    data = BytesIO()
    image.save(data, format=fmt, quality=94, subsampling=0)
    return data.getvalue()


def rewrite(source, transform, additions=()):
    data = BytesIO()
    with ZipFile(source) as original, ZipFile(data, "w") as result:
        for entry in original.infolist():
            content = transform(entry.filename, original.read(entry))
            if content is not None:
                result.writestr(entry, content)
        for name, content in additions:
            result.writestr(name, content, compress_type=ZIP_DEFLATED)
    return data.getvalue()


def build(photo, title, folder, others=(), *, only_20x9=False, smart_colors=None, natural=False,
          soft_white=False, faint_white=False):
    if hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() != TEMPLATE_SHA:
        raise ValueError("Expected the repository's original v4 export")
    photos = (photo, *others)
    album = len(photos) > 1
    if soft_white and faint_white:
        raise ValueError("Select one white shading strength")
    # Unspecified album style uses the phone-tested faint white preset.
    # Explicit True keeps the original v3 palette, False selects v2.
    if smart_colors is None and album and not natural:
        smart_colors = True
        faint_white = not soft_white
    if (soft_white or faint_white) and (not smart_colors or natural):
        raise ValueError("Reduced white shading requires --smart-colors")
    smart_colors = smart_colors or natural
    if smart_colors and not album:
        raise ValueError("Per-photo colors require multiple photos")
    if only_20x9 and not album:
        raise ValueError("The 20:9 diagnostic layout requires multiple photos")
    with ZipFile(TEMPLATE) as source, ZipFile(BytesIO(source.read(LOCK))) as inner:
        ratios = {Path(n).parent.name for n in inner.namelist() if n.endswith("/manifest.xml")}
    ratios.discard("advance")
    ratios.add("20x9")
    if only_20x9:
        ratios = {"20x9"}

    @lru_cache(maxsize=None)
    def smart_frame(index, size, fmt):
        from smart_colors import colorize, contrast
        crop = ImageOps.fit(photos[index], size, Image.Resampling.LANCZOS)
        if natural:
            from natural_text import plan
            data = BytesIO()
            crop.save(data, fmt, quality=92, optimize=True)
            with Image.open(BytesIO(data.getvalue())) as decoded:
                return data.getvalue(), plan(decoded)
        image, inks = colorize(crop, soft_white=soft_white, faint_white=faint_white)
        if faint_white and fmt == "JPEG":
            from smart_colors import protect_dark_text
            # Keep JPEG quantization fixed across passes. Changing it after
            # correction can reintroduce contrast loss at saturated edges.
            for _ in range(3):
                data = BytesIO()
                image.save(data, fmt, quality=94, subsampling=0, optimize=True)
                with Image.open(BytesIO(data.getvalue())) as decoded:
                    if not protect_dark_text(image, decoded, inks):
                        if all(contrast(decoded, role, ink).min() >= 4.5 for role, ink in inks.items()):
                            return data.getvalue(), inks
                        break
            return encoded(image, fmt), inks
        data = BytesIO()
        image.save(data, fmt, quality=92, optimize=True)
        # Chroma subsampling can lower contrast at fine saturated edges.
        if fmt == "JPEG":
            with Image.open(BytesIO(data.getvalue())) as decoded:
                if any(contrast(decoded, role, ink).min() < 4.5 for role, ink in inks.items()):
                    data = BytesIO()
                    image.save(data, fmt, quality=97, subsampling=0, optimize=True)
        return data.getvalue(), inks

    def layer_size(ratio):
        h, w = map(int, ratio.split("x"))
        return 1080, round(1080 * h / w)

    def palettes_for(ratio):
        if not smart_colors:
            return None
        return [smart_frame(i, layer_size(ratio), "PNG" if i == 0 and ratio == "20x9" else "JPEG")[1]
                for i in range(len(photos))]

    @lru_cache(maxsize=32)
    def render(size, fmt, mock):
        if smart_colors:
            data, inks = smart_frame(0, size, fmt)
            if not mock:
                return data
            with Image.open(BytesIO(data)) as image:
                return encoded(preview(image, ALBUM, f"1 / {len(photos)}", inks), fmt)
        image = album_photo(photo, size) if album else portrait(photo, size)
        if mock:
            image = preview(image, ALBUM, f"1 / {len(photos)}") if album else preview(image)
        return encoded(image, fmt)

    def replace_image(raw, mock=False, size=None):
        # The editor writes JPEG streams to some .png paths. Preserve actual codecs.
        with Image.open(BytesIO(raw)) as old:
            return render(size or old.size, old.format, mock)

    def lock(name, raw):
        if name.endswith("/manifest.xml"):
            ratio = Path(name).parent.name
            if only_20x9 or ratio == "advance":
                ratio = "20x9"
            return layout(len(photos), ratio, palettes_for(ratio))
        if name == "advance/lockInfo.xml":
            info = ET.fromstring(raw)
            info.find("name").text = title
            return xml(info)
        if name == "advance/lunar_flashlight.png":
            return None
        if only_20x9 and name.startswith("advance/default_lock_wallpaper_"):
            return None
        if name.startswith("advance/default_lock_wallpaper"):
            size = (1080, 2400) if name == "advance/default_lock_wallpaper.png" else None
            if smart_colors and not size:
                size = layer_size(Path(name).stem.split("_")[-1])
            return replace_image(raw, size=size)
        return raw

    def frames():
        # The root and 20x9 layouts share the same images. Each other layout
        # selects its own crop, all at the lockscreen's 1080 design width.
        if album:
            for ratio in sorted(ratios):
                size = layer_size(ratio)
                for index, source in enumerate(photos[1:], 2):
                    if smart_colors:
                        yield "advance/" + frame_name(ratio, index), smart_frame(index-1, size, "JPEG")[0]
                        continue
                    data = BytesIO()
                    album_photo(source, size).save(data, "JPEG", quality=88, optimize=True)
                    yield "advance/" + frame_name(ratio, index), data.getvalue()

    def wallpaper(name, raw):
        if name.endswith("/oppo_default_keyguard_wallpaper.png"):
            return replace_image(raw)
        return raw

    def theme(name, raw):
        if name == "themeInfo.xml":
            return metadata(raw, title, len(photos))
        if name == LOCK:
            return rewrite(BytesIO(raw), lock, frames())
        if name == "wallpaper":
            return rewrite(BytesIO(raw), wallpaper)
        if name.startswith("picture/") and name.endswith(PREVIEWS):
            return replace_image(raw, mock=True)
        return raw

    package = rewrite(TEMPLATE, theme)
    with ZipFile(BytesIO(package)) as z:
        if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
            raise ValueError("Invalid outer archive")
        for module in (LOCK, "wallpaper"):
            with ZipFile(BytesIO(z.read(module))) as inner:
                if inner.testzip():
                    raise ValueError("Invalid module: " + module)
    if album:
        sheet = Image.new("RGB", (len(photos) * 378 - 18, 800), "#EEEEEE")
        palettes = palettes_for("20x9")
        with ZipFile(BytesIO(package)) as z, ZipFile(BytesIO(z.read(LOCK))) as inner:
            for i in range(len(photos)):
                src = frame_name("20x9", i+1) if i else "default_lock_wallpaper.png"
                raw = inner.read("advance/" + src)
                with Image.open(BytesIO(raw)) as background:
                    mock = preview(background, ALBUM, f"{i+1} / {len(photos)}",
                                   palettes[i] if palettes else None)
                (folder / f"preview-{i+1}.jpg").write_bytes(encoded(mock, "JPEG"))
                sheet.paste(mock.resize((360, 800), Image.Resampling.LANCZOS), (378*i, 0))
        (folder / "preview.jpg").write_bytes(encoded(sheet, "JPEG"))
    else:
        (folder / "preview.jpg").write_bytes(render((1080, 2400), "JPEG", True))
    (folder / (title + "_6.theme")).write_bytes(package)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="Albums default to --smart-colors --faint-white (NumPy).")
    parser.add_argument("photos", nargs="+", type=Path, help="One portrait or photos in wake order")
    parser.add_argument("--title")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--natural", action="store_true",
                       help="Fit photos unchanged and adapt live text, shadow and outline (NumPy)")
    modes.add_argument("--smart-colors", action="store_true", default=None,
                       help="Use original v3 shading unless a white shading option is given")
    modes.add_argument("--legacy-album", dest="smart_colors", action="store_false", default=None,
                       help="Use the v2 album with fixed text colors and broad gradients")
    white = parser.add_mutually_exclusive_group()
    white.add_argument("--soft-white", action="store_true",
                       help="Reduce white shading behind dark text in --smart-colors mode")
    white.add_argument("--faint-white", action="store_true",
                       help="Further reduce white shading and feather its edges in --smart-colors mode")
    parser.add_argument("--only-20x9", action="store_true",
                        help="Diagnostic album for 1080x2400 only, sharing one set of images")
    args = parser.parse_args()
    shading = args.soft_white or args.faint_white
    if shading and (args.natural or args.smart_colors is False):
        parser.error("White shading is incompatible with --natural and --legacy-album")
    if (args.smart_colors is not None or args.natural or shading) and len(args.photos) < 2:
        parser.error("Album options require at least two photos")
    if args.only_20x9 and len(args.photos) < 2:
        parser.error("--only-20x9 requires at least two photos")
    title = args.title.strip() if args.title is not None else (
        "人像农历" if len(args.photos) == 1 else "相册农历")
    if not title or "/" in title or "\\" in title or not title.isprintable():
        parser.error("Provide a printable theme title without path separators")
    photos = []
    for path in args.photos:
        with Image.open(path) as original:
            photos.append(ImageOps.exif_transpose(original).convert("RGB"))
    output = BASE / "local-builds"
    output.mkdir(mode=0o700, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=title + "-", dir=output))
    build(photos[0], title, folder, photos[1:], only_20x9=args.only_20x9,
          smart_colors=args.smart_colors, natural=args.natural, soft_white=args.soft_white,
          faint_white=args.faint_white)
    print(folder / (title + "_6.theme"))


if __name__ == "__main__":
    main()
