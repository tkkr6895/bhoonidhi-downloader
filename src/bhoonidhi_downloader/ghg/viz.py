"""Enhancement-map PNG. Matplotlib is an optional extra."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import NDArray


def save_enhancement_png(
    field: NDArray[np.floating],
    path: str | Path,
    *,
    title: str,
    units: str,
    mask: NDArray[np.bool_] | None = None,
) -> Path:
    """Write a colour-mapped PNG of ``field``. Requires matplotlib."""
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError(
            "PNG maps need matplotlib. Install with: pip install 'bhoonidhi-downloader[ghg]'"
        ) from exc

    data = np.asarray(field, dtype=float)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    finite = np.isfinite(data)
    vmax = float(np.nanpercentile(np.abs(data[finite]), 99)) if np.any(finite) else 1.0
    if vmax == 0:
        vmax = 1.0

    fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=120)
    im = ax.imshow(data, origin="upper", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
    if mask is not None:
        overlay = np.ma.masked_where(~np.asarray(mask, dtype=bool), np.ones(data.shape))
        ax.imshow(overlay, origin="upper", cmap="gray", alpha=0.25, vmin=0, vmax=1)
    ax.set_title(title)
    ax.set_xlabel("pixel x")
    ax.set_ylabel("pixel y")
    fig.colorbar(im, ax=ax, label=units, shrink=0.82)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out
