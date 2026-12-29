"""Regression checks against the layouts in the original eight MT2110 packages."""

import hashlib
import unittest
import xml.etree.ElementTree as ET

from audit_export import lunar_values
from build_verified_themes import TITLES, capsule, layout
from capsule_preview import expr

# SHA-256 over the 11 ratio manifests in lexical ratio order. The unqualified
# manifest is a duplicate of 20x9. S uses the original three-photo ink choices.
MANIFESTS = {
    "S": "56e48fb3459ee6e17d3164d12d280ed857c6e4ef61d6a89b5344d05f750e2079",
    "B": "160ee5d3eda010396184a224902bae02f68a0163595271d495289805c55725d2",
    "C": "7be3a6f3c7e33004c567638402c88c4b264996db75370a85f23d7698938e3f1e",
    "D": "8f0a9fd7949df7933cebd71c573bad1fb7a3a9af502515142f497317b3f4db9f",
    "01": "72256b1eec7708fa864a7c26e40b3a60ec1e640d1bbbcdfe80804c37e6257799",
    "05": "2adb093dae3df095bcbd28c764111e882cd3801019a27a9c922bba857f32dd7f",
    "E": "ef7ca2b206d89c60404d468f230fc630a4ef003cf6c6e6749b19800418f92cf1",
    "H": "ee2574510820c4f89903519cf443f1c0027a99169e7d38c3b2b098e41372887e",
}


class VerifiedThemesTest(unittest.TestCase):
    def test_original_layouts(self):
        self.assertEqual(set(TITLES), set(MANIFESTS))
        self.assertEqual(len(set(TITLES.values())), 8)
        ratios, _ = capsule.template_sizes(False)
        self.assertEqual(len(ratios), 11)
        for key, expected in MANIFESTS.items():
            with self.subTest(style=key):
                digest = hashlib.sha256()
                for ratio in ratios:
                    if key in capsule.STYLES:
                        raw = capsule.make_layout(ratio, True, key)
                    else:
                        raw, _ = layout.make(key, ratio)
                    digest.update(raw)
                self.assertEqual(digest.hexdigest(), expected)

    def test_photo_controls(self):
        ratios, _ = capsule.template_sizes(False)
        for key in ("01", "05", "E", "H"):
            for ratio in ratios:
                with self.subTest(style=key, ratio=ratio):
                    raw, _ = layout.make(key, ratio)
                    root = ET.fromstring(raw)
                    command = root.find(
                        "ExternalCommands/Trigger[@action='resume']/VariableCommand"
                    )
                    step = expr(command.get("expression"))
                    state = 0
                    for index in [1, 2, 3, 1, 2, 3]:
                        state = step({"lc_album": state})
                        self.assertEqual(index, state)
                        frames = [
                            n.get("src")
                            for n in root.findall("Image")
                            if n.get("src").startswith("lcphoto")
                            and expr(n.get("visibility"))({"lc_album": state})
                        ]
                        self.assertEqual(
                            frames,
                            [] if index == 1 else [f"lcphoto{index}r{ratio}.jpg"],
                        )
                    month, day = lunar_values(root)
                    self.assertEqual(
                        (month[5], day[0], day[-1]), ("六月", "初一", "三十")
                    )
                    cell = root.find("Image[@src='lc_cell.png']")
                    charging = root.find("Image[@src='lc_charging.png']")
                    for level in (0, 1, 19, 78, 100, 101):
                        for status in range(4):
                            ctx = {"battery_level": level, "battery_state": status}
                            show = 1 <= level <= 100
                            self.assertEqual(
                                bool(expr(cell.get("visibility"))(ctx)), show
                            )
                            self.assertEqual(
                                bool(expr(charging.get("visibility"))(ctx)),
                                show and status == 1,
                            )

    def test_vertical_date_and_stamp(self):
        raw, _ = layout.make("E", "20x9")
        for stress, date, day in [
            (False, "冬月廿一", "廿一"),
            (True, "闰六月廿九", "廿九"),
        ]:
            layers = layout.sample(raw, stress)

            def column(x, layers):
                return "".join(
                    row["text"]
                    for row in layers
                    if row.get("font") == "brush" and row["x"] == x
                )

            self.assertEqual(column(540, layers), date)
            self.assertEqual(column(879, layers), day)
        root = ET.fromstring(raw)
        root.find("Text[@x='879']").set("textExp", "@lc_mon")
        with self.assertRaises(AssertionError):
            lunar_values(root)


if __name__ == "__main__":
    unittest.main()
