#!/usr/bin/env python3
"""
One-line Stratum installer: downloads Stratum and runs its install.py. Standard library only, Python 3.9+.

macOS / Linux / Git Bash:
    curl -fsSL https://raw.githubusercontent.com/diptasahacse/stratum/main/get-stratum.py | python3 - . --tools auto
Windows PowerShell:
    irm https://raw.githubusercontent.com/diptasahacse/stratum/main/get-stratum.py -OutFile get-stratum.py
    py get-stratum.py . --tools auto

Everything after the options below goes to install.py unchanged (repository path, --tools, --hooks, --ci,
--upgrade, --dry-run, --global-skill ...).

    --repo OWNER/NAME   where Stratum is published (default: $STRATUM_REPO or the REPO constant below)
    --ref REF           branch or tag to install (default: $STRATUM_REF or main)
    --source PATH       use a local Stratum checkout or .zip instead of downloading (offline / air-gapped)
"""
import argparse
import io
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO = "diptasahacse/stratum"  # set by scripts/build_integrations.py --repo


def safe_extract(zf: zipfile.ZipFile, dest: Path):
    root = dest.resolve()
    for member in zf.infolist():
        target = (dest / member.filename).resolve()
        if root != target and root not in target.parents:
            raise SystemExit(f"get-stratum: refusing unsafe path in archive: {member.filename}")
    zf.extractall(dest)


def find_installer(base: Path):
    for cand in [base, *sorted(p for p in base.iterdir() if p.is_dir())]:
        if (cand / "install.py").is_file() and (cand / "kit" / ".stratum").is_dir():
            return cand / "install.py"
    raise SystemExit(f"get-stratum: no install.py + kit/ found in {base}")


def main():
    ap = argparse.ArgumentParser(description="Download Stratum and run its installer.", add_help=False)
    ap.add_argument("--repo", default=os.environ.get("STRATUM_REPO") or REPO)
    ap.add_argument("--ref", default=os.environ.get("STRATUM_REF") or "main")
    ap.add_argument("--source")
    ap.add_argument("-h", "--help", action="store_true")
    a, rest = ap.parse_known_args()
    if a.help:
        print(__doc__)
        return 0
    if sys.version_info < (3, 9):
        raise SystemExit("get-stratum: Python 3.9+ is required")
    with tempfile.TemporaryDirectory(prefix="stratum-") as tmp:
        tmp = Path(tmp)
        if a.source:
            src = Path(a.source).expanduser().resolve()
            if src.is_dir():
                installer = find_installer(src)
            else:
                with zipfile.ZipFile(src) as zf:
                    safe_extract(zf, tmp)
                installer = find_installer(tmp)
        else:
            if "your-org/" in a.repo:
                raise SystemExit("get-stratum: set where Stratum is published: --repo OWNER/NAME or STRATUM_REPO")
            url = f"https://github.com/{a.repo}/archive/{a.ref}.zip"
            print(f"Downloading {url}")
            try:
                with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 - fixed https URL
                    data = r.read()
            except OSError as e:
                raise SystemExit(f"get-stratum: download failed ({e}). Use --source with a local copy.")
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                safe_extract(zf, tmp)
            installer = find_installer(tmp)
        return subprocess.run([sys.executable, str(installer), *rest]).returncode


if __name__ == "__main__":
    sys.exit(main())
