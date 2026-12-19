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

Bhoonidhi ingests selected Sentinel-1/2 and Landsat-8/9 products (primarily
India and surroundings) and serves them from `bhoonidhi.nrsc.gov.in`, marked
`OpenData_DirectDownload`. This CLI can search them and, once you are logged
in, `query download` them. Live checks over Ahmedabad, Delhi, Mundra, and
Singrauli (June–December 2026) returned staged (`CURR_SCENE_NO=Y`) scenes for
`Sentinel-2A:MSI`, `Sentinel-2C:MSI`, and `LandSat-8:OLI+TIRS`, with download
URLs of the form:

```text
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2A/MSI/<year>/<mon>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2C/MSI/<year>/<mon>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/L8/O/<year>/<mon>/<file>.zip
```

That is **not** the Copernicus or USGS global archive. Coverage, latency, and
product mix follow NRSC's ingest, not ESA/USGS. If you already have a
Copernicus or EarthExplorer pipeline, keep it for global work; use this tool
when you want the same missions from Bhoonidhi's India-centric store, in the
same session as ResourceSat / EOS.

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
example Pirana 28 Aug / 12 Jun / 30 Jul 2026). EOS-06 OCM LAC L1C was `Ready`
at all five sites. CartoSat-3 MX was present over Pirana and Vindhyachal and
classified `priced`.

## What this tool will not do for you

- It will not log into Copernicus, USGS, or MOSDAC.
- It will not retrieve methane or NO₂ columns. It fetches the zip the portal
  already hosts. Plume methods (Varon et al. 2021 AMT; Varon et al. 2024 PNAS)
  stay in your analysis stack.
- It will not bypass payment for CartoSat-3. Priced rows go to the cart.
- Unauthenticated download URLs 401. Run `bhd auth login` before
  `query download`.
