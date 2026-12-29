"""用三张照片重建已在一加 MT2110 上测试的锁屏，默认生成全部八款。"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import build_capsule_theme as capsule
import build_photo_theme as base
from capsule_gallery import gallery
from verified import layout

ASSETS = base.BASE / "inputs/verified"
FONTS = ASSETS / "fonts"
TITLES = {
    **{key: "三景" + capsule.STYLES[key].TITLE for key in ("S", "B", "C", "D")},
    "01": "朝夕01天光",
    "05": "朝夕05雾窗",
    "E": "MuseE撕历巨字",
    "H": "MuseH照片毛玻璃",
}


def render_canvas(work, folder, key, photos, preview_only):
    art = work / "art"
    art.mkdir()
    for file in capsule.FONTS.values():
        shutil.copyfile(FONTS / file, work / file)
    if key in ("01", "05"):
        shutil.copyfile(ASSETS / f"clock-{key}.ttf", art / "lc_clock.ttf")
    if key == "E":
        shutil.copyfile(FONTS / "MaShanZheng-Regular.ttf", art / "lc_brush.ttf")
        shutil.copyfile(FONTS / "OFL-MaShanZheng.txt", art / "lc_brush_OFL.txt")

    ratios, sizes = capsule.template_sizes(preview_only)
    frames = []
    layouts = {}
    for ratio in ratios:
        layouts[ratio], shift = layout.make(key, ratio)
        suffix = "" if ratio == "20x9" else "_" + ratio
        for i in range(1, 4):
            file = (
                f"default_lock_wallpaper{suffix}.png"
                if i == 1
                else base.frame_name(ratio, i)
            )
            frames.append(
                {
                    "height": layout.height(ratio),
                    "shift": shift,
                    "index": i - 1,
                    "file": file,
                }
            )
    spec = {
        "style": key,
        "previewOnly": preview_only,
        "frames": frames,
        "scales": sizes,
        "normal": layout.sample(layouts["20x9"], False),
        "stress": layout.sample(layouts["20x9"], True),
    }
    (work / "data.json").write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run(
        ["node", Path(layout.__file__).with_name("render.cjs"), *photos],
        cwd=work,
        check=True,
    )
    for name in ("photo-1.jpg", "photo-2.jpg", "photo-3.jpg", "stress.jpg"):
        shutil.copyfile(work / name, folder / name)
    shutil.copyfile(work / "photo-1.jpg", folder / "preview.jpg")
    return layouts


def build(photos, titles, preview_only):
    output = base.BASE / "local-builds"
    output.mkdir(mode=0o700, exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="三景实测款-", dir=output))
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        classic = Path(tmp) / "classic"
        for key, title in titles.items():
            folder = batch / key if len(titles) > 1 else batch
            folder.mkdir(exist_ok=True)
            if key in capsule.STYLES:
                # Share the original center crops, per-photo ink choices and native renderer.
                work = classic
                if not classic.exists():
                    classic.mkdir()
                    sizes = capsule.prepare(
                        classic, photos, FONTS, preview_only=preview_only
                    )
                    classic_inks = capsule.album_inks(classic, len(photos))
                inks = classic_inks
                capsule.render_style(work, folder, key, True, inks, sizes)
                layouts = None
            else:
                work = Path(tmp) / key
                work.mkdir()
                layouts = render_canvas(work, folder, key, photos, preview_only)
                inks = (
                    capsule.CLASSIC_INKS
                )  # Only the album length is used for supplied layouts.
            if not preview_only:
                path = folder / (title + "_6.theme")
                capsule.write_theme(work, path, title, True, key, inks, layouts=layouts)
                print(path, flush=True)
    return gallery(batch, titles, len(photos))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "photos", nargs=3, type=Path, help="按亮屏顺序提供三张 JPG 或 PNG"
    )
    parser.add_argument("--style", choices=["all", *TITLES], default="all")
    parser.add_argument("--prefix", default="", help="新相册请用独立前缀，区分主题身份")
    parser.add_argument("--preview-only", action="store_true", help="只生成本地预览")
    args = parser.parse_args()
    if not args.prefix.isprintable() or any(c in args.prefix for c in "/\\"):
        parser.error("前缀不能包含路径分隔符或控制字符")
    photos = [p.resolve() for p in args.photos]
    for photo in photos:
        if not photo.is_file():
            parser.error(f"找不到照片 {photo}")
    if hashlib.sha256(base.TEMPLATE.read_bytes()).hexdigest() != base.TEMPLATE_SHA:
        parser.error("请使用原始的 v4 主题母包")
    keys = TITLES if args.style == "all" else [args.style]
    titles = {key: args.prefix.strip() + TITLES[key] for key in keys}
    page = build(photos, titles, args.preview_only)
    print(page, file=sys.stdout if args.preview_only else sys.stderr)


if __name__ == "__main__":
    main()
