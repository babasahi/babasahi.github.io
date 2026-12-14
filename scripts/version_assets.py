"""Refresh cache keys before publishing so HTML uses its matching CSS and JS."""

import hashlib
from pathlib import Path
import re


ASSETS = ("assets/css/style.css", "assets/js/main.js")


def version_assets(root: Path) -> None:
    page = root / "index.html"
    html = page.read_text(encoding="utf-8")
    for asset in ASSETS:
        version = hashlib.sha256((root / asset).read_bytes()).hexdigest()[:12]
        pattern = r'((?:href|src)=")' + re.escape(asset) + r'(?:\?[^\"]*)?(\")'
        html, count = re.subn(
            pattern,
            lambda match: f'{match[1]}{asset}?v={version}{match[2]}',
            html,
        )
        if count != 1:
            raise ValueError(f"Expected one reference to {asset}; found {count}")
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    version_assets(Path(__file__).resolve().parents[1])
