"""Public download sources this server depends on are still served.

Run weekly by CI (`pytest -m network`); HEAD requests only, nothing is
downloaded. Two sources matter:

- TXPipe's example-data tarballs (txpipe_fetch_example_data)
- the conda-forge packages pinned in tools/env/conda-lock.yml, which every
  dispatched job and scripts/env.sh build the environment from
"""

import re
import urllib.request
from pathlib import Path

import pytest

from tools.txpipe_tools import EXAMPLE_DATA

LOCK = Path(__file__).resolve().parents[1] / "tools" / "env" / "conda-lock.yml"
DESC_PACKAGES = ("pyccl", "sacc", "firecrown", "lsstdesc-crow", "tjpcov", "namaster")


def _head(url: str) -> urllib.request.addinfourl:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "desc-mcp-server-ci"})
    return urllib.request.urlopen(req, timeout=60)


@pytest.mark.network
@pytest.mark.parametrize("which", sorted(EXAMPLE_DATA))
def test_txpipe_example_data_is_served(which):
    info = EXAMPLE_DATA[which]
    with _head(info["url"]) as resp:
        assert resp.status == 200
        size_mb = int(resp.headers.get("Content-Length") or 0) / 1e6
    assert size_mb > 0.5 * info["expected_mb"], f"{info['url']}: {size_mb:.0f} MB, expected ~{info['expected_mb']}"


@pytest.mark.network
def test_locked_desc_packages_are_downloadable():
    urls = re.findall(r"^\s+url: (\S+)$", LOCK.read_text(encoding="utf-8"), flags=re.M)
    names = "|".join(re.escape(p) for p in DESC_PACKAGES)
    # the linux-64 (facility nodes, hosted VMs) and noarch builds of the DESC packages
    picked = sorted({u for u in urls if re.search(rf"/(linux-64|noarch)/({names})-\d", u)})
    assert picked, "no DESC packages found in the conda lock"
    for url in picked:
        with _head(url) as resp:
            assert resp.status == 200, url
