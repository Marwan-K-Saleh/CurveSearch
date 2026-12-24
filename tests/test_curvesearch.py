import contextlib
import io
import math
import random
import unittest
import unittest.mock
from bisect import bisect_left

from curvesearch import CurveSearch
from curvesearch.__main__ import main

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
                    self.assertEqual(CurveSearch(data).growth.kind, kind)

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
                data = [make(rng.random()) for _ in range(N)]
                with self.subTest(kind=kind, seed=seed):
                    self.assertEqual(CurveSearch(data).growth.kind, kind)

    def test_degree(self):
        self.assertEqual(CurveSearch(i ** 2 for i in range(N)).growth.degree, 2)
        self.assertEqual(CurveSearch(i ** 3 for i in range(N)).growth.degree, 3)


class SearchTest(unittest.TestCase):
    def check(self, search, queries):
        for x in queries:
            index, probes = search.trace(x)
            self.assertEqual(index, bisect_left(search.data, x), x)
            # Doubling out then halving back in: never worse than about 2*log2(n).
            self.assertLessEqual(len(probes), 2 * math.log2(len(search) + 2) + 3)

    def test_matches_bisect_on_every_shape(self):
        for lists in SHAPES.values():
            for data in lists:
                search = CurveSearch(data, interpolate_linear=True)
                low, high = float(search.data[0]), float(search.data[-1])
                between = [low + (high - low) * k / 300 for k in range(-3, 304)]
                self.check(search, search.data[::7] + between)

    def test_matches_bisect_on_awkward_lists(self):
        rng = random.Random(3)
        for _ in range(150):
            n = rng.randrange(0, 120)
            data = rng.choice([
                [rng.randrange(10) for _ in range(n)],
                [rng.gauss(rng.choice((0, 1e6)), 1) for _ in range(n)],
                [rng.choice((-1, 1)) * 10 ** rng.uniform(-300, 300) for _ in range(n)],
                [int(math.exp(rng.uniform(0, 9))) for _ in range(n)],
            ])
            search = CurveSearch(data, interpolate_linear=True)
            self.check(search, data + [rng.uniform(-5, 12) for _ in range(20)]
                       + [math.inf, -math.inf])

    def test_curve_forced_on_data_it_does_not_fit(self):
        rng = random.Random(4)
        search = CurveSearch(rng.gauss(rng.choice((0, 1000)), 1) for _ in range(N))
        search.strategy, search._step = "curve", 1
        self.check(search, search.data[::7])

    def test_huge_integers_stay_exact(self):
        data = [2 ** 60 + i for i in range(1000)] + [10 ** 400]
        search = CurveSearch(data)
        self.assertEqual([search.find(v) for v in data], list(range(1001)))

    def test_fewer_probes_than_binary(self):
        for kind in ("exponential", "logarithmic", "polynomial"):
            search = CurveSearch(SHAPES[kind][0])
            self.assertEqual(search.strategy, "curve")
            worst = max(len(search.trace(x)[1]) for x in search.data)
            self.assertLessEqual(worst, 5)

    def test_linear_is_ordinary_binary_search_by_default(self):
        data = SHAPES["linear"][0]
        self.assertEqual(CurveSearch(data).strategy, "binary")
        self.assertEqual(CurveSearch(data).trace(data[10])[1][0], (N - 1) // 2)
        self.assertEqual(CurveSearch(data, interpolate_linear=True).strategy, "curve")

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


class CommandLineTest(unittest.TestCase):
    def test_output(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), \
                unittest.mock.patch("sys.stdin", io.StringIO(",".join(str(2 ** i) for i in range(64)))):
            main(["-", "--find", "1024", "1000"])
        self.assertIn("growth:   exponential", out.getvalue())
        self.assertIn("find 1024: index 10", out.getvalue())
        self.assertIn("find 1000: not found (would go at 10)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
