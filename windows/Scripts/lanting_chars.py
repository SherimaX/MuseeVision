"""
The plaques' characters collected from Wang Xizhi's Orchid Pavilion Preface (蘭亭序, the Feng Chengsu copy, assets/paintings/
chinese-orchid-pavilion.jpg): 集王字, a real practice (the 集王聖教序), so every board carries real brushwork, not a font.
CHARS: character -> its centre in the scroll (full-resolution px) and the box half-size. extract(ch) gives an ink mask
(0-255, ink = 255) cropped to the character.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCROLL = os.path.join(HERE, "..", "..", "assets", "paintings", "chinese-orchid-pavilion.jpg")

# Each character's centre in the scroll (full-resolution px), as measured by eye; extract() snaps to the character itself
# (the run of inked rows in its column nearest the guess).
CHARS = {
    "遊": (2555, 250), "目": (2558, 315, 388), "騁": (2556, 422, 521), "懷": (2556, 525, 632),
    "天": (2838, 410), "朗": (2833, 498), "惠": (2841, 818, 932), "風": (2848, 1010),
    "清": (3424, 1098, 1192), "流": (3424, 1196, 1252),
    "流2": (3292, 968, 1034), "觴": (3292, 1086, 1196), "曲": (3292, 1203, 1277), "水": (3292, 1292, 1362),
    "茂": (3414, 524), "林": (3400, 629),
    "山": (3808, 475), "陰": (3790, 580),
    "俯": (2372, 1200), "仰": (2386, 1310),
    "暢": (2972, 915, 997), "敘": (2992, 1050),
    "臨": (920, 967), "文": (920, 1028, 1104),
}
HALF = 62     # a character's half size (px)

_scroll = None


def scroll():
    global _scroll
    if _scroll is None:
        _scroll = np.asarray(Image.open(SCROLL).convert("RGB"), np.float32) / 255.0
    return _scroll


def _ink(sub):
    lum = sub.mean(axis=2)
    red = sub[:, :, 0] - sub[:, :, 1]                     # seals: red, not ink
    paper = np.percentile(lum, 85)
    return np.clip((paper - lum - 0.12) / 0.22, 0, 1) * (red < 0.12)


def extract(ch, pad=6):
    e = CHARS[ch]
    s = HALF
    a = scroll()
    if len(e) == 3:                                       # rows given: the column runs two characters together
        x, r0, r1 = e
        return _cut(a, x, s, r0, r1, pad)
    x, y = e
    # 1. The column strip round the guess: rows of ink, split where the column is blank.
    x0, x1 = max(0, x - int(s * 0.8)), x + int(s * 0.8)
    y0, y1 = max(0, y - 3 * s), y + 3 * s
    ink = _ink(a[y0:y1, x0:x1])
    rows = ndimage.uniform_filter1d((ink > 0.35).sum(axis=1).astype(float), 5)
    on = rows > 1.5
    on = ndimage.binary_closing(on, iterations=4)
    lab, n = ndimage.label(on)
    best, bd = None, 1e9
    for sl in ndimage.find_objects(lab):
        a0, a1 = sl[0].start, sl[0].stop
        if a1 - a0 < 20:
            continue
        d = abs((a0 + a1) / 2 - (y - y0))
        if d < bd:
            best, bd = (a0, a1), d
    if best is None:
        return None
    r0, r1 = y0 + best[0], y0 + best[1]
    return _cut(a, x, s, r0, r1, pad)


def _cut(a, x, s, r0, r1, pad):
    # 2. The character: the ink in those rows, a wider strip, its components centred near the column.
    X0, X1 = max(0, x - int(s * 1.3)), x + int(s * 1.3)
    sub_ink = _ink(a[max(0, r0 - 4):r1 + 4, X0:X1])
    lab2, n2 = ndimage.label(sub_ink > 0.3)
    keep = np.zeros_like(sub_ink, bool)
    for i, sl in enumerate(ndimage.find_objects(lab2), 1):
        cx = (sl[1].start + sl[1].stop) / 2 + X0
        if abs(cx - x) < s * 0.95 and (lab2[sl] == i).sum() > 10:
            keep |= lab2 == i
    keep = ndimage.binary_dilation(keep, iterations=2)
    m = sub_ink * keep
    ys, xs = np.nonzero(m > 0.2)
    if len(ys) == 0:
        return None
    m = m[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]
    return Image.fromarray((m * 255).astype("uint8"))


if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    tiles = []
    for ch in CHARS:
        im = extract(ch)
        t = Image.new("L", (160, 160), 0)
        if im is not None:
            im.thumbnail((150, 150))
            t.paste(im, ((160 - im.width) // 2, (160 - im.height) // 2))
        tiles.append(t)
    cols = 8
    sheet = Image.new("L", (160 * cols, 160 * ((len(tiles) + cols - 1) // cols)), 40)
    for i, t in enumerate(tiles):
        sheet.paste(t, (160 * (i % cols), 160 * (i // cols)))
    sheet.save(out)
    print("".join(CHARS))
