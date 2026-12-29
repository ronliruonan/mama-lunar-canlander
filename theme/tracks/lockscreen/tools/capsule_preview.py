"""Simulate visible nodes from the same manifest used on the phone."""

import ast
import operator
import xml.etree.ElementTree as ET
from functools import lru_cache


def case(*a):
    return next((a[i + 1] for i in range(0, len(a) - 1, 2) if a[i]), a[-1])


ops = {
    "eq": operator.eq,
    "lt": operator.lt,
    "ge": operator.ge,
    "le": operator.le,
    "ifelse": case,
    "round": lambda n: int(n + 0.5),
    "max": max,
}


@lru_cache(None)
def expr(src):
    """Interpret only the small set of operations used by this preset."""

    def tree(n):
        if isinstance(n, ast.Constant):
            return lambda ctx: n.value
        if isinstance(n, ast.Name):
            return lambda ctx: ctx[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            operand = tree(n.operand)
            return lambda ctx: not operand(ctx)
        if isinstance(n, ast.BinOp):
            f = {ast.Mult: operator.mul, ast.Add: operator.add, ast.Sub: operator.sub}[type(n.op)]
            left, right = tree(n.left), tree(n.right)
            return lambda ctx: f(left(ctx), right(ctx))
        if isinstance(n, ast.Call):
            f = ops[n.func.id]
            args = [tree(a) for a in n.args]
            return lambda ctx: f(*(a(ctx) for a in args))
        raise AssertionError(n)

    return tree(ast.parse(src.replace("#", ""), mode="eval").body)


def sample(manifest, idx, stress=False, height=2400):
    """Only the store preview and sidecars use fixture data."""
    root = ET.fromstring(manifest)
    ctx = {
        "lc_album": idx,
        "month_lunar_leap": int(stress),
        "time_format": int(not stress),
        "battery_level": 100 if stress else 78,
        "battery_state": 3 if stress else 0,
        "screen_height": height,
        "screen_width": 1080,
    }
    ctx["lc_power"] = expr(root.find("Var[@name='lc_power']").get("expression"))(ctx)
    fmt = {
        "HH": "09",
        "hh": "09",
        "mm": "46",
        "HH:mm": "09:46",
        "hh:mm": "09:46",
        "EEEE": "Wednesday" if stress else "星期二",
        "yyyy年M月d日": "2026年12月30日" if stress else "2026年12月29日",
    }
    layers = []
    for node in root:
        a = node.attrib
        if node.tag not in ("Image", "Text", "DateTime") or not expr(a.get("visibility", "1"))(ctx):
            continue
        x = int(a["x"])
        y = round(expr(a["y"])(ctx))
        if node.tag == "Image":
            if not a["src"].startswith("lcphoto"):
                layers.append(
                    {"src": a["src"], "x": x, "y": y, "w": expr(a["w"])(ctx), "h": int(a["h"])}
                )
            continue
        if node.tag == "DateTime":
            value = fmt[a["format"]]
        elif "@lc_month_text" in a["textExp"]:
            value = "闰六月廿九" if stress else "冬月廿一"
        elif "#battery_level" in a["textExp"]:
            value = f"{ctx['battery_level']}%"
        elif "#ampm" in a["textExp"]:
            value = "上午"
        else:
            raise ValueError(a)
        layers.append(
            {
                "text": value,
                "x": x,
                "y": y,
                "anchor": {"left": 0, "center": 0.5, "right": 1}[a["align"]],
                "size": int(a["size"]),
                "ink": int(a["color"][1:], 16),
                "bold": a["typeface"] == "lc_bold.otf",
            }
        )
    return layers
