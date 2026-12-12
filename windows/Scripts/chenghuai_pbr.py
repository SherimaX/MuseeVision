"""
Chenghuai's photographed PBR sets (CC0: ambientCG, Poly Haven), fetched into windows/SourceArt/PBR/CH_<name>/ in the
library's layout (Color.png sRGB, Normal.png DirectX, ORM.png = AO / roughness / metal, Height.png), with their
statistics in SourceArt/PBR/chenghuai_stats.json (chenghuai.py adds them to pbr.py's table, as Albion does) and their
credits in SourceArt/PBR/CREDITS_chenghuai.md. Plain Python (PIL, numpy, OpenCV):

    python windows/Scripts/chenghuai_pbr.py [NAME ...] [--derive]

The sets (each checked by eye and by its normal's tilt before use, LESSONS §2):
- CH_FANG       square indoor floor bricks, from the clean clay of Bricks061, ground and laid with filled joints;
- CH_BRICK      Bricks061: reduction-fired grey brick in lime-pointed courses (淌白), about 6.9 cm a course;
- CH_BRICKRUB   derived from it: the same bricks rubbed and laid dry (干摆, 丝缝): the joints filled with the brick's own
                face (inpainted) and left as a hairline, 0.6 mm deep;
- CH_PAVING     PavingStones112, 4K: square grey pavers, photogrammetry, moss and dirt in the joints (the courts' 方砖;
                worn_tile_floor, 50 cm dark grey squares, was tried and read stained and oily in the courts);
- CH_LIME       white_plaster_02: mottled white lime render (粉墙);
- CH_TAIHU      rock_boulder_dry: a pale, dry, water-worn boulder, pitted and eroded, 4K over 1.8 m (the rockery, the
                standing rock; Rock042L was a buff, flaky cliff face at 2K over 2.4 m);
- CH_ROOFCLAY   derived from grey_roof_tiles: weathered grey fired-clay roof tiles with lichen, their layout taken out (the
                gaps inpainted, the tiles' own shading and steps filtered away), so only the clay's grain, soot and lichen
                lie on the modelled 小青瓦 and 筒瓦 (Rock046L was a lichened rock);
- CH_MOSSGROUND Ground037: damp earth under moss and litter, as under a Suzhou garden's trees and in the courts' beds;
- CH_NANMU      angli_veneer: anigre, a fine, even, straight-grained hardwood with a soft silky figure (its tone only),
                tinted to nanmu's gold by the instance (rosewood_veneer_02's cathedral eyes read as a figured veneer);
- CH_CRAZE      derived from mud_cracked_dry_riverbed_002's relief: the fine crazing (断纹) of old lacquer over its
                lime-and-hemp ground, cells 5-20 mm, the cracks 0.1-0.3 mm and dirty. No CC0 scan of crazed lacquer
                exists; worn_cracked_plaster's crazed coat was tried (its cracks traced from its colour) and its fine
                broken network read as grit on the columns, the 断纹 lost.
"""
import io
import json
import os
import sys
import urllib.request
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "SourceArt", "PBR"))
STATS = os.path.join(OUT, "chenghuai_stats.json")
CREDITS = os.path.join(OUT, "CREDITS_chenghuai.md")
UA = {"User-Agent": "MuseeVision texture fetch (github.com/SherimaX/MuseeVision)"}

# name: (source, asset, resolution, metres per repeat, what it stands for)
SETS = {
    "CH_BRICK": ("ambientcg", "Bricks061", "2K", 1.10, "grey brick, lime-pointed courses (淌白)"),
    "CH_PAVING": ("ambientcg", "PavingStones112", "4K", 2.10, "square grey pavers, moss in the joints (the courts' 方砖)"),
    "CH_LIME": ("polyhaven", "white_plaster_02", "2k", 2.0, "white lime render (粉墙)"),
    "CH_TAIHU": ("polyhaven", "rock_boulder_dry", "4k", 1.8, "pale water-worn boulder, pitted and eroded (太湖石, the rockery)"),
    "CH_ROOFSRC": ("polyhaven", "grey_roof_tiles", "4k", 3.0, "weathered grey clay roof tiles with lichen (source of CH_ROOFCLAY)"),
    "CH_NANMU": ("polyhaven", "angli_veneer", "2k", 1.0, "anigre: a fine, even, straight grain with a silky figure (nanmu's)"),
    "CH_MOSSGROUND": ("ambientcg", "Ground037", "2K", 2.0, "damp earth under moss, leaf litter (the garden's ground and the courts' beds)"),
    "CH_CRAZESRC": ("polyhaven", "mud_cracked_dry_riverbed_002", "2k", 2.0, "crack network (source of CH_CRAZE)"),
}
DERIVED = {
    "CH_FANG": ("CH_BRICK", 3.6, "hand-ground square grey floor bricks from the faces of Bricks061"),
    "CH_POST": ("CH_NANMU", 1.0, "iron-red posts, one wrap of grain over six metres"),
    "CH_BRICKRUB": ("CH_BRICK", 1.10, "rubbed dry-laid grey brick (干摆, 丝缝): Bricks061's joints filled flush, a hairline left"),
    "CH_CRAZE": ("CH_CRAZESRC", 0.30, "fine crazing of old lacquer (断纹), from mud_cracked_dry_riverbed_002's relief"),
    "CH_PAINTWEAR": ("CH_NANMU", 2.0, "old iron red's wear along a member (油饰): grain telegraphing, fade, checks, crazing, worn places"),
    "CH_CLAYSKIN": ("CH_ROOFSRC", 3.0, "grey fired clay's skin (小青瓦), quilted from inside grey_roof_tiles' tiles, for each tile's own UV"),
    "CH_ROOFCLAY": ("CH_ROOFSRC", 3.0, "weathered grey fired clay with lichen (小青瓦), grey_roof_tiles with its layout taken out"),
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        return r.read()


def ambientcg(asset, res):
    z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={asset}_{res}-PNG.zip")))
    maps = {}
    for n in z.namelist():
        low = n.lower()
        for key, tag in (("color", "_color."), ("normal", "_normaldx."), ("rough", "_roughness."), ("ao", "_ambientocclusion."),
                         ("height", "_displacement.")):
            if tag in low:
                maps[key] = z.read(n)
    return maps


def polyhaven(asset, res):
    files = json.loads(get(f"https://api.polyhaven.com/files/{asset}"))
    maps = {}
    for key, names in (("color", ("Diffuse", "diff", "col")), ("normal", ("nor_dx",)), ("rough", ("Rough", "rough")), ("ao", ("AO", "ao")),
                       ("height", ("Displacement", "disp"))):
        for n in names:
            if n in files and res in files[n]:
                f = files[n][res]
                url = (f.get("png") or f.get("jpg"))["url"]
                maps[key] = get(url)
                break
    return maps


def load(data, mode):
    return Image.open(io.BytesIO(data)).convert(mode)


def grey8(data):
    """A grey map at 8 bits: Poly Haven's newer roughness and AO come as 16-bit PNGs, which convert("L") clips to white."""
    a = np.asarray(Image.open(io.BytesIO(data)))
    if a.ndim == 3:
        a = a[..., 0]
    a = a.astype(np.float32) / (65535.0 if a.dtype == np.uint16 or a.max() > 255 else 255.0)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def fetch(name):
    src, asset, res, scale, what = SETS[name]
    d = os.path.join(OUT, name)
    if os.path.exists(os.path.join(d, "ORM.png")):
        # Here already, unless SETS now names another asset or resolution for it (a set replaced): then fetched afresh.
        try:
            with open(os.path.join(d, "SET.txt"), encoding="utf-8") as f:
                had = f.read().split("\t")
        except OSError:
            had = []
        if had[2:4] == [asset, res]:
            print(f"{name} {asset}: already here")
            return
        for n in ("Color.png", "Normal.png", "ORM.png", "Height.png"):
            if os.path.exists(os.path.join(d, n)):
                os.remove(os.path.join(d, n))
    os.makedirs(d, exist_ok=True)
    maps = ambientcg(asset, res) if src == "ambientcg" else polyhaven(asset, res)
    if "color" not in maps or "normal" not in maps:
        raise RuntimeError(f"{name} {asset}: missing colour or normal ({sorted(maps)})")
    color = load(maps["color"], "RGB")
    size = color.size
    color.save(os.path.join(d, "Color.png"))
    load(maps["normal"], "RGB").resize(size).save(os.path.join(d, "Normal.png"))
    grey = lambda k, v: grey8(maps[k]).resize(size) if k in maps else Image.new("L", size, v)  # noqa: E731
    Image.merge("RGB", (grey("ao", 255), grey("rough", 160), Image.new("L", size, 0))).save(os.path.join(d, "ORM.png"))
    if "height" in maps:
        h = Image.open(io.BytesIO(maps["height"]))
        h = np.asarray(h, np.float32)
        if h.ndim == 3:
            h = h[..., 0]
        h = (h - h.min()) / max(1e-6, h.max() - h.min())
        Image.fromarray((h * 255 + 0.5).astype(np.uint8)).resize(size).save(os.path.join(d, "Height.png"))
    if name == "CH_NANMU":
        # The grain's tone only (luminance): the instance gives it nanmu's gold (a red wood's own hue ratios, blue near 0,
        # would speckle the tint).
        c = np.asarray(color, np.float32) / 255.0
        y = (c ** 2.2) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        Image.fromarray((np.clip(y ** (1 / 2.2), 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGB").save(os.path.join(d, "Color.png"))
    write_set(name, src, asset, res, scale, what)
    print(f"{name} {asset} {res}: {size[0]}x{size[1]}, maps {sorted(maps)}")


def write_set(name, src, asset, res, scale, what):
    with open(os.path.join(OUT, name, "SET.txt"), "w", encoding="utf-8") as f:
        f.write(f"{name}\t{src}\t{asset}\t{res}\t{scale}\t{what}\n")


def arr(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode), np.float32) / 255.0


def save8(a, path):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


def normal_from_height(h_mm, mm_per_px):
    import cv2
    p = np.pad(h_mm.astype(np.float32), 2, mode="wrap")     # the sets tile
    gx = cv2.Sobel(p, cv2.CV_32F, 1, 0, ksize=3)[2:-2, 2:-2] / (8 * mm_per_px)
    gy = cv2.Sobel(p, cv2.CV_32F, 0, 1, ksize=3)[2:-2, 2:-2] / (8 * mm_per_px)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])   # DirectX: green towards the image's bottom
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def despeckle(img, mask=None, thresh=0.10, desat=0.0):
    """Small pale specks (lime splashes, grit catching the flash) at a texel or three read as white sparkle at a distance
    (the user's rule: no white specks): each pixel much paler than its 7 px median takes the median. `mask` limits it
    (e.g. to the brick faces); `desat` pulls the colour towards its own grey (reduction-fired brick is neutral)."""
    import cv2
    a = img.astype(np.float32)
    med = cv2.medianBlur(img.astype(np.uint8), 7).astype(np.float32)
    lum, lmed = a.mean(2), med.mean(2)
    spot = (lum - lmed) > thresh * 255
    if mask is not None:
        spot &= mask
    spot = cv2.dilate(spot.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    a[spot] = med[spot]
    if desat:
        g = a.mean(2, keepdims=True)
        a = a + (g - a) * desat
    return np.clip(a, 0, 255).astype(np.uint8), float(spot.mean())


def derive_brickrub():
    """干摆 / 丝缝: the joints of Bricks061 (its height's low channels) filled with the bricks' own faces (inpainted), a
    hairline joint 1-1.5 mm left, 0.6 mm deep; the relief of the faces kept."""
    import cv2
    src = os.path.join(OUT, "CH_BRICK")
    d = os.path.join(OUT, "CH_BRICKRUB")
    os.makedirs(d, exist_ok=True)
    orig = os.path.join(src, "source", "Color.png")      # the set's own colour, kept (Color.png is despeckled below)
    if not os.path.exists(orig):
        os.makedirs(os.path.dirname(orig), exist_ok=True)
        os.replace(os.path.join(src, "Color.png"), orig)
    col = (arr(orig) * 255).astype(np.uint8)
    h = arr(os.path.join(src, "Height.png"), "L")
    orm = arr(os.path.join(src, "ORM.png"))
    n_px = h.shape[0]
    mm = SETS["CH_BRICK"][3] * 1000.0 / n_px
    lum = col.astype(np.float32).mean(2) / 255.0
    # The lime joints: pale and low (the height's lower part); the lime smears on the faces go with them.
    joint = ((lum > 0.66) | (h < 0.42)).astype(np.uint8)
    joint = cv2.morphologyEx(joint, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    joint = cv2.morphologyEx(joint, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    grow = cv2.dilate(joint, np.ones((7, 7), np.uint8))
    fill = cv2.inpaint(col, grow * 255, 9, cv2.INPAINT_TELEA).astype(np.float32)
    # The inpaint is smooth: give the filled joints the faces' own grain, borrowed from half a course up or down (a
    # brick's middle), so no smooth band shows where a joint was.
    course = int(round(n_px / 16))
    detail = col.astype(np.float32) - cv2.GaussianBlur(col.astype(np.float32), (0, 0), 3)
    for shift in (course // 2, -course // 2, course):
        src_ok = np.roll(grow, shift, axis=0) == 0
        take = (grow > 0) & src_ok
        fill[take] += np.roll(detail, shift, axis=0)[take]
        grow_left = (grow > 0) & ~src_ok
        if not grow_left.any():
            break
    fill = np.clip(fill, 0, 255).astype(np.uint8)
    fill, specks = despeckle(fill, None, 0.08, desat=0.55)
    # The pointed brick (CH_BRICK) keeps its lime joints but loses the specks on its faces and the beige cast.
    pointed, _ = despeckle(col, grow == 0, 0.10, desat=0.4)
    Image.fromarray(pointed).save(os.path.join(src, "Color.png"))
    # The hairline: the joints' skeleton (the long runs only: the smears on the faces leave short bits, dropped).
    skel = cv2.ximgproc.thinning(joint * 255) > 0
    n_lab, lab, st, _ = cv2.connectedComponentsWithStats(skel.astype(np.uint8), connectivity=8)
    keep = np.zeros(n_lab, bool)
    keep[1:] = np.maximum(st[1:, cv2.CC_STAT_WIDTH], st[1:, cv2.CC_STAT_HEIGHT]) > 60
    ridge = keep[lab]
    line = cv2.GaussianBlur(ridge.astype(np.float32), (0, 0), 0.8)
    line = np.clip(line * 1.8, 0, 1)
    c = fill.astype(np.float32) / 255.0 * (1.0 - 0.28 * line[..., None])
    hh = cv2.inpaint((h * 255).astype(np.uint8), grow * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    h_mm = hh * 1.2 - line * 0.6
    nrm = normal_from_height(cv2.GaussianBlur(h_mm, (0, 0), 0.8), mm)
    rough = cv2.inpaint((orm[..., 1] * 255).astype(np.uint8), grow * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    rough = np.clip(rough + 0.15 * line, 0, 1)
    ao = 1.0 - 0.45 * line
    save8(c, os.path.join(d, "Color.png"))
    save8(nrm * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    Image.merge("RGB", [Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)) for x in (ao, rough, np.zeros_like(ao))]).save(
        os.path.join(d, "ORM.png"))
    save8((h_mm - h_mm.min()) / max(1e-6, h_mm.max() - h_mm.min()), os.path.join(d, "Height.png"))
    write_set("CH_BRICKRUB", "derived", "Bricks061 (ambientCG)", "2K", DERIVED["CH_BRICKRUB"][1], DERIVED["CH_BRICKRUB"][2])
    print(f"CH_BRICKRUB: joints {joint.mean() * 100:.1f} % of the face filled, hairline {line.mean() * 100:.2f} %, specks {specks * 100:.2f} %")


def derive_fang():
    """Hand-ground square grey bricks. One continuous set of maps so the wear crosses the joints
    and the small edge shadows disappear into the mips, instead of an overlaid screen-space grid."""
    import cv2
    rng = np.random.default_rng(734191)
    src = os.path.join(OUT, "CH_BRICK")
    d = os.path.join(OUT, "CH_FANG")
    os.makedirs(d, exist_ok=True)
    def store_map(data, path):
        pixels = (np.clip(data, 0, 1) * 255 + 0.5).astype(np.uint8)
        if pixels.ndim == 3:
            pixels = cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR)
        ok, packed = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if not ok:
            raise OSError(path)
        packed.tofile(path)

    n, unit = 4096, 512
    mm = 1000.0 * DERIVED["CH_FANG"][1] / n
    def field(cells):
        # Bicubic interpolation with a periodic neighbourhood on each side.
        grid = rng.standard_normal((cells, cells), dtype=np.float32)
        count = n // cells
        return cv2.resize(np.pad(grid, 2, mode="wrap"), (n + 4 * count,) * 2,
                          interpolation=cv2.INTER_CUBIC)[2*count:-2*count, 2*count:-2*count]

    # Keep the firing marks and pores of Bricks061. Sample only the clay of the central
    # face, excluding the lime, then overlap the samples so no wall courses survive.
    grey = arr(os.path.join(src, "Color.png"), "L")
    high = arr(os.path.join(src, "Height.png"), "L")
    raw = arr(os.path.join(src, "source", "Color.png"), "L")
    valid = cv2.distanceTransform(((raw < 0.68) & (high > 0.42)).astype(np.uint8), cv2.DIST_L2, 5)
    # The distance transform treats the image boundary as open.
    valid[:32, :] = valid[-32:, :] = 0
    valid[:, :32] = valid[:, -32:] = 0
    cy, cx = np.nonzero(valid >= 36)
    if not len(cx):
        raise ValueError("No intact brick faces in CH_BRICK")
    kernel = np.outer(np.hanning(64), np.hanning(64)).astype(np.float32)
    micro = grey - cv2.GaussianBlur(grey, (0, 0), 12)
    profile = high - cv2.GaussianBlur(high, (0, 0), 8)
    skin = np.zeros((n + 32, n + 32, 2), np.float32)
    pieces = np.dstack([micro, profile])
    for y in range(0, n, 32):
        for x in range(0, n, 32):
            k = rng.integers(len(cx))
            u, v = cx[k], cy[k]
            piece = pieces[v-32:v+32, u-32:u+32]
            skin[y:y+64, x:x+64] += np.rot90(piece, rng.integers(4)) * kernel[..., None]
    skin[:32] += skin[n:]
    skin[:, :32] += skin[:, n:]
    grain, relief = (np.clip(a / max(a.std(), 1e-6), -4, 4) for a in np.moveaxis(skin[:n, :n], 2, 0))
    del skin, pieces

    # An eight-by-eight field, abraded by hand. Each brick has a slight crown and a
    # different sheen. Local edge losses and polished corners interrupt the hairlines.
    x = np.arange(n, dtype=np.float32)[None, :] + 0.5
    y = x.T
    def edge(v):
        t = (v + 0.48 * field(32) + 0.11 * field(256)) % unit
        return np.minimum(t, unit - t) * mm
    dx, dy = edge(x), edge(y)
    loss = np.maximum(field(512) - 1.2, 0) * 2.1
    dist = np.minimum(dx, dy) - np.maximum(3.8 - np.maximum(dx, dy), 0) * 0.57
    dist -= loss + 0.20 * field(1024)
    seam = np.clip(1.42 - dist, 0, 1)
    round_over = np.clip(1 - dist / 4.2, 0, 1)**2
    rim = np.exp(-np.maximum(dist, 0) / 11)
    del dist, loss
    def variation():
        return np.repeat(np.repeat(np.clip(rng.standard_normal((8, 8), dtype=np.float32), -1.8, 1.8), unit, 0), unit, 1)
    cloud = 0.53 * field(16) + 0.29 * field(64) + 0.18 * field(256)
    polish = 0.55 * field(8) + 0.30 * field(32) + 0.15 * field(128)
    tone = variation()
    # Cool reduction-fired clay with a little warm dust embedded in the pores.
    # Pale brick dust remains in the filled seams. Local wear opens short stretches
    # of shadow and leaves the scuffed edges just a shade lighter than the body.
    fill = np.clip(0.68 + 0.33 * field(32) + 0.18 * field(128), 0, 1)
    lum = (0.458 + 0.011 * tone + 0.032 * cloud + 0.014 * grain - 0.016 * polish
           + 0.010 * rim + seam * (0.245 * fill - 0.094) + 0.013 * round_over)
    dust = 0.004 * field(32) + 0.004 * tone + 0.006 * rim
    store_map(np.dstack([lum + dust, lum, lum - 0.007 - dust]), os.path.join(d, "Color.png"))
    del lum, dust
    rough = 0.48 + 0.038 * variation() - 0.061 * polish + 0.022 * grain + 0.015 * cloud + 0.15 * rim + 0.13 * seam
    occlusion = 1.0 - (0.23 - 0.18 * fill) * seam - 0.045 * round_over - 0.025 * np.maximum(-relief, 0)
    store_map(np.dstack([occlusion, rough, np.zeros_like(rough)]), os.path.join(d, "ORM.png"))
    del rough, occlusion, tone, grain, rim
    height = (0.028 * relief + 0.085 * cloud + 0.16 * variation() - 0.105 * polish
              + 0.34 * np.sin(np.pi * dx / (unit * mm)) * np.sin(np.pi * dy / (unit * mm))
              - 0.32 * round_over - (0.36 - 0.21 * fill) * seam)
    store_map(0.52 + height / 3.0, os.path.join(d, "Height.png"))
    store_map(0.5 + 0.5 * normal_from_height(height, mm), os.path.join(d, "Normal.png"))
    write_set("CH_FANG", "derived", "Bricks061 (ambientCG)", "4K", *DERIVED["CH_FANG"][1:])


def derive_craze():
    """断纹: the crack network of a dried riverbed's mud (its relief), made the scale of old lacquer's crazing: the cracks
    thinned to hairlines (0.1-0.3 mm at 0.3 m a repeat), a little dirt in them, the cells each a breath of their own
    tone and polish (faded unevenly), a faint cupping."""
    import cv2
    src = os.path.join(OUT, "CH_CRAZESRC")
    d = os.path.join(OUT, "CH_CRAZE")
    os.makedirs(d, exist_ok=True)
    h = arr(os.path.join(src, "Height.png"), "L")
    n_px = h.shape[0]
    mm = DERIVED["CH_CRAZE"][1] * 1000.0 / n_px
    local = cv2.GaussianBlur(h, (0, 0), 9)
    crack = (h < local - 0.035).astype(np.uint8)
    crack = cv2.morphologyEx(crack, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    crack = cv2.morphologyEx(crack, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    ridge = cv2.ximgproc.thinning(crack * 255) > 0
    line = cv2.GaussianBlur(ridge.astype(np.float32), (0, 0), 0.6)
    line = np.clip(line * 2.0, 0, 1)
    # The cells: their own tone (a faded or darker patch) and a faint cupping towards the cracks.
    _, cells = cv2.connectedComponents((1 - cv2.dilate(crack, np.ones((3, 3), np.uint8))).astype(np.uint8))
    rng = np.random.default_rng(5)
    tone = rng.normal(0.0, 1.0, cells.max() + 1).astype(np.float32)[cells]
    tone = cv2.GaussianBlur(tone, (0, 0), 1.2) * 0.5
    slow = cv2.GaussianBlur(rng.standard_normal(h.shape).astype(np.float32), (0, 0), n_px / 12)
    slow /= slow.std() + 1e-6
    cup = cv2.GaussianBlur(line, (0, 0), 6)
    colour = 1.0 + 0.035 * tone + 0.05 * slow - 0.22 * line
    h_mm = -0.05 * line - 0.02 * cup
    nrm = normal_from_height(cv2.GaussianBlur(h_mm, (0, 0), 0.7), mm)
    rough = 0.45 + 0.04 * tone + 0.06 * slow + 0.25 * line
    ao = 1.0 - 0.5 * line
    c = np.repeat(np.clip(colour * 0.5, 0, 1)[..., None], 3, axis=2)
    save8(c, os.path.join(d, "Color.png"))
    save8(nrm * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    Image.merge("RGB", [Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)) for x in (ao, rough, np.zeros_like(ao))]).save(
        os.path.join(d, "ORM.png"))
    save8((h_mm - h_mm.min()) / max(1e-6, h_mm.max() - h_mm.min()), os.path.join(d, "Height.png"))
    write_set("CH_CRAZE", "derived", "mud_cracked_dry_riverbed_002 (Poly Haven)", "2k", DERIVED["CH_CRAZE"][1], DERIVED["CH_CRAZE"][2])
    print(f"CH_CRAZE: {cells.max()} cells, crack lines {line.mean() * 100:.2f} % of the face")


def derive_roofclay():
    """小青瓦: grey_roof_tiles' clay without its tiles. The roofs model every pan and cover tile, so a photographed roof's
    own courses would print a second, misaligned layout on them: the gaps between its tiles (low in its height) are
    inpainted from the faces round them, and the scales of a tile (its shading down the slope, its step onto the next)
    are filtered out of the colour, the occlusion and the relief, leaving what is finer than a tile (the clay's grain,
    soot, chips, lichen) and what is coarser (the roof's slow drift of tone)."""
    import cv2
    src = os.path.join(OUT, "CH_ROOFSRC")
    d = os.path.join(OUT, "CH_ROOFCLAY")
    os.makedirs(d, exist_ok=True)
    col = (arr(os.path.join(src, "Color.png")) * 255).astype(np.uint8)
    h = arr(os.path.join(src, "Height.png"), "L")
    orm = arr(os.path.join(src, "ORM.png"))
    n_px = h.shape[0]
    mm = DERIVED["CH_ROOFCLAY"][1] * 1000.0 / n_px
    tile = 150.0 / mm                                     # a tile is 15-19 cm in the photograph
    # The gaps: well below the faces round them (the shadowed lap of one course under the next).
    gap = (h < cv2.GaussianBlur(h, (0, 0), tile / 4) - 0.1).astype(np.uint8)
    gap = cv2.morphologyEx(gap, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    gap = cv2.dilate(gap, np.ones((5, 5), np.uint8))
    fill = cv2.inpaint(col, gap * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
    # The courses repeat: their period stands out of the spectrum as peaks above its smooth fall-off. Notched out
    # (the same notches for every channel), the courses go and the unrepeating grain, soot and lichen stay.
    lum0 = fill.mean(2)
    spec = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(lum0 - lum0.mean()))))
    peaks = (spec - cv2.GaussianBlur(spec.astype(np.float32), (0, 0), 6)) > 1.2
    cy, cx = n_px // 2, n_px // 2
    yy, xx = np.mgrid[:n_px, :n_px]
    peaks &= np.hypot(yy - cy, xx - cx) > 4                 # the slow drift of tone kept
    notch = 1.0 - np.clip(cv2.GaussianBlur(peaks.astype(np.float32), (0, 0), 2.0) * 6.0, 0, 1)
    notch = np.fft.ifftshift(notch)
    unrepeat = lambda a: np.real(np.fft.ifft2(np.fft.fft2(a) * notch)).astype(np.float32)   # noqa: E731
    c = np.clip(np.dstack([unrepeat(fill[..., i]) for i in range(3)]), 0, 255)
    fine = tile / 4
    blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)   # noqa: E731
    ao = cv2.inpaint((orm[..., 0] * 255).astype(np.uint8), gap * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    ao = np.clip(ao / np.maximum(blur(ao, fine), 1e-3), 0, 1)
    rough = cv2.inpaint((orm[..., 1] * 255).astype(np.uint8), gap * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    hh = cv2.inpaint((h * 255).astype(np.uint8), gap * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    h_mm = (hh - blur(hh, fine)) * 4.0                   # the grain only: a few tenths of a millimetre to a millimetre
    nrm = normal_from_height(blur(h_mm, 0.8), mm)
    save8(c / 255.0, os.path.join(d, "Color.png"))
    save8(nrm * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    Image.merge("RGB", [Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)) for x in (ao, rough, np.zeros_like(ao))]).save(
        os.path.join(d, "ORM.png"))
    save8((h_mm - h_mm.min()) / max(1e-6, h_mm.max() - h_mm.min()), os.path.join(d, "Height.png"))
    write_set("CH_ROOFCLAY", "derived", "grey_roof_tiles (Poly Haven)", "4k", DERIVED["CH_ROOFCLAY"][1], DERIVED["CH_ROOFCLAY"][2])
    print(f"CH_ROOFCLAY: gaps {gap.mean() * 100:.1f} % of the face inpainted")


def derive_clayskin():
    """小青瓦's skin, for each modelled tile's own face (UV0, in metres): grey_roof_tiles' clay taken only from inside its
    tiles, never across a gap or a tile's edge, and quilted (feathered patches, wrapping) into 3 m with nothing of the
    photographed layout left: the sandy grain of reduction-fired clay, its pits and chips, soot, a little lichen (its
    yellow quietened: a north-China roof is grey and dark-mossed). Each patch's own shading down its tile is levelled,
    so the modelled tiles' own light reads, and only finer detail, and a breath of each tile's tone, remains."""
    import cv2
    rng = np.random.default_rng(11)
    src = os.path.join(OUT, "CH_ROOFSRC")
    d = os.path.join(OUT, "CH_CLAYSKIN")
    os.makedirs(d, exist_ok=True)
    col = arr(os.path.join(src, "Color.png"))
    h = arr(os.path.join(src, "Height.png"), "L")
    orm = arr(os.path.join(src, "ORM.png"))
    n_px = h.shape[0]
    mm = DERIVED["CH_CLAYSKIN"][1] * 1000.0 / n_px   # (the source's 3 m on 4096 px, the output's too)
    tile = 150.0 / mm
    blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)   # noqa: E731
    # Not clay: the gaps (well below the faces round them) and a tile's edges (steep steps in the relief), well clear.
    gap = (h < blur(h, tile / 4) - 0.05).astype(np.uint8)
    gy, gx = np.gradient(blur(h, 3.0))
    edge = (np.hypot(gx, gy) > np.percentile(np.hypot(gx, gy), 82)).astype(np.uint8)
    lum0 = col.mean(2)
    dark = (lum0 < blur(lum0, 12) - 0.05).astype(np.uint8)       # the shadow line under every tile's lip
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((1, 9), np.uint8)) | cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((9, 1), np.uint8))
    bad = cv2.dilate(np.maximum(np.maximum(gap, edge), dark), np.ones((7, 7), np.uint8)).astype(np.float32)
    # Levelled: the tile-scale shading out of colour, occlusion and relief, the grain kept.
    lum = col.mean(2)
    flat = np.clip(col / np.maximum(blur(lum, tile / 5), 1e-3)[..., None] * lum.mean(), 0, 1)
    flat_l = flat.mean(2, keepdims=True)
    flat = np.clip(flat_l + (flat - flat_l) * 0.35, 0, 1)          # the lichen's yellow quietened
    ao = np.clip(orm[..., 0] / np.maximum(blur(orm[..., 0], tile / 5), 1e-3), 0, 1)
    rough = orm[..., 1]
    hp = (h - blur(h, tile / 5)) * 4.0
    # The relief: the photograph's own normals (its sand, pits and chips), the tile-scale tilt taken out.
    n0 = arr(os.path.join(src, "Normal.png")) * 2.0 - 1.0
    nd = n0 - blur(n0, tile / 5) + np.array([0, 0, 1], np.float32)
    P, S = 160, 128                                              # patch and step (inside one tile): 32 px overlaps, feathered
    N = 4096
    ramp = np.ones(P, np.float32)
    o = P - S
    ramp[:o] = np.linspace(0.02, 1.0, o)
    ramp[-o:] = np.linspace(1.0, 0.02, o)
    win = np.outer(ramp, ramp)[..., None]
    chans = np.dstack([flat, ao[..., None], rough[..., None], hp[..., None], nd])
    acc = np.zeros((N, N, chans.shape[2]), np.float32)
    wsum = np.zeros((N, N, 1), np.float32)
    integral = cv2.integral(bad)
    def dirt(y, x):
        return integral[y + P, x + P] - integral[y, x + P] - integral[y + P, x] + integral[y, x]
    picked = missed = 0
    for gy0 in range(0, N, S):
        for gx0 in range(0, N, S):
            # the cleanest of many places: least of a gap, an edge or a lip's shadow in it
            ys0 = rng.integers(0, n_px - P, 600)
            xs0 = rng.integers(0, n_px - P, 600)
            cost = [dirt(a, b) for a, b in zip(ys0, xs0)]
            i = int(np.argmin(cost))
            y, x = ys0[i], xs0[i]
            missed += cost[i] > 0.02 * P * P
            patch = chans[y:y + P, x:x + P].copy()
            k = rng.integers(0, 2)                                   # mirrored at random, never rotated (the light)
            if k:
                patch = patch[:, ::-1]
                patch[..., 6] = -patch[..., 6]                       # (mirrored: the normal's x turns)
            # each patch's mean pulled most of the way to the whole's: a breath of its own tone left
            m = patch[..., :3].reshape(-1, 3).mean(0)
            patch[..., :3] = patch[..., :3] - m * 0.75 + flat.reshape(-1, 3).mean(0) * 0.75
            ys = (np.arange(P) + gy0) % N
            xs = (np.arange(P) + gx0) % N
            acc[np.ix_(ys, xs)] += patch * win
            wsum[np.ix_(ys, xs)] += win
            picked += 1
    out = acc / np.maximum(wsum, 1e-6)
    c, a_o, r, hh = out[..., :3], out[..., 3], out[..., 4], out[..., 5]
    nrm = out[..., 6:9]
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-6)
    save8(c, os.path.join(d, "Color.png"))
    save8(nrm * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    Image.merge("RGB", [Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)) for x in (a_o, r, np.zeros_like(a_o))]).save(
        os.path.join(d, "ORM.png"))
    save8((hh - hh.min()) / max(1e-6, hh.max() - hh.min()), os.path.join(d, "Height.png"))
    write_set("CH_CLAYSKIN", "derived", "grey_roof_tiles (Poly Haven)", "4k", DERIVED["CH_CLAYSKIN"][1], DERIVED["CH_CLAYSKIN"][2])
    print(f"CH_CLAYSKIN: {picked} patches ({missed} over 2 % unclean), {bad.mean() * 100:.0f} % of the source excluded")


def derive_post():
    """One continuous wrap of stained wood. U is six metres, V is one turn of the shaft."""
    import cv2
    d = os.path.join(OUT, "CH_POST")
    os.makedirs(d, exist_ok=True)
    rng = np.random.default_rng(1212)
    h, w = 1024, 4096
    y, x = np.indices((h, w), dtype=np.float32)

    def unit(field):
        return (field - field.mean()) / max(field.std(), 1e-6)

    def sample(field, u, v):
        return cv2.remap(field, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)

    def field(rows, cols):
        return unit(sample(rng.standard_normal((rows, cols), dtype=np.float32), x * cols / w, y * rows / h))

    # Bend the fibres together over shallow undulations of the trunk. Both the displacement
    # and the source scan wrap. The scan occurs only once over the length of the post.
    drift = 4.6 * field(6, 7) + 0.85 * field(15, 19)
    v = y + drift
    scan = arr(os.path.join(OUT, "CH_NANMU", "Color.png"), "L")
    grain = sample(scan, x * scan.shape[1] / w, v * scan.shape[0] / h)
    # Long latewood bands, fine pores and the slower wear of the oil share the same coordinates.
    def blur(sx, sy):
        pad = np.pad(grain, ((40, 40), (72, 72)), mode="wrap")
        return cv2.GaussianBlur(pad, (0, 0), sx, sigmaY=sy)[40:-40, 72:-72]

    broad = blur(16, 8)
    fibres = blur(5, 1.1)
    lines = unit(fibres - broad)
    pores = unit(blur(1.2, 0.48) - fibres)
    fade = 0.65 * field(14, 6) + 0.35 * field(48, 11)
    pigment = np.tanh(0.71 * lines + 0.37 * unit(broad) + 0.30 * pores)
    # Sparse tapered checks that follow the fibre direction and close at both ends.
    checks = np.zeros_like(grain)
    for _ in range(15):
        a, b = rng.uniform(0, w), rng.uniform(0, h)
        dx = ((x - a + w / 2) % w - w / 2) / rng.uniform(85, 355)
        dy = (v - b + 0.65 * dx + h / 2) % h - h / 2
        checks = np.maximum(checks, np.clip(1 - dx * dx - np.abs(dy) * 0.83, 0, 1))

    tone = 0.45 + 0.093 * pigment + 0.025 * fade - 0.17 * checks
    rough = 0.5 - 0.083 * pigment + 0.036 * fade + 0.16 * checks
    height = 0.069 * pigment - 0.22 * checks
    # Store the shallow relief with headroom for compression and attenuate in the instance.
    normal = normal_from_height(3.0 * height, 1.0)
    save8(np.stack([tone] * 3, axis=2), os.path.join(d, "Color.png"))
    save8(np.dstack([1 - 0.48 * checks, rough, np.zeros_like(rough)]), os.path.join(d, "ORM.png"))
    save8(normal * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    write_set("CH_POST", "derived", "angli_veneer (Poly Haven)", "4k", 1.0, DERIVED["CH_POST"][2])


def derive_paintwear():
    """油饰's wear, for the iron red along each member (UV0, U along the grain), 2 m a tile, its colour neutral (the
    material's base gives the red): an old oil-and-iron-red coat on timber as it weathers. The trunk's grain telegraphing
    through it, faint (CH_NANMU, high-passed); slow fade and re-oiling, in long patches along the grain (the sun bleaches
    and chalks the oil there, lighter and rougher; where it was oiled again, deeper and smoother); the timber's own
    checks, a few long fine dark cracks along the grain the coat has followed open; the oil's fine crazing (CH_CRAZE),
    faint; and a few small worn places, the paint gone thin to the grey ground (地仗) under it."""
    import cv2
    rng = np.random.default_rng(23)
    d = os.path.join(OUT, "CH_PAINTWEAR")
    os.makedirs(d, exist_ok=True)
    n = 2048
    tile_m = DERIVED["CH_PAINTWEAR"][1]
    px_m = n / tile_m
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    def noise(su_m, sv_m):
        g = np.exp(-2.0 * np.pi ** 2 * ((fx * su_m * px_m) ** 2 + (fy * sv_m * px_m) ** 2))
        a = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * g))
        return (a - a.mean()) / (a.std() + 1e-9)
    # the grain: the veneer photograph (1 m) twice over, high-passed
    w = arr(os.path.join(OUT, "CH_NANMU", "Color.png")).mean(2)
    w = cv2.resize(np.tile(w, (2, 2)), (n, n), interpolation=cv2.INTER_AREA)
    grain = w - cv2.GaussianBlur(w, (0, 0), 12)
    grain /= grain.std() + 1e-9
    fade = noise(0.35, 0.08)                     # long patches along the grain (U is x)
    blot = noise(0.06, 0.02)
    # checks: long fine cracks along the grain, wrapping
    checks = np.zeros((n, n), np.float32)
    for _ in range(18):
        x0, y0 = rng.uniform(0, n, 2)
        L = rng.uniform(0.15, 0.7) * px_m
        xs = np.linspace(0, L, 60)
        ys = y0 + np.cumsum(rng.normal(0, 0.25, 60))
        pts = np.stack([(x0 + xs) % n, ys % n], 1)
        for k in range(59):
            if abs(pts[k + 1, 0] - pts[k, 0]) < n / 2 and abs(pts[k + 1, 1] - pts[k, 1]) < n / 2:
                t = 1.0 - abs(k / 59 - 0.5) * 2
                cv2.line(checks, tuple(np.int32(pts[k] * 16)), tuple(np.int32(pts[k + 1] * 16)), float(0.5 + 0.5 * t), 1, cv2.LINE_AA, shift=4)
    checks = np.clip(cv2.GaussianBlur(checks, (0, 0), 0.6) * 1.5, 0, 1)
    # the crazing: CH_CRAZE's crack lines (its 0.3 m made 1/6 of the tile, so it wraps)
    cz = arr(os.path.join(OUT, "CH_CRAZE", "Height.png"), "L")
    cz = cv2.resize(cz, (n // 6, n // 6), interpolation=cv2.INTER_AREA)
    cz = np.tile(cz, (6, 6))[:n, :n]
    cz = cv2.resize(cz, (n, n))
    craze = np.clip((np.median(cz) - cz) * 6.0, 0, 1)
    # worn places: a few small soft patches to the ground
    worn = np.zeros((n, n), np.float32)
    for _ in range(0):   # (11s: none; read as pink spots, a rash, on every member)
        x, y = rng.uniform(0, n, 2)
        cv2.ellipse(worn, (int(x), int(y)), (int(rng.uniform(6, 30)), int(rng.uniform(3, 10))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    worn = cv2.GaussianBlur(worn, (0, 0), 3)
    # (11q: the grain and the crazing are a millimetre's detail; drawn into the colour and the sheen they beat against
    # the pixel grid on a flat member a few metres off and came back as ribs a hand apart (A/B against the veneer:
    # gone with it). They stay, softened to the scale a visitor sees, and quieter; the patches, checks and worn places
    # carry the age.)
    grain = cv2.GaussianBlur(grain, (0, 0), 2.5)
    grain /= grain.std() + 1e-9
    craze = cv2.GaussianBlur(craze, (0, 0), 1.5)
    lum = 1.0 + 0.012 * grain + 0.10 * fade + 0.04 * blot - 0.35 * checks - 0.025 * craze
    colour = np.clip(0.45 * lum, 0, 1)[..., None] * np.ones(3, np.float32)
    ground = np.array([0.55, 0.52, 0.48], np.float32)
    colour = colour * (1 - 0.6 * worn[..., None]) + ground * 0.6 * worn[..., None]
    rough = np.clip(0.5 + 0.12 * fade + 0.05 * blot + 0.04 * craze + 0.2 * worn, 0, 1)
    ao = np.clip(1.0 - 0.6 * checks - 0.1 * craze, 0, 1)
    h_mm = 0.02 * grain - 0.3 * checks - 0.04 * craze - 0.05 * worn
    mm = 1000.0 / px_m
    nrm = normal_from_height(cv2.GaussianBlur(h_mm.astype(np.float32), (0, 0), 0.7), mm)
    save8(colour, os.path.join(d, "Color.png"))
    save8(nrm * 0.5 + 0.5, os.path.join(d, "Normal.png"))
    Image.merge("RGB", [Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)) for x in (ao, rough, np.zeros_like(ao))]).save(
        os.path.join(d, "ORM.png"))
    save8((h_mm - h_mm.min()) / max(1e-6, h_mm.max() - h_mm.min()), os.path.join(d, "Height.png"))
    write_set("CH_PAINTWEAR", "derived", "angli_veneer + mud_cracked_dry_riverbed_002 (Poly Haven)", "2k", tile_m, DERIVED["CH_PAINTWEAR"][2])
    print("CH_PAINTWEAR: written")


def srgb_to_linear(c):
    c = c / 255.0
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def tilt(name):
    n = arr(os.path.join(OUT, name, "Normal.png")) * 2 - 1
    return float(np.degrees(np.arctan2(np.hypot(n[..., 0], n[..., 1]), np.maximum(n[..., 2], 1e-3))).mean())


def stats():
    # Re-read a set only when one of its source maps or its physical scale changed.
    existing = {}
    stamp = 0
    if os.path.exists(STATS):
        with open(STATS, encoding="utf-8") as f:
            existing = json.load(f)
        stamp = os.stat(STATS).st_mtime_ns
    out = {}
    for name in list(SETS) + list(DERIVED):
        d = os.path.join(OUT, name)
        if not os.path.exists(os.path.join(d, "Color.png")):
            continue
        scale = SETS[name][3] if name in SETS else DERIVED[name][1]
        maps = [os.path.join(d, k + ".png") for k in ("Color", "Normal", "ORM", "Height")]
        known = existing.get(name, {})
        if (known.get("scale") == scale and known.get("has_height") == os.path.exists(maps[-1])
                and all(os.stat(p).st_mtime_ns < stamp for p in maps if os.path.exists(p))):
            out[name] = known
            continue
        c = np.asarray(Image.open(os.path.join(d, "Color.png")).convert("RGB").resize((256, 256), Image.BILINEAR), np.float32)
        mean = srgb_to_linear(c).reshape(-1, 3).mean(0)
        g = np.asarray(Image.open(os.path.join(d, "ORM.png")).convert("RGB").resize((256, 256), Image.BILINEAR), np.float32)[..., 1] / 255.0
        out[name] = {"color_mean": [round(float(v), 4) for v in mean], "rough_mean": round(float(g.mean()), 4), "scale": scale,
                     "has_height": os.path.exists(os.path.join(d, "Height.png")), "tilt_deg": round(tilt(name), 2)}
    with open(STATS, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(f"{k}: mean {v['color_mean']} rough {v['rough_mean']} tilt {v['tilt_deg']} deg")


def credits():
    rows = []
    for name, (src, asset, res, scale, what) in SETS.items():
        url = f"https://ambientcg.com/view?id={asset}" if src == "ambientcg" else f"https://polyhaven.com/a/{asset}"
        rows.append(f"| {name} | {asset} ({'ambientCG' if src == 'ambientcg' else 'Poly Haven'}, {res}) | {what} | {scale} m | {url} | CC0 1.0 |")
    for name, (base, scale, what) in DERIVED.items():
        rows.append(f"| {name} | derived from {base} (chenghuai_pbr.py) | {what} | {scale} m | as {base} | CC0 1.0 |")
    with open(CREDITS, "w", encoding="utf-8") as f:
        f.write("# Chenghuai's PBR sets: credits\n\nFetched and derived by `windows/Scripts/chenghuai_pbr.py`. All CC0 1.0 (public "
                "domain).\n\n| key | set | stands for | scale | source | licence |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for k in args or list(SETS):
        if k in SETS:
            try:
                fetch(k)
            except Exception as e:  # noqa: BLE001
                print(f"{k}: FAILED {e}")
    if "--derive" in sys.argv or not os.path.exists(os.path.join(OUT, "CH_BRICKRUB", "ORM.png")):
        derive_brickrub()
    if "--derive" in sys.argv or not os.path.exists(os.path.join(OUT, "CH_CRAZE", "ORM.png")):
        derive_craze()
    if "--derive" in sys.argv or not os.path.exists(os.path.join(OUT, "CH_ROOFCLAY", "ORM.png")):
        derive_roofclay()
    if "--derive" in sys.argv or not os.path.exists(os.path.join(OUT, "CH_PAINTWEAR", "ORM.png")):
        derive_paintwear()
    if "--derive" in sys.argv or not os.path.exists(os.path.join(OUT, "CH_CLAYSKIN", "ORM.png")):
        derive_clayskin()
    if "--derive" in sys.argv or "CH_POST" in args or not os.path.exists(os.path.join(OUT, "CH_POST", "ORM.png")):
        derive_post()
    if "--derive" in sys.argv or "CH_FANG" in args or not os.path.exists(os.path.join(OUT, "CH_FANG", "ORM.png")):
        derive_fang()
    credits()
    stats()
