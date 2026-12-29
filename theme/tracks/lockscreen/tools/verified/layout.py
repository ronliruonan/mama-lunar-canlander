"""Live controls for the four photo layouts built with Canvas."""

import xml.etree.ElementTree as ET

import build_photo_theme as b
from capsule_preview import expr


def height(r):
    h, w = map(int, r.split("x"))
    return round(1080 * h / w)


bold = "lc_bold.otf"
heavy = "lc_heavy.otf"
brush = "lc_brush.ttf"
ink = "#27221B"
white = "#FFFFFF"


def make(style, ratio):
    if style not in ("01", "05", "E", "H"):
        raise ValueError(f"Unknown layout: {style}")
    e = style == "E"
    sky = style == "01"
    h = height(ratio)
    scale = min(h / 2400, 1)
    root = ET.fromstring(b.layout(3, ratio))
    if ratio != "20x9":
        root.find("Wallpaper").set("src", f"default_lock_wallpaper_{ratio}.png")
    lunar = next(
        n.get("textExp")
        for n in root.findall("Text")
        if "@lc_month_text" in n.get("textExp", "")
    )
    support = root.find("SupportPictorialButton")
    for n in list(root):
        if n.tag in ("DateTime", "Text", "SupportPictorialButton"):
            root.remove(n)
    color = ink if e else "#1E2326" if style == "05" else white

    def cy(y):
        return f"#screen_height*{y / 2400:.8f}"

    def text(
        x,
        y,
        size,
        *,
        fmt=None,
        exp=None,
        value=None,
        visible=None,
        face=bold,
        fill=color,
    ):
        a = {
            "x": str(x),
            "y": cy(y),
            "size": str(round(size * scale)),
            "align": "center",
            "alignV": "center",
            "color": fill,
            "typeface": face,
        }
        if visible:
            a["visibility"] = visible
        if fmt:
            a["format"] = fmt
        elif exp:
            a["textExp"] = exp
        else:
            a["text"] = value
        return ET.SubElement(root, "DateTime" if fmt else "Text", a)

    def power(x, y, w, ht, px, fs):
        show = "ge(#battery_level,1)*le(#battery_level,100)"

        def icon(name, x, width, hgt, cond=show):
            ET.SubElement(
                root,
                "Image",
                src="lc_" + name + ".png",
                x=str(x),
                y=cy(y) + "-" + str(hgt // 2),
                w=str(width),
                h=str(hgt),
                visibility=cond,
            )

        icon("cell", x, w, ht)
        icon(
            "fill",
            x + round(w * 8 / 85),
            "max(1,round(#battery_level*%.2f))" % (round(60 * w / 85) / 100),
            round(ht * 26 / 42),
        )
        icon(
            "charging",
            x + round(w * 0.33),
            round(w * 0.28),
            round(ht * 0.97),
            show + "*eq(#battery_state,1)",
        )
        text(px, y, fs, exp="int(#battery_level)+'%'", visible=show)

    def clock(y):
        text(540, y, 316 if e else 322, fmt="HH:mm", visible="#time_format", face=heavy)
        text(
            480,
            y,
            267 if e else 269,
            fmt="hh:mm",
            visible="not(#time_format)",
            face=heavy,
        )
        text(923, y, 46, exp="ifelse(#ampm,'下午','上午')", visible="not(#time_format)")

    if style in ("01", "05"):
        shift = max(0, 300 / scale - 320) if sky else min(0, 300 - 302 / scale)

        def icon(name, x, y, width, hgt, visible):
            ET.SubElement(
                root,
                "Image",
                src="lc_" + name + ".png",
                x=str(x),
                y=cy(y) + "-" + str(hgt // 2),
                w=str(width),
                h=str(hgt),
                visibility=visible,
            )

        y = (320 if sky else 1412) + shift
        text(230, y, 59, fmt="M月d日")
        text(547, y, 52, fmt="EEEE")
        show = "ge(#battery_level,1)*le(#battery_level,100)"
        icon("cell", 727, y, 85, 42, show)
        icon("fill", 735, y, "max(1,round(#battery_level*0.60))", 26, show)
        icon("charging", 704, y, 18, 32, show + "*eq(#battery_state,1)")
        text(898, y, 52, exp="int(#battery_level)+'%'", visible=show)
        t = (547 if sky else 1638) + shift
        text(
            540,
            t,
            362 if sky else 340,
            fmt="HH:mm",
            visible="#time_format",
            face="lc_clock.ttf",
        )
        text(
            484,
            t,
            300 if sky else 285,
            fmt="hh:mm",
            visible="not(#time_format)",
            face="lc_clock.ttf",
        )
        text(919, t, 46, exp="ifelse(#ampm,'下午','上午')", visible="not(#time_format)")
        for leap, size in enumerate((216, 174) if sky else (174, 139)):
            text(
                540 if sky else 605,
                1964 if sky else 1956 + shift,
                size,
                exp=lunar,
                visible=f"eq(#month_lunar_leap,{leap})",
            )
    elif e:
        # Split each month and day at build time. Only the current indices come from the phone.
        months, days = root.findall("VarArray")

        def values(a):
            return [el.get("value") for el in a.findall("Items/Item")]

        mon, day = values(months), values(days)
        assert all(len(x) == 2 and x[1] == "月" for x in mon) and all(
            len(x) == 2 for x in day
        )
        root.remove(months)
        root.remove(days)
        for key, rows, n, index in [
            ("lc_mon", mon, 0, "#month_lunar-1"),
            ("lc_ten", day, 0, "#date_lunar-1"),
            ("lc_unit", day, 1, "#date_lunar-1"),
        ]:
            a = ET.SubElement(root, "VarArray", type="string")
            ET.SubElement(ET.SubElement(a, "Vars"), "Var", name=key, index=index)
            items = ET.SubElement(a, "Items")
            for value in rows:
                ET.SubElement(items, "Item", value=value[n])
        top = max(265, 257 / scale)
        bottom = 1244
        for leap in (0, 1):
            chars = (["闰"] if leap else []) + ["@lc_mon", "月", "@lc_ten", "@lc_unit"]
            pitch = (bottom - top) / len(chars)
            for i, c in enumerate(chars):
                field = {"exp": c} if c.startswith("@") else {"value": c}
                text(
                    540,
                    top + pitch * (i + 0.5),
                    pitch * 0.997,
                    visible=f"eq(#month_lunar_leap,{leap})",
                    face=brush,
                    fill="#AF250C",
                    **field,
                )
        # Stamp repeats only the day, using the same live variables.
        text(879, 1088, 80, exp="@lc_ten", face=brush, fill="#FFF5DF")
        text(879, 1166, 80, exp="@lc_unit", face=brush, fill="#FFF5DF")
        clock(1408)
        text(269, 1645, 58, fmt="EEEE", fill="#FFF9EB")
        text(742, 1645, 60, fmt="yyyy年M月d日", fill="#FFF9EB")
        power(424, 1797, 76, 40, 590, 53)
        shift = 0
    else:
        # Reserve space below the text row for the system camera and swipe area.
        shift = round(min(-112, 2400 - 2201 - 308 / scale))
        clock(1611 + shift)
        for leap, size in enumerate((215, 172)):
            text(
                540,
                1884 + shift,
                size,
                exp=lunar,
                visible=f"eq(#month_lunar_leap,{leap})",
                face=heavy,
                fill="#FFCE66",
            )
        text(229, 2145 + shift, 45, fmt="EEEE")
        text(581, 2145 + shift, 43, fmt="yyyy年M月d日")
        power(800, 2145 + shift, 55, 30, 927, 44)
    root.append(support)
    ET.indent(root)
    return b.xml(root), shift


def sample(raw, stress, h=2400):
    """Preview only. Dates and battery values in the theme are live controls."""
    ctx = {
        "time_format": int(not stress),
        "month_lunar_leap": int(stress),
        "battery_level": 100 if stress else 78,
        "battery_state": 1 if stress else 0,
        "screen_height": h,
        "month_lunar": 6 if stress else 11,
        "date_lunar": 29 if stress else 21,
    }
    root = ET.fromstring(raw)
    layers = []
    for arr in root.findall("VarArray"):
        var = arr.find("Vars/Var")
        ctx["@" + var.get("name")] = arr.findall("Items/Item")[
            expr(var.get("index"))(ctx)
        ].get("value")
    for n in root:
        if n.tag not in ("Image", "Text", "DateTime") or n.get("src", "").startswith(
            "lcphoto"
        ):
            continue
        if not expr(n.get("visibility", "1"))(ctx):
            continue
        layer = {"x": int(n.get("x")), "y": round(expr(n.get("y"))(ctx))}
        if n.tag == "Image":
            layer.update(
                src=n.get("src"), width=expr(n.get("w"))(ctx), height=int(n.get("h"))
            )
        else:
            ex = n.get("textExp", "")
            if n.tag == "DateTime":
                v = {
                    "HH:mm": "09:46",
                    "hh:mm": "11:58",
                    "M月d日": "12月29日",
                    "yyyy年M月d日": "2026年12月29日",
                    "EEEE": "Wednesday" if stress else "星期二",
                }[n.get("format")]
            elif n.get("text"):
                v = n.get("text")
            elif ex in ctx:
                v = ctx[ex]
            elif "ampm" in ex:
                v = "上午"
            elif "level" in ex:
                v = str(ctx["battery_level"]) + "%"
            else:
                v = (
                    ("闰" if stress else "")
                    + ctx["@lc_month_text"]
                    + ctx["@lc_day_text"]
                )
            layer.update(
                text=v,
                font={
                    "lc_clock.ttf": "clock",
                    brush: "brush",
                    bold: "body",
                    heavy: "heavy",
                }[n.get("typeface")],
                size=int(n.get("size")),
                color=n.get("color"),
            )
        layers.append(layer)
    return layers
