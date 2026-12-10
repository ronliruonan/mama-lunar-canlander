#!/usr/bin/env python3
"""Audit source and an unchanged official export; does not certify runtime support."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
report = {"scope": "static structure only; no runtime, readability or license certification"}
sources = []
for path in sorted((ROOT / "source").glob("lunar-only-*/layout/layout.xml")):
    root = ET.parse(path).getroot()
    lunar = root.findall(".//LunarView")
    assert root.tag == "GroupLayout" and len(lunar) == 1
    assert {node.tag for node in root.iter()} == {"GroupLayout", "LunarView"}
    assert not any(node.text and node.text.strip() for node in root.iter())
    assert "text" not in lunar[0].attrib and "format" not in lunar[0].attrib
    assert lunar[0].get("supportVisiableLunar") == "true"
    assert lunar[0].get("linearGradientColors") == "#FFFFFF|#FFFFFF"
    sources.append({"path": str(path.relative_to(ROOT)), "textSize": lunar[0].get("textSize"),
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
assert {item["textSize"] for item in sources} == {"14", "36", "48"}
report["source_candidates"] = sources
exports = []
for path in sorted((ROOT / "exports").glob("*.zip")):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {"aod_info.xml", "layout/layout.xml", "layout/background.png",
                                         "previewPics/preview_1.jpg", "thumbnailPics/thumnail_1.jpg"}
        info = ET.fromstring(archive.read("aod_info.xml"))
        layout = ET.fromstring(archive.read("layout/layout.xml"))
        lunar = layout.findall(".//LunarView")
        assert len(lunar) == 1
        assert archive.read("layout/background.png") == (ROOT / "source/original-rule.png").read_bytes()
        exports.append({"path": str(path.relative_to(ROOT)),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "bytes": path.stat().st_size, "author": info.findtext("author"),
                        "packageName": info.findtext("packageName"),
                        "engineInfo": [node.attrib for node in info.findall("engineInfo/item")],
                        "lunar": lunar[0].attrib,
                        "visible_views": [node.tag for node in layout.iter()
                                          if node.get("visibility") == "visiable"],
                        "background_matches_original_source": True})
assert len(exports) == 1
report["official_exports"] = exports
out = ROOT / "evidence/2026-10-13/static-audit.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(report, ensure_ascii=False, indent=2))
