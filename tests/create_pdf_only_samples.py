from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from generate_test_cases import PROFILES, ROOT, TEST_ROOT


PDF_ROOT = ROOT / "LoanDocVerify_PDF_Samples"
PDF_ZIP = ROOT / "LoanDocVerify_PDF_Samples.zip"


def create_pdf_only_package() -> None:
    PDF_ROOT.mkdir(parents=True, exist_ok=True)
    for stale in PDF_ROOT.rglob("*"):
        if stale.is_file() and stale.suffix.lower() != ".pdf":
            stale.unlink()
    for profile in PROFILES:
        category = "Successful_Applications" if profile["expected"] == "PASS" else "Unsuccessful_Applications"
        source = TEST_ROOT / category / profile["slug"]
        target = PDF_ROOT / category / profile["slug"]
        target.mkdir(parents=True, exist_ok=True)
        for pdf in source.glob("*.pdf"):
            shutil.copyfile(pdf, target / pdf.name)


def create_zip() -> None:
    with zipfile.ZipFile(PDF_ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in PDF_ROOT.rglob("*.pdf"):
            archive.write(path, path.relative_to(ROOT))


def main() -> None:
    create_pdf_only_package()
    create_zip()
    pdf_count = len(list(PDF_ROOT.rglob("*.pdf")))
    print(f"Created {pdf_count} PDF-only samples in {PDF_ROOT}")


if __name__ == "__main__":
    main()
