"""D · 朱脊撕历，左对齐时间和公历，右对齐大字农历。"""

from capsule_layout import BOLD

TITLE = "朱脊撕历"
RED = "#B52D1E"
NIGHT = "#21160D"


def layout(height, txt, img, lunar_date, power, inks, avoid_lock_icon):
    shift = max(0, 260 * 2400 / height - 260)
    txt(80, 401 + shift, 266, NIGHT, "left", show="#time_format", fmt="HH:mm")
    txt(80, 401 + shift, 266, NIGHT, "left", show="not(#time_format)", fmt="hh:mm")
    txt(944, 463 + shift, 50, RED, show="not(#time_format)", expr="ifelse(#ampm,'下午','上午')")
    txt(78, 628 + shift, 100, RED, "left", fmt="EEEE")
    txt(78, 746 + shift, 72, NIGHT, "left", BOLD, fmt="yyyy年M月d日")
    power(60, 1610, center=False)
    lunar_date(1006, 1854, 224, 182, "#FFFFFF", "right")
