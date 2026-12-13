"""Survey Chenghuai window seats and inspect the five fixed backlit views."""
import argparse
import csv
from pathlib import Path

SAVED = Path(__file__).resolve().parents[2]/"Saved"
# Pose is x, y, feet, yaw, pitch. Use fixed_height, 70 degree horizontal
# field of view and hour 15.75. Rectangles scale from a 1920 x 1080 frame.
VIEWS = {
    "sqSouthLow": ((-11.55, -20.45, -0.43, -67, -20), (612, 153, 1010, 712)),
    "sqRearLow": ((-17.81, -59.45, -0.31, 54, -33), (1178, 0, 1432, 335)),
    "gapInner": ((-10.5, -20.45, -0.43, -111, -20), (500, 156, 856, 720)),
    "gapNormal": ((-11.02, -20.26, -0.45, -90, -14), (398, 308, 766, 730)),
    "gapOblique": ((-11.92, -20.95, -0.43, -54, -19), (869, 187, 1186, 778)),
}


def survey(path):
    with path.open(encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))

    def boxes(name, triangles):
        out = []
        for r in rows:
            if r["item"] != name:
                continue
            if r["closed"] != "1" or int(r["triangles"]) != triangles:
                raise ValueError(f"Unexpected {name} solid {r['group']}")
            out.append(tuple(float(r[k]) for k in ("x0", "y0", "z0", "x1", "y1", "z1")))
        if len(out) != 14 or len(set(out)) != 14:
            raise ValueError(f"Check {name} count or duplicates")
        return set(out)

    seats = boxes("Sill wall", 12)
    sills = boxes("Splayed sill", 28)
    boards = boxes("Sill board", 44)
    for x, y, z, X, Y, Z in sills:
        span = min(X-x, Y-y)
        if abs(span-340) > .001 or abs(Z-z-790) > .001:
            raise ValueError(f"Wall section at {x}, {y}")
        a, b = (30, 10) if X-x < Y-y else (10, 30)
        seats.remove((x, y, z-50, X, Y, z))
        boards.remove(tuple(round(v, 3) for v in (x-a, y-b, Z, X+a, Y+b, Z+60)))
    print("14 window bases seated, all 14 sill boards at bearing elevation")


def light_test(directory):
    from PIL import Image
    bad = []
    for view, (_, rect) in VIEWS.items():
        with Image.open(directory/(view+".png")) as shot:
            w, h = shot.size
            if w*9 != h*16 or w < 1920:
                raise ValueError("Expected a 16 by 9 frame at 1080p or above")
            zone = shot.convert("L").crop(tuple(round(v*w/1920) for v in rect))
            hist = zone.histogram()
            if sum(hist[10:95]) < .2*zone.width*zone.height:
                raise ValueError(f"Verify camera and exposure at {view}")
            count = sum(hist[181:])
            print(view, count, "bright pixels in the shaded return")
            if count:
                bad.append(view)
    if bad:
        raise ValueError(f"Inspect masonry light leaks in {bad}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", type=Path, default=SAVED/"Chenghuai.schedule.tsv")
    parser.add_argument("--shots", type=Path, help="Optional folder of fixed UE captures. Needs Pillow.")
    args = parser.parse_args()
    survey(args.schedule)
    if args.shots:
        light_test(args.shots)
