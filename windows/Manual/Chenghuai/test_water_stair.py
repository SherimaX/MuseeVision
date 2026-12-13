"""Regression examples for the flower hall stair and pond edge."""
from pathlib import Path
import unittest
from water_stair import check_bank, check_masonry, check_pond_order, check_return, check_stair_stock, check_terrace, survey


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


if __name__ == "__main__":
    unittest.main()
