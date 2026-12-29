"""Run with python3 -m unittest discover -s theme/tracks/lockscreen/tools."""

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

from build_capsule_theme import smart_center
from capsule_gallery import gallery
from capsule_layout import INK, make_layout
from capsule_preview import expr, sample
from capsule_styles import STYLES
from PIL import Image


class StyleTest(unittest.TestCase):
    def test_cycle_and_lunar(self):
        for style in STYLES:
            for count in (1, 2, 3, 5):
                for ratio in ("16x9", "20x9", "7x3"):
                    with self.subTest(style=style, count=count, ratio=ratio):
                        inks = tuple(INK if i % 2 else "#FFFFFF" for i in range(count))
                        raw = make_layout(ratio, True, style, inks)
                        root = ET.fromstring(raw)
                        command = root.find("ExternalCommands/Trigger/VariableCommand")
                        self.assertEqual(command is None, count == 1)
                        frames = [
                            n for n in root.findall("Image") if n.get("src").startswith("lcphoto")
                        ]
                        ctx = {"lc_album": 0}
                        for i in [*range(1, count + 1), 1]:
                            if command is not None:
                                ctx["lc_album"] = expr(command.get("expression"))(ctx)
                                self.assertEqual(ctx["lc_album"], i)
                            visible = [
                                n.get("src") for n in frames if expr(n.get("visibility"))(ctx)
                            ]
                            self.assertEqual(visible, [] if i == 1 else [f"lcphoto{i}r{ratio}.jpg"])
                            for stress in (False, True):
                                layers = sample(raw, i, stress)
                                texts = [v["text"] for v in layers if "text" in v]
                                self.assertEqual(texts.count("上午"), int(stress))
                                self.assertIn("100%" if stress else "78%", texts)
                                self.assertIn("Wednesday" if stress else "星期二", texts)
                                lunar = [
                                    v for v in layers if v.get("text") in ("闰六月廿九", "冬月廿一")
                                ]
                                self.assertEqual(len(lunar), 1)
                                if style == "S":
                                    self.assertEqual(lunar[0]["ink"], int(inks[i - 1][1:], 16))

    def test_crop_axis(self):
        scene = Image.new("L", (180, 90))
        for x in range(148, 174, 4):
            scene.paste(255, (x, 10, x + 2, 80))
        x, y = smart_center(scene, (1080, 2400))
        self.assertGreater(x, 0.75)
        self.assertEqual(y, 0.5)
        x, y = smart_center(scene.transpose(Image.Transpose.TRANSPOSE), (2400, 1080))
        self.assertEqual(x, 0.5)
        self.assertGreater(y, 0.75)
        self.assertEqual(smart_center(Image.new("L", (1, 1)), (1080, 2400)), (0.5, 0.5))

    def test_gallery_escapes_title(self):
        with TemporaryDirectory() as tmp:
            page = gallery(Path(tmp), {"S": "<script>test</script>"}, 2).read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;test", page)
            self.assertIn('value="photo-2"', page)
            self.assertNotIn('value="photo-3"', page)


if __name__ == "__main__":
    unittest.main()
