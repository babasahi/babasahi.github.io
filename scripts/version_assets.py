"""Refresh CSS/JS cache keys across generated pages; the site build also does this."""

import hashlib
from pathlib import Path
import re

ASSETS = ("assets/css/style.css", "assets/js/main.js")


def version_assets(root: Path) -> None:
    pages = [p for p in root.rglob("*.html") if not {"templates", "_site", ".git"}.intersection(p.relative_to(root).parts)]
    versions = {asset: hashlib.sha256((root / asset).read_bytes()).hexdigest()[:12] for asset in ASSETS}
    for page in pages:
        html = page.read_text(encoding="utf-8")
        for asset, version in versions.items():
            pattern = r'((?:href|src)=")(/?)' + re.escape(asset) + r'(?:\?[^\"]*)?(\")'
            html = re.sub(pattern, lambda m: f'{m[1]}{m[2]}{asset}?v={version}{m[3]}', html)
        page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    version_assets(Path(__file__).resolve().parents[1])
