"""Clearance of real rock envelopes from the water pavilion, bridge and paving.

The stock survey is in room millimetres. A footprint is the convex hull of
one stone or one path segment. This test can reject a tight fit in a hollow,
but cannot pass an intersection contained within the surveyed envelopes.
"""
from itertools import islice
from math import hypot, isfinite


def hull(points):
    points = sorted(set(points))
    if not all(isfinite(x) and isfinite(y) for x, y in points):
        raise ValueError("Invalid survey coordinate")

    def chain(vertices):
        line = []
        for x, y in vertices:
            while len(line) >= 2:
                (a, b), (c, d) = line[-2:]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                line.pop()
            line.append((x, y))
        return line[:-1]

    ring = chain(points) + chain(reversed(points))
    if len(ring) < 3:
        raise ValueError("Missing plan area")
    return ring


def separation(a, b):
    """Signed separating-axis lower bound on plan clearance in millimetres."""
    best = float("-inf")
    for ring, other in ((a, b), (b, a)):
        for i, (x, y) in enumerate(ring):
            u, v = ring[i-1]
            dx, dy = y-v, u-x
            best = max(best, min((a0-x)*dx+(a1-y)*dy for a0, a1 in other) / hypot(dx, dy))
    return best


def paths(kerbs):
    # Each pair of kerbs shares the path sweep frames. Bottom faces are
    # emitted in segment order, then the other three sides and two ends.
    if len(kerbs) % 2 or not kerbs:
        raise ValueError("Missing a path kerb")
    for a, b in zip(kerbs[::2], kerbs[1::2]):
        n, more = divmod(len(a)-12, 24)
        if len(a) != len(b) or more or n <= 0:
            raise ValueError("Path sweep topology changed")
        for j in range(0, 6*n, 6):
            corners = a[j:j+6]+b[j:j+6]
            if any(abs(z+60.) > .01 for x, y, z in corners):
                raise ValueError("Check the path sweep order")
            yield hull((x, y) for x, y, z in corners)


def envelopes(path):
    stones, kerbs, solids = {}, [], []
    with path.open("rb") as stream:
        for line in stream:
            if not line.startswith(b"piece|"):
                continue
            _, part, number, name, count = line.decode().strip().split("|")
            n = int(count)
            if n < 3 or n % 3:
                raise ValueError("Bad triangle count")
            faces = islice(stream, n)
            if part not in ("Granite", "BankStone") and name != "Path kerb":
                for _ in faces:
                    pass
                continue
            # Repeated triangle corners in the export share positions.
            if name == "Path kerb":
                kerbs.append([tuple(map(float, v.split()[:3])) for v in faces])
                continue
            points = {tuple(map(float, v.split()[:3])) for v in set(faces)}
            xy = hull((x, y) for x, y, z in points)
            if part == "BankStone":
                if int(number) in stones or name != "Edge rock":
                    raise ValueError("Unexpected bank stock")
                stones[int(number)] = (xy, max(z for x, y, z in points))
            else:
                solids.append((name, xy))
    return stones, list(paths(kerbs)), solids


def bounds(ring):
    x, y = zip(*ring)
    return min(x), min(y), max(x), max(y)


def pavilion(rows):
    # The body sits 60 mm inboard of the platform footing on all sides.
    bodies = [s for s in rows if s["item"] == "Platform body"
              and float(s["x0"]) < 14500 < float(s["x1"])
              and float(s["y0"]) < -48350 < float(s["y1"])]
    if len(bodies) != 1:
        raise ValueError("Cannot locate the water pavilion")
    x, y, z, u, v = (float(bodies[0][k]) for k in ("x0", "y0", "z0", "x1", "y1"))
    return hull([(x-60, y-60), (x-60, v+60), (u+60, v+60), (u+60, y-60)]), z


def check(rows, stones, routes, solids, margin=12.):
    deck, soffit = pavilion(rows)
    tests = [("pavilion", deck)] + [("path", p) for p in routes] + solids
    obstacles = [(name, p, bounds(p)) for name, p in tests]
    expected = {int(p["group"]) for p in rows if p["part"] == "BankStone"}
    if set(stones) != expected or not expected or not routes or not solids:
        raise ValueError("Incomplete pond survey")
    minimum = {}
    for i, (stone, top) in stones.items():
        x, y, u, v = bounds(stone)
        for name, q, (a, b, c, d) in obstacles:
            if max(x-c, y-d, a-u, b-v) > max(100., margin):
                continue
            gap = separation(stone, q)
            if name == "pavilion":
                gap = max(gap, soffit-top)
            if gap < margin-.01:
                raise ValueError(f"Bank stone {i} encroaches on {name} ({gap:.2f} mm)")
            minimum[name] = min(minimum.get(name, gap), gap)
    return {k: round(v, 2) for k, v in minimum.items()}


def check_survey(rows, path):
    return check(rows, *envelopes(path))
