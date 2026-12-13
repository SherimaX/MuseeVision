"""Check sawn furniture against its assembly, standing trees and saw order."""
import hashlib
import json
import math
from pathlib import Path


def validate_desk(cuts):
    legs = [c for c in cuts if c["name"]=="Table round leg"]
    ends = [c for c in cuts if c["name"]=="Table end rail"]
    directions = {(-1,-1), (-1,1), (1,-1), (1,1)}
    if (len(legs)!=4 or {tuple(c.get("outward_corner",[])) for c in legs}!=directions
            or len({c["lower_mm"][2] for c in legs})!=1
            or {(math.copysign(1,c["lower_mm"][0]), math.copysign(1,c["lower_mm"][1]))
                for c in legs}!=directions):
        raise ValueError("Expected four matched legs from one cross section")
    for c in legs:
        gap = c.get("stub_clearance_mm")
        if (c.get("selection")!="outward quadrant" or not 0<=c.get("corner_error_deg", -1)<=5.
                or c.get("stations",0)<2 or gap is None or not math.isfinite(gap) or gap<=0):
            raise ValueError("Unverified pith direction or branch clearance")
    if len(ends)!=2 or any(c.get("selection")!="radial ends" for c in ends):
        raise ValueError("Expected two radial end rails")


def validate(parts, assemblies):
    groups = {}
    for part in parts:
        groups.setdefault(part["room"], []).append(part)
    if set(groups) != {r["room"] for r in assemblies} or len(groups)!=len(assemblies):
        raise ValueError("One tree and one order required per room")
    trees = set()
    for assembly in assemblies:
        room = assembly["room"]
        cuts = groups[room]
        log = cuts[0]["tree"]
        if (log["species"] != "Dalbergia odorifera" or log["sha256"] in trees or len(log["sha256"])!=64
                or log["heartwood_margin_mm"]<0 or log["pith_margin_mm"]<=0
                or log["count"]!=len(cuts) or len(cuts)!=len(assembly["members"])):
            raise ValueError("Wrong or inadequate log for "+room)
        if assembly.get("style")=="desk":
            validate_desk(cuts)
        trees.add(log["sha256"])
        blanks = []
        for item,cut in zip(assembly["members"], cuts,strict=True):
            if (cut["geometry_sha256"] != assembly["sha256"] or cut["member"] != item["number"]
                    or cut["name"] != item["member"] or cut["seed"] != log["seed"] or cut["tree"]!=log
                    or cut["material"]!="HuanghualiWax" or cut["finish"]!=23):
                raise ValueError("Stale saw ticket in "+room)
            a, dims = cut["lower_mm"], cut["blank_mm"]
            b = [u+v for u,v in zip(a,dims,strict=True)]
            if (len(a)!=3 or not all(math.isfinite(n) for n in a+b) or min(dims)<=0 or a[2]<0
                    or b[2]>log["blank"]["length_mm"]+.001 or (a[1]<23.999 and b[1]>-23.999)
                    or cut["kerf_mm"]<3.2 or cut["planing_mm"]<2 or cut["trim_mm"]<12
                    or math.hypot(max(abs(a[0]),abs(b[0])), max(abs(a[1]),abs(b[1])))>
                    log["blank"]["butt_mm"]+.001):
                raise ValueError("Blank outside the dry log in "+room)
            for lo,hi in blanks:
                if max(max(a[d]-hi[d],lo[d]-b[d]) for d in range(3))<cut["kerf_mm"]-.001:
                    raise ValueError("Overlapping blanks in "+room)
            blanks.append((a,b))


def check_order(folder, stock):
    folder = Path(folder)
    assembly = folder.parent.parent/"Chenghuai"/"Tables"
    orders = json.loads((assembly/"tables.json").read_bytes())
    if {o["room"] for o in orders}!={"Chenghuai","Linchi","Changnan","Linquan"}:
        raise ValueError("Unexpected table schedule")
    for row in orders:
        if hashlib.sha256((assembly/(row["room"]+".chft")).read_bytes()).hexdigest()!=row["sha256"]:
            raise ValueError("Assembly changed for "+row["room"])
    uv = (folder/"Huali.chuv").read_bytes()
    if not uv.startswith(b"CH01") or hashlib.sha256(uv[4:]).hexdigest()!=stock["sha256"]:
        raise ValueError("Timber coordinates changed")
    validate(stock["parts"],orders)


def schedule(pieces):
    logs, parts = [], []
    rooms = set()
    for p in pieces:
        if p["part"]!="Huali":
            continue
        room = p["room"]
        t = p["tree"]
        if room not in rooms:
            logs.append([room,t["age"],t["dbh_mm"],t["heartwood_dbh_mm"],t["count"],
                         t["heartwood_margin_mm"],t["seed"],t["sha256"]])
            rooms.add(room)
        parts.append([room,p["member"],p["name"],"/".join(map(str,p["flitch"])),
                      " × ".join(map(str,p["blank_mm"])),", ".join(map(str,p["lower_mm"])),
                      p.get("selection","—"),p.get("corner_error_deg","—"),
                      p.get("stub_clearance_mm","—")])
    return {"logs": logs, "parts": parts} if logs else None
