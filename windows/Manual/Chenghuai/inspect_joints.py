"""Check the sampled fit of exposed round columns and their jambs.

Use the same CH_BUILD_GUIDE=1 survey as the room register. All coordinates
are millimetres. A plan bounding box will report false intersections with
a concave jamb. Evaluate points on the actual triangles against successive
rings of the solid of revolution, including its separate stone drum.
"""
from collections import Counter
import argparse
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
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
