import io
import json
import unittest
from contextlib import redirect_stdout

from dmc_palette import (
    THIRD_PARTY_NOTICE,
    all_colors,
    calculate_fabric_size,
    delta_e_76,
    delta_e_2000,
    estimate_floss,
    get_color,
    hex_to_lab,
    hex_to_rgb,
    lab_to_hex,
    nearest_colors,
    rgb_to_hex,
    search_colors,
)
from dmc_palette.cli import main as cli_main


class TestDmcPalette(unittest.TestCase):
    def test_dataset_count_and_known_codes(self):
        colors = all_colors()
        self.assertEqual(len(colors), 454)
        self.assertEqual(get_color("310").hex, "#000000")
        self.assertEqual(get_color("b5200").hex, "#ffffff")
        self.assertEqual(get_color("ECRU").code, "Ecru")
        self.assertEqual(get_color("666").name, "Bright Red")
        self.assertIsNone(get_color("NONEXISTENT"))

    def test_attribution_notice_present(self):
        self.assertIn("Copyright (c) 2018 Paul Makes Stuff", THIRD_PARTY_NOTICE)
        self.assertIn("not affiliated", THIRD_PARTY_NOTICE.lower())

    def test_srgb_lab_roundtrip(self):
        self.assertEqual(hex_to_rgb("#22407a"), (34, 64, 122))
        self.assertEqual(rgb_to_hex((34, 64, 122)), "#22407a")
        lab = hex_to_lab("#22407a")
        self.assertAlmostEqual(lab[0], 27.88, places=2)
        self.assertEqual(lab_to_hex(lab), "#22407a")

    def test_sharma_2005_ciede2000_reference_pairs(self):
        # Reference pairs from Sharma, Wu, Dalal (2005) Table 1
        self.assertAlmostEqual(delta_e_2000((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485)), 2.0425, places=4)
        self.assertAlmostEqual(delta_e_2000((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485)), 2.8615, places=4)
        self.assertAlmostEqual(delta_e_2000((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485)), 3.4412, places=4)
        self.assertAlmostEqual(delta_e_2000((50.0, -1.3802, -84.2814), (50.0, 0.0, -82.7485)), 1.0000, places=4)
        self.assertAlmostEqual(delta_e_2000((50.0, 0.0, 0.0), (50.0, 0.0, 0.0)), 0.0, places=6)

    def test_cie76_distance(self):
        self.assertAlmostEqual(delta_e_76((50.0, 0.0, 0.0), (53.0, 4.0, 0.0)), 5.0, places=6)

    def test_exact_and_brand_navy_matches(self):
        m_black = nearest_colors("#000000", limit=1, metric="ciede2000")[0]
        self.assertEqual(m_black.code, "310")
        self.assertAlmostEqual(m_black.delta_e, 0.0, places=6)

        m_white = nearest_colors("#ffffff", limit=1, metric="ciede2000")[0]
        self.assertEqual(m_white.code, "B5200")
        self.assertAlmostEqual(m_white.delta_e, 0.0, places=6)

        m_red = nearest_colors("#e31d42", limit=1, metric="ciede2000")[0]
        self.assertEqual(m_red.code, "666")
        self.assertAlmostEqual(m_red.delta_e, 0.0, places=6)

        m_navy_2000 = nearest_colors("#22407a", limit=3, metric="ciede2000")
        self.assertEqual(len(m_navy_2000), 3)
        self.assertEqual(m_navy_2000[0].code, "336")
        self.assertAlmostEqual(m_navy_2000[0].delta_e, 2.1603, places=4)
        self.assertLessEqual(m_navy_2000[0].delta_e, m_navy_2000[1].delta_e)

        m_navy_76 = nearest_colors("#22407a", limit=3, metric="cie76")
        self.assertEqual(len(m_navy_76), 3)
        self.assertEqual(m_navy_76[0].code, "336")
        self.assertAlmostEqual(m_navy_76[0].delta_e, 2.6739, places=4)

    def test_search_colors(self):
        hits = search_colors("salmon")
        self.assertGreaterEqual(len(hits), 5)
        self.assertTrue(any(c.code == "3713" for c in hits))

    def test_fabric_geometry_and_floss_benchmark(self):
        # 100x120 stitches on 14-ct Aida, over 1, 3 in margin each side
        fab = calculate_fabric_size(100, 120, fabric_count=14, over_threads=1, margin=3.0, margin_unit="in")
        self.assertEqual(fab.total_stitches, 12000)
        self.assertAlmostEqual(fab.stitches_per_inch, 14.0, places=6)
        self.assertAlmostEqual(fab.design_width_in, 100 / 14, places=6)
        self.assertAlmostEqual(fab.design_height_in, 120 / 14, places=6)
        self.assertAlmostEqual(fab.cut_width_in, 100 / 14 + 6.0, places=6)
        self.assertAlmostEqual(fab.cut_height_in, 120 / 14 + 6.0, places=6)
        self.assertAlmostEqual(fab.floss_meters, 42.048703, places=5)
        self.assertEqual(fab.skeins, 6)
        self.assertIsNone(fab.estimated_cost)

    def test_linen_over_2_and_cm_margin(self):
        # 150x200 on 28-ct linen over 2 => 14 spi
        fab = calculate_fabric_size(150, 200, fabric_count=28, over_threads=2, margin=7.62, margin_unit="cm")
        self.assertAlmostEqual(fab.stitches_per_inch, 14.0, places=6)
        self.assertAlmostEqual(fab.margin_in, 3.0, places=4)
        self.assertAlmostEqual(fab.cut_width_in, 150 / 14 + 6.0, places=4)

    def test_floss_with_caller_supplied_price(self):
        est = estimate_floss(12000, fabric_count=14, over_threads=1, strands=2, price_per_skein=0.65)
        self.assertEqual(est.skeins, 6)
        self.assertAlmostEqual(est.estimated_cost, 3.90, places=2)

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            hex_to_rgb("not-a-color")
        with self.assertRaises(ValueError):
            calculate_fabric_size(0, 100)
        with self.assertRaises(ValueError):
            calculate_fabric_size(100, 100, over_threads=3)
        with self.assertRaises(ValueError):
            nearest_colors("#22407a", metric="unknown")

    def test_cli_json_and_notice(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["match", "#22407a", "--limit", "3", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(len(payload["matches"]), 3)
        self.assertIn("Paul Makes Stuff", payload["notice"])

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = cli_main(["notice"])
        self.assertEqual(rc2, 0)
        self.assertIn("Copyright (c) 2018 Paul Makes Stuff", buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
