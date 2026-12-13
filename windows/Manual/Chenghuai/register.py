"""Build the Chenghuai field register from one geometry survey and one live run.

No Unreal, network, artwork, or third-party Python dependencies are needed
to read the resulting self-contained HTML. The two raw surveys and the
stock files stay outside Git. Run this script again after a kept change.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

import furniture
from paving import RUB, check_putty, check_rub
from timber import COATING, coating
from water_stair import check_bank_order, check_bank_stock, check_pond_order, check_stair_stock

HERE = Path(__file__).resolve().parent
WINDOWS = HERE.parents[1]
SAVED = WINDOWS / "Saved"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_schedule(path):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            k = r["part"], int(r["group"])
            if k in result:
                raise ValueError(f"Duplicate geometry {k}")
            box = tuple(float(r[c]) for c in ("x0", "y0", "x1", "y1"))
            result[k] = (r["item"], box)
    return result


def read_stock(root, geometry):
    result, hashes = {}, {}
    for family in ("Granite", "BankStone", "StepStone", "StoneKerb", "RedPost", "NanmuPost", "Huali", "FloorLarge", "FloorSmall", "GardenTile"):
        path = root / family / f"{family}.stock.json"
        stock = read_json(path)
        hashes[family] = digest(path)
        if family == "Granite":
            check_stair_stock(stock["parts"])
            check_pond_order(stock["parts"], read_json(HERE / "pond.json")[family])
        if family == "BankStone":
            if digest(path.with_name("BankStone.chbk")) != stock.get("geometry_sha256"):
                raise ValueError("Stale bank geometry")
            check_bank_order(stock["parts"], read_json(HERE / "bank.json"))
            check_bank_stock(stock["parts"], read_json(HERE / "pond.json")[family], geometry)
        if family == "Huali":
            furniture.check_order(path.parent, stock)
        if family in RUB:
            check_rub(family, stock)
            check_putty(family, stock)
        for piece in stock["parts"]:
            key = piece["part"], int(piece["number"])
            if key in result or key[0] != family or geometry.get(key, [""])[0] != piece["name"]:
                raise ValueError(f"Stock differs from survey at {key}")
            result[key] = piece
        if len(stock["parts"]) != sum(k[0] == family for k in geometry):
            raise ValueError(f"Incomplete cutting list for {family}")
    return result, hashes


def name(slot):
    return slot.rsplit("/", 1)[-1].split(".", 1)[0]


def index_actors(actors):
    """Use actor indices. Labels repeat for some pots, placards and vases."""
    slots = set()
    for i, a in enumerate(actors):
        if "musee.wing:Chenghuai" not in a["tags"] or "musee.retired" in a["tags"]:
            raise ValueError(f"Out of scope actor {a['name']}")
        for m in a["meshes"]:
            shown = m["visible"] and not a["hidden"]
            for slot in m["materials"]:
                if not slot:
                    raise ValueError(f"Unbound material on {a['name']}")
                slots.add((i, name(slot), shown))
    return slots


def box_cm(box):
    x0, y0, x1, y1 = box
    return round(x0 / 10), round(y0 / 10), max(1, round((x1-x0) / 10)), max(1, round((y1-y0) / 10))


def footprint(boxes):
    """Use exact bounds for isolated parts and bin dense assemblies for the small plan."""
    if len(boxes) <= 350:
        return sorted({box_cm(b) for b in boxes})
    # Dense repeated parts share plan cells. Retain long beams and case outlines.
    result = set()
    for b in boxes:
        x, y, w, h = box_cm(b)
        if max(w, h) > 190:
            result.add((x, y, w, h))
        else:
            result.add((round((x+w/2)/35)*35-17, round((y+h/2)/35)*35-17, 35, 35))
    return sorted(result)


def summarise_stock(keys, stock, tree_ledger):
    pieces = [stock[k] for k in sorted(keys) if k in stock]
    if not pieces:
        return None
    trees = [tree_ledger[f'{p["part"]}/{p["number"]:02d}'] for p in pieces if "tree" in p and p["part"] != "Huali"]
    return {
        "materials": dict(Counter(p["material"] for p in pieces)),
        "sources": len({p["source"] for p in pieces}),
        "trees": trees,
        "furniture": furniture.schedule(pieces),
        "finishes": {f: RUB[f] for f in sorted({p["part"] for p in pieces
                                                if "kiln" in p})},
        "kiln": [
            [p["number"], p["seed"], *p["location_mm"], p["fired_face_mm"],
             *p["blank_mm"][:2], round(p["kiln"]["peak_c"], 1), round(p["kiln"]["grind"], 2),
             round(100*p["face_state"][3], 2), round(100*p["core_state"][3], 2),
             round(100*p["face_state"][1], 1), round(100*p["core_state"][1], 1)]
            for p in pieces if "kiln" in p
        ],
        "pieces": [[p["part"], p["number"], p["name"], p["material"], p["source"],
                    [round(v, 3) for v in p["blank_mm"]], p["finish"] if "finish" in p else p["cut"]]
                   for p in pieces if "tree" not in p]
    }


def compile_register(book, geometry, actors, stock, ledger):
    slots = index_actors(actors)
    structures = [i for i, a in enumerate(actors) if a["kind"] == "ChenghuaiStructure"]
    if len(structures) != 1:
        raise ValueError("Expected exactly one active Chenghuai structure")
    structure = structures[0]
    by_part = defaultdict(set)
    for k in geometry:
        by_part[k[0]].add(k)
    seen, claimed, placed, result = set(), set(), set(), []
    ids = set()
    for row in book["records"]:
        rid = row["id"]
        if not re.fullmatch("[a-z0-9-]+", rid) or rid in ids:
            raise ValueError(f"Duplicate or invalid key {rid}")
        ids.add(rid)
        if row["category"] not in book["families"] or row["state"] not in book["status"]:
            raise ValueError(f"Unknown family or status in {rid}")
        for ref in row.get("sources", []):
            if ref not in book["sources"] or not book["sources"][ref][1].startswith("https://"):
                raise ValueError(f"Missing source {ref}")
        visible = row["state"] != "Hidden"
        proposal = row["state"] == "Selected"
        keys, owners, assignments = set(), set(), set()
        for section in row.get("sections", []):
            subset = {k for k in by_part[section] if
                      ("groups" not in row or k[1] in row["groups"])
                      and ("items" not in row or re.search(row["items"], geometry[k][0]))
                      and ("stock" not in row or stock.get(k, {}).get("material") in row["stock"])}
            if not subset or ("groups" in row and len(subset) != len(row["groups"])):
                raise ValueError(f"Geometry selection failed for {rid} in {section}")
            keys.update(subset)
            slot = (structure, "MI_Ch_" + section, visible)
            if slot not in slots:
                raise ValueError(f"Missing live binding for {section}")
            assignments.add(slot)
        if "actors" in row:
            owners = {i for i, a in enumerate(actors) if re.search(row["actors"], a["name"])}
            if not owners:
                raise ValueError(f"No matching actors for {rid}")
            matched = {s for s in slots if s[0] in owners and s[2] == visible and re.search(row["materials"], s[1])}
            matched_owners = {s[0] for s in matched}
            if not matched and row["state"] != "Seasonal":
                raise ValueError(f"No actor material for {rid}")
            if row["state"] != "Seasonal":
                owners = matched_owners
            assignments.update(matched)
        if not proposal:
            seen.update(keys)
            claimed.update(assignments)
            placed.update(owners)
        survey = {k: row[k] for k in ("id", "name", "zh", "state", "at", "detail", "finish", "category")}
        survey["refs"] = row.get("sources", [])
        survey["parts"] = dict(sorted(Counter(geometry[k][0] for k in keys).items()))
        survey["groups"] = len(keys)
        survey["actors"] = len(owners)
        survey["labels"] = sorted(actors[i]["name"] for i in owners)
        survey["slots"] = sorted({s[1] for s in assignments})
        survey["boxes"] = footprint([geometry[k][1] for k in keys])
        if rid == "pond":
            survey["boxes"] = footprint([bounds for label, bounds in geometry.values() if label == "Pond bed"])
        survey["points"] = sorted([round(v) for v in actors[i]["at"][:2]] for i in owners if i != structure)
        if not proposal:
            supply = summarise_stock(keys, stock, ledger)
            if supply:
                survey["stock"] = supply
            elif row["state"] == "Grown":
                raise ValueError(f"No cut record for {rid}")
        result.append(survey)
    unclaimed = sorted((actors[i]["name"], m, shown) for i, m, shown in slots - claimed)
    absent = sorted(actors[i]["name"] for i in set(range(len(actors))) - placed - {structure})
    gaps = sorted(set(geometry) - seen)
    if unclaimed or absent or gaps:
        raise ValueError(f"Uncatalogued slots {unclaimed[:8]}, actors {absent[:8]}, groups {gaps[:8]}")
    return {**book, "records": result,
            "counts": {"sections": len(by_part), "groups": len(geometry), "actors": len(actors),
                       "materials": len({s[1] for s in slots}), "bindings": len(slots),
                       "visible": len({s[1] for s in slots if s[2]})}}


def check_trees(path, stock):
    with path.open(encoding="utf-8-sig", newline="") as f:
        ledger = {r["part"]: r for r in csv.DictReader(f,delimiter="\t")}
    trees = {f"{p}/{n:02d}": s for (p, n), s in stock.items() if p in ("RedPost","NanmuPost")}
    if ledger.keys() != trees.keys():
        raise ValueError("Update timber.tsv after cutting the posts")
    for n, s in trees.items():
        r = ledger[n]
        if (tuple(r.get(key) for key in COATING) != coating(s)
                or r["tree_sha256"] != s["tree"]["sha256"] or r["species"] != s["tree"]["species"]
                or int(r["finish"]) != s["finish"] or int(r["years"]) != s["tree"]["age"]
                or r["heartwood_margin_mm"] != str(s["tree"].get("heartwood_margin_mm", ""))):
            raise ValueError(f"Timber ledger is stale for post {n}")
    if len({r["tree_sha256"] for r in ledger.values()}) != len(ledger):
        raise ValueError("Duplicate tree record in the pillar stock")
    return ledger


def plan(geometry):
    pieces = defaultdict(set)
    for (p, n), (label, box) in geometry.items():
        if p in {"BrickFine", "BrickPointed", "BrickHairline", "PlasterWhite"} and label in {
                "Wall", "Wall base", "Gable wall", "Back wall", "Porch wall", "Sill wall"}:
            pieces["wall"].add(box_cm(box))
        elif p in {"FloorLarge", "FloorSmall", "GardenTile"} or label in {
                "Floor", "Pavilion platform", "Terrace cap", "Terrace paving", "Terrace step"}:
            pieces["floor"].add(box_cm(box))
        elif p == "PondBed" and label == "Pond bed":
            pieces["pond"].add(box_cm(box))
        elif p == "GardenGround" and label in {"Bed", "Tree pit"}:
            pieces["bed"].add(box_cm(box))
        elif p == "Granite" and label in {"Bridge slab","Bridge landing"}:
            pieces["deck"].add(box_cm(box))
        elif p in ("RedPost", "NanmuPost"):
            pieces["posts"].add(box_cm(box))
    return {k:sorted(v) for k,v in pieces.items()}


def render(data, template):
    encoded = json.dumps(data, separators=(",", ":"),ensure_ascii=False).replace("<", r"\u003c")
    if template.count("%%REGISTRY%%") != 1:
        raise ValueError("The template requires one data slot")
    return template.replace("%%REGISTRY%%", encoded)


def write_index(data, path):
    lines = ["# 澄懷  ·  Chenghuai material register", "", data["description"], "",
             f"{data['date']}  ·  {data['edition']}  ·  {len(data['records'])} entries", "",
             "The interactive field guide includes locations, bindings, tree records, stock and references. "
             "Generate it from the two surveys using [the build notes](README.md).",
             "", " | ".join(f"[{k}](#{k.lower()})" for k in data["families"]), ""]
    for k,v in data["status"].items():
        lines.extend([f"**{k}**  {v}", ""])
    for k in data["families"]:
        lines.extend([f"## {k}", "", "| Material | Status | Location |", "| --- | --- | --- |"])
        for r in data["records"]:
            if r["category"] == k:
                lines.append(f"| {r['zh']} · {r['name']} | {r['state']} | {r['at']} |")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bindings", type=Path, required=True, help="bindings.json from -RegisterWing=Chenghuai")
    parser.add_argument("--schedule", type=Path, default=SAVED / "Chenghuai.schedule.tsv")
    parser.add_argument("--stock", type=Path, default=WINDOWS / "SourceArt" / "Aevum")
    parser.add_argument("--out", type=Path, default=SAVED / "Chenghuai-Materials.html")
    parser.add_argument("--index", action="store_true", help="Refresh the tracked, readable Materials.md")
    args = parser.parse_args()
    geometry = read_schedule(args.schedule)
    stock, fingerprints = read_stock(args.stock, geometry)
    ledger = check_trees(HERE / "timber.tsv", stock)
    data = compile_register(read_json(HERE / "materials.json"), geometry,
                            read_json(args.bindings), stock, ledger)
    data["site"] = plan(geometry)
    data["hashes"] = {"schedule": digest(args.schedule), "runtime": digest(args.bindings), **fingerprints}
    data["capture"] = args.bindings.parent.name
    content = render(data, (HERE / "register.html").read_text(encoding="utf-8-sig"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(content, encoding="utf-8")
    if args.index:
        write_index(data, HERE / "Materials.md")
    print(len(data["records"]), data["counts"], args.out)


if __name__ == "__main__":
    main()
