"""Tests for the field guide. No private survey, cut stock or Unreal install required."""

import copy
import json
from pathlib import Path
import unittest

import register as survey
import timber


def actor(label, slots, kind="StaticMeshActor", hidden=False):
    return {"name": label, "kind": kind, "hidden": hidden, "at": [1, 2, 3],
            "tags": ["musee.wing:Chenghuai"],
            "meshes": [{"visible": not hidden, "materials": ["/Game/" + x + "." + x for x in slots]}]}


def record(key, **kwargs):
    return dict(id=key, category="Sample", zh="木", name="Timber", at="Hall",
                detail="Survey", finish="Oil", **kwargs)


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.book = dict(families={"Sample": "示例"},
                         status={s: s for s in ("Applied", "Hidden", "Seasonal", "Selected", "Grown")},
                         records=[record("lattice", sections=["Wood"], state="Applied"),
                                  record("guard", actors="^Handle", materials="^Grid$", state="Hidden"),
                                  record("lotus", actors="^Lotus$", materials="^Leaf$", state="Seasonal")])
        self.geom = {("Wood", 1): ("Bar", (0, 1, 30, 40))}
        self.actors = [actor("Structure", ["MI_Ch_Wood"], "ChenghuaiStructure"),
                       actor("Handle", ["Grid"], hidden=True),
                       actor("Handle", ["Grid"], hidden=True), actor("Lotus", [])]

    def compile(self):
        return survey.compile_register(self.book, self.geom, self.actors, {}, {})

    def test_hidden_duplicates_and_dormancy(self):
        report = self.compile()
        self.assertEqual(report["counts"]["visible"], 1)
        self.assertEqual(report["records"][1]["actors"], 2)
        self.assertEqual(report["records"][2]["slots"], [])
        self.assertEqual(report["records"][2]["actors"], 1)

    def test_selection_cannot_cover_existing_stock(self):
        self.book["records"][0]["state"] = "Selected"
        with self.assertRaisesRegex(ValueError, "Uncatalogued"):
            self.compile()

    def test_missing_live_material(self):
        self.actors[0]["meshes"][0]["materials"] = []
        with self.assertRaisesRegex(ValueError, "Missing live"):
            self.compile()

    def test_unclaimed_slot(self):
        self.actors[1]["meshes"][0]["materials"].append("Unrecorded")
        with self.assertRaisesRegex(ValueError, "Unrecorded"):
            self.compile()

    def test_unclaimed_group(self):
        self.geom[("Wood", 2)] = ("Panel", (0, 0, 4, 4))
        self.book["records"][0]["items"] = "^Bar$"
        with self.assertRaisesRegex(ValueError, "Uncatalogued"):
            self.compile()

    def test_grown_requires_record(self):
        self.book["records"][0]["state"] = "Grown"
        with self.assertRaisesRegex(ValueError, "No cut"):
            self.compile()

    def test_different_wing_rejected(self):
        self.actors[1]["tags"] = ["musee.wing:Salon"]
        with self.assertRaisesRegex(ValueError, "Out of scope"):
            self.compile()

    def test_duplicate_card_key(self):
        self.book["records"].append(copy.deepcopy(self.book["records"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.compile()

    def test_safe_embedded_json(self):
        data = {"label": "</script><script>金丝楠"}
        text = survey.render(data, "%%REGISTRY%%")
        self.assertNotIn("<", text)
        self.assertEqual(json.loads(text), data)

    def test_post_finish(self):
        pine = {"material": "KoreanPineRed", "finish": 22, "coat_load": .986,
                "paint": dict(ground="sealed_ash", binder="drying_oil", colour_passes=3,
                              red_earth_fraction=.28, body="vermilion_red_earth", profile=timber.PALACE_PROFILE)}
        self.assertEqual(timber.coating(pine), ("二朱油", "28", "3", timber.PALACE_PROFILE, "0.98600"))
        for bad in (dict(pine, paint={}), dict(pine, material="NanmuRed"), dict(pine, finish=21),
                    dict(pine, paint=dict(pine["paint"], colour_passes=2)),
                    dict(pine, paint=dict(pine["paint"], profile="stale"))):
            with self.assertRaises(ValueError):
                timber.coating(bad)
        direct = {"material": "NanmuVermilion", "finish": 24, "coat_load": 1.,
                  "paint": dict(ground="turned_wood", binder="drying_oil", colour_passes=1,
                              red_earth_fraction=0., body="vermilion", profile=timber.DIRECT_PROFILE)}
        self.assertEqual(timber.coating(direct), ("朱红油 · 直饰", "0", "1", timber.DIRECT_PROFILE, "1.00000"))
        for edit in (dict(ground="sealed_ash"),dict(colour_passes=2),dict(red_earth_fraction=.28),
                     dict(profile=timber.PALACE_PROFILE),dict(body="red_earth")):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                timber.coating(dict(direct, paint=dict(direct["paint"], **edit)))
        with self.assertRaises(ValueError):
            timber.coating(dict(direct,material="KoreanPineRed"))
        blend = dict(direct["paint"], red_earth_fraction=.16, body="vermilion_red_earth",
                     earth_profile=timber.EARTH_PROFILE)
        self.assertEqual(timber.coating(dict(direct,paint=blend)),
                         ("朱砂与红土 · 直饰","16","1",timber.DIRECT_PROFILE + " + " +
                          timber.EARTH_PROFILE,"1.00000"))
        for change in (dict(earth_profile=None),dict(earth_profile=timber.DIRECT_PROFILE),
                       dict(red_earth_fraction=.80),dict(body="vermilion"),dict(red_earth_fraction=False)):
            with self.assertRaises(ValueError):
                timber.coating(dict(direct,paint=dict(blend,**change)))
        clear = {"material": "NanmuOil", "finish": 21, "coat_load": 1.}
        self.assertEqual(timber.coating(clear), ("Tung oil", "", "", "", "1.00000"))

    def test_matching_post_stock(self):
        book = json.loads(Path(__file__).with_name("post-stock.json").read_text(encoding="utf8"))
        rows = timber.specified(book["RedPost"] + book["NanmuPost"])
        self.assertEqual(len(rows),6)
        for xy, line in list(rows.items()):
            material = line["material"]
            piece = {"tree": {"species":"Phoebe zhennan","heartwood_margin_mm":10.2},
                     "material": material, "foot_radius_mm": line["diameter_mm"]*.5,
                     "finish":{"NanmuOil":21, "NanmuVermilion":24}[material]}
            if material == "NanmuVermilion":
                self.assertEqual(line["red_earth_fraction"], .16)
                piece["paint"] = dict(red_earth_fraction=line["red_earth_fraction"])
                with self.assertRaisesRegex(ValueError,"Paint differs"):
                    timber.check_piece(dict(piece,paint=dict(red_earth_fraction=0.)),xy+(20.,),rows.copy())
            else:
                with self.assertRaisesRegex(ValueError,"red earth"):
                    timber.specified([dict(line,red_earth_fraction=.16)])
            for invalid in (dict(piece,finish=20),dict(piece,finish=22),dict(piece,foot_radius_mm=20.),
                            dict(piece,tree=dict(piece["tree"],heartwood_margin_mm=-.01))):
                with self.assertRaises(ValueError):
                    timber.check_piece(invalid,xy+(20.,),rows.copy())
            timber.check_piece(piece,xy+(20.,),rows)
        self.assertFalse(rows)

    def test_kiln_record_and_filler(self):
        stone = ("FloorLarge", 2)
        paste = ("FloorLarge", 3)
        common = dict(part=stone[0], location_mm=[1., 2., 3.], blank_mm=[565., 350., 80.])
        brick = dict(common, number=2, name="Jin brick", material="Jinzhuan", source="clay_1",
                     seed=72, fired_face_mm=565., kiln={"peak_c": 985., "grind": 1.6},
                     face_state=[.54, .85, .60, .253], core_state=[.52, .78, .42, .254], finish=8)
        joint = dict(common, number=3, name="Oil putty", material="OilPutty", source="paste_1",
                     cut="pressed")
        result = survey.summarise_stock([paste, stone], {stone: brick, paste: joint}, {})
        self.assertEqual(result["kiln"], [[2, 72, 1., 2., 3., 565., 565., 350., 985., 1.6,
                                          25.3, 25.4, 85., 78.]])
        self.assertEqual(result["pieces"][1][-1], "pressed")
        self.assertEqual(result["finishes"], {"FloorLarge": survey.RUB["FloorLarge"]})

        square = ("FloorSmall", 6)
        unit = dict(brick, number=6, part=square[0], name="Square brick", material="Fangzhuan",
                    fired_face_mm=410., blank_mm=[410., 250., 60.])
        small = survey.summarise_stock([square], {square: unit}, {})
        self.assertEqual(small["finishes"], {"FloorSmall": survey.RUB["FloorSmall"]})
        self.assertEqual(small["kiln"][0][5:8], [410., 410., 250.])

    def test_finish_order(self):
        for family, rub in survey.RUB.items():
            self.assertEqual(survey.check_rub(family, dict(rub=rub.copy())), rub)
            for bad in ({}, dict(rub=None), dict(rub=dict(rub, oil=False)),
                        dict(rub=dict(rub, polishing=rub["polishing"]+.1))):
                with self.assertRaises(ValueError):
                    survey.check_rub(family, bad)

    def test_putty_order(self):
        from paving import PUTTY
        mix = PUTTY["FloorSmall"]
        survey.check_putty("GardenTile", {"putty": PUTTY["GardenTile"]})
        with self.assertRaises(ValueError):
            survey.check_putty("GardenTile", {"putty": mix})
        survey.check_putty("FloorLarge", {"putty": mix})
        survey.check_putty("FloorSmall", {"putty": mix})
        with self.assertRaises(ValueError):
            survey.check_putty("FloorLarge", {})
        with self.assertRaises(ValueError):
            survey.check_putty("FloorLarge", {"putty": dict(mix, lampblack=0.)})
        with self.assertRaises(ValueError):
            survey.check_putty("FloorSmall", {"putty": dict(mix, lampblack=0.)})
        with self.assertRaises(ValueError):
            survey.check_putty("FloorSmall", {})

    def test_paving_obstructions(self):
        import paving
        slab = paving.Box(0, 0, 0, 2, 2, 1)
        foot = paving.Box(0, 0, 0, 1, 2, 1)
        brick = paving.Box(1, 0, 0, 2, 2, 1)
        self.assertEqual(paving.fit(slab, [("support", foot), ("brick", brick)]), 2)
        with self.assertRaises(ValueError):
            paving.fit(slab, [("support", foot), ("brick", slab)])
        with self.assertRaises(ValueError):
            paving.fit(slab, [("support", foot), ("brick", paving.Box(1.1, 0, 0, 2, 2, 1))])

    def test_garden_courses(self):
        import paving
        field = paving.FIELDS["GardenTile"][0]
        x = (field.x + field.X) / 2.
        y = (field.y + field.Y) / 2.
        half = paving.JOINT_MM / 2.
        vertical = paving.Box(x-half, field.y, 88., x+half, field.Y, 148.)
        lines = [y+(i-41)*(410.+paving.JOINT_MM) for i in range(1,82)]
        across = [paving.Box(field.x, a-half, 88., field.X, a+half, 148.) for a in lines]
        paving.inspect_bond(field, [vertical]+across)
        for damaged in (across, [vertical]+across[:-1]):
            with self.assertRaisesRegex(ValueError,"out of line"):
                paving.inspect_bond(field, damaged)

    def test_gallery_cross_joints(self):
        import paving
        f = paving.FIELDS["FloorSmall"][5]
        mid = (f.y + f.Y)/2
        pitch = 410 + paving.JOINT_MM
        def seam(i, y):
            x = f.x + (f.X-f.x)*i/12
            return paving.Box(x, y-paving.JOINT_MM/2, f.z, x+350, y+paving.JOINT_MM/2, f.Z)
        whole = [seam(i, mid) for i in range(0, 12, 2)]
        half = [seam(i, mid+pitch*s) for i in range(1, 12, 2) for s in (-.5, .5)]
        paving.inspect_bond(f, whole + half)
        with self.assertRaises(ValueError):
            paving.inspect_bond(f, whole + [seam(i, mid) for i in range(1, 12, 2)])
        with self.assertRaises(ValueError):
            paving.inspect_bond(f, whole + half[:-1])

    def test_seat_on_partial_bed(self):
        import paving
        room = paving.Box(0, 0, 0, 2, 2, 2)
        floor = paving.Box(1.0013, 0, 0, 2, 2, 2)
        seat = paving.Box(0, 0, 1, 1.001, 2, 2)
        support = paving.Box(0, 0, 0, 1.0013, 2, 1)
        parts = [("support", seat), ("floor", floor)]
        with self.assertRaises(ValueError):
            paving.fit(room, parts)
        self.assertEqual(paving.fit(room, parts+[("lime", support)]), 4)

    def test_card_catalogue(self):
        root = Path(__file__).resolve().parent
        book = survey.read_json(root / "materials.json")
        keys = {row["id"] for row in book["records"]}
        self.assertEqual(len(keys), len(book["records"]))
        self.assertTrue({"stairs", "nan", "pine", "hua", "zitan", "path", "pond", "post-red"} <= keys)
        self.assertIn("%%REGISTRY%%", (root / "register.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
