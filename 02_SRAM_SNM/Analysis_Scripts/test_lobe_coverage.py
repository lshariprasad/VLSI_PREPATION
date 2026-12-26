"""Synthetic coverage checks for the rotated VTC grid."""
import unittest

import numpy as np

from snm_max_square import rotated_lobe_margins


class LobeCoverageTests(unittest.TestCase):
    def test_partial_overlap_in_either_direction(self):
        full = np.linspace(0.1, 0.9, 9)
        for start in (0.5, 0.6):
            partial = np.linspace(start, 0.9, 5)
            for x in (partial, 1 - partial):
                with self.subTest(x=x.tolist()):
                    with self.assertRaisesRegex(ValueError, "both lobes"):
                        rotated_lobe_margins(full, 1 - full, x, 1 - x)

    def test_single_grid_point_is_insufficient(self):
        x = np.linspace(0.1, 0.9, 9)
        with self.assertRaisesRegex(ValueError, "both lobes"):
            rotated_lobe_margins(x, 1 - x, x, 1 - x, n=1)

    def test_two_sided_zero_retains_peak_locations(self):
        x = np.linspace(0.1, 0.9, 9)
        result = rotated_lobe_margins(x, 1 - x, x, 1 - x)
        self.assertEqual(result["snm_v"], 0.0)
        self.assertLess(result["left_lobe"]["u_at_peak_v"], 0)
        self.assertGreater(result["right_lobe"]["u_at_peak_v"], 0)
