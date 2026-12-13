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


def check_return(rows):
    """Keep the small sloping stone off the walking line and below the upper tread."""
    stones = [r for r in rows if r["item"] == "Water stair return"]
    if len(stones) != 1:
        raise ValueError("Expected one return east of the pond stair")
    stone = stones[0]
    if stone["part"] != "Granite" or not int(stone["closed"]) or int(stone["triangles"]) < 32:
        raise ValueError("Missing facets or wrong stock on the east return")
    if (abs(float(stone["x0"])-11412.) > .05 or abs(float(stone["y0"])+53688.) > .05
            or float(stone["z0"]) >= 0 or not 0 < float(stone["z1"]) < 200.):
        raise ValueError("Check the open margins and height of the east return")
    return dict(returns=1, height_mm=float(stone["z1"]))


def check_masonry(rows):
    """The step shoulders meet the backing at Y. A mortar bed closes each bearing."""
    course = ("Water stair footing", "Water stair plinth", "Terrace step")
    stones = [r for r in rows if r["item"] in course]
    if len(stones) != 4 or any(int(s["triangles"]) <= 12 or not int(s["closed"]) for s in stones):
        raise ValueError("Expected four dressed solids from bed to stair")
    toe, base, top, low = sorted(stones, key=lambda r: (float(r["z0"]), float(r["y0"])))
    if (toe["item"], base["item"]) != course[:2] or float(toe["z0"]) > -850.:
        raise ValueError("Water stair foundation misses the pond bed")
    joints = [r for r in rows if r["part"] == low["part"] and r["item"] == "Lime pointing"
              and 9900. <= float(r["x0"]) < float(r["x1"]) <= 11400.
              and -53700. <= float(r["y0"]) < float(r["y1"]) <= -53100.]
    contacts = [("z", toe["z1"], base["z0"], 6.), ("z", base["z1"], top["z0"], 5.),
                ("y", -53700., top["y0"], 3.), ("y", top["y1"], low["y0"], 3.)]
    if len(joints) != 4 or abs(float(low["z0"])-float(top["z0"])) > .05:
        raise ValueError("Both steps need a common bed and filled joints")
    for axis, start, end, width in contacts:
        match = [r for r in joints if abs(float(r[axis+"0"])-float(start)) < .05
                 and abs(float(r[axis+"1"])-float(end)) < .05]
        if (len(match) != 1 or abs(float(end)-float(start)-width) > .05
                or float(match[0]["x1"])-float(match[0]["x0"]) < 1400.):
            raise ValueError(f"Check the {width} mm lime joint at {start}")
    return dict(dressed_blocks=len(stones), filled_joints=len(joints))


def check_stair_stock(parts):
    """Check the two neighbouring cuts and the origin of the mortar."""
    steps = sorted((p for p in parts if p["name"] == "Terrace step"), key=lambda p: p["bed_mm"])
    if len(steps) != 2:
        raise ValueError("Expected two dressed pond treads")
    upper, lower = steps
    if (not upper.get("source") or upper["source"] != lower["source"]
            or upper["seed"] != lower["seed"]
            or any(p["material"] != "Jinshan" for p in steps)):
        raise ValueError("The two treads must come from the same Jinshan block")
    kerf = upper["kerf_mm"]
    remaining = lower["bed_mm"] - upper["bed_mm"] - upper["blank_mm"][2]
    if abs(kerf - 4.5) > .01 or abs(remaining-kerf) > .05:
        raise ValueError("Saw allowance is missing between the two treads")
    joints = [p for p in parts if p["name"] == "Lime pointing"]
    if len(joints) < 4 or any(p["material"] != "GreyLime" or p.get("cut") != "placed"
                              or "kerf_mm" in p for p in joints):
        raise ValueError("Use placed lime in the stair and landing joints")
    return dict(tread_block=upper["source"], kerf_mm=kerf, lime=len(joints))


def check_pond_order(parts, order):
    """Join the free surface in the site order to the quarry frame of each stone."""
    contact = set(order["contact"])
    if {p["name"] for p in parts if "exposure" in p} != contact:
        raise ValueError("Pond contact list differs from the retained granite")
    for p in parts:
        if p["name"] not in contact:
            continue
        profile = p["exposure"]
        level = profile["bed_level_mm"] - p["bed_mm"] + p["location_mm"][2]
        if (any(profile[k] != v for k, v in order["water"].items())
                or abs(level - order["water"]["level_mm"]) > .05 or profile["rise_mm"] <= 0):
            raise ValueError(f"Check installed water level for {p['name']}")


def check_terrace(rows):
    """Check dressing envelopes at three heights, including the concealed hall projection."""
    from collections import Counter
    from itertools import combinations
    names = {"Terrace footing": 5, "Terrace face": 6, "Terrace cap": 5, "Terrace paving": 7,
             "Terrace core": 2}
    pieces = [r for r in rows if r["item"] in names]
    if Counter(r["item"] for r in pieces) != names:
        raise ValueError("Missing member in the flower hall terrace")
    joints = [r for r in rows if r["item"] == "Lime pointing" and r["part"] == "Granite"
              and float(r["y0"]) < -53700.]
    if len(joints) != 27:
        raise ValueError("Missing bed or head joint")
    for r in pieces + joints:
        if not int(r["closed"]):
            raise ValueError(f"Open member {r['item']} {r['group']}")
        if r["item"] in names and r["item"] != "Terrace core":
            if r["part"] != "Granite" or int(r["triangles"]) <= 12:
                raise ValueError(f"Undressed stone {r['group']}")
    # Plane bounds intentionally include the little rolls of the arrises.
    def extent(p, axis):
        return float(p[axis + "1"]) - float(p[axis + "0"])

    def overlap(a, b, axis):
        return (min(float(a[axis+"1"]), float(b[axis+"1"]))
                - max(float(a[axis+"0"]), float(b[axis+"0"])))

    for a, b in combinations(pieces + joints, 2):
        if all(overlap(a, b, axis) > .05 for axis in "xyz"):
            raise ValueError(f"Overlap between {a['item']} {a['group']} and {b['item']} {b['group']}")
    for z, back in [(-25., -55150.), (95., -55200.), (240., -55200.)]:
        level = [r for r in pieces + joints if float(r["z0"]) < z < float(r["z1"])]
        if any(float(r["x0"]) < 8099.95 or float(r["x1"]) > 13200.05
               or float(r["y0"]) < back-.05 or float(r["y1"]) > -53699.95 for r in level):
            raise ValueError(f"Course enters a neighbour at {z} mm")
        area = sum(extent(r, "x") * extent(r, "y") for r in level)
        if abs(area - 5100. * (-53700.-back)) > 1000.:
            raise ValueError(f"Incomplete course at {z} mm")
    top = [r for r in pieces if r["item"] in {"Terrace paving", "Terrace cap"}]
    if any(abs(float(r["z1"])-300.) > .05 for r in top):
        raise ValueError("Uneven landing")
    if not any(float(r["x0"]) <= 9800. and float(r["x1"]) >= 11500.
               and abs(float(r["y1"])+53700.) < .05 for r in top):
        raise ValueError("Cap joint at the head of the stair")
    paths = [r for r in rows if r["item"] in {"Path kerb", "Pebble path"}
             and float(r["y0"]) < -53700. and float(r["y1"]) > -55200.]
    for key, x in [("x1", 8100.), ("x0", 13200.)]:
        if sum(abs(float(r[key])-x) < .05 for r in paths) != 3:
            raise ValueError("Path and two kerbs must finish against each end")
    return dict(stones=len(pieces)-2, lime=len(joints), area_m2=7.65)


def survey(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schedule", type=Path, nargs="?",
                    default=Path(__file__).resolve().parents[2]/"Saved/Chenghuai.schedule.tsv")
    measured = survey(ap.parse_args().schedule)
    print(check_bank(measured), check_masonry(measured), check_terrace(measured), check_return(measured))
