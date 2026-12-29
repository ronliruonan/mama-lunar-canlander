"""C · 黛蓝月弧，农历置顶，时间下移。"""

from capsule_layout import BOLD

TITLE = "黛蓝月弧"
AMBER = "#FFBF5F"
MOON = "#FFFBEF"


def layout(height, txt, img, lunar_date, power, inks, avoid_lock_icon):
    shift = max(0, 260 * 2400 / height - 260)
    lunar_date(540, 438 + shift, 192, 176, MOON)
    txt(540, 651 + shift, 96, AMBER, fmt="EEEE")
    txt(540, 760 + shift, 69, MOON, font=BOLD, fmt="yyyy年M月d日")
    power(540, 1560)
    txt(540, 1800, 332, MOON, font=BOLD, show="#time_format", fmt="HH:mm")
    txt(540, 1800, 332, MOON, font=BOLD, show="not(#time_format)", fmt="hh:mm")
    txt(540, 1992, 52, AMBER, show="not(#time_format)", expr="ifelse(#ampm,'下午','上午')")
