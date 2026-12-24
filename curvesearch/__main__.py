"""Command line: python -m curvesearch numbers.txt --find 42"""

import argparse
import sys

from .search import CurveSearch


def _number(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="curvesearch", description=__doc__)
    parser.add_argument("file", help="numbers separated by spaces, commas or newlines; - for stdin")
    parser.add_argument("--find", type=_number, nargs="+", default=[], metavar="X")
    parser.add_argument("--interpolate-linear", action="store_true",
                        help="use the curve for linear data too")
    args = parser.parse_args(argv)
    try:
        if args.file == "-":
            text = sys.stdin.read()
        else:
            with open(args.file) as handle:
                text = handle.read()
        search = CurveSearch(map(_number, text.replace(",", " ").split()), args.interpolate_linear)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    growth = search.growth
    degree = f" (degree {growth.degree:.3g})" if growth.degree else ""
    print(f"values:   {len(search)}")
    print(f"growth:   {growth.kind}{degree}")
    print(f"curve:    {growth.formula}")
    print(f"strategy: {search.strategy}")
    for kind, rmse in sorted(growth.candidates.items(), key=lambda item: item[1]):
        print(f"  {kind:<12} off by {rmse:.4g} positions (rmse)")
    for x in args.find:
        index, probes = search.trace(x)
        found = index < len(search) and search.data[index] == x
        where = f"index {index}" if found else f"not found (would go at {index})"
        print(f"find {x}: {where}, {len(probes)} probes {probes}")


if __name__ == "__main__":
    main()
