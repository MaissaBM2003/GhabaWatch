"""NBR and before-minus-after dNBR with explicit validity and alignment."""
import numpy as np

from .preprocess import Grid


def nbr(nir: np.ndarray, swir: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    if nir.shape != swir.shape or (mask is not None and mask.shape != nir.shape):
        raise ValueError("Dimensions NIR, SWIR ou masque incompatibles")
    nir = nir.astype("float64", copy=False)
    swir = swir.astype("float64", copy=False)
    total = nir + swir
    valid = np.isfinite(nir) & np.isfinite(swir) & np.isfinite(total) & (total > 1e-8)
    if mask is not None:
        valid &= mask.astype(bool)
    result = np.full(nir.shape, np.nan, dtype="float32")
    np.divide(nir - swir, total, where=valid, out=result)
    return result


def dnbr(before: np.ndarray, after: np.ndarray, first: Grid, second: Grid) -> np.ndarray:
    if first != second or before.shape != first.shape or after.shape != second.shape:
        raise ValueError("Grilles NBR incompatibles")
    return np.where(np.isfinite(before) & np.isfinite(after), before - after, np.nan).astype("float32")
