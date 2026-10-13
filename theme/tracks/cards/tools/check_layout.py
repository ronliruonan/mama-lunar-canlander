"""Host font fit checks at documented reference sizes; not an OPPO renderer test."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def luminance(rgb):
    channels = [v / 255 for v in rgb]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
    return sum(v * w for v, w in zip(linear, [.2126, .7152, .0722]))


def check():
    results = []
    for size, width, height in [("w2_h2", 474, 474), ("w4_h2", 984, 474), ("w4_h4", 984, 984)]:
        root = ET.parse(ROOT / "source/theme-widget" / size / "widget1/manifest.xml").getroot()
        months, days = [[item.get("value") for item in a.findall("Items/Item")] for a in root.findall("VarArray")]
        date_size = int(next(t for t in root.findall("Text") if t.get("textExp")).get("size"))
        font = ImageFont.truetype(FONT, date_size)
        strings = [prefix + m + d for prefix in ["", "闰"] for m in months for d in days] if size == "w4_h2" else [prefix + m for prefix in ["", "闰"] for m in months] + days
        box_width = width * (.84 if size == "w4_h2" else .8)
        box_height = height * (.40 if size == "w4_h2" else .28)
        def bounds(s):
            x0, y0, x1, y1 = font.getbbox(s)
            return max(font.getlength(s), x1 - x0), y1 - y0
        widest = max(strings, key=lambda s: bounds(s)[0])
        measured_width, _ = bounds(widest)
        measured_height = max(bounds(s)[1] for s in strings)
        assert measured_width <= box_width and measured_height <= box_height, size
        results.append({"size": size, "reference_px": [width, height], "font_px": date_size,
                        "checked_strings": len(strings), "widest_string": widest,
                        "max_glyph_px": [measured_width, measured_height], "text_box_px": [box_width, box_height], "fit": "pass"})
    contrast = (luminance([244,235,221]) + .05) / (luminance([23,61,51]) + .05)
    assert contrast >= 7
    return {"renderer": "Pillow with host STHeiti Medium; font is not bundled", "contrast_ratio": round(contrast,2), "layouts": results,
            "limits": "Reference sizes only. OPPO font metrics, bold, baseline, rounded clipping, launcher layouts and system font scaling require device validation."}


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
