"""Repeatable floor review in the Chenghuai test game.

Run without arguments for the Live shots JSON, or pass its finished output
directory to measure the three repeated views. Requires Pillow and NumPy for
analysis only. Check the screenshots as well. This flags isolated dark marks
in a known crop under one lighting condition, including any real dark grains.
It is not a measure of photorealism or a generic denoiser benchmark.
"""
import argparse
import json
from pathlib import Path
from statistics import median


def request(run):
    corner = [-10.14, -49.22, -.32, 28, -8]
    poses = [
        ("jinSpotsA", corner),
        ("jinEntry", [-9.21, -49.03, -.46, 91, -8]),
        ("jinGlaze", [-11.13, -47.82, -.32, 50, -11]),
        ("jinSpotsB", corner),
        ("jinTool", [-9.82, -48.1, -.6, 122, -43]),
        ("fangNear", [-9.08, -47.5, -.03, -127, -52]),
        ("jinSpotsC", corner),
        ("fangAxis", [-9.2, -46., .75, -90, -22]),
    ]
    return dict(id=run, photo=False, fixed_height=True, settle=2.36, perf=1.01, fov=70,
                wait_material="/Game/Museum/Materials/Chenghuai/MI_Ch_FloorLarge.MI_Ch_FloorLarge",
                shots=[dict(name=n, pose=p, hour=15.75) for n, p in poses])


def count_marks(mask):
    # Eight-connected components. Include diagonal and multi-pixel dots.
    pending = set(zip(*mask.nonzero()))
    count = 0
    while pending:
        todo = [pending.pop()]
        count += 1
        while todo:
            y, x = todo.pop()
            for i in range(y-1, y+2):
                for j in range(x-1, x+2):
                    if (i, j) in pending:
                        pending.remove((i, j))
                        todo.append((i, j))
    return count


def inspect(folder):
    import numpy as np
    from PIL import Image

    done = json.loads((folder/"done.json").read_text(encoding="utf-8-sig"))
    if done.get("failed") or not done.get("files"):
        raise ValueError("Incomplete capture")
    masks, levels = [], []
    for suffix in "ABC":
        with Image.open(folder/("jinSpots"+suffix+".png")) as im:
            if im.size not in ((1920, 1080), (3840, 2160)):
                raise ValueError("Unexpected camera dimensions")
            scale = im.width//1920
            crop = tuple(k*scale for k in (533, 477, 1146, 627))
            grey = np.asarray(im.crop(crop).convert("L"), dtype=np.float32)
        # Darker than all four neighbours. The border exclusion also
        # discards wrapped samples and the ends of oblique course lines.
        d = 6*scale
        outer = np.minimum.reduce([np.roll(grey, s, a) for s in (-d, d) for a in (0, 1)])
        mask = (grey < outer*.68) & (outer-grey > 18.)
        masks.append(mask[d:-d, d:-d])
        levels.append(round(float(grey.mean()), 2))
    persistent = np.logical_and.reduce(masks)
    return dict(width=1920*scale, mean_grey=levels, marks=list(map(count_marks, masks)),
                pixels=[int(m.sum()) for m in masks], common_pixels=int(persistent.sum()),
                seconds=round(done["seconds"], 2),
                fps=round(median(p["fps"] for p in done["perf"].values()), 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--id", default="floor_rt")
    args = parser.parse_args()
    print(json.dumps(inspect(args.folder) if args.folder else request(args.id), indent=2))
