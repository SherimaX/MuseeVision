"""A post owns a trunk. A group of sawn boards can share one."""
import copy
import unittest

from furniture import validate,schedule,validate_desk


class BoardTest(unittest.TestCase):
    def setUp(self):
        tree = dict(species="Dalbergia odorifera",sha256="a"*64,heartwood_margin_mm=1.,
                    pith_margin_mm=21.,count=2,seed=2,blank=dict(length_mm=3000.,butt_mm=112.),
                    age=150,dbh_mm=480.,heartwood_dbh_mm=401.)
        self.cuts = [dict(part="Huali",name="Table panel board",member=i,room="Desk",tree=tree,
                          geometry_sha256="b"*64,seed=2,material="HuanghualiWax",finish=23,
                          lower_mm=[-70.,24.+28.*i,0.],blank_mm=[140.,24.8,1850.],kerf_mm=3.2,
                          planing_mm=2.,trim_mm=12.,flitch=[i,0]) for i in range(2)]
        self.orders = [dict(room="Desk",sha256="b"*64,
                            members=[dict(number=i,member="Table panel board") for i in range(2)])]

    def test_neighbors(self):
        validate(self.cuts,self.orders)
        self.assertEqual(len(schedule(self.cuts)["logs"]),1)
        self.assertEqual(len(schedule(self.cuts)["parts"]),2)

    def test_kerf(self):
        self.cuts[-1]["lower_mm"][1] -= .1
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            validate(self.cuts,self.orders)

    def test_core_and_cambium(self):
        for y in (-12.,81.):
            trial = copy.deepcopy(self.cuts)
            trial[0]["lower_mm"][1] = y
            with self.assertRaisesRegex(ValueError,"outside"):
                validate(trial,self.orders)

    def test_swapped_member(self):
        with self.assertRaisesRegex(ValueError,"Stale"):
            validate(self.cuts[::-1], self.orders)

    def test_wrong_log(self):
        self.cuts[1]["tree"] = {**self.cuts[0]["tree"],"sha256":"c"*64}
        with self.assertRaisesRegex(ValueError,"Stale"):
            validate(self.cuts,self.orders)

    def test_desk_grading(self):
        legs = [dict(name="Table round leg", selection="outward quadrant",
                     outward_corner=[i,j], lower_mm=[-i*64.,-j*64.,800.],
                     stations=2, corner_error_deg=1.3, stub_clearance_mm=4.85)
                for i in (-1,1) for j in (-1,1)]
        cuts = legs + [dict(name="Table end rail",selection="radial ends") for _ in range(2)]
        validate_desk(cuts)
        for key,value in (("outward_corner",[1,1]), ("corner_error_deg",5.001),
                          ("stub_clearance_mm",0.), ("lower_mm",[64.,64.,960.]),
                          ("stations",1), ("selection","flat")):
            with self.subTest(field=key), self.assertRaises(ValueError):
                validate_desk([{**legs[0],key:value}]+cuts[1:])
        with self.assertRaisesRegex(ValueError,"end rails"):
            validate_desk(cuts[:-1])
