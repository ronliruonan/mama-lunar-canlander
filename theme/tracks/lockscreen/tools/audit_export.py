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


def audit_album(lock, names, count, only_20x9=False):
    """Check actual XML, simulate its bounded counter and decode referenced assets."""
    from PIL import Image

    assert count >= 2
    assert len(lock.namelist()) == len(set(lock.namelist()))
    checked = set()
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
        assert bg.attrib == {"src": "default_lock_wallpaper.png", "visibility": "1"}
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
                      if "lc_album" in node.get("visibility", "")}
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
                    assert frame.size == ((1080, round(1080 * h / w)) if active else (1080, 2400))
                    assert not frame.getexif()
                checked.add(asset)
    if only_20x9:
        assert len(checked) == count
        assert not any(n.startswith("advance/default_lock_wallpaper_") for n in lock.namelist())
    return {"frames": len(checked), "photos": count, "host_cycles": 2,
            "only_20x9": only_20x9,
            "resume_on_device": "not tested by this script"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--album-count", type=int, help="Expected photos per wake cycle (requires Pillow)")
    parser.add_argument("--only-20x9", action="store_true", help="Expect a single 1080x2400 album set")
    parser.add_argument("--interaction", action="store_true",
                        help="Check the no-horizontal-navigation interaction candidate")
    parser.add_argument("--flashlight", action="store_true",
                        help="Also check the original flashlight asset and explicit on/off commands")
    args = parser.parse_args()
    if args.only_20x9 and args.album_count is None:
        parser.error("--only-20x9 requires --album-count")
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
                result["album"] = audit_album(lock, names, args.album_count, args.only_20x9)
            for name in names:
                xml = lock.read(name)
                root = ET.fromstring(xml)
                assert b"NNNN" not in xml
                arrays = root.findall("VarArray")
                assert len(arrays) == 2
                months = [n.get("value") for n in arrays[0].findall("Items/Item")]
                days = [n.get("value") for n in arrays[1].findall("Items/Item")]
                assert len(months) == 12 and len(days) == 30
                assert arrays[0].find("Vars/Var").get("index") == "#month_lunar-1"
                assert arrays[1].find("Vars/Var").get("index") == "#date_lunar-1"
                date = next(n for n in root.findall("Text") if "@lc_month_text" in n.get("textExp", ""))
                assert date.get("textExp") == "ifelse(#month_lunar_leap,'闰','')+@lc_month_text+@lc_day_text"
                clocks = {n.get("format"): n.get("visibility") for n in root.findall("DateTime")}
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
