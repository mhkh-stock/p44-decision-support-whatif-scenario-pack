#!/usr/bin/env python3
"""Recalculate the workbook's live formulas with LibreOffice (P44).

openpyxl writes formulas, not cached values, so this step opens the
built workbook in LibreOffice (headless), which calculates every
formula, and saves outputs/.recalc/scenario_workbook_SAMPLE.xlsx.
src/checks.py reads the calculated values from that copy. The recalc
copy is a local verification artefact: NOT uploaded to GitHub.

Run: python3 src/recalc.py   (after src/build_workbook.py)
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "outputs" / "scenario_workbook_SAMPLE.xlsx"
RECALC_DIR = ROOT / "outputs" / ".recalc"
RECALC = RECALC_DIR / "scenario_workbook_SAMPLE.xlsx"


def main():
    if not WORKBOOK.exists():
        print(f"workbook not found: {WORKBOOK}\n"
              "run `python3 src/build_workbook.py` first.")
        sys.exit(1)
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice is None:
        print("LibreOffice is not installed, so the formulas cannot be "
              "recalculated here.\nInstall LibreOffice and re-run "
              "`python3 src/recalc.py`.")
        sys.exit(1)
    RECALC_DIR.mkdir(parents=True, exist_ok=True)
    if RECALC.exists():
        RECALC.unlink()
    profile = tempfile.mkdtemp(prefix="p44-recalc-profile-")
    try:
        subprocess.run(
            [soffice, "--headless", "--calc",
             f"-env:UserInstallation=file://{profile}",
             "--convert-to", "xlsx", "--outdir", str(RECALC_DIR),
             str(WORKBOOK)],
            check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        print("LibreOffice recalc failed:")
        print(e.stdout)
        print(e.stderr, file=sys.stderr)
        sys.exit(1)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    if not RECALC.exists():
        print("LibreOffice finished but wrote no recalc copy.")
        sys.exit(1)
    print(f"wrote {RECALC} (formulas recalculated by LibreOffice)")


if __name__ == "__main__":
    main()
