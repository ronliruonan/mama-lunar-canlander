"""Build photo lock screens with a live lunar calendar and battery on macOS."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import build_photo_theme as base
from capsule_gallery import gallery
from capsule_layout import CLASSIC_INKS, INK, make_layout
from capsule_preview import sample
from capsule_styles import STYLES
from PIL import Image, ImageFilter, ImageOps, ImageStat

FONTS = {
    "lc_bold.otf": "SourceHanSansCN-Bold.otf",
    "lc_heavy.otf": "SourceHanSansCN-Heavy.otf",
    "OFL.txt": "LICENSE-SourceHanSans.txt",
}


def scaled_name(raw, preview):
    with Image.open(BytesIO(raw)) as im:
        if im.format != "JPEG":
            raise ValueError("Unexpected template image format")
        return f"{int(preview)}-{im.width}x{im.height}"


def smart_center(photo, target):
    """Favor detailed regions, with a center bias. No subject or face recognition."""
    # Score a small grayscale copy. Only one axis will be cropped by fit().
    gray = photo.convert("L")
    gray.thumbnail((192, 192))
    if min(gray.size) < 8:
        return (0.5, 0.5)
    edges = gray.filter(ImageFilter.FIND_EDGES)
    horizontal = gray.width / gray.height > target[0] / target[1]
    if not horizontal:
        edges = edges.transpose(Image.Transpose.TRANSPOSE)
    ratio = target[0] / target[1] if horizontal else target[1] / target[0]
    span = round(edges.height * ratio)
    free = edges.width - span
    if free < 4 or span < 3:
        return (0.5, 0.5)
    # Ignore the artificial frame produced by the edge filter.
    weights = (
        edges.crop((1, 1, edges.width - 1, edges.height - 1))
        .resize((edges.width, 1), Image.Resampling.BOX)
        .tobytes()
    )

    if not any(weights):
        return (0.5, 0.5)

    def score(i):
        region = weights[i : i + span]
        return sum(region) * (1 - 0.22 * (2 * i / free - 1) ** 2) - 0.001 * abs(2 * i - free)

    offset = max(range(free + 1), key=score) / free
    return (offset, 0.5) if horizontal else (0.5, offset)


def template_sizes(preview_only):
    """Read the display ratios and preview sizes shared by both renderers."""
    with (
        ZipFile(base.TEMPLATE) as template,
        ZipFile(BytesIO(template.read(base.LOCK))) as lock,
        ZipFile(BytesIO(template.read("wallpaper"))) as wall,
    ):
        ratios = {Path(n).parent.name for n in lock.namelist() if n.endswith("/manifest.xml")}
        ratios.discard("advance")
        sizes = {
            scaled_name(template.read(n), True)
            for n in template.namelist()
            if n.startswith("picture/") and n.endswith(base.PREVIEWS)
        }
        sizes.update(
            scaled_name(wall.read(n), False)
            for n in wall.namelist()
            if n.endswith("/oppo_default_keyguard_wallpaper.png")
        )
    if preview_only:
        ratios = {"20x9"}
        sizes = set()
    return sorted(ratios), sorted(sizes)


def prepare(work, paths, fonts, smart=False, preview_only=False):
    """Recreate the unshaded album crops used in the original design study."""
    frames = work / "frames"
    frames.mkdir()
    (work / "art").mkdir()
    for filename in FONTS.values():
        shutil.copyfile(fonts / filename, work / filename)
    ratios, sizes = template_sizes(preview_only)
    for index, path in enumerate(paths, 1):
        with Image.open(path) as src:
            photo = ImageOps.exif_transpose(src).convert("RGB")
        for ratio in ratios:
            h, w = map(int, ratio.split("x"))
            size = (1080, round(1080 * h / w))
            center = smart_center(photo, size) if smart else (0.5, 0.5)
            crop = ImageOps.fit(photo, size, Image.Resampling.LANCZOS, centering=center)
            suffix = "" if ratio == "20x9" else "_" + ratio
            name = (
                f"default_lock_wallpaper{suffix}.png"
                if index == 1
                else base.frame_name(ratio, index)
            )
            fmt = "PNG" if index == 1 and not suffix else "JPEG"
            crop.save(frames / name, fmt, quality=92, optimize=True)
    subprocess.run(
        [
            "clang",
            "-O2",
            "-fobjc-arc",
            "-framework",
            "AppKit",
            "-framework",
            "CoreText",
            "-framework",
            "CoreGraphics",
            "-framework",
            "Foundation",
            "-framework",
            "CoreImage",
            Path(__file__).resolve().with_name("render_capsule.m"),
            "-o",
            work / "render",
        ],
        check=True,
        cwd=work,
    )
    return sizes


def package(
    work, title, avoid_lock_icon=False, style="S", inks=CLASSIC_INKS, *, layouts=None
):
    art = work / "art"

    def replace_lock(name, raw):
        if name.endswith("/manifest.xml"):
            ratio = Path(name).parent.name
            ratio = "20x9" if ratio == "advance" else ratio
            if layouts is not None:
                return layouts[ratio]
            return make_layout(ratio, avoid_lock_icon, style, inks)
        if name == "advance/lockInfo.xml":
            root = ET.fromstring(raw)
            root.find("name").text = title
            return base.xml(root)
        if name.startswith("advance/default_lock_wallpaper"):
            return (art / Path(name).name).read_bytes()
        if name == "advance/lunar_flashlight.png":
            return None
        return raw

    def extra():
        for p in sorted(art.glob("lc*")):
            yield "advance/" + p.name, p.read_bytes()
        for name, src in FONTS.items():
            yield "advance/" + name, (work / src).read_bytes()

    def wallpaper(name, raw):
        if name.endswith("/oppo_default_keyguard_wallpaper.png"):
            return (work / (scaled_name(raw, False) + ".jpg")).read_bytes()
        return raw

    def outer(name, raw):
        if name == "themeInfo.xml":
            root = ET.fromstring(base.metadata(raw, title, len(inks)))
            root.find(
                "Description"
            ).text = "三张照片亮屏轮换，大字农历与电量胶囊。仅混搭锁屏，上滑解锁。个人实测包。"
            if layouts is not None:
                root.find("Description").text = (
                    "三张照片亮屏轮换，动态时间、农历与电量。仅混搭锁屏，上滑解锁。个人测试版。"
                )
            elif len(inks) != 3:
                summary = "单张照片" if len(inks) == 1 else f"{len(inks)} 张照片亮屏轮换"
                root.find("Description").text = (
                    summary + "，大字农历与电量胶囊。仅混搭锁屏，上滑解锁。个人实测包。"
                )
            return base.xml(root)
        if name == base.LOCK:
            return base.rewrite(BytesIO(raw), replace_lock, extra())
        if name == "wallpaper":
            return base.rewrite(BytesIO(raw), wallpaper)
        if name.startswith("picture/") and name.endswith(base.PREVIEWS):
            return (work / (scaled_name(raw, True) + ".jpg")).read_bytes()
        return raw

    return base.rewrite(base.TEMPLATE, outer)


def frame_path(index):
    return "default_lock_wallpaper.png" if index == 1 else base.frame_name("20x9", index)


def album_inks(work, count):
    """Pick lunar ink from the actual crop, keeping it stable across screen ratios."""

    inks = []
    for idx in range(1, count + 1):
        with Image.open(work / "frames" / frame_path(idx)) as im:
            light = ImageStat.Stat(im.crop((76, 1780, 1004, 1996)).convert("L")).mean[0]
            inks.append(INK if light >= 130 else "#FFFFFF")
    return tuple(inks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", nargs="+", type=Path, help="Photos in wake order")
    parser.add_argument(
        "--fonts",
        type=Path,
        required=True,
        help="Source Han Sans CN Bold, Heavy and license directory",
    )
    parser.add_argument(
        "--avoid-lock-icon",
        action="store_true",
        help="Reserve space for the MT2110 lock and face indicators",
    )
    parser.add_argument("--title")
    parser.add_argument(
        "--smart-crop", action="store_true", help="Favor detail-rich regions when cropping"
    )
    parser.add_argument(
        "--preview-only", action="store_true", help="Render only the 1080 x 2400 comparison"
    )
    parser.add_argument(
        "--style", choices=[*STYLES, "all"], help="Choose a layout with icon clearance"
    )
    args = parser.parse_args()
    if not args.style and len(args.photos) != 3:
        parser.error("Use --style S for a different album size")
    styles = list(STYLES) if args.style == "all" else [args.style or "S"]
    avoid = bool(args.style or args.avoid_lock_icon)
    prefix = "三景" if len(args.photos) == 3 else f"{len(args.photos)}景"
    title = args.title.strip() if args.title is not None else prefix
    if not title or "/" in title or "\\" in title or not title.isprintable():
        parser.error("Provide a printable theme title without path separators")
    titles = {
        key: title
        if args.title is not None and len(styles) == 1
        else title + (STYLES[key].TITLE if avoid else "稻穗居中")
        for key in styles
    }
    if hashlib.sha256(base.TEMPLATE.read_bytes()).hexdigest() != base.TEMPLATE_SHA:
        parser.error("Expected the original v4 theme export")
    for src in [*args.photos, *(args.fonts / file for file in FONTS.values())]:
        if not src.is_file():
            parser.error(f"Missing input: {src}")
    output = base.BASE / "local-builds"
    output.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        sizes = prepare(work, args.photos, args.fonts, args.smart_crop, args.preview_only)
        inks = album_inks(work, len(args.photos)) if args.style else CLASSIC_INKS
        batch = Path(
            tempfile.mkdtemp(
                prefix=(title if len(styles) > 1 else titles[styles[0]]) + "-", dir=output
            )
        )
        for key, name in titles.items():
            folder = batch / key if len(styles) > 1 else batch
            folder.mkdir(exist_ok=True)
            render_style(work, folder, key, avoid, inks, sizes)
            if not args.preview_only:
                out = folder / (name + "_6.theme")
                write_theme(work, out, name, avoid, key, inks)
                print(out, flush=True)
        page = gallery(batch, titles, len(inks))
        print(page, file=sys.stdout if args.preview_only else sys.stderr)


def render_style(work, folder, style, avoid, inks, sizes):
    flags = "".join("1" if ink == INK else "0" for ink in inks)
    (work / "preview.jpg").unlink(missing_ok=True)
    manifest = make_layout("20x9", avoid, style, inks)
    previews = [
        {"src": frame_path(i), "file": f"photo-{i}.jpg", "layers": sample(manifest, i)}
        for i in range(1, len(inks) + 1)
    ]
    previews.append(
        {"src": frame_path(1), "file": "stress.jpg", "layers": sample(manifest, 1, True)}
    )
    (work / "samples.json").write_text(json.dumps(previews))
    subprocess.run([work / "render", str(int(avoid)), flags, style, *sizes], check=True, cwd=work)
    shutil.copyfile(work / "preview.jpg", folder / "preview.jpg")
    for spec in previews:
        shutil.copyfile(work / spec["file"], folder / spec["file"])


def write_theme(work, out, title, avoid, style, inks, *, layouts=None):
    data = package(work, title, avoid, style, inks, layouts=layouts)
    with ZipFile(BytesIO(data)) as theme:
        if theme.testzip():
            raise ValueError("Invalid theme archive")
        with ZipFile(BytesIO(theme.read(base.LOCK))) as lock:
            if lock.testzip() or len(lock.namelist()) != len(set(lock.namelist())):
                raise ValueError("Invalid lockstyle archive")
    out.write_bytes(data)


if __name__ == "__main__":
    main()
