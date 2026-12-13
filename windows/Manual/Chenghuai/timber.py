"""Export the measured column schedule for the Chenghuai manual."""
import argparse
import csv
from pathlib import Path
import json
import hashlib
from math import isfinite


# SHA-256 of the three oil loadings in the linear uint16 response loaded on the saw for this installation.
PALACE_PROFILE = "palace-D65-93bd8581d3401477b96c209dd4de285030558e777a8285c094f2b97808cb9c06"

# SHA-256 of the 201-band oil coefficients and three scattering factors.
DIRECT_PROFILE = "vermilion-wood-D65-c1752530c31679bc5b0baab44ad5244ca239075454d6d0f20f2130b202fddd73"

# Separate K and S for the red earth mixed into the oil before the film calculation.
EARTH_PROFILE = "red-ochre-KS-12925739166a74b9b1700bda5fb46ed12fa41996e55e8293439766ffa722b777"

STOCK = {
    "KoreanPineRed": ("Pinus koraiensis", 22),
    "NanmuRed": ("Phoebe zhennan", 22),
    "NanmuVermilion": ("Phoebe zhennan", 24),
    "NanmuOil": ("Phoebe zhennan", 21),
}


def specified(orders):
    rows = {}
    for line in orders:
        xy = tuple(line["centre_mm"])
        if xy in rows or len(xy) != 2 or line["material"] not in STOCK:
            raise ValueError("Duplicate or invalid column order")
        if "red_earth_fraction" in line:
            earth = line["red_earth_fraction"]
            if (line["material"] != "NanmuVermilion" or type(earth) not in (int, float)
                    or not 0. <= earth <= 1.):
                raise ValueError(f"Check red earth in column order at {xy}")
        rows[xy] = line
    return rows


def check_piece(piece, center, rows):
    line = rows.pop(center[:2], None)
    name = line["material"] if line else "KoreanPineRed"
    diameter = 2.*piece["foot_radius_mm"]
    if line and not abs(line["diameter_mm"]-diameter) <= .05:
        raise ValueError(f"Post diameter changed at {center}")
    tree = piece["tree"]
    if piece["material"] != name or STOCK[name] != (tree["species"], piece["finish"]):
        raise ValueError(f"Species or finish disagrees with the cutting order at {center}")
    if (piece["finish"] == 24 and
            piece.get("paint", {}).get("red_earth_fraction") != line.get("red_earth_fraction", 0.)):
        raise ValueError(f"Paint differs from the order at {center}")
    if tree["species"] == "Phoebe zhennan":
        margin = tree.get("heartwood_margin_mm", -1.)
        if not isfinite(margin) or margin < 0.:
            raise ValueError(f"Unverified heartwood at {center}")


POSTS = ("RedPost", "NanmuPost")


COATING = ("surface", "red_earth_pct", "colour_coats", "paint_profile", "relative_load")


def coating(piece):
    load = piece.get("coat_load", 0.)
    if not isfinite(load) or load <= 0.:
        raise ValueError("Missing coating load")
    paint = piece.get("paint")
    if piece["finish"] == 21 and not paint:
        return ("Tung oil", "", "", "", f"{load:.5f}")
    if piece["finish"] == 24:
        earth = paint.get("red_earth_fraction") if paint else None
        if (piece.get("material") != "NanmuVermilion" or type(earth) not in (int, float)
                or earth not in (0., .16) or paint.get("ground") != "turned_wood"
                or paint.get("binder") != "drying_oil" or paint.get("profile") != DIRECT_PROFILE
                or paint.get("body") != ("vermilion_red_earth" if earth else "vermilion")
                or paint.get("earth_profile") != (EARTH_PROFILE if earth else None)
                or paint.get("colour_passes") != 1):
            raise ValueError("Check the direct nanmu oil finish")
        if earth:
            return ("朱砂与红土 · 直饰", f"{100*earth:g}", "1",
                    DIRECT_PROFILE + " + " + EARTH_PROFILE, f"{load:.5f}")
        return ("朱红油 · 直饰", "0", "1", DIRECT_PROFILE, f"{load:.5f}")
    if piece["finish"] != 22 or not paint or piece.get("material") not in ("NanmuRed","KoreanPineRed"):
        raise ValueError("Missing or incorrect coating record")
    earth = paint.get("red_earth_fraction", -1.)
    if (paint.get("ground") != "sealed_ash" or paint.get("binder") != "drying_oil"
            or not 0. <= earth < 1. or paint.get("colour_passes") != 3
            or paint.get("profile") != PALACE_PROFILE
            or paint.get("body") != ("vermilion_red_earth" if earth else "vermilion")
            or earth != (0. if piece["material"] == "NanmuRed" else .28)):
        raise ValueError("Coating differs from the published palace finish")
    return ("二朱油" if earth else "朱红油", f"{100*earth:g}", str(paint["colour_passes"]),
            paint["profile"], f"{load:.5f}")


def cut_parts(folder, family):
    source = json.loads((folder/family/(family+".stock.json")).read_text(encoding="utf-8-sig"))
    uv = (folder/family/(family+".chuv")).read_bytes()
    if uv[:4] != b"CH01" or hashlib.sha256(uv[4:]).hexdigest() != source["sha256"]:
        raise ValueError("Column geometry and cut list differ")
    for piece in source["parts"]:
        if piece["part"] != family or (piece["material"] == "NanmuOil") != (family == "NanmuPost"):
            raise ValueError("Post belongs to the wrong surface atlas")
        yield piece


def write(folder, dest, order=Path(__file__).with_name("post-stock.json")):
    book = json.loads(order.read_text(encoding="utf-8-sig"))
    pending = specified([line for family in POSTS for line in book[family]])
    if folder.name == "RedPost":
        folder = folder.parent
    trees, positions = set(), set()
    rows = []
    for piece in (piece for family in POSTS for piece in cut_parts(folder,family)):
        row = piece["tree"]
        axis = row["axis"]
        blank = row["blank"]
        position = piece["location_mm"]
        size = piece["blank_mm"]
        center = tuple(round(position[k]+size[k]/2, 2) for k in (0,1))+(position[2],)
        check_piece(piece, center, pending)
        if center in positions or row["sha256"] in trees:
            raise ValueError("Duplicate post position or duplicate source log")
        if axis["allowance_mm"] < 0 or piece["seed"] != row["order_key"]:
            raise ValueError("Unverified fit or source")
        trees.add(row["sha256"])
        positions.add(center)
        rows.append((f'{piece["part"]}/{piece["number"]:02d}', *center, size[2], round(piece["foot_radius_mm"]*2.,2),
                     round(2.*blank["top_mm"],2), row["species"], piece["finish"], *coating(piece), row["seed"], row["age"],
                     row["height_m"], row["dbh_mm"], axis["start"], round(axis["bow_mm"],3),
                     round(axis["allowance_mm"],3), row.get("heartwood_margin_mm",""), row["sha256"]))
    if pending:
        raise ValueError(f"Missing ordered posts at {list(pending)}")
    if not rows:
        raise ValueError("Missing column records")
    with dest.open("w", encoding="utf8", newline="") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(("part", "x_mm", "y_mm", "base_z_mm", "length_mm", "foot_dia_mm", "top_stock_dia_mm",
                    "species", "finish", *COATING, "tree_seed", "years", "height_m", "dbh_mm", "start_m",
                    "pith_bow_mm", "rough_margin_mm", "heartwood_margin_mm", "tree_sha256"))
        w.writerows(sorted(rows))
    print(len(rows), "different stems, minimum stock margin", min(r[-3] for r in rows), "mm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stock",type=Path, default=Path(__file__).resolve().parents[2]/"SourceArt/Aevum")
    ap.add_argument("--out",type=Path, default=Path(__file__).with_name("timber.tsv"))
    ap.add_argument("--order",type=Path, default=Path(__file__).with_name("post-stock.json"))
    args = ap.parse_args()
    write(args.stock,args.out,args.order)
