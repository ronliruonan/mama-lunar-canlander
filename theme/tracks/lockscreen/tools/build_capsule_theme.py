"""Build photo lock screens with a live lunar calendar and battery on macOS."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import build_photo_theme as base
from capsule_layout import CLASSIC_INKS, INK, make_layout
from capsule_preview import sample
from capsule_styles import STYLES
from PIL import Image, ImageOps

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


def prepare(work, paths, fonts):
    """Recreate the unshaded album crops used in the original design study."""
    frames = work / "frames"
    frames.mkdir()
    (work / "art").mkdir()
    for filename in FONTS.values():
        shutil.copyfile(fonts / filename, work / filename)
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
    for index, path in enumerate(paths, 1):
        with Image.open(path) as src:
            photo = ImageOps.exif_transpose(src).convert("RGB")
        for ratio in sorted(ratios):
            h, w = map(int, ratio.split("x"))
            crop = ImageOps.fit(photo, (1080, round(1080 * h / w)), Image.Resampling.LANCZOS)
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
    return sorted(sizes)


def package(work, title, avoid_lock_icon=False, style="S", inks=CLASSIC_INKS):
    art = work / "art"

    def replace_lock(name, raw):
        if name.endswith("/manifest.xml"):
            ratio = Path(name).parent.name
            return make_layout(
                "20x9" if ratio == "advance" else ratio, avoid_lock_icon, style, inks
            )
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
            if len(inks) != 3:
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
    from PIL import ImageStat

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
    parser.add_argument("--style", choices=list(STYLES), help="Choose a layout with icon clearance")
    args = parser.parse_args()
    if not args.style and len(args.photos) != 3:
        parser.error("Use --style S for a different album size")
    style = args.style or "S"
    avoid = bool(args.style or args.avoid_lock_icon)
    prefix = "三景" if len(args.photos) == 3 else f"{len(args.photos)}景"
    default_title = prefix + STYLES[style].TITLE if avoid else "三景稻穗居中"
    title = default_title if args.title is None else args.title.strip()
    if not title or "/" in title or "\\" in title or not title.isprintable():
        parser.error("Provide a printable theme title without path separators")
    if hashlib.sha256(base.TEMPLATE.read_bytes()).hexdigest() != base.TEMPLATE_SHA:
        parser.error("Expected the original v4 theme export")
    for src in [*args.photos, *(args.fonts / file for file in FONTS.values())]:
        if not src.is_file():
            parser.error(f"Missing input: {src}")
    output = base.BASE / "local-builds"
    output.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        sizes = prepare(work, args.photos, args.fonts)
        inks = album_inks(work, len(args.photos)) if args.style else CLASSIC_INKS
        flags = "".join("1" if ink == INK else "0" for ink in inks)
        manifest = make_layout("20x9", avoid, style, inks)
        previews = [
            {"src": frame_path(i), "file": f"photo-{i}.jpg", "layers": sample(manifest, i)}
            for i in range(1, len(inks) + 1)
        ]
        previews.append(
            {"src": frame_path(1), "file": "stress.jpg", "layers": sample(manifest, 1, True)}
        )
        (work / "samples.json").write_text(json.dumps(previews))
        subprocess.run(
            [work / "render", str(int(avoid)), flags, style, *sizes], check=True, cwd=work
        )
        data = package(work, title, avoid, style, inks)
        with ZipFile(BytesIO(data)) as theme:
            if theme.testzip():
                raise ValueError("Invalid theme archive")
            with ZipFile(BytesIO(theme.read(base.LOCK))) as lock:
                if lock.testzip() or len(lock.namelist()) != len(set(lock.namelist())):
                    raise ValueError("Invalid lockstyle archive")
        folder = Path(tempfile.mkdtemp(prefix=title + "-", dir=output))
        out = folder / (title + "_6.theme")
        shutil.copyfile(work / "preview.jpg", folder / "preview.jpg")
        for spec in previews:
            shutil.copyfile(work / spec["file"], folder / spec["file"])
        out.write_bytes(data)
        print(out)


if __name__ == "__main__":
    main()
