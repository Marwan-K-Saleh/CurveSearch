"""Ordinary binary search that records where it looks."""

from typing import Iterable, List, Optional, Tuple


class CurveSearch:
    """A sorted list to search.

    The input is copied and sorted; returned indexes refer to ``self.data``.
    """

    def __init__(self, data: Iterable):
        self.data = list(data)
        if any(v != v for v in self.data):
            raise ValueError("data contains NaN, which cannot be ordered")
        self.data.sort()

    def find(self, x) -> Optional[int]:
        """Index of the first value equal to x, or None if it is absent."""
        i = self.bisect_left(x)
        return i if i < len(self.data) and self.data[i] == x else None

    def __contains__(self, x) -> bool:
        return self.find(x) is not None

    def __len__(self) -> int:
        return len(self.data)

    def bisect_left(self, x) -> int:
        """Index of the first value >= x, the same answer as bisect.bisect_left."""
        return self.trace(x)[0]

    def trace(self, x) -> Tuple[int, List[int]]:
        """Like bisect_left, but also returns the indexes inspected, in order."""
        if x != x:
            raise ValueError("cannot search for NaN")
        data, probes = self.data, []
        n = len(data)
        # The two end values are always known, so out-of-range needs no search.
        if n == 0 or x <= data[0]:
            return 0, probes
        if x > data[-1]:
            return n, probes

        # Invariant from here on: data[lo] < x <= data[hi]
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            probes.append(mid)
            if data[mid] < x:
                lo = mid
            else:
                hi = mid
        return hi, probes
