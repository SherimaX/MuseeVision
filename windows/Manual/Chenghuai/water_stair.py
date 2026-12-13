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


def check_pavilion(rows):
    """Follow both posts and the two measured head joints to piers in the water."""
    from math import isclose, isfinite

    def centre(row, axis):
        return (float(row[axis+"0"])+float(row[axis+"1"]))/2

    def at(value, target):
        return isclose(float(value), float(target), abs_tol=.05)

    def across(row, axis, x, margin=0.):
        return float(row[axis+"0"])+margin <= x <= float(row[axis+"1"])-margin

    piers = [s for s in rows if s["item"] == "Water pavilion pier"]
    beds = [s for s in rows if s["item"] == "Lime pointing" and s["part"] == "Granite"
            and 12950 < centre(s, "x") < 13500 and -50700 < centre(s, "y") < -46000]
    course = [s for s in rows if s["item"] == "Platform footing" and s["part"] == "StoneKerb"
              and at(s["x0"], 12950.) and at(s["x1"], 13135.)
              and -50700 < centre(s, "y") < -46000]
    posts = [s for s in rows if s["item"] == "Column" and at(centre(s, "x"), 13300.)
             and -50700 < centre(s, "y") < -46000]
    for group in (course, posts, piers, beds):
        group.sort(key=lambda s: centre(s, "y"))
    if (len(course), len(posts), len(piers), len(beds)) != (3, 2, 4, 4):
        raise ValueError("Expect three front stones, two posts and four bedded water piers")
    seats = [centre(s, "y") for s in posts]
    for left, right in zip(course, course[1:]):
        a, b = float(left["y1"]), float(right["y0"])
        if not at(b-a, 3.) or not at(left["z0"], -100.) or not at(right["z0"], -100.):
            raise ValueError("Check pavilion front course and head joints")
        seats.append((a+b)/2)
    joints = 0
    for y, block, pad in zip(sorted(seats), piers, beds):
        if (block["part"] != "Granite" or int(block["triangles"]) <= 12 or
                not int(block["closed"]) or not int(pad["closed"]) or
                not isfinite(float(block["z0"])) or float(block["z0"]) > -850.):
            raise ValueError("Missing dressed stone between bed and pavilion")
        if not at(y, centre(block, "y")) or not at(y, centre(pad, "y")):
            raise ValueError("Pier misses a column or a beam joint")
        if (not at(pad["z1"], -100.) or not at(pad["z0"], -106.) or
                not at(block["z1"], pad["z0"])):
            raise ValueError("Missing 6 mm lime bed above a water pier")
        if (not all(across(block, k[0], float(pad[k]), 5.) for k in ("x0", "y0", "x1", "y1")) or
                not across(pad, "x", centre(course[0], "x"), 20.) or
                not across(pad, "x", centre(posts[0], "x"), 20.) or
                not across(pad, "y", y, 100.)):
            raise ValueError("Insufficient contact with front stone or post")
        joints += 1
    return dict(piers=len(piers), lime_beds=joints, axes_mm=[round(y, 2) for y in sorted(seats)])


def check_bank_order(pieces, seats):
    """Check the identity and rigid placement of the surveyed foot and cap stones."""
    import math
    identity = [[1., 0., 0.], [0., 1., 0.], [0., 0., 1.]]
    if (len(pieces) != len(seats) or
            {p["number"] for p in pieces} != set(range(len(seats)))):
        raise ValueError("Bank order and stock count disagree")
    for p in pieces:
        seat = seats[p["number"]]
        if "Taihu_"+"_".join(map(str, seat["station"])) != p["source"]:
            raise ValueError("Stone belongs to a different collection station")
        if seat["course"] != ("foot" if "exposure" in p or "pond_contact_mm" in p else "cap"):
            raise ValueError("Incorrect footing at the waterline")
        axes = seat.get("axes", identity)
        if (len(axes) != 3 or len(p["axes"]) != 3 or
                any(len(row) != 3 for row in [*axes, *p["axes"]]) or
                any(not math.isclose(a, b, abs_tol=1.e-6)
                    for u, v in zip(axes, p["axes"]) for a, b in zip(u, v))):
            raise ValueError("Stone orientation differs from order")
        origin = p["rock_origin_mm"]
        shift = [origin[i]-seat["origin_mm"][i] for i in range(3)]
        for i, axis in enumerate(axes):
            coordinate = seat["at_mm"][i]+sum(a*b for a, b in zip(axis, shift))
            if not math.isclose(coordinate, p["location_mm"][i], abs_tol=.01):
                raise ValueError("The site position and mineral datum no longer agree")


def check_bank_stock(pieces, order, geometry):
    """A natural stone carries its own bedding and can only draw from direct water contact."""
    import math
    import re
    water = order["water"]
    z = water["level_mm"]
    r = water["channel_radius_mm"]
    angle = water["contact_angle_deg"]
    if r <= 0 or not math.isfinite(r) or not math.isfinite(z) or not 0. <= angle < 90.:
        raise ValueError("Invalid bank water order")
    head = 2.*.0728*math.cos(math.radians(angle))*1e6 / (998.2*9.80665*r)
    wet = 0
    for field in ("source", "seed", "column_sha256"):
        if len({s[field] for s in pieces}) != len(pieces):
            raise ValueError(f"Repeated bank {field}")
    for s in pieces:
        if (s["part"] != "BankStone" or s["name"] != "Edge rock" or s["material"] != "Taihu" or
                s["cut"] != "natural" or "kerf_mm" in s or
                not re.fullmatch("[0-9a-f]{64}", s["column_sha256"])):
            raise ValueError("The bank needs intact natural limestone blocks")
        x, y, low = s["location_mm"]
        dx, dy, dz = s["blank_mm"]
        if any(not math.isfinite(t) for t in (x, y, low, dx, dy, dz)) or min(dx, dy, dz) <= 0:
            raise ValueError("Invalid bank envelope")
        entry = geometry.get(("BankStone", s["number"]))
        if (not entry or entry[0] != "Edge rock" or
                any(abs(a-b) > .01 for a, b in zip((x, y, x+dx, y+dy), entry[1]))):
            raise ValueError("Bank stone footprint differs from survey")
        exposed = s.get("exposure")
        supplied = z > low
        if "shoreline_mm" in order:
            if ("pond_contact_mm" in s) != supplied:
                raise ValueError("Water contact needs a new site survey")
            hit = s.get("pond_contact_mm")
            supplied = hit is not None
            if supplied:
                a, b, h = hit
                if not (x-.01 <= a <= x+dx+.01 and y-.01 <= b <= y+dy+.01 and
                        low-.01 <= h <= min(z, low+dz)+.01):
                    raise ValueError("Water contact outside the stone")
                ring = order["shoreline_mm"]
                inside = False
                for i, (u, v) in enumerate(ring):
                    m, n = ring[i-1]
                    if (v > b) != (n > b) and a < u+(m-u)*(b-v)/(n-v):
                        inside = not inside
                if not inside:
                    raise ValueError("Supplied contact outside pond")
        if supplied:
            if (not exposed or any(exposed.get(k) != v for k, v in water.items()) or
                    not math.isclose(exposed["bed_level_mm"], z-low, abs_tol=.002) or
                    not math.isclose(exposed["rise_mm"], head, abs_tol=.001)):
                raise ValueError("Incorrect water contact at the bank")
            wet += 1
        elif exposed is not None:
            raise ValueError("Dry rock carries pond water")
    return dict(stones=len(pieces), wet=wet, rise_mm=round(head, 3))


def survey(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schedule", type=Path, nargs="?",
                    default=Path(__file__).resolve().parents[2]/"Saved/Chenghuai.schedule.tsv")
    from bank_clearance import check_survey
    schedule = ap.parse_args().schedule
    measured = survey(schedule)
    print(check_pavilion(measured))
    print(check_survey(measured, schedule.with_name("Chenghuai.stock")))
    print(check_bank(measured), check_masonry(measured), check_terrace(measured), check_return(measured))
