import math
import random
import unittest

from curvesearch import CurveSearch, fit_growth

N = 5000
SHAPES = {
    "linear": [
        [3 * i + 7 for i in range(N)],
        [-0.5 * i for i in range(N)],
    ],
    "exponential": [
        [math.exp(0.01 * i) for i in range(N)],
        [100 + 3 * math.exp(0.002 * i) for i in range(N)],
        [-50 + math.exp(0.004 * i) for i in range(N)],
        [2 ** i for i in range(1000)],
    ],
    "logarithmic": [
        [math.log(i + 1) for i in range(N)],
        [10 + 4 * math.log(i + 20) for i in range(N)],
    ],
    "polynomial": [
        [i ** 2 for i in range(N)],
        [i ** 2 + 5 * i + 3 for i in range(N)],
        [i ** 3 - 1000 for i in range(N)],
        [math.sqrt(i) for i in range(N)],
    ],
}


class GrowthTest(unittest.TestCase):
    def test_exact_curves(self):
        for kind, lists in SHAPES.items():
            for number, data in enumerate(lists):
                with self.subTest(kind=kind, number=number):
                    self.assertEqual(fit_growth(sorted(data)).kind, kind)

    def test_noisy_curves(self):
        makers = {
            "linear": lambda u: u,
            "exponential": lambda u: math.exp(20 * u),
            "logarithmic": lambda u: math.log(1 + 5000 * u),
            "polynomial": lambda u: u ** 2,
        }
        for kind, make in makers.items():
            for seed in range(10):
                rng = random.Random(seed)
                data = sorted(make(rng.random()) for _ in range(N))
                with self.subTest(kind=kind, seed=seed):
                    self.assertEqual(fit_growth(sorted(data)).kind, kind)

    def test_degree(self):
        self.assertEqual(fit_growth([i ** 2 for i in range(N)]).degree, 2)
        self.assertEqual(fit_growth([i ** 3 for i in range(N)]).degree, 3)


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
