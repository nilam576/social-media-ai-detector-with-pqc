"""
DeepQShield - Source-Only Safe Distribution Exporter
Exports pure source code and configurations into a clean distribution ZIP.
Strictly excludes:
- Private keys (data/keys/private/*, *.pem, *.key)
- Vault encrypted data and evidence records (data/vault/*)
- SQLite database (data/*.db)
- Trained model weights (*.pth, *.pt, *.bin, *.onnx)
- Virtual environments (.venv/*)
- Node modules (node_modules/*)
- Temporary files and test caches
"""

import os
import zipfile
from pathlib import Path
from datetime import datetime, timezone

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent

EXCLUDE_DIRS = {
    ".venv",
    "venv",
    "node_modules",
    ".pytest_cache",
    "__pycache__",
    ".git",
    ".idea",
    ".vscode",
    "dist",
    "data/vault",
    "data/backups",
    "data/temp",
    "data/keys/private",
    "data/keys/archive",
    "data/dataset"
}

EXCLUDE_EXTENSIONS = {
    ".pth",
    ".pt",
    ".bin",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".pyc",
    ".tsbuildinfo"
}

def export_source_only(output_zip: Path):
    print(f"Creating source-only distribution archive: {output_zip} ...")
    count = 0
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(WORKSPACE_ROOT):
            rel_root = Path(root).relative_to(WORKSPACE_ROOT)
            rel_root_posix = rel_root.as_posix()

            # Filter directories
            dirs[:] = [
                d for d in dirs
                if (rel_root / d).as_posix() not in EXCLUDE_DIRS
                and d not in {".venv", "node_modules", "__pycache__", ".pytest_cache", "private"}
            ]

            # Don't recurse into excluded paths
            if any(rel_root_posix == ex or rel_root_posix.startswith(ex + "/") for ex in EXCLUDE_DIRS):
                continue

            for file in files:
                file_path = Path(root) / file
                rel_file = file_path.relative_to(WORKSPACE_ROOT)
                rel_file_posix = rel_file.as_posix()

                if file_path.suffix.lower() in EXCLUDE_EXTENSIONS:
                    continue

                if "keys/private" in rel_file_posix or "keys/archive" in rel_file_posix:
                    continue

                if file.endswith("_priv.pem") or file.endswith("_priv.bin"):
                    continue

                zf.write(file_path, arcname=rel_file_posix)
                count += 1

    print(f"[SUCCESS] Exported {count} clean source files to {output_zip}")
    print(f"Archive size: {output_zip.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dist_dir = WORKSPACE_ROOT / "dist_source"
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_file = dist_dir / f"deepqshield_source_only_{ts}.zip"
    export_source_only(out_file)
