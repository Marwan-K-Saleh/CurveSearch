"""Binary search customised to how your data grows."""

from .growth import Growth, fit_growth
from .search import CurveSearch

__all__ = ["CurveSearch", "Growth", "fit_growth"]
__version__ = "0.1.0"
