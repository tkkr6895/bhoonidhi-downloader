"""Synthetic-plume tests for Varon 2021 SBMP/MBSP/MBMP and IME."""

from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from bhoonidhi_downloader.cli.main import app
from bhoonidhi_downloader.ghg.methods import (
    BACKGROUND_CH4_MOL_M2,
    DOUBLING_FRACTION,
    column_from_residual,
    fractional_residual,
    mbmp,
    mbsp,
    nox_sbmp,
    quantify,
    sbmp,
    scale_factor,
)

pytest.importorskip("numpy")


def _scene(
    n: int = 64, c: float = 1.1, plume: float = 0.0
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    ref = 0.4 + 0.05 * rng.random((n, n))
    obs = c * ref.copy()
    if plume:
        yy, xx = np.ogrid[:n, :n]
        blob = np.exp(-((yy - n // 2) ** 2 + (xx - n // 2) ** 2) / (2 * 4.0**2))
        obs = obs * (1.0 + plume * blob)  # plume < 0 → extra absorption
    return obs, ref


def test_scale_factor_recovers_known_c():
    obs, ref = _scene(c=1.17)
    assert scale_factor(obs, ref) == pytest.approx(1.17, rel=1e-6)


def test_sbmp_recovers_injected_column_sign_and_ime():
    doubling = DOUBLING_FRACTION["s2a_sbmp"]
    # ΔR = (ΔΩ/Ω0) * doubling  →  0.5 Ω0 of extra CH4 ⇒ ΔR = 0.5 * -0.035
    target_omega = 0.5 * BACKGROUND_CH4_MOL_M2
    frac = (target_omega / BACKGROUND_CH4_MOL_M2) * doubling
    obs, ref = _scene(c=1.0, plume=frac)
    col = sbmp(obs, ref, instrument="s2a_sbmp")
    # Peak should be positive methane near centre
    assert col[32, 32] > 0.1
    q = quantify(col, pixel_m=20.0, u10_m_s=3.0)
    assert q.n_pixels > 0
    assert q.ime_kg > 0
    assert q.rate_t_h is not None and q.rate_t_h > 0


def test_linearized_column_matches_jacobian():
    delta_r = np.array([[DOUBLING_FRACTION["s2a_sbmp"]]])
    col = column_from_residual(delta_r, doubling_fraction=DOUBLING_FRACTION["s2a_sbmp"])
    assert col[0, 0] == pytest.approx(BACKGROUND_CH4_MOL_M2)


def test_mbmp_subtracts_reference_mbsp():
    r12, r11 = _scene(c=0.9)
    r12_ref, r11_ref = r12.copy(), r11.copy()
    # Identical passes → MBMP ~ 0
    col = mbmp(r12, r11, r12_ref, r11_ref, instrument="s2a_mbsp")
    assert np.nanmax(np.abs(col)) < 1e-9


def test_mbsp_is_fractional_residual_converted():
    r12, r11 = _scene(c=0.95)
    col = mbsp(r12, r11, instrument="s2a_mbsp")
    dr = fractional_residual(r12, r11)
    expected = column_from_residual(dr, doubling_fraction=DOUBLING_FRACTION["s2a_mbsp"])
    np.testing.assert_allclose(col, expected)


def test_liss3_jacobian_is_weaker_than_s2_b12():
    assert abs(DOUBLING_FRACTION["liss3_sbmp"]) < abs(DOUBLING_FRACTION["s2a_sbmp"]) / 4


def test_nox_sbmp_returns_fractional_residual_not_column():
    obs, ref = _scene(c=1.0, plume=-0.02)
    residual = nox_sbmp(obs, ref)
    # Absorption → negative ΔR; this is *not* mol m^-2
    assert residual[32, 32] < 0
    assert np.nanmax(np.abs(residual)) < 1.0


def test_cli_sbmp_writes_png_and_summary(tmp_path: Path):
    obs, ref = _scene(c=1.0, plume=-0.02)
    obs_p = tmp_path / "obs.npy"
    ref_p = tmp_path / "ref.npy"
    np.save(obs_p, obs)
    np.save(ref_p, ref)
    out = tmp_path / "out"
    result = CliRunner().invoke(
        app,
        [
            "ghg",
            "map",
            "--method",
            "sbmp",
            "--obs",
            str(obs_p),
            "--ref",
            str(ref_p),
            "--out",
            str(out),
            "--pixel-m",
            "20",
            "--wind",
            "3",
        ],
    )
    assert result.exit_code == 0, result.output
    assert (out / "map.png").is_file()
    assert (out / "summary.json").is_file()
    assert (out / "field.npy").is_file()
