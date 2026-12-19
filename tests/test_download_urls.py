"""Download URL shapes for Sentinel-2 and Landsat NRSC copies.

Paths below match ProductSearch results from 19 December 2026 IST
(Sentinel-2A/C L1C and Landsat-8 L1 over Pirana). They lock the remap
the portal's /bhoonidhi/data path expects so a later SENSOR-code change
404s in CI instead of in production.
"""

from bhoonidhi_downloader.core.download.utils import build_download_url

JWT = "test-token"


def _url(scene: dict) -> str:
    return build_download_url(scene, JWT).split("?")[0]


def test_sentinel2a_msi_uses_msi_path():
    scene = {
        "ID": "SEN2A_1",
        "SATELLITE": "SEN2A",
        "SENSOR": "MSI",
        "FILENAME": "SEN2A_MSI_zzz_07JUN2026_005_T42QZL_ESA_STUBTAOJD_20260607T092054",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//SEN2A/MSI//2026/JUN/07/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/SEN2A/MSI/2026/JUN/"
        "SEN2A_MSI_zzz_07JUN2026_005_T42QZL_ESA_STUBTAOJD_20260607T092054.zip"
    )


def test_sentinel2c_msi_matches_sen2a_path_shape():
    scene = {
        "ID": "SEN2C_1",
        "SATELLITE": "SEN2C",
        "SENSOR": "MSI",
        "FILENAME": "SEN2C_MSI_zzz_05JUN2026_005_T42QZL_ESA_STUBTAOJD_20260605T090720",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//SEN2C/MSI//2026/JUN/05/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/SEN2C/MSI/2026/JUN/"
        "SEN2C_MSI_zzz_05JUN2026_005_T42QZL_ESA_STUBTAOJD_20260605T090720.zip"
    )


def test_landsat8_oli_remaps_to_o():
    scene = {
        "ID": "L8_1",
        "SATELLITE": "L8",
        "SENSOR": "OLI",
        "FILENAME": "L8O16JUN2026000000001480044PSANSTUC00GTDF",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//L8/OLI/2026/JUN/16/",
    }
    assert _url(scene).endswith(
        "/bhoonidhi/data/L8/O/2026/JUN/L8O16JUN2026000000001480044PSANSTUC00GTDF.zip"
    )


def test_download_url_carries_token_query():
    scene = {
        "ID": "L8_1",
        "SATELLITE": "L8",
        "SENSOR": "OLI",
        "FILENAME": "L8O16JUN2026000000001480044PSANSTUC00GTDF",
        "DIRPATH": "/imgarchive/PRODUCTJPGS//L8/OLI/2026/JUN/16/",
    }
    url = build_download_url(scene, JWT)
    assert f"token={JWT}" in url
    assert "product_id=L8O16JUN2026000000001480044PSANSTUC00GTDF" in url
