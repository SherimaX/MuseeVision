"""Export the measured column schedule for the Chenghuai manual."""
import argparse
import csv
from pathlib import Path
import json
import hashlib


def write(folder, dest):
    source = json.loads((folder/"RedPost.stock.json").read_text(encoding="utf-8-sig"))
    uv = (folder/"RedPost.chuv").read_bytes()
    if uv[:4] != b"CH01" or hashlib.sha256(uv[4:]).hexdigest() != source["sha256"]:
        raise ValueError("Column geometry and cut list differ")
    trees, positions = set(), set()
    rows = []
    for piece in source["parts"]:
        row = piece["tree"]
        axis = row["axis"]
        blank = row["blank"]
        position = piece["location_mm"]
        size = piece["blank_mm"]
        center = tuple(round(position[k]+size[k]/2, 2) for k in (0,1))+(position[2],)
        if center in positions or row["sha256"] in trees:
            raise ValueError("Duplicate post position or duplicate source log")
        if axis["allowance_mm"] < 0 or piece["seed"] != row["order_key"]:
            raise ValueError("Unverified fit or source")
        trees.add(row["sha256"])
        positions.add(center)
        rows.append((piece["number"], *center, size[2], round(piece["foot_radius_mm"]*2.,2),
                     round(2.*blank["top_mm"],2), row["species"], piece["finish"], row["seed"], row["age"],
                     row["height_m"], row["dbh_mm"], axis["start"], round(axis["bow_mm"],3),
                     round(axis["allowance_mm"],3), row["sha256"]))
    if not rows:
        raise ValueError("Missing column records")
    with dest.open("w", encoding="utf8", newline="") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(("part", "x_mm", "y_mm", "base_z_mm", "length_mm", "foot_dia_mm", "top_stock_dia_mm",
                    "species", "finish", "tree_seed", "years", "height_m", "dbh_mm", "start_m",
                    "pith_bow_mm", "rough_margin_mm", "tree_sha256"))
        w.writerows(sorted(rows))
    print(len(rows), "different stems, minimum stock margin", min(r[-2] for r in rows), "mm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stock",type=Path, default=Path(__file__).resolve().parents[2]/"SourceArt/Aevum/RedPost")
    ap.add_argument("--out",type=Path, default=Path(__file__).with_name("timber.tsv"))
    args = ap.parse_args()
    write(args.stock,args.out)
