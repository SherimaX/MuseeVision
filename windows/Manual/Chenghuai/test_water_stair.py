"""Regression examples for the flower hall stair and pond edge."""
from pathlib import Path
import unittest
from water_stair import check_bank, check_bank_order, check_bank_stock, check_masonry, check_pavilion, check_pond_order, check_return, check_stair_stock, check_terrace, survey


def row(item, x0, y0, x1, y1, z1):
    return dict(item=item, group=0, closed=1, x0=x0, y0=y0, x1=x1, y1=y1, z1=z1)


class WaterStair(unittest.TestCase):
    def setUp(self):
        self.rows = [
            row("Terrace step", 9900, -53697, 11400, -53400, 200),
            row("Terrace step", 9900, -53397, 11400, -53100, 100),
            row("Edge rock", 8619, -53688, 9888, -52801, 261),
            row("Edge rock", 11412, -53688, 12998, -52581, 193),
            row("Pond guard", 9710, -52850, 10263, -52800, 1100),
            row("Pond guard", 10263, -52850, 10819, -52800, 1100),
            row("Pond guard", 10819, -52850, 11370, -52800, 1100),
        ]

    def test_laid_bank(self):
        self.assertEqual(check_bank(self.rows)["rock_clearance_mm"], 12.)

    def test_rock_through_lower_step_only(self):
        self.rows.append(row("Edge rock", 10100, -53250, 11000, -52900, 280))
        with self.assertRaisesRegex(ValueError, "bedding"):
            check_bank(self.rows)

    def test_rock_through_landing(self):
        self.rows[2]["y0"] = -53812
        with self.assertRaisesRegex(ValueError, "enters the terrace"):
            check_bank(self.rows)

    def test_buried_or_missing_guard(self):
        for change in [dict(y0=-53139), dict(x0=10320), dict(y1=-52600)]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "stop"):
                check_bank([dict(p, **change) if i == 5 else p for i, p in enumerate(self.rows)])

    def test_rise_and_go(self):
        for change in [dict(x1=11350), dict(y1=-53000), dict(z1=105), dict(closed=0)]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "setting out"):
                check_bank([dict(p, **change) if i == 1 else p for i, p in enumerate(self.rows)])


    def test_east_return(self):
        part = dict(row("Water stair return", 11412, -53688, 11731, -53330, 133),
                    part="Granite", triangles=86, z0=-130)
        self.assertEqual(check_return([part])["returns"], 1)
        for change in [dict(closed=0), dict(part="BlueStone"), dict(x0=11380),
                       dict(y0=-53730), dict(z1=200), dict(z0=3)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_return([dict(part, **change)])
        with self.assertRaises(ValueError):
            check_return([part, part])

    def test_tread_source_and_allowance(self):
        high = dict(name="Terrace step", material="Jinshan", source="Jinshan_Granite_6", seed=42,
                    concentration=1.01, blank_mm=[1500., 297., 228.], bed_mm=407.5, kerf_mm=4.5)
        low = dict(high, bed_mm=640., concentration=.95, blank_mm=[1500., 297., 128.])
        lime = dict(name="Lime pointing", material="GreyLime", cut="placed")
        batch = [low, high] + [lime] * 4
        self.assertEqual(check_stair_stock(batch)["kerf_mm"], 4.5)
        for setting in [dict(seed=43), dict(bed_mm=635.5), dict(source="Jinshan_Granite_7")]:
            with self.subTest(setting=setting), self.assertRaises(ValueError):
                check_stair_stock([dict(low, **setting), *batch[1:]])
        with self.assertRaisesRegex(ValueError, "placed lime"):
            check_stair_stock([*batch[:-1], dict(lime, kerf_mm=4.5)])


    def test_site_datum(self):
        order = dict(contact=["Water stair plinth"], water=dict(level_mm=-280.))
        entry = dict(name="Water stair plinth", location_mm=[0, 0, -436], bed_mm=25.,
                     exposure=dict(level_mm=-280., bed_level_mm=181., rise_mm=46.))
        check_pond_order([entry], order)
        with self.assertRaisesRegex(ValueError, "installed water level"):
            check_pond_order([dict(entry, bed_mm=0.)], order)
        with self.assertRaisesRegex(ValueError, "contact list"):
            check_pond_order([], order)


SCHEDULE = Path(__file__).resolve().parents[2] / "Saved" / "Chenghuai.schedule.tsv"


@unittest.skipUnless(SCHEDULE.is_file(), "Requires the local Unreal measurement")
class SurveyedTerrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = survey(SCHEDULE)

    def test_masonry(self):
        self.assertEqual(check_masonry(self.rows)["dressed_blocks"], 4)
        self.assertEqual(check_terrace(self.rows)["stones"], 23)
        self.assertEqual(check_return(self.rows)["returns"], 1)

    def test_footing_intrusion(self):
        rows = [dict(r, y0=-55200.) if r["item"] == "Terrace footing" and abs(float(r["y0"])+55150.) < .05
                else r for r in self.rows]
        with self.assertRaisesRegex(ValueError, "neighbour"):
            check_terrace(rows)

    def test_skew_path_intrusion(self):
        rows = [dict(r, x0=12995.) if r["item"] == "Path kerb" and abs(float(r["x0"])-13200.) < .05
                else r for r in self.rows]
        with self.assertRaisesRegex(ValueError, "Path"):
            check_terrace(rows)

    def test_missing_head_or_bed(self):
        rows = [r for r in self.rows if not (r["part"] == "Granite" and r["item"] == "Lime pointing"
                and abs(float(r["z0"])-164.) < .05)]
        with self.assertRaisesRegex(ValueError, "bed"):
            check_terrace(rows)


class BankStone(unittest.TestCase):
    def setUp(self):
        self.order = {"water": {"level_mm": -280., "channel_radius_mm": .143, "contact_angle_deg": 38.}}
        self.stones = [
            dict(part="BankStone", number=0, name="Edge rock", material="Taihu", cut="natural",
                 source="A", seed=47, column_sha256="0"*64,
                 location_mm=(1105, 1503, -501), blank_mm=(305, 720, 601),
                 exposure=dict(**self.order["water"], bed_level_mm=221., rise_mm=81.963)),
            dict(part="BankStone", number=1, name="Edge rock", material="Taihu", cut="natural",
                 source="B", seed=75, column_sha256="f"*64,
                 location_mm=(1035, 2599, -70), blank_mm=(530, 807, 384))]
        self.bounds = {("BankStone", 0): ("Edge rock", (1105, 1503, 1410, 2223)),
                       ("BankStone", 1): ("Edge rock", (1035, 2599, 1565, 3406))}

    def checked(self):
        return check_bank_stock(self.stones, self.order, self.bounds)

    def test_rotation_and_placement(self):
        r = [[0., 0., 1.], [0., 1., 0.], [-1., 0., 0.]]
        stone = dict(self.stones[0], source="Taihu_12_1_17", axes=r, rock_origin_mm=[0., 1., 2.])
        seat = dict(station=[12, 1, 17], course="foot", axes=r,
                    origin_mm=[3., 0., -1.], at_mm=[1102., 1502., -504.])
        check_bank_order([stone], [seat])
        for change in [dict(source="Other"), dict(axes=r[::-1]),
                       dict(rock_origin_mm=[0., 1., 2.5]), dict(number=1)]:
            with self.assertRaises(ValueError):
                check_bank_order([dict(stone, **change)], [seat])
        with self.assertRaises(ValueError):
            check_bank_order([stone], [dict(seat, course="cap")])

    def test_buried_footing(self):
        self.order["shoreline_mm"] = [[1100., 1500.], [1250., 1500.], [1250., 2300.], [1100., 2300.]]
        with self.assertRaises(ValueError):
            self.checked()
        stone = self.stones[0]
        stone["pond_contact_mm"] = [1300., 1666., -280.]
        with self.assertRaisesRegex(ValueError, "outside pond"):
            self.checked()
        stone["pond_contact_mm"] = [1211., 1666., -280.]
        self.assertEqual(self.checked()["wet"], 1)
        stone["pond_contact_mm"] = None
        with self.assertRaisesRegex(ValueError, "Dry rock"):
            self.checked()
        del stone["exposure"]
        self.assertEqual(self.checked()["wet"], 0)

    def test_two_independent_stones(self):
        self.assertEqual(self.checked(), dict(stones=2, wet=1, rise_mm=81.963))

    def test_reused_sediment(self):
        self.stones[1]["column_sha256"] = self.stones[0]["column_sha256"]
        with self.assertRaisesRegex(ValueError, "Repeated"):
            self.checked()

    def test_perched_stone_stays_dry(self):
        self.stones[1]["exposure"] = self.stones[0]["exposure"]
        with self.assertRaisesRegex(ValueError, "Dry rock"):
            self.checked()

    def test_changed_capillary_model(self):
        self.order["water"]["channel_radius_mm"] *= 2.
        with self.assertRaisesRegex(ValueError, "Incorrect water"):
            self.checked()

    def test_stale_plan(self):
        self.stones[1]["location_mm"] = (1034., 2599., -70.)
        with self.assertRaisesRegex(ValueError, "footprint"):
            self.checked()


class PavilionSupports(unittest.TestCase):
    def setUp(self):
        self.rows = []

        def member(item, part, x0, y0, x1, y1, z0, z1):
            self.rows.append(dict(row(item, x0, y0, x1, y1, z1),
                                  part=part, z0=z0, triangles=444))

        for a, b in [(-50700., -49101.5), (-49098.5, -47601.5), (-47598.5, -46000.)]:
            member("Platform footing", "StoneKerb", 12950., a, 13135., b, -100., 30.)
        for y in (-50300., -46400.):
            member("Column", "Chestnut", 13200., y-100., 13400., y+100., 407., 2950.)
        for y in (-50300., -49100., -47600., -46400.):
            member("Water pavilion pier", "Granite", 12990., y-130., 13390., y+130., -910., -106.)
            member("Lime pointing", "Granite", 13004., y-116., 13376., y+116., -106., -100.)

    def test_four_supports(self):
        self.assertEqual(check_pavilion(self.rows)["piers"], 4)

    def test_dropped_beam_joint(self):
        self.rows[1]["y1"] += 60
        self.rows[2]["y0"] += 60
        with self.assertRaisesRegex(ValueError, "misses"):
            check_pavilion(self.rows)

    def test_pier_above_bed(self):
        self.rows[-2]["z0"] = -350
        with self.assertRaisesRegex(ValueError, "dressed"):
            check_pavilion(self.rows)

    def test_floating_end(self):
        self.rows[-1]["z1"] -= 3
        with self.assertRaisesRegex(ValueError, "lime bed"):
            check_pavilion(self.rows)

    def test_short_pad(self):
        self.rows[-1]["x1"] -= 100
        with self.assertRaisesRegex(ValueError, "contact"):
            check_pavilion(self.rows)


if __name__ == "__main__":
    unittest.main()
