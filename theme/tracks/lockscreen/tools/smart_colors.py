"""Offline photo analysis for the 1080-design-pixel lockscreen, after cropping."""
import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageFilter

DARK = "#0D1823"
LIGHT = "#FFFFFF"
# Internal margin for JPEG, resampling and rounding. Check encoded images again.
TARGET = 5.5
# Row centers and conservative bounding boxes include the 12-hour suffix,
# two-digit months, long weekdays in Chinese and five characters for leap dates.
ROWS = {
    "clock": (0.117, 237, 925, 164),
    "solar": (0.188, 191, 889, 62),
    "index": (0.235, 474, 606, 44),
    "label": (0.718, 468, 612, 62),
    "lunar": (0.782, 154, 926, 158),
}


def bounds(size, role):
    w, h = size
    cy, left, right, height = ROWS[role]
    scale = w / 1080
    dy = height * scale / 2
    return (round(left*scale), round(cy*h-dy), round(right*scale), round(cy*h+dy))


def luminance(rgb):
    x = np.asarray(rgb, dtype=np.float32) / 255
    linear = np.where(x <= .04045, x / 12.92, ((x+.055) / 1.055)**2.4)
    return linear @ np.array([.2126, .7152, .0722], dtype=np.float32)


def contrast(image, role, ink):
    fg = luminance(ImageColor.getrgb(ink))
    bg = luminance(image.crop(bounds(image.size, role)))
    return (np.maximum(fg, bg) + .05) / (np.minimum(fg, bg) + .05)


def protect_dark_text(image, decoded, inks):
    """Restore only small spots where JPEG rounding lost the contrast margin."""
    changed = False
    for role, ink in inks.items():
        if ink != DARK:
            continue
        ratio = contrast(decoded, role, ink)
        if ratio.min() >= 4.5:
            continue
        # Pad around the affected pixels and fade the correction into the photo.
        # Leave other rows and the rest of the image unchanged.
        box = bounds(image.size, role)
        amount = np.where(ratio < 4.5, np.clip((4.85-ratio)*18, 5, 20), 0)
        mask = Image.fromarray(amount.astype("uint8"))
        mask = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2))
        image.paste((255,)*3, box, mask)
        changed = True
    return changed


def choose(luma):
    # Estimate how far each pixel must move in perceptual brightness.
    # A split background should not win just because its average looks good.
    limit_dark = TARGET * (luminance(ImageColor.getrgb(DARK)) + .05) - .05
    limit_light = 1.05 / TARGET - .05
    tone = np.sqrt(luma)
    brighten = np.maximum(np.sqrt(limit_dark) - tone, 0)
    dim = np.maximum(tone - np.sqrt(limit_light), 0)
    if np.mean(brighten) <= np.mean(dim):
        return DARK, limit_dark
    return LIGHT, limit_light


def _adjust(image, role, ink, limit, soft_white=False, faint_white=False):
    # Apply the minimum required veil only behind problematic parts of a row.
    # Feather outwards; never blur the source pixels or paint text into the photo.
    x0, y0, x1, y1 = bounds(image.size, role)
    scale = image.width / 1080
    pad = max(4, round(82 * scale))
    box = (max(0, x0-pad), max(0, y0-pad),
           min(image.width, x1+pad), min(image.height, y1+pad))
    patch = image.crop(box)
    pixels = np.asarray(patch, dtype=np.float32)
    target = 255 if ink == DARK else 0
    reduced = (soft_white or faint_white) and ink == DARK
    if reduced:
        # Keep v3 ink selection, but use less headroom above the 4.5 audit
        # threshold. Only the minimum needed for dark lettering is protected.
        margin = 4.65 if faint_white else 4.9
        limit = margin * (luminance(ImageColor.getrgb(DARK)) + .05) - .05

    def fails(data):
        bg = luminance(data)
        return bg < limit if ink == DARK else bg > limit

    needs = fails(pixels)
    if not needs[y0-box[1]:y1-box[1], x0-box[0]:x1-box[0]].any():
        return
    lo = np.zeros(needs.shape, dtype=np.float32)
    hi = needs.astype(np.float32)
    for _ in range(8):
        mid = (lo + hi) * .5
        more = fails(pixels + mid[..., None] * (target-pixels))
        lo = np.where(more, mid, lo)
        hi = np.where(more, hi, mid)
    # Spread strong corrections smoothly into nearby texture. Keep full contrast
    # within the row, with a soft edge outside its bounding box.
    mask = Image.fromarray(np.ceil(hi*255).astype("uint8"))
    small = mask.resize((max(1, patch.width//6), max(1, patch.height//6)), Image.Resampling.BOX)
    smooth = small.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
    spread = np.asarray(smooth.resize(patch.size))
    if reduced:
        spread = spread * (.30 if faint_white else .60)
    alpha = np.maximum(np.asarray(mask), spread)
    x, y = np.arange(box[0], box[2]), np.arange(box[1], box[3])
    distance = np.hypot(np.maximum(0, np.maximum(x0-x, x-x1)),
                        np.maximum(0, np.maximum(y0-y, y-y1))[:, None])
    t = np.clip(1 - distance/pad, 0, 1)
    # On short screens the lunar title and date are separated by just a few
    # pixels. Protect neighboring rows even when their ink colors differ.
    for other in ROWS:
        if role == other:
            continue
        left, top, right, bottom = bounds(image.size, other)
        if bottom <= box[1] or top >= box[3]:
            continue
        gap = np.hypot(np.maximum(0, np.maximum(left-x, x-right)),
                       np.maximum(0, np.maximum(top-y, y-bottom))[:, None])
        t = np.minimum(t, gap / np.maximum(1, distance + gap))
    if reduced:
        # Reduce the halo outside the row without cutting the fade abruptly.
        if faint_white:
            # Smooth falloff with zero slope at both ends.
            alpha = alpha * (.30 + .70*t*t*(3-2*t))
        else:
            alpha = alpha * (.60 + .40*t)
    mask = Image.fromarray(np.rint(alpha*t*t*(3-2*t)).astype("uint8"))
    image.paste((target,)*3, box, mask)


def colorize(crop, *, soft_white=False, faint_white=False):
    """Return a local copy and the ink for each row; keep the original intact."""
    image = crop.copy()
    colors = {}
    for role in ("solar", "clock", "index", "label", "lunar"):
        region = crop.crop(bounds(crop.size, role))
        light = luminance(region)
        ink, limit = choose(light)
        colors[role] = ink
        # Only soften a busy strip under the small date (e.g. printed words).
        # Smooth sky and low-detail backgrounds are left alone.
        if role == "solar" and np.std(np.diff(light, axis=1)) > .025:
            left, top, right, bottom = bounds(crop.size, role)
            radius = max(1, crop.width / 65)
            margin = round(radius * 1.5)
            mask = Image.new("L", crop.size)
            mask.paste(255, (left, top-margin, right, bottom+margin))
            mask = mask.filter(ImageFilter.GaussianBlur(radius))
            blurred = crop.filter(ImageFilter.GaussianBlur(radius))
            if (soft_white or faint_white) and ink == DARK:
                # Printed details can turn into pale patches under the date.
                # Reduce only the brightening component of this blur.
                lift = ImageChops.subtract(blurred, crop)
                reduction = .52 if faint_white else .25
                blurred = ImageChops.subtract(blurred, lift.point(lambda x: x * reduction))
            image.paste(blurred, (0, 0), mask)
        _adjust(image, role, ink, limit, soft_white, faint_white)
    return image, colors
