"""Download URL shapes for missions used in live India searches.

Paths below match ProductSearch results from 19 December 2026
(ResourceSat-2A LISS-3, EOS-06 OCM LAC, Sentinel-2C, Landsat-8).
They lock the remap the portal's /bhoonidhi/data path expects so a
later SENSOR-code change 404s in CI instead of in production.
"""

from bhoonidhi_downloader.core.download.utils import build_download_url

JWT = "test-token"


def _url(scene: dict) -> str:
    return build_download_url(scene, JWT).split("?")[0]


def test_resourcesat_2a_liss3_uses_short_code_3():
    scene = {
        "ID": "R2A_LIS3_1",
        "SATELLITE": "R2A",
        "SENSOR": "LIS3",
        "FILENAME": "RA328AUG2026050455009300055PSANSTUC00GTDF",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//R2A/LIS3/2026/AUG/28/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/R2A/3/2026/AUG/RA328AUG2026050455009300055PSANSTUC00GTDF.zip"
    )


def test_eos06_ocm_lac_keeps_sensor_name():
    scene = {
        "ID": "E06_OCM_1",
        "SATELLITE": "E06",
        "SENSOR": "OCM",
        "FILENAME": "E06_OCM_LAC_03NOV2026_307074057059_20797_STGO00GND_51_13_F",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//E06/OCM/2026/NOV/03/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/E06/OCM/2026/NOV/E06_OCM_LAC_03NOV2026_307074057059_20797_STGO00GND_51_13_F.zip"
    )


def test_sentinel2c_msi_matches_sen2a_path_shape():
    scene = {
        "ID": "SEN2C_1",
        "SATELLITE": "SEN2C",
        "SENSOR": "MSI",
        "FILENAME": "SEN2C_MSI_zzz_22NOV2026_005_T42QZL_ESA_STUBTAOJD_20261122T073221",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//SEN2C/MSI//2026/NOV/22/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/SEN2C/MSI/2026/NOV/SEN2C_MSI_zzz_22NOV2026_005_T42QZL_ESA_STUBTAOJD_20261122T073221.zip"
    )


def test_landsat8_oli_remaps_to_o():
    scene = {
        "ID": "L8_1",
        "SATELLITE": "L8",
        "SENSOR": "OLI",
        "FILENAME": "L8O22OCT2026000000001480044PSANSTUC00GTDF",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//L8/OLI/2026/OCT/22/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/L8/O/2026/OCT/L8O22OCT2026000000001480044PSANSTUC00GTDF.zip"
    )
