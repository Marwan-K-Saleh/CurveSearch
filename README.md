# curvesearch

> **disclaimer:** this readme was written by claude after the user brain dumped the idea.

different data grows and concentrates at different points, so why does binary search
always start in the middle?

this takes a list of data, figures out how it grows, and customizes binary search to
fit it. exponential data concentrates a lot in the lower numbers, so instead of the
middle, the search starts around `ln(x)`, where x is the data we want.

```python
from curvesearch import CurveSearch

search = CurveSearch([2 ** i for i in range(64)])
search.growth.kind   # 'exponential'
search.find(1024)    # 10 (None if it's not there)
search.trace(1024)   # (10, [10, 9]) -> the index, and every spot it looked at
```

or give it a file of numbers:

```bash
python -m curvesearch numbers.txt --find 1024
```

needs python 3.9+, nothing else. install with `pip install .`

## how it works

1. first identify the growth: linear, exponential, logarithmic or polynomial
2. take the best fitting curve and flip it, so it tells you where x should be
3. start there, step outwards until x is boxed in, then halve like normal

| growth | where the search starts |
|---|---|
| linear | the middle, just normal binary search |
| exponential | `a + b*ln(x - c)` |
| logarithmic | `a + b*e^(x/s)` |
| polynomial | `a + b*(x - c)^(1/p)` |

the `a`, `b`, `c`, `s` and `p` come from fitting your data.

a bad fit can cost extra steps but never gives a wrong answer. if no curve helps, it
just does normal binary search.

linear data can start at its predicted spot too, with
`CurveSearch(data, interpolate_linear=True)`.

## does it work

100,000 values, average number of spots checked per search (`python benchmark.py`):

| data | normal binary search | curvesearch |
|---|--:|--:|
| exponential | 16.7 | 2.0 |
| exponential, random | 16.7 | 8.8 |
| logarithmic | 16.7 | 2.0 |
| polynomial, i^2 | 16.7 | 2.0 |
| polynomial, i^3 random | 16.7 | 9.1 |
| linear | 16.7 | 16.7 |
| linear, `interpolate_linear=True` | 16.7 | 2.0 |
| linear random, `interpolate_linear=True` | 16.7 | 9.3 |
| two clusters, fits no curve | 16.7 | 16.7 |

## good to know

- python's built-in `bisect` is still faster in real time (about 0.3 us vs 0.6 to
  1.5 us) because it's written in C. checking fewer spots matters when each check is
  slow, like disk or network, but for now this only searches lists in memory
- small noisy lists are hard to read. with 50 random values, quadratic data usually
  gets called something else. under 8 values it doesn't try
- your list gets copied and sorted, so indexes are for `search.data`

## tests

```bash
python -m unittest discover tests
```
