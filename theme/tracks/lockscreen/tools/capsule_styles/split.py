"""B · 撞色双栏，右栏单独容纳完整英文星期。"""

from capsule_layout import BOLD

TITLE = "撞色双栏"
GOLD = "#FFDE69"
WHITE = "#FFFFFF"


def layout(height, txt, img, lunar_date, power, inks, avoid_lock_icon):
    shift = max(0, 260 * 2400 / height - 260)
    txt(54, 380 + shift, 270, WHITE, "left", show="#time_format", fmt="HH")
    txt(54, 380 + shift, 270, WHITE, "left", show="not(#time_format)", fmt="hh")
    txt(54, 647 + shift, 270, GOLD, "left", fmt="mm")
    txt(653, 279 + shift, 42, GOLD, show="not(#time_format)", expr="ifelse(#ampm,'下午','上午')")
    txt(494, 378 + shift, 86, GOLD, "left", fmt="EEEE")
    txt(495, 508 + shift, 66, WHITE, "left", BOLD, fmt="yyyy年M月d日")
    power(494, 682 + shift, center=False)
    lunar_date(56, 1876, 231, 186, WHITE, "left")
