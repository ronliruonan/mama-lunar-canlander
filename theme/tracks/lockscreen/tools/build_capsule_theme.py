"""Build the centered three-photo lockscreen with a live battery capsule on macOS."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import build_photo_theme as base
from PIL import Image, ImageOps

FONTS = {
    "lc_bold.otf": "SourceHanSansCN-Bold.otf",
    "lc_heavy.otf": "SourceHanSansCN-Heavy.otf",
    "OFL.txt": "LICENSE-SourceHanSans.txt",
}
INK = "#101D27"
HEAVY = "lc_heavy.otf"
BOLD = "lc_bold.otf"


def header_shift(height):
    # The face indicator ends near y=235 on MT2110. Keep the top of the
    # numerals around y=270, even on shorter 1080-wide layout variants.
    return max(120, 270 - height // 16)


def make_layout(ratio, avoid_lock_icon=False):
    r = ET.fromstring(base.layout(3, ratio))
    if ratio != "20x9":
        r.find("Wallpaper").set("src", f"default_lock_wallpaper_{ratio}.png")
    lunar = next(
        n.get("textExp") for n in r.findall("Text") if "@lc_month_text" in n.get("textExp", "")
    )
    for n in list(r):
        if n.tag in ("DateTime", "Text"):
            r.remove(n)
    last = r.find("SupportPictorialButton")
    r.remove(last)
    height = round(1080 * int(ratio.split("x")[0]) / int(ratio.split("x")[1]))
    scale = min(1, height / 2400)
    shift = header_shift(height) * 2400 / height if avoid_lock_icon else 0
    date_shift = shift + 10 * 2400 / height if avoid_lock_icon else 0

    def cy(y):
        return f"#screen_height*{y / 2400:.8f}"

    def txt(x, y, size, color=INK, align="center", font=HEAVY, show=None, fmt=None, expr=None):
        a = {
            "x": str(x),
            "y": cy(y),
            "size": str(round(size * scale)),
            "align": align,
            "alignV": "center",
            "color": color,
            "typeface": font,
        }
        if show:
            a["visibility"] = show
        if fmt:
            a["format"] = fmt
        else:
            a["textExp"] = expr
        return ET.SubElement(r, "DateTime" if fmt else "Text", a)

    def img(name, x, y, w, h, show=None):
        a = {
            "src": "lc_" + name + ".png",
            "x": str(x),
            "y": cy(y) + "-" + str(h // 2),
            "w": str(w),
            "h": str(h),
        }
        if show:
            a["visibility"] = show
        ET.SubElement(r, "Image", a)

    # Give localized weekday names their own full-width row.
    txt(540, 246 + shift, 256, show="#time_format", fmt="HH:mm")
    txt(540, 246 + shift, 256, show="not(#time_format)", fmt="hh:mm")
    txt(969, 293 + shift, 44, show="not(#time_format)", expr="ifelse(#ampm,'下午','上午')")
    txt(540, 411 + shift, 104, "#A3201B", fmt="EEEE")
    txt(540, 510 + date_shift, 68, font=BOLD, fmt="yyyy年M月d日")
    img("grain", 270, 1640, 540, 100)
    for visible, color in [("le(#lc_album,2)", "#FFFFFF"), ("eq(#lc_album,3)", INK)]:
        for leap, size in [(0, 220), (1, 184)]:
            txt(540, 1888, size, color, show=f"{visible}*eq(#month_lunar_leap,{leap})", expr=lunar)
    # Local style numbers: 0 normal, 1 low, 2 charging, 3 full.
    # Prefer OS charging/full states even at <20%. Ignore unavailable data.
    ET.SubElement(
        r,
        "Var",
        name="lc_power",
        type="number",
        expression="ifelse(eq(#battery_state,3),3,eq(#battery_state,1),2,lt(#battery_level,20),1,0)",
    )
    battery_y = 618 + date_shift
    for st, w, variant in [
        (0, 298, "lt"),
        (0, 338, "eq"),
        (1, 458, None),
        (2, 458, "lt"),
        (2, 498, "eq"),
        (3, 498, None),
    ]:
        show = f"ge(#battery_level,1)*le(#battery_level,100)*eq(#lc_power,{st})"
        if variant:
            show += f"*{variant}(#battery_level,100)"
        x = (1080 - w) // 2
        img(f"b{st}w{w}", x, battery_y, w, 100, show)
        img(f"fill{st}", x + 36, battery_y, "max(1,round(#battery_level*0.6))", 28, show)
        if st:
            img(f"mark{st}", x + 28, battery_y, 84, 44, show)
        txt(
            671 if st else 591,
            battery_y,
            68,
            "#FFFFFF",
            "center",
            BOLD,
            show,
            expr="int(#battery_level)+'%'",
        )
    r.append(last)
    ET.indent(r)
    return base.xml(r)


def scaled_name(raw, preview):
    with Image.open(BytesIO(raw)) as im:
        if im.format != "JPEG":
            raise ValueError("Unexpected template image format")
        return f"{int(preview)}-{im.width}x{im.height}"


def prepare(work, paths, fonts, avoid_lock_icon=False):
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
    subprocess.run(
        [work / "render", str(int(avoid_lock_icon)), *sorted(sizes)], check=True, cwd=work
    )


def package(work, title, avoid_lock_icon=False):
    art = work / "art"

    def replace_lock(name, raw):
        if name.endswith("/manifest.xml"):
            ratio = Path(name).parent.name
            return make_layout("20x9" if ratio == "advance" else ratio, avoid_lock_icon)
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
            root = ET.fromstring(base.metadata(raw, title, 3))
            root.find(
                "Description"
            ).text = "三张照片亮屏轮换，大字农历与电量胶囊。仅混搭锁屏，上滑解锁。个人实测包。"
            return base.xml(root)
        if name == base.LOCK:
            return base.rewrite(BytesIO(raw), replace_lock, extra())
        if name == "wallpaper":
            return base.rewrite(BytesIO(raw), wallpaper)
        if name.startswith("picture/") and name.endswith(base.PREVIEWS):
            return (work / (scaled_name(raw, True) + ".jpg")).read_bytes()
        return raw

    return base.rewrite(base.TEMPLATE, outer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", nargs=3, type=Path, help="Three photos in wake order")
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
    args = parser.parse_args()
    default_title = "三景稻穗留顶" if args.avoid_lock_icon else "三景稻穗居中"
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
        prepare(work, args.photos, args.fonts, args.avoid_lock_icon)
        data = package(work, title, args.avoid_lock_icon)
        with ZipFile(BytesIO(data)) as theme:
            if theme.testzip():
                raise ValueError("Invalid theme archive")
            with ZipFile(BytesIO(theme.read(base.LOCK))) as lock:
                if lock.testzip() or len(lock.namelist()) != len(set(lock.namelist())):
                    raise ValueError("Invalid lockstyle archive")
        folder = Path(tempfile.mkdtemp(prefix=title + "-", dir=output))
        out = folder / (title + "_6.theme")
        shutil.copyfile(work / "preview.jpg", folder / "preview.jpg")
        out.write_bytes(data)
        print(out)


if __name__ == "__main__":
    main()
