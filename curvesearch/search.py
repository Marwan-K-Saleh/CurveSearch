"""Binary search whose starting point comes from the data's growth curve."""

import math
from typing import Iterable, List, Optional, Tuple

from .growth import Growth, fit_growth


class CurveSearch:
    """A sorted list with a search customised to how its values grow.

    The input is copied and sorted; returned indexes refer to ``self.data``.

    Linear data uses ordinary binary search. Pass ``interpolate_linear=True`` to
    start linear data at its predicted index too, as the other curves do.
    """

    def __init__(self, data: Iterable, interpolate_linear: bool = False):
        self.data = list(data)
        if any(v != v for v in self.data):
            raise ValueError("data contains NaN, which cannot be ordered")
        self.data.sort()
        self.growth: Growth = fit_growth(self.data)

        usable = self.growth.guess is not None
        if self.growth.kind == "linear" and not interpolate_linear:
            usable = False
        if usable:
            self._step = max(1, math.ceil(self.growth.typical_error))
            # One probe at the guess, about two to bracket, then halving. If that
            # would not beat halving the whole list, the curve is not worth using.
            expected = 3 + math.log2(self._step)
            usable = expected < math.log2(len(self.data))
        self.strategy = "curve" if usable else "binary"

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
        if self.strategy == "curve":
            lo, hi = self._bracket(x, lo, hi, probes)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            probes.append(mid)
            if data[mid] < x:
                lo = mid
            else:
                hi = mid
        return hi, probes

    def _bracket(self, x, lo, hi, probes):
        """Start at the curve's guess, then step outwards until x is enclosed.

        Steps double, so even a terrible guess costs O(log n) probes.
        """
        data = self.data
        step = self._step
        at = round(self.growth.guess(x))
        at = min(max(at, lo + 1), hi - 1)
        probes.append(at)
        if data[at] < x:
            lo = at
            while lo + step < hi:
                at = lo + step
                probes.append(at)
                if data[at] >= x:
                    return lo, at
                lo = at
                step *= 2
        else:
            hi = at
            while hi - step > lo:
                at = hi - step
                probes.append(at)
                if data[at] < x:
                    return at, hi
                hi = at
                step *= 2
        return lo, hi
