"""Varon 2021 AMT methane retrievals on 2-D TOA reflectance arrays.

Implements the published SBMP / MBSP / MBMP *fractional reflectance*
steps and the linearized column conversion given in that paper, plus the
IME source-rate formula from Varon et al. 2018 AMT as used in Varon
2021 §4.1. This is not the paper's 100-layer radiative-transfer model
(code on request from the authors); it uses the doubling Jacobians they
report for SZA=40°, VZA=0°, sea level.

References:
    Varon et al. 2021, Atmos. Meas. Tech. 14, 2771–2785.
    Varon et al. 2018, Atmos. Meas. Tech. 11, 5673–5686.
    Varon et al. 2024, PNAS 121, e2317077121 (blue-band NOx SBMP analog).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

# Background CH4 column used in Varon 2021 (1875 ppb, ~0.65 mol m^-2).
BACKGROUND_CH4_MOL_M2 = 0.65

# Fractional TOA change in the methane-sensitive band for a *doubling* of
# the methane column (ΔΩ = Ω0). Varon 2021 §3.1–3.2, SZA=40°, VZA=0°.
DOUBLING_FRACTION = {
    "s2a_sbmp": -0.035,
    "s2b_sbmp": -0.027,
    "s2a_mbsp": -0.029,
    "s2b_mbsp": -0.022,
    # Landsat-8 OLI B7 (~2.11–2.29 µm) is the paper's stated S2 B12 analog;
    # use the S2A SBMP Jacobian as a first-order stand-in.
    "l8_sbmp": -0.035,
    # ResourceSat LISS-3 Band 5 is a Sentinel-2 B11 analog. Mean CH4
    # optical depth in S2 B12 is 5× B11 (Varon 2021 Fig. 1), so a B11-class
    # SBMP doubling fraction is ~1/5 of B12. Unvalidated — no peer-reviewed
    # ResourceSat CH4 retrieval exists.
    "liss3_sbmp": -0.007,
}

# Varon 2021 §4.1 LES fit for Sentinel-2 IME: U_eff = α U10 + β.
U_EFF_ALPHA = 0.33
U_EFF_BETA = 0.45  # m s^-1

CH4_KG_PER_MOL = 0.01604


def scale_factor(
    observed: NDArray[np.floating],
    reference: NDArray[np.floating],
    mask: NDArray[np.bool_] | None = None,
) -> float:
    """Least-squares scale ``c`` with zero intercept (Varon 2021 eq. 1).

    Fits ``observed ≈ c * reference`` on finite pixels. ``mask`` True keeps
    a pixel; None uses every finite pair.
    """
    obs = np.asarray(observed, dtype=float)
    ref = np.asarray(reference, dtype=float)
    valid = np.isfinite(obs) & np.isfinite(ref) & (ref != 0)
    if mask is not None:
        valid &= np.asarray(mask, dtype=bool)
    if not np.any(valid):
        raise ValueError("No finite pixels to fit the Varon scale factor c.")
    r = ref[valid]
    o = obs[valid]
    denom = float(np.dot(r, r))
    if denom == 0.0:
        raise ValueError("Reference band is all zeros; cannot fit c.")
    return float(np.dot(r, o) / denom)


def fractional_residual(
    observed: NDArray[np.floating],
    reference: NDArray[np.floating],
    mask: NDArray[np.bool_] | None = None,
) -> NDArray[np.float64]:
    """``(c*R_obs - R_ref) / R_ref`` — Varon 2021 eqs. 1 and 3."""
    obs = np.asarray(observed, dtype=float)
    ref = np.asarray(reference, dtype=float)
    c = scale_factor(obs, ref, mask=mask)
    out = np.full(obs.shape, np.nan, dtype=np.float64)
    ok = np.isfinite(obs) & np.isfinite(ref) & (ref != 0)
    out[ok] = (c * obs[ok] - ref[ok]) / ref[ok]
    return out


def column_from_residual(
    delta_r: NDArray[np.floating],
    *,
    doubling_fraction: float,
    background: float = BACKGROUND_CH4_MOL_M2,
) -> NDArray[np.float64]:
    """Linearized inversion of Varon 2021 eqs. 2 / 4.

    For a doubling, ``m(Ω0) = doubling_fraction``. Then
    ``ΔΩ ≈ ΔR * Ω0 / doubling_fraction``. Absorption (ΔR < 0) yields
    ΔΩ > 0 when ``doubling_fraction`` is negative, as in the paper.
    """
    if doubling_fraction == 0:
        raise ValueError("doubling_fraction must be the paper's non-zero Jacobian.")
    dr = np.asarray(delta_r, dtype=np.float64)
    return dr * (background / doubling_fraction)


def sbmp(
    r12: NDArray[np.floating],
    r12_ref: NDArray[np.floating],
    *,
    instrument: str = "s2a_sbmp",
    mask: NDArray[np.bool_] | None = None,
) -> NDArray[np.float64]:
    """Single-band multi-pass CH4 column enhancement (mol m^-2)."""
    delta_r = fractional_residual(r12, r12_ref, mask=mask)
    return column_from_residual(delta_r, doubling_fraction=_jacobian(instrument))


def mbsp(
    r12: NDArray[np.floating],
    r11: NDArray[np.floating],
    *,
    instrument: str = "s2a_mbsp",
    mask: NDArray[np.bool_] | None = None,
) -> NDArray[np.float64]:
    """Multi-band single-pass CH4 column enhancement (mol m^-2)."""
    delta_r = fractional_residual(r12, r11, mask=mask)
    return column_from_residual(delta_r, doubling_fraction=_jacobian(instrument))


def mbmp(
    r12: NDArray[np.floating],
    r11: NDArray[np.floating],
    r12_ref: NDArray[np.floating],
    r11_ref: NDArray[np.floating],
    *,
    instrument: str = "s2a_mbsp",
    mask: NDArray[np.bool_] | None = None,
) -> NDArray[np.float64]:
    """MBMP = MBSP_target − MBSP_reference (Varon 2021 eq. 5)."""
    return mbsp(r12, r11, instrument=instrument, mask=mask) - mbsp(
        r12_ref, r11_ref, instrument=instrument, mask=mask
    )


def nox_sbmp(
    blue: NDArray[np.floating],
    blue_ref: NDArray[np.floating],
    mask: NDArray[np.bool_] | None = None,
) -> NDArray[np.float64]:
    """Blue-band SBMP residual (Varon 2024 analog).

    Returns the fractional reflectance residual, not an NO2 column. The
    2024 paper's NO2→NOx conversion is scene- and chemistry-dependent;
    do not treat this array as a mixing ratio.
    """
    return fractional_residual(blue, blue_ref, mask=mask)


def _jacobian(instrument: str) -> float:
    try:
        return DOUBLING_FRACTION[instrument]
    except KeyError as exc:
        known = ", ".join(sorted(DOUBLING_FRACTION))
        raise ValueError(f"Unknown instrument '{instrument}'. Known: {known}") from exc


def median_filter_3(field: NDArray[np.floating]) -> NDArray[np.float64]:
    """3×3 median filter (Varon 2021 §4.1 plume-mask smoother)."""
    a = np.asarray(field, dtype=np.float64)
    padded = np.pad(a, 1, mode="edge")
    windows = np.lib.stride_tricks.sliding_window_view(padded, (3, 3))
    return np.median(windows, axis=(-2, -1))


def plume_mask(
    column: NDArray[np.floating],
    percentile: float = 95.0,
) -> NDArray[np.bool_]:
    """True on pixels above ``percentile`` after a 3×3 median filter."""
    smoothed = median_filter_3(np.asarray(column, dtype=float))
    finite = np.isfinite(smoothed)
    if not np.any(finite):
        return np.zeros(smoothed.shape, dtype=bool)
    thresh = float(np.nanpercentile(smoothed, percentile))
    return finite & (smoothed >= thresh)


def integrated_mass_enhancement(
    column_mol_m2: NDArray[np.floating],
    mask: NDArray[np.bool_],
    pixel_m: float,
) -> float:
    """IME in kg of CH4 over the plume mask (Varon 2018 / 2021 §4.1)."""
    col = np.asarray(column_mol_m2, dtype=float)
    keep = np.asarray(mask, dtype=bool) & np.isfinite(col)
    area = pixel_m * pixel_m
    ime_mol = float(np.sum(col[keep]) * area)
    return ime_mol * CH4_KG_PER_MOL


def effective_wind(u10_m_s: float) -> float:
    """LES-calibrated U_eff for Sentinel-2 IME (Varon 2021 eq. 8)."""
    return U_EFF_ALPHA * u10_m_s + U_EFF_BETA


def source_rate_kg_s(
    ime_kg: float,
    u10_m_s: float,
    length_m: float,
) -> float:
    """``Q = IME × U_eff / L`` (Varon 2018 eq. 7, used in Varon 2021 §4.1)."""
    if length_m <= 0:
        raise ValueError("Plume length L must be positive.")
    return ime_kg * effective_wind(u10_m_s) / length_m


def plume_length_m(mask: NDArray[np.bool_], pixel_m: float) -> float:
    """``L = sqrt(mask area)`` as in Varon 2021 §4.1."""
    n = int(np.count_nonzero(mask))
    return float(np.sqrt(n * pixel_m * pixel_m))


@dataclass(frozen=True)
class PlumeQuantification:
    """IME + optional source rate for one enhancement field."""

    ime_kg: float
    n_pixels: int
    length_m: float
    u10_m_s: float | None
    rate_kg_s: float | None
    rate_t_h: float | None


def quantify(
    column_mol_m2: NDArray[np.floating],
    pixel_m: float,
    u10_m_s: float | None = None,
    percentile: float = 95.0,
) -> PlumeQuantification:
    """Mask, IME, and (if ``u10_m_s`` is set) Varon 2021 source rate."""
    mask = plume_mask(column_mol_m2, percentile=percentile)
    ime_kg = integrated_mass_enhancement(column_mol_m2, mask, pixel_m)
    length = plume_length_m(mask, pixel_m)
    rate = None
    rate_th = None
    if u10_m_s is not None and length > 0:
        rate = source_rate_kg_s(ime_kg, u10_m_s, length)
        rate_th = rate * 3.6  # kg s^-1 → t h^-1
    return PlumeQuantification(
        ime_kg=ime_kg,
        n_pixels=int(np.count_nonzero(mask)),
        length_m=length,
        u10_m_s=u10_m_s,
        rate_kg_s=rate,
        rate_t_h=rate_th,
    )
