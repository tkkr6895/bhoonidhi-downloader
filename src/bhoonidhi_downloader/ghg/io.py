"""Load a 2-D band from .npy or (if rasterio is installed) GeoTIFF/JP2."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from bhoonidhi_downloader.exceptions import BhoonidhiValidationError


def load_band(path: str | Path) -> NDArray[np.float64]:
    """Read one 2-D array. ``.npy`` always; raster formats need rasterio."""
    p = Path(path)
    if not p.exists():
        raise BhoonidhiValidationError(f"Band file not found: {p}")
    suffix = p.suffix.lower()
    if suffix == ".npy":
        arr = np.load(p)
        if arr.ndim != 2:
            raise BhoonidhiValidationError(f"{p} is {arr.ndim}-D; expected a 2-D band.")
        return np.asarray(arr, dtype=np.float64)
    try:
        import rasterio
    except ImportError as exc:
        raise BhoonidhiValidationError(
            f"Reading {suffix} needs rasterio. Save bands as .npy, or "
            "pip install rasterio."
        ) from exc
    with rasterio.open(p) as src:
        band = src.read(1).astype(np.float64)
    return band
