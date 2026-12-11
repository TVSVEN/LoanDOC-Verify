from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from run_e2e_tests import (  # noqa: E402
    ApiClient,
    PASSWORD,
    application_payload,
    free_port,
    login,
    signup,
    start_server,
    stop_server,
)
from generate_test_cases import PROFILES  # noqa: E402


def write_file(folder: Path, name: str, content: bytes) -> Path:
    path = folder / name
    path.write_bytes(content)
    return path


def run() -> int:
    with tempfile.TemporaryDirectory(prefix="loandocverify-upload-") as temp:
        data_dir = Path(temp) / "data"
        port = free_port()
        process = start_server(data_dir, port)
        try:
            applicant = ApiClient(port)
            profile = next(item for item in PROFILES if item["slug"] == "Karthik_Sharma")
            signup(applicant, profile["name"], profile["email"], "applicant")
            application = applicant.ok("POST", "/api/applications", application_payload(profile))
            app_id = application["id"]

            fixture = Path(temp) / "fixtures"
            fixture.mkdir()
            pdf = write_file(fixture, "PAN.pdf", (ROOT / "LoanDocVerify_PDF_Samples" / "Successful_Applications" / "Karthik_Sharma" / "PAN.pdf").read_bytes())
            txt = write_file(fixture, "Employment_Proof.txt", b"Employment Proof\nEmployee: Karthik Sharma\nEmployer: Northstar Analytics Pvt Ltd\n")
            csv_file = write_file(fixture, "Bank_Statement.csv", b"Field,Value\nAccount Holder Name,Karthik Sharma\nStatement Period,01 January 2026 to 30 June 2026\nSalary Credit January 2026,INR 82000\n")
            salary_files = [
                write_file(fixture, f"Salary_Slip_{index}.pdf", (ROOT / "LoanDocVerify_PDF_Samples" / "Successful_Applications" / "Karthik_Sharma" / f"Salary_Slip_{index}.pdf").read_bytes())
                for index in range(1, 4)
            ]
            unsupported = write_file(fixture, "PAN.exe", b"not a supported document")
            empty = write_file(fixture, "Empty.pdf", b"")
            oversized = write_file(fixture, "Oversized.pdf", b"x" * (10 * 1024 * 1024 + 1))

            upload = applicant.ok("POST", f"/api/applications/{app_id}/documents", files=[pdf, txt, csv_file, *salary_files])
            assert len(upload["uploaded"]) == 6
            assert [item["quality"] for item in upload["uploaded"]] == ["Readable"] * 6

            status, _ = applicant.request("POST", f"/api/applications/{app_id}/documents", files=[unsupported])
            assert status == 415
            status, _ = applicant.request("POST", f"/api/applications/{app_id}/documents", files=[empty])
            assert status == 400
            status, _ = applicant.request("POST", f"/api/applications/{app_id}/documents", files=[oversized])
            assert status == 413
            status, _ = applicant.request("POST", f"/api/applications/{app_id}/documents")
            assert status == 400

            before = applicant.ok("GET", f"/api/applications/{app_id}")["documents"]
            assert len(before) == 6
            assert not any(item["file_name"] == "PAN.exe" for item in before)

            replacement = write_file(
                fixture,
                "PAN_Replacement.pdf",
                (ROOT / "LoanDocVerify_PDF_Samples" / "Successful_Applications" / "Karthik_Sharma" / "Bank_Statement.pdf").read_bytes(),
            )
            replacement_upload = applicant.ok("POST", f"/api/applications/{app_id}/documents", files=[replacement])
            assert replacement_upload["uploaded"][0]["quality"] == "Readable"
            current = applicant.ok("GET", f"/api/applications/{app_id}")["documents"]
            replacement_doc = next(item for item in current if item["file_name"] == "PAN_Replacement.pdf")
            applicant.ok("DELETE", f"/api/documents/{replacement_doc['id']}")
            current = applicant.ok("GET", f"/api/applications/{app_id}")["documents"]
            assert not any(item["file_name"] == "PAN_Replacement.pdf" for item in current)

            officer = ApiClient(port)
            officer_email = "upload.officer@example.test"
            signup(officer, "Upload Officer", officer_email, "officer")
            officer.ok("POST", "/api/application-invites/accept", {"code": application["invitation_code"]})
            officer_case = officer.ok("GET", f"/api/applications/{app_id}")
            assert len(officer_case["documents"]) == 6
            file_name = officer_case["documents"][0]["storage_path"].split("/")[-1]
            with officer.opener.open(f"http://127.0.0.1:{port}/files/{file_name}", timeout=15) as response:
                assert response.status == 200

            stop_server(process)
            process = start_server(data_dir, port)
            login(applicant, profile["email"])
            restarted = applicant.ok("GET", f"/api/applications/{app_id}")
            assert len(restarted["documents"]) == 6

            connection = sqlite3.connect(data_dir / "loandocverify.sqlite3")
            try:
                assert connection.execute("SELECT COUNT(*) FROM documents WHERE application_id=?", (app_id,)).fetchone()[0] == 6
            finally:
                connection.close()

            for loan_type in ("Education Loan", "Home Loan"):
                payload = application_payload(profile)
                payload["loan_type"] = loan_type
                other_application = applicant.ok("POST", "/api/applications", payload)
                other_upload = applicant.ok(
                    "POST",
                    f"/api/applications/{other_application['id']}/documents",
                    files=[pdf],
                )
                assert other_upload["uploaded"][0]["quality"] == "Readable"
        finally:
            stop_server(process)
    print("PASS: PDF/TXT/CSV upload, validation, replace/remove, officer access and restart persistence")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
