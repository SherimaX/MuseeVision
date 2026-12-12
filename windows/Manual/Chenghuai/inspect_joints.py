"""Check the sampled fit of exposed round columns and their jambs.

Use the same CH_BUILD_GUIDE=1 survey as the room register. All coordinates
are millimetres. A plan bounding box will report false intersections with
a concave jamb. Evaluate points on the actual triangles against successive
rings of the solid of revolution, including its separate stone drum.
"""
from collections import Counter
import argparse
import csv
from pathlib import Path

import numpy as np


def read(file, names=()):
    with file.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.startswith("piece|"):
                continue
            _, part, number, name, count = line.rstrip().split("|")
            if names and name not in names:
                continue
            data = "".join(next(stream) for _ in range(int(count)))
            yield (part, int(number), name), np.fromstring(data, sep=" ").reshape(-1, 6)[:, :3]


class Post:
    def __init__(self, key, xyz):
        self.key = key
        self.center = (xyz[:, :2].max(0)+xyz[:, :2].min(0))*.5
        unique, inverse = np.unique(xyz[:, 2], return_inverse=True)
        self.z = unique
        self.r = np.zeros(len(unique))
        np.maximum.at(self.r, inverse, np.linalg.norm(xyz[:, :2]-self.center, axis=1))
        if len(self.z) < 2 or self.r.min() < 1:
            raise ValueError("Invalid post " + str(key))

    def gap(self, xyz):
        inside = (xyz[:, 2] >= self.z[0]) & (xyz[:, 2] <= self.z[-1])
        p = xyz[inside]
        if not len(p):
            return np.inf
        return float((np.linalg.norm(p[:, :2]-self.center, axis=1)-np.interp(p[:, 2], self.z, self.r)).min())


def samples(v):
    # Include the interior of each facet, each edge midpoint and both
    # ends. This is a clearance sample, not a proof of arbitrary CSG.
    a = v.reshape(-1, 3, 3)
    return np.concatenate((v, a.mean(1), (.5*(a+np.roll(a, 1, axis=1))).reshape(-1, 3)))


def evaluate(folder):
    joints = dict(read(folder/"Chenghuai.joints"))
    posts = [Post(k, v) for k, v in read(folder/"Chenghuai.stock", {"Column", "Base drum"})]
    posts += [Post(k, v) for k, v in joints.items() if k[2] == "Column"]
    rows = []
    for (part, index, kind), vertices in joints.items():
        if kind not in ("Screen post", "Frame post", "Door stile", "Door panel", "Door rail"):
            continue
        p, q = vertices.min(0), vertices.max(0)
        pts = None
        for post in posts:
            dx = np.maximum(np.maximum(p[:2]-post.center, post.center-q[:2]), 0.)
            if float(dx @ dx) > (post.r.max()+20.)**2:
                continue
            if pts is None:
                pts = samples(vertices)
            gap = post.gap(pts)
            if gap < 20.:
                rows.append((part, index, kind, *post.key, gap))
    return rows


def bearings(folder, posts):
    """At each end of an axial member, test its top corner on the actual shaft.

    A circular post offers a shorter chord across the thickness of a bracket.
    The visible arris is the first place a gap can open. The query excludes
    wall ends and skew members. Positive depth is an embedded end, distinct
    from the small clearances required around a jamb and a door leaf.
    """
    with (folder/"Chenghuai.schedule.tsv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["item"] not in ("Bracket", "Hanging fret rail"):
                continue
            lo, hi = [np.array([float(row[a+b]) for a in "xyz"]) for b in "01"]
            along = int(np.argmax((hi-lo)[:2]))
            across = 1-along
            for end, sign in ((lo[along], 1), (hi[along], -1)):
                for post in posts:
                    reach = (end-post.center[along])*sign
                    offset = (lo[across]+hi[across])*.5-post.center[across]
                    if (abs(offset) > .1 or reach < 10 or reach > post.r.max()+50
                            or hi[2] > post.z[-1] or lo[2] < post.z[0]):
                        continue
                    radius = np.interp(hi[2], post.z, post.r)
                    half = (hi[across]-lo[across])*.5
                    chord = np.sqrt(max(0., radius**2-(abs(offset)+half)**2))
                    yield row["item"], row["group"], post.key, round(float(chord-reach), 3)


def upper_fit(folder, verbose):
    timber = {"Column", "Gallery column", "Gate column", "Gate middle column", "Chuihua column"}
    posts = [Post(k, v) for k, v in read(folder/"Chenghuai.stock", timber)
             if k[0] in ("RedPost", "NanmuPost")]
    if not posts:
        raise ValueError("No standing posts")
    # Hanging stubs and garden posts have their own profiles.
    errors = [(p.key, abs(2*(p.r.max()-p.r[-1])-.01*(p.z[-1]-p.z[0]))) for p in posts]
    print(f"{len(posts)} standing posts, maximum taper error {max(v for _, v in errors):.4f} mm")
    posts.extend(Post(k, v) for k, v in read(folder/"Chenghuai.joints", {"Column"}))
    seats = list(bearings(folder, posts))
    for kind in ("Bracket", "Hanging fret rail"):
        depths = [v[-1] for v in seats if v[0] == kind]
        if not depths:
            raise ValueError(f"No contacts for {kind}")
        print(f"{kind}, {len(depths)} aligned ends, bearing {min(depths):.3f} to {max(depths):.3f} mm")
    issues = [e for e in errors if e[-1] > .025] + [s for s in seats if s[-1] <= 0]
    if verbose:
        for issue in issues:
            print(issue)
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=Path(__file__).resolve().parents[2]/"Saved")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    rows = evaluate(args.source)
    if not rows:
        raise ValueError("Empty joint audit")
    problems = [r for r in rows if r[-1] < -.025]
    for key, count in sorted(Counter((r[2], r[5]) for r in rows).items()):
        subset = [r[-1] for r in rows if (r[2], r[5]) == key]
        print(f"{key}, {count} close pairs, minimum sampled clearance {min(subset):.3f} mm")
    print(f"{len(problems)} negative clearances beyond 0.025 mm tolerance")
    if args.verbose:
        for row in problems:
            print(row)
    upper = upper_fit(args.source, args.verbose)
    if problems or upper:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
