"""Original tabular clock faces, designed on a 168 × 292 grid."""

import pathops as sk
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path


def clock(font_path, sky):
    face = "ZhaoxiSky" if sky else "ZhaoxiMist"
    stroke = 33 if sky else 45
    cap = sk.LineCap.ROUND_CAP if sky else sk.LineCap.BUTT_CAP
    a = stroke / 2
    right, base = 168 - a, 292 - a
    # 6 and 9 use a common loop. Digits have equal advance for HH:mm.
    shapes = {
        "0": f"M{a} 84 A{84 - a} {84 - a} 0 0 1 {right} 84 V208 A{84 - a} {84 - a} 0 0 1 {a} 208 Z",
        "1": f"M28 72 L96 {a} H100 V{base} M37 {base} H160",
        "2": f"M{a} 81 C{a} -9 {right} -4 {right} 84 C{right} 156 46 177 {a} {base} H{right}",
        "3": f"M{a + 4} 72 C24 1 143 -3 143 78 Q143 142 73 142 C182 139 173 {base} 83 {base} Q25 {base} {a} 219",
        "4": f"M126 {base} V{a} H116 L{a} 198 H{right}",
        "5": f"M{right - 4} {a} H34 L{a + 4} 143 C60 94 {right} 103 {right} 195 C{right} 294 33 299 {a} 217",
        "7": f"M{a} {a} H{right} L46 {base}",
    }

    def loop(cx, cy, rx, ry):
        return f"M{cx - rx} {cy} A{rx} {ry} 0 1 0 {cx + rx} {cy} A{rx} {ry} 0 1 0 {cx - rx} {cy}Z"

    shapes["8"] = loop(84, 73, 76 - a, 73 - a) + loop(84, 210, 84 - a, 82 - a)
    shapes["9"] = (
        loop(84, 92, 84 - a, 92 - a) + f"M{right} 92 C{right} 204 135 {base} 43 {base}"
    )
    if not sky:
        shapes["0"] = loop(84, 146, 84 - a, 146 - a)
        shapes["9"] = (
            loop(84, 97, 84 - a, 97 - a)
            + f"M{right} 97 C{right} 179 148 {base} 80 {base} Q38 {base} 27 226"
        )
    shapes["6"] = shapes["9"]
    shapes[":"] = loop(32, 88, 21 if sky else 24, 21 if sky else 24) + loop(
        32, 204, 21 if sky else 24, 21 if sky else 24
    )
    cmap = {ord(c): f"uni{ord(c):04X}" for c in sorted(shapes)}
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (600, 0)}
    for c, svg in shapes.items():
        name = cmap[ord(c)]
        path = sk.Path()
        parse_path(svg, path.getPen())
        if c != ":":
            path.stroke(stroke, cap, sk.LineJoin.ROUND_JOIN, 4)
            path.convertConicsToQuads(0.05)
            path.simplify(clockwise=False)
        if c == "6":
            path = path.transform(-1, 0, 0, -1, 168, 292)
        sx = 3.07 if sky else 3.5
        cell = (102 if sky else 89) if c == ":" else (209 if sky else 194)
        offset = (cell - (64 if c == ":" else 168)) * 0.5
        pen = TTGlyphPen(None)
        path.draw(TransformPen(Cu2QuPen(pen, 0.65), (sx, 0, 0, -3, offset * sx, 876)))
        glyphs[name] = pen.glyph()
        metrics[name] = (round(cell * sx), min(x for x, y in glyphs[name].coordinates))
    fb = FontBuilder(1200, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1038, descent=-162, lineGap=0)
    fb.setupNameTable(
        {
            "familyName": face,
            "styleName": "Regular",
            "uniqueFontIdentifier": face,
            "fullName": face,
            "psName": face,
            "version": "Version 1.0",
        }
    )
    fb.setupOS2(
        sTypoAscender=1038,
        sTypoDescender=-162,
        usWinAscent=1038,
        usWinDescent=162,
        sxHeight=876,
        sCapHeight=876,
    )
    fb.setupPost()
    fb.save(font_path)
