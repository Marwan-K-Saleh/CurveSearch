import math
import unittest

from curvesearch import CurveSearch


class SearchTest(unittest.TestCase):
    def test_find(self):
        search = CurveSearch([5, 1, 3, 3])
        self.assertEqual(search.data, [1, 3, 3, 5])
        self.assertEqual(search.find(3), 1)
        self.assertIsNone(search.find(4))
        self.assertIn(5, search)
        self.assertIsNone(CurveSearch([]).find(1))
        self.assertEqual(CurveSearch([7] * 50).find(7), 0)

    def test_nan_rejected(self):
        with self.assertRaises(ValueError):
            CurveSearch([1.0, math.nan])
        with self.assertRaises(ValueError):
            CurveSearch([1.0]).find(math.nan)


if __name__ == "__main__":
    unittest.main()
