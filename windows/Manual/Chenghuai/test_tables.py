"""Round-trip table checks. Run outside Unreal with manifold3d and NumPy."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import unittest

try:
    import manifold3d
    import numpy as np
except ModuleNotFoundError:
    manifold3d = None

HERE = Path(__file__).resolve().parent


@unittest.skipIf(manifold3d is None, "The optional solid modeller is unavailable")
class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(HERE.parents[1]/"Scripts"))
        try:
            import chenghuai_joinery as joinery
        finally:
            sys.path.pop(0)
        cls.j = joinery
        cls.designs = [joinery.Design(**row) for row in json.loads((HERE/"tables.json").read_bytes())]

    def test_fit_and_repeat(self):
        expected = {"Chenghuai": 23, "Linchi": 30, "Changnan": 25, "Linquan": 31}
        self.assertCountEqual([d.room for d in self.designs], list(expected))
        for design in self.designs:
            raw, order = self.j.pack(self.j.Table(design).make())
            n = expected[design.room]
            self.assertEqual(order["checked_pairs"], n*(n-1)//2)
            self.assertEqual(len(order["members"]), n)
            self.assertEqual(order["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(raw, self.j.pack(self.j.Table(design).make())[0])

    def test_delivered_surfaces(self):
        for d in self.designs:
            raw, order = self.j.pack(self.j.Table(d).make())
            self.assertEqual(self.j.HEADER.unpack_from(raw), (b"JN01", len(order["members"]),
                                                            d.length, d.width, d.height))
            at = self.j.HEADER.size
            for part in order["members"]:
                name, count, *axes = self.j.PIECE.unpack_from(raw, at)
                self.assertEqual(name.rstrip(b"\0").decode("ascii"), part["member"])
                self.assertEqual(count, 3*part["triangles"])
                basis = np.array(axes).reshape(2, 3)
                np.testing.assert_allclose(basis @ basis.T, np.eye(2), atol=1.e-6)
                at += self.j.PIECE.size
                rows = np.frombuffer(raw, dtype=self.j.POINT, offset=at, count=count)
                at += rows.nbytes
                self.assertTrue(np.all(np.isfinite(rows)))
                xyz = rows[:, :3].astype(float)
                _, ids = np.unique(xyz, axis=0, return_inverse=True)
                tri = ids.reshape(-1, 3)
                edges = collections.Counter(zip(tri.flat, np.roll(tri, 1, axis=1).flat))
                self.assertEqual(max(edges.values()), 1)
                self.assertEqual(set(edges), {(v,u) for u,v in edges})
                a,b,c = xyz.reshape(-1,3,3).transpose(1,0,2)
                cross = np.cross(b-a,c-a)
                self.assertGreater(np.min(np.linalg.norm(cross,axis=1)), 1.e-6)
                self.assertGreater(np.sum(a*cross)/6., 0.)
                normal = rows[:,3:6].reshape(-1,3,3)
                self.assertTrue((np.einsum("ik,ijk->ij",cross,normal) > 0.).all())
            self.assertEqual(at, len(raw))

    def test_protruding_foot(self):
        from dataclasses import replace
        d = next(t for t in self.designs if t.room == "Linquan")
        with self.assertRaisesRegex(ValueError, "Outside table"):
            self.j.check(self.j.Table(replace(d,inset=46)).make())


if __name__ == "__main__":
    unittest.main()
