"""Work out how a sorted list grows, and turn that into a starting index.

Every growth curve is fitted in its *inverted* form, "which index should hold x?":

    linear        x = A + B*i          ->  i = a + b * x
    exponential   x = c + A*e^(B*i)    ->  i = a + b * ln(x - c)
    logarithmic   x = A + s*ln(i + k)  ->  i = a + b * e^(x / s)
    polynomial    x = c + A*(i + k)^p  ->  i = a + b * (x - c)^(1/p)

All of them are ``i = a + b * feature(x)``, so a and b come from least squares, and
the errors of different curves are all in the same unit: positions in the list.
"""

import math
from bisect import bisect_left
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Sequence

SAMPLE_SIZE = 512
MIN_POINTS = 8
POWERS = (1 / 3, 1 / 2, 1.5, 2, 2.5, 3, 4, 5)

# A more flexible curve must beat a simpler one by this many halvings of the error,
# otherwise random noise in linear data gets mistaken for a gentle bend.
PENALTY = {"linear": 0.0, "exponential": 1.5, "logarithmic": 1.5, "polynomial": 2.0}
# Errors far below one position are equally good, so do not reward shrinking them.
NEGLIGIBLE = 0.05


@dataclass
class Growth:
    kind: str  # linear, exponential, logarithmic, polynomial, constant, unknown
    formula: str = ""
    rmse: float = math.inf  # typical distance, in positions, from guess to truth
    typical_error: float = math.inf  # median of the same distance
    degree: Optional[float] = None  # polynomial only
    guess: Optional[Callable[[float], float]] = field(default=None, repr=False)
    candidates: Dict[str, float] = field(default_factory=dict)  # kind -> rmse


def _regress(features, targets):
    """Least squares for target = a + b*feature. Returns (rmse, a, b)."""
    n = len(features)
    mean_f = math.fsum(features) / n
    mean_t = math.fsum(targets) / n
    var = math.fsum((f - mean_f) ** 2 for f in features)
    if var == 0:
        return math.inf, mean_t, 0.0
    b = math.fsum((f - mean_f) * (t - mean_t) for f, t in zip(features, targets)) / var
    a = mean_t - b * mean_f
    sse = math.fsum((a + b * f - t) ** 2 for f, t in zip(features, targets))
    return math.sqrt(sse / n), a, b


def _minimise(loss, low, high, steps, extra=()):
    """Minimise loss(v) for v > 0: log-spaced grid, then golden-section refinement."""
    lo, hi = math.log(low), math.log(high)
    width = (hi - lo) / (steps - 1)
    best_loss, best = min(
        (loss(v), v) for v in [math.exp(lo + k * width) for k in range(steps)] + list(extra)
    )
    lo, hi = math.log(best) - width, math.log(best) + width
    ratio = (math.sqrt(5) - 1) / 2
    for _ in range(25):
        m1, m2 = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
        if loss(math.exp(m1)) <= loss(math.exp(m2)):
            hi = m2
        else:
            lo = m1
    refined = math.exp((lo + hi) / 2)
    return refined if loss(refined) < best_loss else best


def fit_growth(data: Sequence) -> Growth:
    """Identify the growth of ``data``, which must be sorted ascending."""
    n = len(data)
    if n < MIN_POINTS:
        return Growth("unknown", "too few values to tell")
    try:
        first, last = float(data[0]), float(data[-1])
    except OverflowError:
        return Growth("unknown", "values too large to fit")
    span = last - first
    if not math.isfinite(span):
        return Growth("unknown", "range too large to fit")
    if span == 0:
        return Growth("constant", "every value is the same")

    size = min(n, SAMPLE_SIZE)
    values = [data[k * (n - 1) // (size - 1)] for k in range(size)]
    # With duplicates, searches look for the first copy, so fit to that position.
    targets = [bisect_left(data, v) for v in values]
    # Position of each value within the range, 0..1. Avoids overflow and cancellation.
    ts = [(float(v) - first) / span for v in values]
    smallest = min(t for t in ts if t > 0)

    # Each entry: kind -> (rmse, a, b, feature(t), degree, formula)
    fits = {}

    rmse, a, b = _regress(ts, targets)
    fits["linear"] = (rmse, a, b, lambda t: t, None, _linear_formula(a, b, first, span))

    # Exponential. shift = (first - c) / span
    def exp_loss(shift):
        return _regress([math.log(t + shift) for t in ts], targets)[0]

    zero_floor = [first / span] if first > 0 and first / span > 0 else []  # c = 0
    shift = _minimise(exp_loss, max(smallest * 1e-3, 1e-307), 10, 30, zero_floor)
    rmse, a, b = _regress([math.log(t + shift) for t in ts], targets)
    fits["exponential"] = (
        rmse, a, b, lambda t, s=shift: math.log(t + s), None,
        f"start = {a - b * math.log(span):.4g} + {b:.4g} * ln(x - {first - shift * span:.4g})",
    )

    # Logarithmic. scale = s / span
    def log_loss(scale):
        return _regress([math.exp((t - 1) / scale) for t in ts], targets)[0]

    scale = _minimise(log_loss, 0.01, 10, 20)
    rmse, a, b = _regress([math.exp((t - 1) / scale) for t in ts], targets)
    fits["logarithmic"] = (
        rmse, a, b, lambda t, s=scale: math.exp((t - 1) / s), None,
        f"start = {a:.4g} + {b:.4g} * e^((x - {last:.4g}) / {scale * span:.4g})",
    )

    # Polynomial, one fit per candidate degree.
    for p in POWERS:
        def poly_loss(shift, r=1 / p):
            return _regress([(t + shift) ** r for t in ts], targets)[0]

        shift = _minimise(poly_loss, 1e-9, 10, 12)
        if poly_loss(0.0) <= poly_loss(shift):
            shift = 0.0
        rmse, a, b = _regress([(t + shift) ** (1 / p) for t in ts], targets)
        if "polynomial" not in fits or rmse < fits["polynomial"][0]:
            fits["polynomial"] = (
                rmse, a, b, lambda t, s=shift, r=1 / p: (t + s) ** r, p,
                f"start = {a:.4g} + {b:.4g} * "
                f"((x - {first - shift * span:.4g}) / {span:.4g})^(1/{p:.3g})",
            )

    kind = min(fits, key=lambda k: math.log2(NEGLIGIBLE + fits[k][0]) + PENALTY[k])
    rmse, a, b, feature, degree, formula = fits[kind]

    def guess(x):
        """Predicted index of x. x must lie between data[0] and data[-1]."""
        return a + b * feature((float(x) - first) / span)

    errors = sorted(abs(guess(v) - t) for v, t in zip(values, targets))
    return Growth(
        kind, formula, rmse, errors[len(errors) // 2], degree, guess,
        {k: f[0] for k, f in fits.items()},
    )


def _linear_formula(a, b, first, span):
    return f"start = {a - b * first / span:.4g} + {b / span:.4g} * x"
