"""Descarga dependencias visuales versionadas para usar SoporteTI sin internet."""
from pathlib import Path
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent / "static" / "vendor"
ASSETS = {
    "bootstrap.min.css": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css",
    "bootstrap.bundle.min.js": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/js/bootstrap.bundle.min.js",
    "sweetalert2.min.css": "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/dist/sweetalert2.min.css",
    "sweetalert2.all.min.js": "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/dist/sweetalert2.all.min.js",
    "bootstrap-LICENSE": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/LICENSE",
    "sweetalert2-LICENSE": "https://cdn.jsdelivr.net/npm/sweetalert2@11.26.25/LICENSE",
}
BASE.mkdir(parents=True, exist_ok=True)
for name, url in ASSETS.items():
    with urlopen(url, timeout=30) as response:
        data = response.read()
    (BASE / name).write_bytes(data)
    print("Listo:", name)
print("Recursos locales preparados.")
