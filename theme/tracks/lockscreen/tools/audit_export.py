#!/usr/bin/env python3
"""Read-only structural audit. Fixtures do not execute the OPPO engine."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile


def archive(data, path):
    result = {"path": path, "crc_error": None, "xml_errors": [], "nested": []}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        result["crc_error"] = z.testzip()
        for name in z.namelist():
            if name.endswith("/"):
                continue
            raw = z.read(name)
            if name.endswith(".xml"):
                try:
                    ET.fromstring(raw)
                except ET.ParseError as error:
                    result["xml_errors"].append({"file": name, "error": str(error)})
            if zipfile.is_zipfile(io.BytesIO(raw)):
                result["nested"].append(archive(raw, name))
    assert result["crc_error"] is None and not result["xml_errors"], result
    return result


def check_edges(root):
    """Validate and remove only the offset copies before checking live text."""
    from smart_colors import LIGHT, DARK
    pending = []
    for node in list(root):
        if node.tag not in ("DateTime", "Text"):
            continue
        if "shadow" not in node.attrib:
            pending.append(node)
            continue
        big = int(node.get("size")) > 100
        reverse = {LIGHT: "#10151C", DARK: "#FFFFFF"}[node.get("color")]
        assert node.get("shadow") == f"{5 if big else 3}.0|0|1|{reverse}"
        assert re.fullmatch(r"#screen_height\*0\.\d+", node.get("y"))
        if pending:
            d = 2 if big else 1
            assert len(pending) == 4
            for back, (dx, dy) in zip(pending, [(-d,-d), (-d,d), (d,-d), (d,d)]):
                expected = dict(node.attrib)
                del expected["shadow"]
                expected.update(x=str(int(node.get("x"))+dx), y=node.get("y")+f"{dy:+d}", color=reverse)
                assert back.tag == node.tag and back.attrib == expected
                root.remove(back)
            pending.clear()
    assert not pending


def smart_inks(root, count, natural=False):
    """Verify the visibility permutations for both clock formats and all frames."""
    from smart_colors import ROWS, DARK, LIGHT

    inks = [{} for _ in range(count)]
    checks = [
        ("clock", "DateTime[@format='HH:mm']", "#time_format"),
        ("clock", "DateTime[@format='hh:mm']", "not(#time_format)"),
        ("clock", "Text[@size='42']", "not(#time_format)"),
        ("solar", "DateTime[@format='yyyy年M月d日 EEEE']", None),
        ("label", "Text[@text='农历']", None),
        ("lunar", "Text[@size='146']", None),
    ]
    for role, query, original in checks:
        nodes = root.findall(query)
        assert len(nodes) in ((count,) if natural else (1, count)), query
        for i, palette in enumerate(inks):
            node = nodes[0] if len(nodes) == 1 else nodes[i]
            visibility = original
            if len(nodes) > 1:
                active = f"eq(#lc_album,{i+1})" if i else "le(#lc_album,1)"
                visibility = f"{active}*{original}" if original else active
            assert node.get("visibility") == visibility
            if not natural:
                assert node.get("y") == f"#screen_height*{ROWS[role][0]}"
            assert palette.setdefault(role, node.get("color")) == node.get("color")
            if role == "lunar":
                assert node.get("textExp") == "ifelse(#month_lunar_leap,'闰','')+@lc_month_text+@lc_day_text"
    for i, palette in enumerate(inks, 1):
        palette["index"] = root.find(f"Text[@text='{i} / {count}']").get("color")
        assert set(palette.values()) <= {LIGHT, DARK}
    assert root.find(f"Text[@text='– / {count}']").get("color") == inks[0]["index"]
    return inks


def audit_album(lock, names, count, only_20x9=False, smart=False, natural=False):
    """Check actual XML, simulate its bounded counter and decode referenced assets."""
    from PIL import Image

    assert count >= 2
    assert len(lock.namelist()) == len(set(lock.namelist()))
    checked = set()
    measurements = {}
    plans = {}
    smart = smart or natural
    for name in names:
        root = ET.fromstring(lock.read(name))
        cursor = root.find("Var[@name='lc_album']")
        assert cursor is not None and cursor.get("persist") == "true"
        assert cursor.get("expression") is None
        triggers = root.findall("ExternalCommands/Trigger")
        assert len(triggers) == 1 and triggers[0].get("action") == "resume"
        commands = root.findall(".//VariableCommand")
        assert len(commands) == 1 and commands[0] in triggers[0]
        cmd = commands[0]
        assert cmd.get("name") == "lc_album" and cmd.get("persist") == "true"
        match = re.fullmatch(r"ifelse\(ge\(#lc_album,(\d+)\),1,#lc_album\+1\)", cmd.get("expression", ""))
        assert match and int(match[1]) == count
        bg = root.find("Wallpaper")
        ratio = name.split("/")[1] if not only_20x9 and name.count("/") == 2 else "20x9"
        suffix = f"_{ratio}" if smart and ratio != "20x9" else ""
        assert bg.attrib == {"src": f"default_lock_wallpaper{suffix}.png", "visibility": "1"}
        if natural:
            from natural_text import plan
            from build_photo_theme import layout
            filenames = [bg.get("src")] + [n.get("src") for n in root.findall("Image")]
            for filename in filenames:
                if filename not in plans:
                    with Image.open(io.BytesIO(lock.read("advance/" + filename))) as photo:
                        plans[filename] = plan(photo)
            # Recompute the positions from the actual crop and verify every
            # foreground and outline uses the same frame and clock conditions.
            assert lock.read(name) == layout(count, ratio, [plans[f] for f in filenames])
            check_edges(root)
        if smart:
            from smart_colors import contrast
            palettes = smart_inks(root, count, natural)
        assert root[0] is bg
        h, w = map(int, ratio.split("x"))
        layers = root.findall("Image")
        assert len(layers) == count - 1
        for index, layer in enumerate(layers, 2):
            assert list(root).index(layer) < list(root).index(root.find("DateTime"))
            assert layer.attrib == dict(src=f"lcphoto{index}r{ratio}.jpg",
                                        x="0", y="0", w="#screen_width", h="#screen_height",
                                        visibility=f"eq(#lc_album,{index})")
        indicators = {node.get("visibility"): node.get("text") for node in root.findall("Text")
                      if node.get("size") == "36" and "lc_album" in node.get("visibility", "")}
        assert indicators == {f"eq(#lc_album,{i})": f"{i or '–'} / {count}" for i in range(count + 1)}
        state = 0
        for i in range(2 * count + 1):
            state = 1 if state >= int(match[1]) else state + 1
            assert state == i % count + 1
            active = [layer for layer in layers if layer.get("visibility") == f"eq(#lc_album,{state})"]
            assert len(active) == int(state > 1)
            asset = "advance/" + (active[0] if active else bg).get("src")
            if asset not in checked:
                with Image.open(io.BytesIO(lock.read(asset))) as frame:
                    frame.load()
                    assert frame.size == ((1080, round(1080 * h / w)) if active or smart else (1080, 2400))
                    assert not frame.getexif()
                    if smart and not natural:
                        values = {role: float(contrast(frame, role, ink).min())
                                  for role, ink in palettes[state-1].items()}
                        assert min(values.values()) >= 4.5, (asset, values)
                        measurements[asset] = values
                checked.add(asset)
    if only_20x9:
        assert len(checked) == count
        assert not any(n.startswith("advance/default_lock_wallpaper_") for n in lock.namelist())
    return {"frames": len(checked), "photos": count, "host_cycles": 2,
            "text_plans": plans or None,
            "estimated_region_contrast": measurements or None,
            "only_20x9": only_20x9,
            "resume_on_device": "not tested by this script"}


def lunar_values(root):
    """Read normal month/day labels or the vertical calendar and its day stamp."""
    arrays = root.findall("VarArray")
    assert len(arrays) in (2, 3)
    variables = [a.find("Vars/Var") for a in arrays]
    assert variables[0].get("index") == "#month_lunar-1"
    assert all(var.get("index") == "#date_lunar-1" for var in variables[1:])
    values = [[n.get("value") for n in a.findall("Items/Item")] for a in arrays]
    assert len(values[0]) == 12 and all(len(row) == 30 for row in values[1:])
    if len(arrays) == 2:
        date = next(n for n in root.findall("Text") if "@lc_month_text" in n.get("textExp", ""))
        assert date.get("textExp") == "ifelse(#month_lunar_leap,'闰','')+@lc_month_text+@lc_day_text"
        return values[0], values[1]

    assert [v.get("name") for v in variables] == ["lc_mon", "lc_ten", "lc_unit"]
    chars = ["@lc_mon", "月", "@lc_ten", "@lc_unit"]
    column = root.findall("Text[@x='540']")
    for leap in (0, 1):
        row = [n.get("textExp") or n.get("text") for n in column
               if n.get("visibility") == f"eq(#month_lunar_leap,{leap})"]
        assert row == (["闰"] if leap else []) + chars
    stamp = root.findall("Text[@x='879']")
    assert [n.get("textExp") for n in stamp] == chars[-2:]
    assert all(n.get("visibility") is None for n in stamp)
    return [m + "月" for m in values[0]], [a + b for a, b in zip(values[1], values[2])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--album-count", type=int, help="Expected photos per wake cycle (requires Pillow)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--natural", action="store_true", help="Verify adaptive positions, shadows and outlines")
    modes.add_argument("--smart-colors", action="store_true", help="Verify per-photo text and contrast")
    parser.add_argument("--only-20x9", action="store_true", help="Expect a single 1080x2400 album set")
    parser.add_argument("--interaction", action="store_true",
                        help="Check the no-horizontal-navigation interaction candidate")
    parser.add_argument("--flashlight", action="store_true",
                        help="Also check the original flashlight asset and explicit on/off commands")
    args = parser.parse_args()
    if (args.only_20x9 or args.smart_colors or args.natural) and args.album_count is None:
        parser.error("Album options require --album-count")
    raw = args.package.read_bytes()
    result = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
              "structure": archive(raw, args.package.name), "manifests": []}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        info = ET.fromstring(z.read("themeInfo.xml"))
        result["identity"] = {n.tag: n.text for n in info}
        with zipfile.ZipFile(io.BytesIO(z.read("lockscreen/lockstyle"))) as lock:
            names = [n for n in lock.namelist() if n.endswith("manifest.xml")]
            assert len(names) == 12, names
            if args.album_count is not None:
                result["album"] = audit_album(lock, names, args.album_count, args.only_20x9,
                                              args.smart_colors, args.natural)
            for name in names:
                xml = lock.read(name)
                root = ET.fromstring(xml)
                assert b"NNNN" not in xml
                months, days = lunar_values(root)
                if not (args.smart_colors or args.natural):
                    clocks = {n.get("format"): n.get("visibility") for n in root.findall("DateTime")}
                    if "mm" in clocks:
                        assert clocks["mm"] is None
                        assert clocks["HH"] == "#time_format"
                        assert clocks["hh"] == "not(#time_format)"
                        assert "HH:mm" not in clocks and "hh:mm" not in clocks
                    else:
                        assert clocks["HH:mm"] == "#time_format"
                        assert clocks["hh:mm"] == "not(#time_format)"
                if args.interaction:
                    support = root.findall("SupportPictorialButton")
                    assert len(support) == 1 and support[0].get("visibility") == "0", name
                    assert not root.findall(".//IntentCommand"), name
                    assert not root.findall(".//Intent"), name
                    unlocker = root.find("Unlocker")
                    assert unlocker is not None, name
                    assert unlocker.find("StartPoint").get("y") == (
                        "ifelse(lt(#touch_begin_y,#screen_height-300),#touch_begin_y,-1)"), name
                    assert unlocker.find("EndPoint").get("y") == (
                        "ifelse(gt(-#unlocker.move_y,450)*lt(abs(#touch_x-#touch_begin_x),180),#touch_y,-1)"), name
                if args.flashlight:
                    button = root.find("Button[@name='lc_torch_button']")
                    assert button is not None, name
                    commands = button.findall("Triggers/Trigger[@action='up']/ExternCommand")
                    assert [c.get("command") for c in commands] == ["openFlashlight"], name
                    off_button = root.find("Button[@name='lc_torch_off_button']")
                    assert off_button is not None, name
                    commands += off_button.findall("Triggers/Trigger[@action='up']/ExternCommand")
                    assert [c.get("command") for c in commands] == ["openFlashlight", "closeFlashlight"], name
                    assert all("lt(abs(#touch_x-#touch_begin_x),60)" in c.get("condition", "") for c in commands), name
                    assert not root.findall("VariableBinders"), name
                    assert "advance/lunar_flashlight.png" in lock.namelist(), name
                fixtures = [(9, 4, 0, "九月初四"), (8, 29, 0, "八月廿九"),
                            (9, 1, 0, "九月初一"), (6, 1, 1, "闰六月初一"),
                            (6, 30, 0, "六月三十"), (12, 30, 0, "腊月三十")]
                for month, day, leap, expected in fixtures:
                    assert ("闰" if leap else "") + months[month-1] + days[day-1] == expected
                result["manifests"].append({"file": name, "host_string_fixtures": "pass",
                                             "engine_validation": "not performed by this script"})
    result["release_gaps"] = [key for key in ("LockscreenDescription", "IconsDescription")
                              if not result["identity"].get(key)]
    if args.interaction:
        result["interaction_structure"] = "pass; device behavior requires separate testing"
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
