"""稻穗居中与已验证的留顶版。"""

from capsule_layout import BOLD, INK

TITLE = "稻穗留顶"


def header_shift(height):
    # The face indicator ends near y=235 on MT2110. Keep the top of the
    # numerals around y=270, even on shorter 1080-wide layout variants.
    return max(120, 270 - height // 16)


def layout(height, txt, img, lunar_date, power, inks, avoid_lock_icon):
    shift = header_shift(height) * 2400 / height if avoid_lock_icon else 0
    date_shift = shift + 10 * 2400 / height if avoid_lock_icon else 0

    # Give localized weekday names their own full-width row.
    txt(540, 246 + shift, 256, show="#time_format", fmt="HH:mm")
    txt(540, 246 + shift, 256, show="not(#time_format)", fmt="hh:mm")
    txt(969, 293 + shift, 44, show="not(#time_format)", expr="ifelse(#ampm,'下午','上午')")
    txt(540, 411 + shift, 104, "#A3201B", fmt="EEEE")
    txt(540, 510 + date_shift, 68, font=BOLD, fmt="yyyy年M月d日")
    img("grain", 270, 1640, 540, 100)
    if inks == ("#FFFFFF", "#FFFFFF", INK):
        groups = [("le(#lc_album,2)", "#FFFFFF"), ("eq(#lc_album,3)", INK)]
    elif len(set(inks)) == 1:
        groups = [(None, inks[0])]
    else:
        groups = [
            ("le(#lc_album,1)" if i == 1 else f"eq(#lc_album,{i})", ink)
            for i, ink in enumerate(inks, 1)
        ]
    for visible, color in groups:
        lunar_date(540, 1888, 220, 184, color, visible=visible)
    power(540, 618 + date_shift)
