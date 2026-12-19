"""``bhd ghg`` — Varon-family residual maps on arrays you already have."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from bhoonidhi_downloader.exceptions import BhoonidhiError, BhoonidhiValidationError
from bhoonidhi_downloader.logger import get_console

ghg_app = typer.Typer(
    name="ghg",
    help=(
        "Methane and NOx residual maps from Varon et al. 2021/2024, run on "
        "bands you already downloaded. This does not fetch scenes."
    ),
    no_args_is_help=True,
    add_completion=False,
)

console = get_console()

_METHODS = ("sbmp", "mbsp", "mbmp", "nox-sbmp")


@ghg_app.command("map")
def map_cmd(
    method: str = typer.Option(
        "sbmp",
        "--method",
        help="sbmp | mbsp | mbmp | nox-sbmp (Varon 2021/2024)",
    ),
    obs: Path = typer.Option(
        None, "--obs", help="Target methane-sensitive or blue band (.npy/.tif)"
    ),
    ref: Path = typer.Option(
        None, "--ref", help="Reference pass of the same band (SBMP / NOx SBMP)"
    ),
    weak: Path = typer.Option(
        None, "--weak", help="Same-pass continuum band (B11 analog) for MBSP/MBMP"
    ),
    ref_obs: Path = typer.Option(
        None, "--ref-obs", help="Reference-pass methane band for MBMP"
    ),
    ref_weak: Path = typer.Option(
        None, "--ref-weak", help="Reference-pass continuum band for MBMP"
    ),
    instrument: str = typer.Option(
        "auto",
        "--instrument",
        help="Jacobian key, or auto (s2a_sbmp for SBMP, s2a_mbsp for MBSP/MBMP). "
        "Also: s2b_sbmp, s2b_mbsp, l8_sbmp, liss3_sbmp",
    ),
    pixel_m: float = typer.Option(20.0, "--pixel-m", help="Pixel size in metres"),
    wind: float | None = typer.Option(
        None, "--wind", help="U10 in m s^-1; if set, also report IME source rate"
    ),
    out: Path = typer.Option(Path("./ghg-out"), "--out", help="Output directory"),
) -> None:
    """Write residual/column Geo-free arrays, a PNG map, and a JSON summary."""
    try:
        _run_map(
            method=method,
            obs=obs,
            ref=ref,
            weak=weak,
            ref_obs=ref_obs,
            ref_weak=ref_weak,
            instrument=instrument,
            pixel_m=pixel_m,
            wind=wind,
            out=out,
        )
    except BhoonidhiError as exc:
        console.print(f"[red]Error:[/] {exc}")
        raise typer.Exit(1) from exc
    except ImportError as exc:
        console.print(f"[red]Error:[/] {exc}")
        raise typer.Exit(1) from exc


def _run_map(
    *,
    method: str,
    obs: Path | None,
    ref: Path | None,
    weak: Path | None,
    ref_obs: Path | None,
    ref_weak: Path | None,
    instrument: str,
    pixel_m: float,
    wind: float | None,
    out: Path,
) -> None:
    method = method.lower()
    if method not in _METHODS:
        raise BhoonidhiValidationError(
            f"Unknown --method {method}. Choose from {_METHODS}."
        )
    if instrument == "auto":
        instrument = "s2a_mbsp" if method in ("mbsp", "mbmp") else "s2a_sbmp"

    from bhoonidhi_downloader.ghg.io import load_band
    from bhoonidhi_downloader.ghg.methods import (
        mbmp,
        mbsp,
        nox_sbmp,
        plume_mask,
        quantify,
        sbmp,
    )
    from bhoonidhi_downloader.ghg.viz import save_enhancement_png

    if obs is None:
        raise BhoonidhiValidationError("--obs is required.")

    field = None
    units = "mol m$^{-2}$ CH$_4$"
    title = f"Varon {method.upper()} column"
    if method == "sbmp":
        if ref is None:
            raise BhoonidhiValidationError(
                "SBMP needs --obs (B12/B7/LISS-3 B5) and --ref."
            )
        field = sbmp(load_band(obs), load_band(ref), instrument=instrument)
    elif method == "mbsp":
        if weak is None:
            raise BhoonidhiValidationError("MBSP needs --obs (B12) and --weak (B11).")
        field = mbsp(load_band(obs), load_band(weak), instrument=instrument)
    elif method == "mbmp":
        if None in (weak, ref_obs, ref_weak):
            raise BhoonidhiValidationError(
                "MBMP needs --obs, --weak, --ref-obs, and --ref-weak."
            )
        field = mbmp(
            load_band(obs),
            load_band(weak),
            load_band(ref_obs),
            load_band(ref_weak),
            instrument=instrument,
        )
    else:
        if ref is None:
            raise BhoonidhiValidationError("nox-sbmp needs --obs (blue) and --ref.")
        field = nox_sbmp(load_band(obs), load_band(ref))
        units = "fractional ΔR (not an NO2 column)"
        title = "Varon 2024-style blue SBMP residual"

    out.mkdir(parents=True, exist_ok=True)
    import numpy as np

    np.save(out / "field.npy", field)
    mask = None
    summary: dict = {"method": method, "instrument": instrument, "pixel_m": pixel_m}
    if method != "nox-sbmp":
        mask = plume_mask(field)
        np.save(out / "plume_mask.npy", mask)
        q = quantify(field, pixel_m, u10_m_s=wind)
        summary.update(
            {
                "ime_kg": q.ime_kg,
                "n_pixels": q.n_pixels,
                "length_m": q.length_m,
                "u10_m_s": q.u10_m_s,
                "rate_kg_s": q.rate_kg_s,
                "rate_t_h": q.rate_t_h,
            }
        )
    png = save_enhancement_png(
        field, out / "map.png", title=title, units=units, mask=mask
    )
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    console.print(f"[green]Wrote[/] {png}")
    console.print(f"[green]Wrote[/] {out / 'summary.json'}")
    if "ime_kg" in summary:
        console.print(
            f"IME = {summary['ime_kg']:.3f} kg CH4 over {summary['n_pixels']} pixels"
        )
        if summary.get("rate_t_h") is not None:
            console.print(f"Q ≈ {summary['rate_t_h']:.2f} t h⁻¹ (U10={wind} m s⁻¹)")
