"""Compare probes (list reads) and time against ordinary binary search."""

import bisect
import math
import random
import time

from curvesearch import CurveSearch

N = 100_000
QUERIES = 5_000


def datasets(rng):
    yield "linear", [3 * i + 7 for i in range(N)]
    yield "linear, random", [rng.random() for _ in range(N)]
    yield "exponential", [math.exp(i * 0.005) for i in range(N)]
    yield "exponential, noisy", [math.exp(rng.uniform(0, 50)) for _ in range(N)]
    yield "logarithmic", [math.log(i + 1) for i in range(N)]
    yield "polynomial, i^2", [i * i for i in range(N)]
    yield "polynomial, i^3 noisy", [(N * rng.random()) ** 3 for _ in range(N)]
    yield "two clusters", [rng.gauss(rng.choice((0, 1000)), 1) for _ in range(N)]


def timed(function, queries):
    start = time.perf_counter()
    for q in queries:
        function(q)
    return (time.perf_counter() - start) / len(queries) * 1e6


def main():
    rng = random.Random(1)
    print("| data | detected | strategy | binary probes | curve probes "
          "| binary us | curve us | C bisect us |")
    print("|---|---|---|--:|--:|--:|--:|--:|")
    for name, data in datasets(rng):
        for interpolate in ((False, True) if name.startswith("linear") else (False,)):
            search = CurveSearch(data, interpolate_linear=interpolate)
            plain = CurveSearch(data)
            plain.strategy = "binary"
            queries = rng.choices(search.data, k=QUERIES)

            def mean_probes(s):
                return sum(len(s.trace(q)[1]) for q in queries) / QUERIES

            label = name + (" (interpolate_linear)" if interpolate else "")
            print(f"| {label} | {search.growth.kind} | {search.strategy} "
                  f"| {mean_probes(plain):.1f} | {mean_probes(search):.1f} "
                  f"| {timed(plain.find, queries):.2f} | {timed(search.find, queries):.2f} "
                  f"| {timed(lambda q: bisect.bisect_left(search.data, q), queries):.2f} |")


if __name__ == "__main__":
    main()
