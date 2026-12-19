"""Optional GHG retrievals on arrays you already downloaded from Bhoonidhi.

Needs numpy (``pip install 'bhoonidhi-downloader[ghg]'``). These functions
implement Varon et al. 2021 (AMT) SBMP/MBSP/MBMP and the 2018 IME rate
formula. They do not download scenes and they do not claim a validated
ResourceSat methane product.
"""

from bhoonidhi_downloader.ghg.methods import (
    BACKGROUND_CH4_MOL_M2,
    DOUBLING_FRACTION,
    PlumeQuantification,
    column_from_residual,
    fractional_residual,
    mbmp,
    mbsp,
    nox_sbmp,
    plume_mask,
    quantify,
    sbmp,
    scale_factor,
)

__all__ = [
    "BACKGROUND_CH4_MOL_M2",
    "DOUBLING_FRACTION",
    "PlumeQuantification",
    "column_from_residual",
    "fractional_residual",
    "mbmp",
    "mbsp",
    "nox_sbmp",
    "plume_mask",
    "quantify",
    "sbmp",
    "scale_factor",
]
