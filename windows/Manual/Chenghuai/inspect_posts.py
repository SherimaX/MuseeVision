"""Detect 4K Nanite dropouts in the red columns of Chenghuai.

Use with a running 3840x2160 -Live game and the normal device profile.
--capture asks live.py for the fixed views. To check an older run, supply
one or more directories covering the views. This is a continuity check
on a specific paint and exposure, not a measure of historical accuracy.
"""
import argparse
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


WINDOWS = Path(__file__).resolve().parents[2]
VIEWS = {
    "redPond": "-10.62,-44.45,.375,138,5",
    "redShade": "-15.44,-30.80,.28,-12,0",
    "axisRed": "-11.15,-43.537,.35,-90,0",
    "axisSide": "-10.688,-44.00,.24,180,0",
    "axisPond": "-10.812,-44.33,.48,136,12",
    "axisSmall": "-15.399,-30.785,.27,-16,0",
    "axisTall": "-11.15,-43.534,.32,-90,42",
    "axisDark": "-11.15,-43.538,.12,-90,-38",
}
BANDS = {"redPond": (.385, .637), "redShade": (.351, .612)}


def examine(path):
    with Image.open(path) as im:
        w, h = im.size
        if (w, h) != (3840, 2160):
            raise ValueError(f"{path} needs 3840 x 2160. Smaller views hid the defect.")
        a, b = BANDS.get(path.stem, (.444, .556))
        crop = im.crop((int(w*a), int(h*.07), int(w*b), int(h*.92)))
        r, g, blue = np.asarray(crop.convert("RGB"), dtype=np.int16).transpose(2, 0, 1)
        red = (r > g*1.4+5) & (r > blue*1.07)
        edges = np.abs(np.diff(r, axis=1)) > 25
        # At the gallery the same queue overflow punctures the solid
        # wall to the left. Green leaves should never be visible there.
        leaves = 0
        if path.stem == "redShade":
            wall = im.crop((50, int(h*.08), int(w*.216), int(h*.92)))
            r, g, blue = np.asarray(wall.convert("RGB"), dtype=np.int16).transpose(2, 0, 1)
            leaves = np.count_nonzero((g > r+11) & (g > blue+9))
        return red.mean(), edges.mean(), leaves


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--capture", action="store_true")
    source.add_argument("--from", dest="runs", type=Path, nargs="+")
    args = parser.parse_args()
    if args.capture:
        root = WINDOWS / "Saved/Live/shots"
        existing = set(root.glob("postTest_*"))
        subprocess.run([sys.executable, "-B", str(WINDOWS/"Scripts/live.py"), "shots", "postTest",
                        *(f"{name}={pose}" for name, pose in VIEWS.items()),
                        "--hour", "15.75", "--settle", "2.37", "--perf", "1.01",
                        "--fixed-height", "--fov", "70"], check=True)
        args.runs = list(set(root.glob("postTest_*")) - existing)
        if len(args.runs) != 1 or not (args.runs[0]/"done.json").is_file():
            raise SystemExit("Expected one new, complete capture")
    passed = True
    for name in VIEWS:
        matches = [d/(name+".png") for d in args.runs if (d/(name+".png")).is_file()]
        if len(matches) != 1:
            raise SystemExit(f"Expected exactly one {name}.png, found {len(matches)}")
        coverage, edge, leaves = examine(matches[0])
        ok = coverage >= .99 and edge <= .005 and leaves <= 100
        print(f"{name:12} {coverage:8.3%} red, {edge:7.3%} strong edges, {leaves} green pixels",
              "pass" if ok else "inspect")
        passed &= ok
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
