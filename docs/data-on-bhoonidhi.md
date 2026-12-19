# What Bhoonidhi actually hosts

This tool talks only to [ISRO/NRSC's Bhoonidhi portal](https://bhoonidhi.nrsc.gov.in/).
It is **not** a Copernicus Data Space, USGS EarthExplorer, or MOSDAC client.
Search needs no login. Download needs your own Bhoonidhi session — unauthenticated
requests to `/bhoonidhi/data/...` return 401.

The catalogue is fetched live (`bhd archive list`). The notes below are what that
catalogue contained on 19 December 2026, checked with live `ProductSearch` calls
over Indian sites. Re-run the commands rather than treating the scene counts as
a promise.

## Sentinel and Landsat *are* on Bhoonidhi — as NRSC copies

Bhoonidhi is NRSC's **regional** distributor of Sentinel-1/2 and Landsat-8/9
in India — not a mirror of Copernicus Data Space or USGS EarthExplorer
([Bhoonidhi home](https://bhoonidhi.nrsc.gov.in/bhoonidhi/home.html):
"Regional distribution of Sentinel, LandSat (8 & 9) data in India"; user
manual: daily ingest covering India and surroundings; Landsat is acquired at
NRSC for the Indian region under the ISRO–USGS MOU).

This CLI can search those copies without login and DirectDownload them after
`bhd auth login`. Live `ProductSearch` on 19 December 2026 (June–December 2026
window, 25 km radius) mapped the footprint:

| Place | S2A MSI | L8 OLI+TIRS |
| --- | ---: | ---: |
| Pirana, Mundra (India) | 35 / 38 | 22 / 46 |
| Dhaka, Kathmandu, Kabul | 35–36 | 23–33 |
| Karachi, Colombo, Yangon | **0** | 33–46 |
| Dubai, Paris, Beijing | 0 | 0 |
| Hassi Messaoud (DZ), Korpezhe (TM), Permian (US) — Varon 2021 | **0** | **0** |
| Bełchatów (PL), Matimba (ZA) — Varon 2024-class plants | **0** | **0** |

Sentinel-2 on Bhoonidhi is tighter than Landsat-8 (Pakistan / Sri Lanka /
Myanmar returned L8 but not S2 in this window). Neither mission is global
here. You **cannot** replay the published Hassi Messaoud or Korpezhe time
series from this portal. You **can** run the same Varon 2021 MBMP / 2024
blue-band SBMP methods on Indian (and some neighbouring) L1C/L1 scenes this
CLI fetches, then `bhd ghg map` on the bands.

Download URLs look like:

```text
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2A/MSI/<year>/<mon>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2C/MSI/<year>/<mon>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/L8/O/<year>/<mon>/<file>.zip
```

## ISRO products that are actually fetchable for gas experiments

These are the operational ISRO optical products this downloader can *search*
today, and whether `query download` will fetch them. None of this is a claim
that the retrieval has been shown to work — only that the files exist on the
portal as DirectDownload (or do not).

| Goal | Sensor | `--sat` to copy | Access (live, Dec 2026) | Why this product |
| --- | --- | --- | --- | --- |
| Weak-band CH₄ SBMP (Varon 2021 family, **not** MBMP) | ResourceSat-2 / 2A LISS-3 | `ResourceSat-2A:LISS3:L2` | DirectDownload, staged over Pirana, Ghazipur, Jharia, Mundra, Vindhyachal | Band 5 is 1.55–1.70 µm (Sentinel-2 B11 analog). **L2** is terrain-corrected TOA-family data. There is no 2.2 µm band, so MBMP/MBSP are impossible. |
| Same, surface reflectance | ResourceSat-2A LISS-3 BOA | `ResourceSat-2A:LISS3:BOA-Archives` | DirectDownload, staged at the same sites | 6S surface reflectance using MODIS AOD/WV/O₃. Atmospheric correction can treat a local CH₄ absorption as haze — **do not** use BOA as the Varon L1C stand-in. |
| NO₂ blue-band SBMP analog | EOS-06 OCM-3 LAC L1C | `"EOS-06:OCM(LAC):L1C"` | DirectDownload, dense (~140 scenes / 6 months at 15 km radius) | Bands at 412 / 443 / 490 nm (Varon 2024 uses ~430–530 nm). 360 m pixels. OCM ATBDs **correct** for NO₂ from OMI climatology; they do not publish an NO₂ product. |
| Same, 1 m blue | CartoSat-3 MX | `CartoSat-3:MX(SPOT)` | **Priced** — `query download` skips; `cart add` only | MX blue is 450–520 nm (Landsat-7 blue analog). Not open data. |
| Hyperspectral CH₄ / CO₂ (2.3 µm matched filter) | HySIS | — | **Not in the live catalogue.** `--sat HySIS` is skipped as an unknown satellite | PRISMA-class 30 m / ~10 nm, 400–2500 nm. Ask NRSC/SAC; this tool cannot request it. |

ResourceSat-2A LISS-3 L2 and BOA pairs were both `Ready` on the same dates (for
example Pirana 28 Aug and 12 Jun 2026). EOS-06 OCM LAC L1C was `Ready`
at all five sites. CartoSat-3 MX was present over Pirana and Vindhyachal and
classified `priced`.

## Running Varon methods on what you downloaded

`bhd ghg map` (optional extra: `pip install 'bhoonidhi-downloader[ghg]'`)
implements the published SBMP / MBSP / MBMP *fractional reflectance* steps
and the linearized doubling Jacobian from Varon et al. 2021 AMT 14:2771,
plus the IME rate `Q = IME × U_eff / L` from Varon et al. 2018 AMT 11:5673
as used in that 2021 paper. It is not the authors' 100-layer RT model.

| Product you can actually fetch | Detection | Visualisation | Quantification |
| --- | --- | --- | --- |
| Sentinel-2 L1C (India + some neighbours) | SBMP / MBSP / MBMP on B11+B12 | `bhd ghg map` PNG of ΔΩ | IME + U10 → t h⁻¹. Validated in the paper on arid scenes at ~3 t h⁻¹, **not** on Indian urban landfills. |
| Landsat-8 L1 (wider neighbourhood than S2) | Same family on OLI B6/B7 (CH₄) or B1/B2 (NOx SBMP residual) | PNG | CH₄ as above (L8 Jacobian is a first-order S2A stand-in). NOx map is fractional ΔR only — 2024 NO₂→NOx conversion is not baked in. |
| ResourceSat-2A LISS-3 L2 | Experimental SBMP on Band 5 (`--instrument liss3_sbmp`) | PNG | Unvalidated. No 2.2 µm band, so MBMP is impossible. |
| EOS-06 OCM L1C 443 nm | Experimental blue SBMP (`--method nox-sbmp`) | PNG of ΔR | Not an NO₂ column. 360 m pixels. |
| CartoSat-3 MX blue | Priced — not DirectDownload | — | — |
| HySIS | Not in the catalogue | — | — |

## What this tool will not do for you

- It will not log into Copernicus, USGS, or MOSDAC.
- It will not fetch Hassi Messaoud, Korpezhe, or other extra-regional Varon
  scenes — they are not on this archive.
- It will not bypass payment for CartoSat-3. Priced rows go to the cart.
- Unauthenticated download URLs 401. Run `bhd auth login` before
  `query download`.
- `ghg map` does not open the zip for you: export B11/B12 (or LISS-3 B5,
  or a blue band) to `.npy` or GeoTIFF first.
