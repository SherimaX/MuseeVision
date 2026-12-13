"""Regression cases for pond survey clearances."""
import unittest

from bank_clearance import check, hull, paths, separation


def box(a, b, c, d):
    return hull(((a, b), (c, b), (c, d), (a, d)))


class Clearance(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(part="BankStone", group="1", item="Edge rock"),
                     dict(part="BlueStone", item="Platform body", x0=13010., x1=16390.,
                          y0=-50640., y1=-46060., z0=-100.)]
        self.paths = [box(13000., -45000., 14600., -44100.)]
        self.bridge = [("Bridge slab", box(9000., -44950., 13000., -44050.))]

    def check(self, rock, high=400.):
        return check(self.rows, {1: (rock, high)}, self.paths, self.bridge)

    def test_under_the_pavilion(self):
        base = box(13700., -48400., 14400., -47600.)
        self.assertEqual(self.check(base, -123.)["pavilion"], 23.)
        for height in (-111., -50., 731.):
            with self.assertRaisesRegex(ValueError, "pavilion"):
                self.check(base, height)

    def test_hull_not_its_box(self):
        a = hull([(10., 10.), (20., 20.), (0., 0.), (60., 0.), (0., 60.)])
        self.assertEqual(len(a), 3)
        self.assertAlmostEqual(separation(a, box(40., 40., 80., 80.)), 20./2.**.5)
        self.assertLess(separation(a, box(10., 10., 70., 60.)), 0.)

    def test_kerb_and_path_interior(self):
        with self.assertRaisesRegex(ValueError, "path"):
            self.check(box(13200., -44890., 13800., -44300.))
        self.assertEqual(self.check(box(13200., -45600., 13800., -45018.))["path"], 18.)
        with self.assertRaisesRegex(ValueError, "Bridge"):
            self.check(box(11300., -45100., 11800., -44952.))

    def test_empty_and_partial_surveys(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            check(self.rows, {}, self.paths, self.bridge)
        with self.assertRaisesRegex(ValueError, "kerb"):
            list(paths([[]]))
        with self.assertRaisesRegex(ValueError, "topology"):
            list(paths([[0]*36, [0]*60]))
