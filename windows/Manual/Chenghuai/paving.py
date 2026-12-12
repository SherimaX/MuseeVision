"""Check finished paving, seats and bed against the measured Chinese wing.

Run after CH_BUILD_GUIDE=1 chenghuai_stock.py and Aevum stock.py.
The test uses actual triangles, including the returns of a notched
brick, plus an independent schedule for the walls and stone seats.
No Unreal or third-party Python modules are needed.
"""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
JOINT_MM = 10./14.
# Retain the surface schedule independently from the generated cutting lists.
RUB = {"FloorLarge": {"ink": 0, "oil": 1, "polishing": 1.72, "arris": 1,
                      "traffic": 0, "abrasion": 0, "specks": 0, "oil_aging": 0.81}}


def check(truth, reason):
    if not truth:
        raise ValueError(reason)


def check_rub(family, cuts):
    rub = cuts.get("rub")
    check(family in RUB and isinstance(rub, dict) and
          all(type(v) in (int, float) for v in rub.values()) and rub == RUB[family],
          f"Finish differs from the recorded paving for {family}")
    return rub


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    z: float
    X: float
    Y: float
    Z: float

    def overlap(self, other):
        v = Box(max(self.x, other.x), max(self.y, other.y), max(self.z, other.z),
                min(self.X, other.X), min(self.Y, other.Y), min(self.Z, other.Z))
        return v if v.x < v.X and v.y < v.Y and v.z < v.Z else None

    def corners(self):
        return (self.x, self.y, self.z), (self.X, self.Y, self.Z)


def solids(path, family):
    raw = path.read_bytes()
    header = re.compile(rb"^piece\|"+family.encode()+rb"\|(\d+)\|([^|]+)\|(\d+)\r?\n", re.M)
    for match in header.finditer(raw):
        key, name, size = match.groups()
        start = match.end()
        end = raw.find(b"piece|", start)
        data = raw[start:end if end > 0 else None].splitlines()
        check(len(data) == int(size) and len(data) % 3 == 0, f"Bad survey count {key}")
        verts = [tuple(map(float, row.split()[:3])) for row in data]
        axes = list(zip(*verts))
        bounds = Box(*map(min, axes), *map(max, axes))
        top, bottom, edges = Counter(), Counter(), Counter()
        for i in range(0, len(verts), 3):
            a, b, c = verts[i:i+3]
            for p, q in ((a, b), (b, c), (c, a)):
                check(p != q, f"Zero length edge at {key}")
                edges[p, q] += 1
            if a[2] == b[2] == c[2]:
                xx, yy, _ = zip(a, b, c)
                rect = min(xx), min(yy), max(xx), max(yy)
                twice = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
                check(twice != 0 and len(set(xx)) == len(set(yy)) == 2,
                      f"Invalid floor face {key}")
                (top if a[2] == bounds.Z else bottom)[rect] += 1
        check(all(n == edges[q, p] == 1 for (p, q), n in edges.items()),
              f"Open or overlapping triangle edge {key}")
        check(top and top == bottom and set(top.values()) == {2}, f"Unpaired faces {key}")
        cells = [Box(x, y, bounds.z, X, Y, bounds.Z) for x, y, X, Y in top]
        yield int(key), name.decode(), bounds, cells


def footprints(path):
    names = {"Column base", "Sill wall", "Back wall base"}
    with path.open(encoding="utf-8-sig") as f:
        return [Box(*(float(row[k]) for k in ("x0", "y0", "z0", "x1", "y1", "z1")))
                for row in csv.DictReader(f, delimiter="\t")
                if row["item"] in names and row["part"] in
                {"StoneKerb", "BrickFine", "BrickHairline", "BrickPointed"}]


def fit(field, objects):
    # Partition all three axes wherever an actual solid or socket
    # terminates. Every elementary volume must be covered exactly once.
    data = list(zip(*(p for _, box in objects for p in box.corners())))
    xs, ys, zs = (sorted(set(axis)) for axis in data)
    check(Box(xs[0], ys[0], zs[0], xs[-1], ys[-1], zs[-1]) == field, "Field mismatch")
    occupied = {}
    for name, box in objects:
        for i in range(xs.index(box.x), xs.index(box.X)):
            for j in range(ys.index(box.y), ys.index(box.Y)):
                for k in range(zs.index(box.z), zs.index(box.Z)):
                    cell = i, j, k
                    if cell in occupied:
                        if name == occupied[cell] == "support":
                            continue  # test the union of supporting masonry
                        raise ValueError(f"{name} overlaps {occupied[cell]} at {xs[i], ys[j], zs[k]}")
                    occupied[cell] = name
    for i, x in enumerate(xs[:-1]):
        for j, y in enumerate(ys[:-1]):
            for k, z in enumerate(zs[:-1]):
                if (i, j, k) not in occupied:
                    raise ValueError(f"Open joint or unsupported floor at {x, y, z}")
    return len(occupied)


def inspect(saved, source, family="FloorLarge"):
    uv = (source/(family+".chuv")).read_bytes()
    cuts = json.loads((source/(family+".stock.json")).read_text(encoding="utf-8-sig"))
    check_rub(family, cuts)
    check(uv[:4] == b"CH01" and hashlib.sha256(uv[4:]).hexdigest() == cuts["sha256"],
          "Mismatched layout")
    order = {row["number"]: row for row in cuts["parts"]}
    check(len(order) == len(cuts["parts"]), "Duplicate order")
    obstructions = footprints(saved/"Chenghuai.schedule.tsv")
    rooms, seeds = [], set()
    for key, name, bounds, solids_here in solids(saved/"Chenghuai.stock", family):
        row = order.pop(key)
        check(row["part"] == family and row["name"] == name, f"Incorrect label {key}")
        a, b = bounds.corners()
        check(all(abs(p-q) < .001 for p, q in zip(a, row["location_mm"]))
              and all(abs(r-p-q) < .001 for p, r, q in zip(a, b, row["blank_mm"])),
              f"Stock not seated at {key}")
        if name == "Lime bed" and (not rooms or rooms[-1][0].overlap(bounds) is None):
            rooms.append((Box(bounds.x, bounds.y, bounds.z, bounds.X, bounds.Y, bounds.Z+80.), []))
        field, pieces = rooms[-1]
        check(bounds.overlap(field) == bounds, f"Piece outside room {key}")
        if name == "Jin brick":
            check(row["seed"] not in seeds, f"Reused blank {key}")
            seeds.add(row["seed"])
            check(row["material"] == "Jinzhuan" and bounds.Z == field.Z and bounds.z == field.Z-80.,
                  f"Wrong layer {key}")
            w = row["fired_face_mm"]
            check(all(.50*w < span <= w+.001 for span in (bounds.X-bounds.x, bounds.Y-bounds.y)),
                  f"Sliver or oversize cut {key}")
        elif name == "Oil putty":
            check(row["material"] == "OilPutty" and abs(field.Z-bounds.Z-.22) < .001
                  and bounds.z == field.Z-80., f"Putty depth {key}")
            for box in solids_here:
                joint = min(box.X-box.x, box.Y-box.y)
                check(min(abs(joint-JOINT_MM), abs(joint-JOINT_MM*.5)) < .001, f"Joint width {key}")
        else:
            check(name == "Lime bed" and row["material"] == "GreyLime", f"Unexpected piece {key}")
        pieces.append((name, row, solids_here))
    check(not order, "Unlaid pieces")
    totals = Counter()
    for field, pieces in rooms:
        objects = [("support", cross) for box in obstructions if (cross := field.overlap(box))]
        sockets = len(objects)
        bricks, notched, area = 0, 0, 0.
        for name, row, boxes in pieces:
            for box in boxes:
                objects.append((name, box))
                if name == "Jin brick":
                    area += (box.X-box.x)*(box.Y-box.y)
                if name == "Oil putty":
                    # Include the measured freeboard in the coverage test.
                    objects.append(("recess", Box(box.x, box.y, box.Z, box.X, box.Y, field.Z)))
            if name == "Jin brick":
                bricks += 1
                notched += len(boxes) > 1
        cells = fit(field, objects)
        print(f"{(field.X+field.x)/2:g} mm axis | {bricks} bricks | {notched} returns | "
              f"{sockets} supports | {area/1.e6:.3f} m2 | {cells} volumes")
        totals.update(bricks=bricks, returns=notched, supports=sockets, rooms=1)
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saved", type=Path, default=ROOT/"Saved")
    parser.add_argument("--source", type=Path, default=ROOT/"SourceArt/Aevum/FloorLarge")
    args = parser.parse_args()
    totals = inspect(args.saved, args.source)
    check(totals == dict(rooms=3, bricks=366, returns=32, supports=11), f"Check room revision {totals}")
    print("Paving passed")
