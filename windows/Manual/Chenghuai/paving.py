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
                      "traffic": 0, "abrasion": 0, "specks": 0, "oil_aging": 0.81},
       "GardenTile": {"ink": 0, "oil": 0.36, "polishing": 1.21, "arris": 0.53,
                      "traffic": 0, "abrasion": 0, "specks": 0, "oil_aging": 0.38},
       "FloorSmall": {"ink": 0, "oil": 0.85, "polishing": 1.02, "arris": 1.89,
                      "traffic": 0, "abrasion": 0, "specks": 0, "oil_aging": 0.64}}


def check(truth, reason):
    if not truth:
        raise ValueError(reason)


PUTTY = {"GardenTile": {"lime": 1., "bamboo": .08, "tung": .34, "powder": 0.8,
                        "dry_ks": [.0738194, .14879887, .35022692]},
         "FloorSmall": {"lime": 1., "flour": 2., "lampblack": .7, "tung": 2.5,
                        "scatter_ratio": 3, "dry_ks": [5.7588423, 4.5340508, 4.2056123]}}
PUTTY["FloorLarge"] = dict(PUTTY["FloorSmall"])


def check_putty(family, cuts):
    check(cuts.get("putty") == PUTTY.get(family), f"Check filler recipe for {family}")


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


# Design envelopes in plan mm, independent of the triangulation. The
# lowest elevation is the top of the platform, including the 2 mm
# overlap of the platform body with its kerb, where present.
FIELDS = {
    "GardenTile": (
        Box(2610, -56060, 22, 3360, -22740, 148),       # covered walk
        Box(6890, -59110, 322, 14410, -55540, 448),    # flower hall
        Box(13340, -50310, 222, 16060, -46390, 348),   # water pavilion
    ),
    "FloorLarge": (
        Box(-14360, -51560, 602, -4040, -43640, 748),
        Box(-17360, -50560, 372, -15040, -45640, 498),
        Box(-3360, -50560, 372, -1040, -45640, 498),
    ),
    "FloorSmall": (
        Box(-20360, -22560, 152, -2640, -17340, 298),     # inverted row
        Box(-1960, -22160, 752, 1960, -17340, 898),       # entrance
        Box(-20360, -41060, 302, -14940, -31340, 448),    # side halls
        Box(-3460, -41060, 302, 1960, -31340, 448),
        Box(-20360, -61560, 152, 1960, -56440, 298),      # rear row
        Box(-16060, -29660, 322, -11240, -28840, 448),   # southern galleries
        Box(-7160, -29660, 322, -2340, -28840, 448),
        Box(-16060, -30660, 322, -15240, -30340, 448),
        Box(-3160, -30660, 322, -2340, -30340, 448),
        Box(-16400, -43000, 330, -14950, -41400, 448),   # west turn
        Box(-16400, -45350, 630, -14950, -43350, 748),
        Box(-14950, -45350, 630, -14700, -43900, 748),
        Box(-3450, -43000, 330, -2000, -41400, 448),      # east turn
        Box(-3450, -45350, 630, -2000, -43350, 748),
        Box(-3700, -45350, 630, -3450, -43900, 748),
        Box(-10600, -29300, 330, -7800, -27200, 448),     # festooned gate
    ),
}


# Measured number of transverse courses and first full joint count.
# The short, single-paver returns have no interior joints across the walk.
GALLERIES = dict(zip(FIELDS["FloorSmall"][5:15], [
    (12, 1), (12, 1), (2, 0), (2, 0),
    (4, 3), (5, 3), (4, 0), (4, 3), (5, 3), (4, 0),
]))


# Independent shop drawing, x and y counts before trimming to the kerb.
GARDEN_COURSES = dict(zip(FIELDS["GardenTile"], [(2,82), (19,9), (7,10)]))


def inspect_square_courses(field, joints, seats):
    """Measure the lines through every course, including the two cut ends."""
    for axis, (u,v) in enumerate(((0,1),(1,0))):
        def local(b):
            lo, hi = b.corners()
            return lo[u], hi[u], lo[v], hi[v]
        start, stop, first, last = local(field)
        count, width = GARDEN_COURSES[field][u], GARDEN_COURSES[field][v]
        # Midpoints of the actual edge returns stay well clear of
        # intersecting joint lines, even on the narrow covered walk.
        along = [start]+[(start+stop)*.5+(i-count*.5)*(410.+JOINT_MM)
                         for i in range(1,count)]+[stop]
        across = [(first+last)*.5+(i-width*.5)*(410.+JOINT_MM) for i in range(1,width)]
        excluded = [local(s) for s in seats if s.Z > field.Z-60.]
        measured = [local(j) for j in joints]
        for a,b in zip(along,along[1:]):
            p = (a+b)*.5
            expected = [x for x in across if not any(i <= p <= k and j <= x <= l
                                                    for i,k,j,l in excluded)]
            actual = sorted({(c+d)*.5 for lo,hi,c,d in measured
                             if lo < p < hi and abs(d-c-JOINT_MM) < .001})
            check(len(actual)==len(expected) and all(abs(x-y)<.001 for x,y in zip(actual,expected)),
                  f"Square courses out of line on axis {axis} at {p:.3f} mm")


def inspect_bond(field, joints, seats=()):
    if field in GARDEN_COURSES:
        inspect_square_courses(field, joints, seats)
        return
    if field not in GALLERIES:
        return
    n, first = GALLERIES[field]
    along_x = field.X-field.x > field.Y-field.y
    def local(b):
        return (b.x, b.X, b.y, b.Y) if along_x else (b.y, b.Y, b.x, b.X)
    start, stop, lo, hi = local(field)
    pitch = 410.+JOINT_MM
    cross = [local(b) for b in joints]
    for row in range(n):
        probe = start+(row+.5)*(stop-start)/n
        # Intersect the paste, not the paving module generator. Skip the
        # half joints against the kerb and count a cut across two faces once.
        actual = sorted({(x+y)/2. for a, b, x, y in cross
                         if a < probe < b and abs(y-x-JOINT_MM) < .001})
        count = first + (row % 2 if first else 0)
        expected = [(lo+hi)/2. + (i-(count-1)/2.)*pitch for i in range(count)]
        # Do not expect a trace where a drum or a wall replaces the paste.
        covered = [local(b) for b in seats if b.Z > field.Z-60.]
        expected = [u for u in expected if not any(a <= probe <= b and x <= u <= y
                                                   for a, b, x, y in covered)]
        check(len(actual) == len(expected) and all(abs(u-v) < .001 for u, v in zip(actual, expected)),
              f"Wrong bond at {field.x}, {field.y}, course {row+1}: {actual}")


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


def footprints(path, family):
    names = {"Column base", "Sill wall", "Back wall base"}
    if family in {"FloorSmall", "GardenTile"}:
        names.update({"Kerb side", "Drum base", "Back wall plaster"})
    with path.open(encoding="utf-8-sig") as f:
        return [Box(*(float(row[k]) for k in ("x0", "y0", "z0", "x1", "y1", "z1")))
                for row in csv.DictReader(f, delimiter="\t")
                if row["item"] in names and row["part"] in
                {"StoneKerb", "BrickFine", "BrickHairline", "BrickPointed", "PlasterRoom"}]


def fit(field, objects):
    # Partition all three axes wherever an actual solid or socket
    # terminates. Every elementary volume must be covered exactly once.
    # The support survey records micrometres, whereas the stock file
    # uses 0.1 micrometres. Compare at the coarser precision only here.
    objects = [(name, Box(*(round(x, 3) for p in box.corners() for x in p)))
               for name, box in objects]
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
    check_putty(family, cuts)
    check(uv[:4] == b"CH01" and hashlib.sha256(uv[4:]).hexdigest() == cuts["sha256"],
          "Mismatched layout")
    if family == "GardenTile":
        beds = {p["number"] for p in cuts["parts"] if p["material"] == "PackedSand"}
        mixes = cuts.get("grindings", [])
        check(len(beds)==len(mixes)==3 and beds=={v["bed"] for v in mixes}
              and sorted(v["fired"] for v in mixes)==[70,164,171],
              "Check the grinding record for each sand bed")
        for v in mixes:
            check(v["powder_mm3"]>0 and len(v["surface_ks"])==3 and
                  all(.5 < a < 6. for a in v["surface_ks"]), "Check the rubbed joint")
    order = {row["number"]: row for row in cuts["parts"]}
    check(len(order) == len(cuts["parts"]), "Duplicate order")
    obstructions = footprints(saved/"Chenghuai.schedule.tsv", family)
    rooms = [(field, []) for field in FIELDS[family]]
    seeds = set()
    brick, material, depth = {
        "FloorLarge": ("Jin brick", "Jinzhuan", 80),
        "FloorSmall": ("Square brick", "Fangzhuan", 60),
        "GardenTile": ("Square brick", "Fangzhuan", 60),
    }[family]
    for key, name, bounds, solids_here in solids(saved/"Chenghuai.stock", family):
        row = order.pop(key)
        check(row["part"] == family and row["name"] == name, f"Incorrect label {key}")
        a, b = bounds.corners()
        check(all(abs(p-q) < .001 for p, q in zip(a, row["location_mm"]))
              and all(abs(r-p-q) < .001 for p, r, q in zip(a, b, row["blank_mm"])),
              f"Stock not seated at {key}")
        found = [(field, pieces) for field, pieces in rooms
                 if bounds.overlap(field) == bounds]
        check(len(found) == 1, f"Piece outside a single room {key}")
        field, pieces = found[0]
        if name == brick:
            check(row["seed"] not in seeds, f"Reused blank {key}")
            seeds.add(row["seed"])
            check(row["material"] == material and row["kiln"]["thickness"] == depth and bounds.Z == field.Z and bounds.z == field.Z-depth,
                  f"Wrong layer {key}")
            w = row["fired_face_mm"]
            check(w in ((500., 565.) if depth == 80 else (410.,)), f"Unspecified face {key}")
            # Short stock at a wall, drum or column must touch a socket.
            # A half bond ends with matched cuts on the two sides of a walk.
            gallery = depth == 60 and field in GALLERIES
            minimum = w*(.2 if gallery else .5)
            if depth == 60 and any(not (x.X < bounds.x or x.x > bounds.X or x.Y < bounds.y or
                                        x.y > bounds.Y or x.Z <= bounds.z or x.z >= bounds.Z)
                                   for x in obstructions):
                minimum = 0.
            check(all(minimum < span <= w+.001 for span in (bounds.X-bounds.x, bounds.Y-bounds.y)),
                  f"Sliver or oversize cut {key}")
        elif name == "Oil putty":
            check(row["material"] == "OilPutty" and abs(field.Z-bounds.Z) < .001
                  and bounds.z == field.Z-depth, f"Putty depth {key}")
            for box in solids_here:
                joint = min(box.X-box.x, box.Y-box.y)
                check(min(abs(joint-JOINT_MM), abs(joint-JOINT_MM*.5)) < .001, f"Joint width {key}")
        else:
            bed = ("Sand bed", "PackedSand") if family == "GardenTile" else ("Lime bed", "GreyLime")
            check((name, row["material"]) == bed, f"Unexpected piece {key}")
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
                if name == brick:
                    area += (box.X-box.x)*(box.Y-box.y)
            if name == brick:
                bricks += 1
                notched += len(boxes) > 1
        inspect_bond(field, [b for label, b in objects if label == "Oil putty"],
                     [b for label, b in objects if label == "support"])
        cells = fit(field, objects)
        print(f"{(field.X+field.x)/2:g} mm axis | {bricks} bricks | {notched} returns | "
              f"{sockets} supports | {area/1.e6:.3f} m2 | {cells} volumes")
        totals.update(bricks=bricks, returns=notched, supports=sockets, rooms=1)
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saved", type=Path, default=ROOT/"Saved")
    parser.add_argument("--family", choices=FIELDS)
    parser.add_argument("--source", type=Path, help="Path to one stock family. Requires --family.")
    args = parser.parse_args()
    if args.source and not args.family:
        parser.error("--source requires --family")
    for family in ([args.family] if args.family else FIELDS):
        totals = inspect(args.saved, args.source or ROOT/"SourceArt/Aevum"/family, family)
        if family == "FloorLarge":
            check(totals == dict(rooms=3, bricks=366, returns=32, supports=11), f"Check room revision {totals}")
        elif family == "FloorSmall":
            check(totals == dict(rooms=16, bricks=2273, returns=129, supports=59), f"Check gallery revision {totals}")
        elif family == "GardenTile":
            check(totals == dict(rooms=3, bricks=405, returns=8, supports=6), f"Check Suzhou revision {totals}")
        print(f"{family} passed {dict(totals)}")
