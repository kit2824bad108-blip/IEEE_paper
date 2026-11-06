"""Build a deterministic source artifact and SHA-256 digest.

``python scripts/package.py`` writes ``dist/skillgapai-research-2.0.0.zip`` and
``dist/...sha256``.  Local environments, caches, databases, node_modules and
generated run output are excluded.  Zip entry timestamps and the manifest date
are fixed, so two builds from identical files produce the same digest.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "skillgapai-research-2.0.0"
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".hypothesis",
    "node_modules",
    ".next",
    "runs",
    "dist",
    "__pycache__",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".db", ".sqlite3", ".coverage", ".log"}


def _include(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in EXCLUDE_DIRS for part in relative.parts):
        return False
    return not any(path.name.endswith(suffix) for suffix in EXCLUDE_SUFFIXES)


def main() -> int:
    output_dir = ROOT / "dist"
    output_dir.mkdir(exist_ok=True)
    archive = output_dir / f"{NAME}.zip"
    files = sorted(path for path in ROOT.rglob("*") if path.is_file() and _include(path))
    manifest = {
        "name": NAME,
        "release_date": "2026-10-18T00:00:00+00:00",
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in files
        ],
    }
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in files:
            info = zipfile.ZipInfo(
                f"{NAME}/{path.relative_to(ROOT).as_posix()}",
                date_time=(1980, 1, 1, 0, 0, 0),
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            bundle.writestr(info, path.read_bytes())
        manifest_info = zipfile.ZipInfo(
            f"{NAME}/MANIFEST.json", date_time=(1980, 1, 1, 0, 0, 0)
        )
        manifest_info.compress_type = zipfile.ZIP_DEFLATED
        manifest_info.external_attr = 0o644 << 16
        bundle.writestr(
            manifest_info, json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        )
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output_dir / f"{NAME}.sha256").write_text(
        f"{digest}  {archive.name}\n", encoding="ascii"
    )
    print(f"{archive}  ({len(files)} files)  sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
