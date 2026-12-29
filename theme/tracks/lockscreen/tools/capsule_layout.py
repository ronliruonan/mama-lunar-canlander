"""Shared ColorOS runtime nodes. Coordinates are in 1080 x 2400 design pixels."""

import xml.etree.ElementTree as ET

import build_photo_theme as base

INK = "#101D27"
HEAVY = "lc_heavy.otf"
BOLD = "lc_bold.otf"


CLASSIC_INKS = ("#FFFFFF", "#FFFFFF", INK)


def make_layout(ratio, avoid_lock_icon=False, style="S", inks=CLASSIC_INKS):
    r = ET.fromstring(base.layout(len(inks), ratio))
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

    def lunar_date(x, y, normal, leap, color, align="center", visible=None):
        for flag, size in enumerate((normal, leap)):
            test = f"eq(#month_lunar_leap,{flag})"
            txt(x, y, size, color, align, show=f"{visible}*{test}" if visible else test, expr=lunar)

    def power(anchor, battery_y, center=True):
        # Local style numbers: 0 normal, 1 low, 2 charging, 3 full.
        # Prefer OS charging/full states even at <20%. Ignore unavailable data.
        ET.SubElement(
            r,
            "Var",
            name="lc_power",
            type="number",
            expression="ifelse(eq(#battery_state,3),3,eq(#battery_state,1),2,lt(#battery_level,20),1,0)",
        )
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
            x = anchor - w // 2 if center else anchor
            img(f"b{st}w{w}", x, battery_y, w, 100, show)
            img(f"fill{st}", x + 36, battery_y, "max(1,round(#battery_level*0.6))", 28, show)
            if st:
                img(f"mark{st}", x + 28, battery_y, 84, 44, show)
            txt(
                x + w // 2 + (131 if st else 51),
                battery_y,
                68,
                "#FFFFFF",
                "center",
                BOLD,
                show,
                expr="int(#battery_level)+'%'",
            )

    from capsule_styles import STYLES

    STYLES[style].layout(height, txt, img, lunar_date, power, inks, avoid_lock_icon)
    r.append(last)
    ET.indent(r)
    return base.xml(r)
