"""Check the opening of the flower hall water stair in a measured Chenghuai build."""
import argparse
import csv
from pathlib import Path


def check_bank(rows):
    """Conservative plan bounds in millimetres. Also check the hidden visitor stop."""
    steps = sorted((p for p in rows if p["item"] == "Terrace step"),
                   key=lambda p: float(p["y1"]))
    if len(steps) != 2:
        raise ValueError("Expected two steps between the terrace and pond")
    for p, y, z in zip(steps, (-53400., -53100.), (200., 100.)):
        if (not int(p["closed"]) or
                any(abs(float(p[k])-v) > .05 for k, v in
                    [("x0", 9900.), ("x1", 11400.), ("y1", y), ("z1", z)])):
            raise ValueError("Water stair no longer follows the 1500 × 300 × 100 mm setting out")
    low = steps[-1]
    west, east, end = (float(low[k]) for k in ("x0", "x1", "y1"))
    clear = []
    spans = []
    for row in rows:
        if row["item"] not in {"Edge rock", "Pond guard"}:
            continue
        x0, x1, y0, y1 = (float(row[k]) for k in ("x0", "x1", "y0", "y1"))
        if row["item"] == "Edge rock":
            if x1 >= 8100 and x0 <= 13200 and y1 >= -55200 and y0 < -53700:
                raise ValueError(f'Bank rock {row["group"]} enters the terrace')
            if y0 < end and y1 > -53700:
                clear.append(max(west - x1, x0 - east))
        elif y0 < end+700 and x1 > west and x0 < east:
            spans.append((x0, x1, y0, y1))
    if not clear or min(clear) < 11.95:
        raise ValueError(f"Rocks in the water stair bedding, minimum clearance {min(clear, default=None)}")
    # At the centreline of a 300 mm radius visitor the rail ends the walk
    # 50 mm before the low nose. Include a little more width on each side.
    left, right = west+200., east-200.
    for x0, x1, y0, y1 in sorted(spans):
        if x1 < left or x0 > right:
            continue
        if x0 > left+.05 or abs(y0-end-250.) > .05 or abs(y1-end-300.) > .05:
            raise ValueError(f"Water stair stop displaced at {left}")
        left = max(left, x1)
    if left < right:
        raise ValueError("Missing pond stop across the foot of the stair")
    return dict(treads=len(steps), opening_mm=east-west, rock_clearance_mm=min(clear),
                capsule_stop_before_edge_mm=50.)


def survey(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schedule", type=Path, nargs="?",
                    default=Path(__file__).resolve().parents[2]/"Saved/Chenghuai.schedule.tsv")
    print(check_bank(survey(ap.parse_args().schedule)))
