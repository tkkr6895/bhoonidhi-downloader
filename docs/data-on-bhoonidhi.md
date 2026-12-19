# What Bhoonidhi actually hosts

This tool talks only to [ISRO/NRSC's Bhoonidhi portal](https://bhoonidhi.nrsc.gov.in/).
It is **not** a Copernicus Data Space, USGS EarthExplorer, or MOSDAC client.

Search (`ProductSearch`) needs no login. Raster download needs your own
Bhoonidhi session — unauthenticated requests to `/bhoonidhi/data/...` return
**401** (`permission_denied` HTML). Quicklook JPEGs, and Sentinel-2 tile
metadata (`_MTD.xml`), are public without a token. Landsat metadata files
still 404 at the URL the portal's own logic would build (a portal-side gap,
already noted in the changelog).

The catalogue is fetched live (`bhd archive list`). Counts below are from
live `ProductSearch` on **19 December 2026 IST**. Re-run the commands rather
than treating the numbers as a promise.

## Sentinel and Landsat are NRSC regional copies

Bhoonidhi is NRSC's **regional** distributor of Sentinel-1/2 and Landsat-8/9
in India — not a mirror of Copernicus Data Space or USGS EarthExplorer.
The [Bhoonidhi home page](https://bhoonidhi.nrsc.gov.in/bhoonidhi/home.html)
says it facilitates "Regional distribution of Sentinel, LandSat (8 & 9) data
in India."

This CLI can search those copies without login and DirectDownload them after
`bhd auth login`. Live `ProductSearch` (June–December 2026, 25 km radius)
mapped the footprint:

| Place | S2A MSI | L8 OLI+TIRS |
| --- | ---: | ---: |
| Pirana, Mundra (India) | 35 / 38 | 22 / 46 |
| Dhaka, Kathmandu, Kabul | 35 / 36 / 55 | 33 / 33 / 23 |
| Karachi, Colombo, Yangon | **0** | 46 / 34 / 33 |
| Dubai, Paris, Beijing | 0 | 0 |
| Hassi Messaoud (DZ), Korpezhe (TM), Permian (US) | **0** | **0** |
| Bełchatów (PL), Matimba (ZA) | **0** | **0** |
| Riyadh 9, Al-Qurayyah (SA), Jim Bridger (US) | **0** | **0** |

Sentinel-2 on Bhoonidhi is tighter than Landsat-8 (Pakistan / Sri Lanka /
Myanmar returned L8 but not S2 in this window). Neither mission is global
here.

The same three Varon 2021 sites were also **zero** in the paper's own date
windows (Hassi Messaoud 2019-10-01–2020-08-09; Korpezhe 2019-10-01–2020-11-01,
clipped to Bhoonidhi's Sentinel-2 start of 1 October 2019). NRSC did not
ingest those tiles — this is not just a current-year gap.

You **cannot** replay published extra-regional Sentinel-2 / Landsat time
series (Hassi Messaoud, Korpezhe, Permian, Riyadh, …) from this archive.
You **can** search and DirectDownload Indian (and some neighbouring) scenes
this CLI already knows how to fetch. For global holdings, use Copernicus
Data Space or USGS EarthExplorer — a different client.

Pirana / Mundra also returned Sentinel-2B, Sentinel-2C, and Landsat-9 in
the same 2026 window, all `OpenData_DirectDownload` / Ready. HySIS is not
in the live `GETAVCONFIG` (42 missions on this check; CartoSat-1 is present
and the August 2026 snapshot in [supported missions](supported-missions.md)
had 41).

## Product types (L1C vs L2A vs L1)

`--sat Sentinel-2A:MSI` (sensor only) returns **both** products, roughly
half and half. Varon et al. 2021 used **Sentinel-2 L1C** top-of-atmosphere
reflectance. Narrow the search:

```console
$ bhd query create 2026-06-01 2026-12-01 --sat Sentinel-2A:MSI:Level-1C \
    --lat 23.022 --lon 72.602 --radius 25 --no-save
```

| Mission | `--sat` | What the portal stores | Access (live, Dec 2026) |
| --- | --- | --- | --- |
| Sentinel-2A/B/C | `Sentinel-2A:MSI:Level-1C` | ESA L1C TOA (Bhoonidhi label `Level-1C`) | DirectDownload, Ready over India + some neighbours |
| Sentinel-2A/B/C | `Sentinel-2A:MSI:Level-2A` | ESA L2A surface reflectance (Sen2Cor; **not** NRSC `BOA-Archives`) | Same footprint as L1C in this check |
| Landsat-8/9 | `LandSat-8:OLI+TIRS:L1` | Level-1 georeferenced (`L1`). No L2 / BOA product in the catalogue | DirectDownload, Ready; wider neighbourhood than S2 |

There is **no** NRSC `BOA-Archives` product for Sentinel-2 or Landsat.
S2 L2A is the atmosphere-corrected sibling of L1C, not a ResourceSat-style
6S BOA archive. All S2/L8/L9 scenes in the table above were
`OpenData_DirectDownload` and staged (`Ready`) — none were priced or
on-order.

Download URL shapes observed live:

```text
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2A/MSI/<year>/<MON>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/SEN2C/MSI/<year>/<MON>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/L8/O/<year>/<MON>/<file>.zip
https://bhoonidhi.nrsc.gov.in/bhoonidhi/data/L9/O/<year>/<MON>/<file>.zip
```

`query download` appends `?token=<jwt>&product_id=<file>`. Without a valid
JWT the portal returns 401; a dummy token is not enough.

## Login / session

- **Search:** no account. `bhd query create --no-save` is enough to see
  whether a site has scenes.
- **Download:** `bhd auth login` (email OTP if the portal mails one), then
  `bhd query download`. The CLI refuses to fetch when there is no stored
  session (`Not authenticated.`). `--dry-run` previews without logging in
  and without touching the network.
- Recent portal accounts need `VERIFY_OTP` after `VALIDATE_LOGIN`; the CLI
  already waits for that instead of treating the mailed-OTP message as a
  failed login.

## CLI notes that affect fetching

These are catalogue / portal facts, not Copernicus bugs:

- **`+` in Landsat dispNames.** The search payload must send
  `LandSat-8_OLI%2BTIRS_L1`. A raw `+` is decoded as a space and matches
  nothing. The client already percent-encodes this.
- **Sentinel-2C short code.** Live scenes report `SATELLITE=SEN2C`,
  `SENSOR=MSI`. The download remap lists `SEN2C` explicitly next to
  `SEN2A`/`SEN2B` so a later SENSOR-code change 404s in tests instead of
  in production. Path: `/data/SEN2C/MSI/...`.
- **No fetch-blocking URL bug** was found for S2A / S2C / L8 / L9 on this
  check: constructed paths match live `DIRPATH`/`FILENAME` values. The
  blocker for actually writing a zip is authentication, not path shape.
- Landsat metadata `.meta` links 404 (portal). That does not block the
  zip.

## What this tool will not do for you

- It will not log into Copernicus, USGS, or MOSDAC.
- It will not fetch Hassi Messaoud, Korpezhe, the Permian, Riyadh, or other
  extra-regional scenes — they are not on this archive.
- Unauthenticated download URLs 401. Run `bhd auth login` before
  `query download`.
