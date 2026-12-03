from affine import Affine
import numpy as np
import pytest
from rasterio.crs import CRS

from scripts.compute_dnbr import dnbr, nbr
from scripts.preprocess import Grid


def test_nbr_invalid_and_identical():
    nir = np.array([[0.6, 0.0, np.nan, 0.8]])
    swir = np.array([[0.2, 0.0, 0.1, 0.2]])
    values = nbr(nir, swir, np.array([[True, True, True, False]]))
    np.testing.assert_allclose(values, [[0.5, np.nan, np.nan, np.nan]])
    grid = Grid(CRS.from_epsg(32632), Affine(20, 0, 100, 0, -20, 200), 1, 4)
    np.testing.assert_allclose(dnbr(values, values, grid, grid), [[0, np.nan, np.nan, np.nan]])


def test_bad_shapes_and_alignment():
    with pytest.raises(ValueError, match="Dimensions"):
        nbr(np.zeros((2, 2)), np.zeros((1, 2)))
    one = Grid(CRS.from_epsg(32632), Affine(20, 0, 100, 0, -20, 200), 2, 2)
    two = Grid(one.crs, Affine(20, 0, 101, 0, -20, 200), *one.shape)
    with pytest.raises(ValueError, match="Grilles"):
        dnbr(np.zeros(one.shape), np.zeros(two.shape), one, two)
