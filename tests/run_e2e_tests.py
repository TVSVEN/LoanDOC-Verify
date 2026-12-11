from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar
from pathlib import Path

from generate_test_cases import PROFILES, ROOT, TEST_ROOT, create_zip

sys.path.insert(0, str(ROOT))
import app


PASSWORD = "TestPassword123!"
PDF_ROOT = ROOT / "LoanDocVerify_PDF_Samples"


class ApiClient:
    def __init__(self, port: int):
        self.base = f"http://127.0.0.1:{port}"
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def request(self, method: str, path: str, payload=None, files=None):
        headers = {}
        body = None
        if files:
            boundary = f"----LDV{uuid.uuid4().hex}"
            chunks = []
            for file_path in files:
                raw = file_path.read_bytes()
                chunks.extend([
                    f"--{boundary}\r\n".encode(),
                    f'Content-Disposition: form-data; name="files"; filename="{file_path.name}"\r\n'.encode(),
                    f"Content-Type: application/octet-stream\r\n\r\n".encode(),
                    raw,
                    b"\r\n",
                ])
            chunks.append(f"--{boundary}--\r\n".encode())
            body = b"".join(chunks)
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=15) as response:
                status = response.status
                raw = response.read()
        except urllib.error.HTTPError as error:
            status = error.code
            raw = error.read()
        content_type = "application/json"
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = raw.decode("utf-8", "ignore")
        return status, parsed

    def ok(self, method: str, path: str, payload=None, files=None):
        status, data = self.request(method, path, payload, files)
        if status < 200 or status >= 300:
            raise AssertionError(f"{method} {path} returned {status}: {data}")
        return data


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_server(data_dir: Path, port: int) -> subprocess.Popen:
    env = os.environ.copy()
    env.update({"DATA_DIR": str(data_dir), "HOST": "127.0.0.1", "PORT": str(port), "LDV_NO_BROWSER": "1"})
    process = subprocess.Popen(
        [str(Path(os.environ.get("PYTHON", ROOT / ".venv" / "Scripts" / "python.exe")),), str(ROOT / "app.py")],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    deadline = time.time() + 20
    while time.time() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise AssertionError(f"Server exited during startup:\n{output}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=1) as response:
                if response.status == 200:
                    return process
        except Exception:
            time.sleep(0.2)
    process.terminate()
    raise AssertionError("Server did not become healthy.")


def stop_server(process: subprocess.Popen) -> None:
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=5)


def signup(client: ApiClient, name: str, email: str, role: str):
    return client.ok("POST", "/api/auth/signup", {"name": name, "email": email, "password": PASSWORD, "role": role})


def login(client: ApiClient, email: str):
    return client.ok("POST", "/api/auth/login", {"email": email, "password": PASSWORD, "remember": True})


def application_payload(profile: dict) -> dict:
    return {
        "applicant_name": profile["name"],
        "dob": profile["dob"],
        "phone": profile["phone"],
        "email": profile["email"],
        "loan_type": "Personal Loan",
        "requested_amount": profile["loan_amount"],
        "declared_income": profile.get("declared_income", profile["net_salary"]),
        "employer": profile["employer"],
        "employment_type": profile["employment_type"],
        "purpose": profile["purpose"],
    }


def folder_for(profile: dict) -> Path:
    category = "Successful_Applications" if profile["expected"] == "PASS" else "Unsuccessful_Applications"
    return PDF_ROOT / category / profile["slug"]


def result_folder_for(profile: dict) -> Path:
    category = "Successful_Applications" if profile["expected"] == "PASS" else "Unsuccessful_Applications"
    return TEST_ROOT / category / profile["slug"]


def actual_text(profile: dict, app_id: str, code: str, verification: dict) -> str:
    checks = verification["checks"]
    lines = [
        f"Applicant: {profile['name']}",
        f"Application ID: {app_id}",
        f"Invitation code: {code}",
        f"Actual status: {verification['status']}",
        f"Sandbox approval recommendation: {verification['recommendation']}",
        "Actual verification checks:",
    ]
    lines += [f"- {check['check_type']}: {check['result']}" for check in checks]
    return "\n".join(lines) + "\n"


def expected_check_results(profile: dict) -> dict[str, str]:
    if profile["expected"] == "PASS":
        return {}
    mapping = {
        "IDENTITY_NAME_AND_DOB_MISMATCH": {"Identity name match": "Needs attention", "Date of birth match": "Needs attention"},
        "DECLARED_INCOME_MISMATCH": {"Declared vs payslip income": "Needs attention"},
        "BANK_CREDIT_MISMATCH": {"Payslip vs bank credits": "Needs attention"},
        "EMPLOYER_MISMATCH": {"Employer consistency": "Needs attention"},
        "SHORT_COVERAGE_AND_DUPLICATE": {"Bank statement coverage": "Needs attention", "Duplicate file check": "Needs attention"},
    }
    return mapping[profile["expected"]]


def assert_verification(profile: dict, verification: dict) -> list[str]:
    failures = []
    actual = {check["check_type"]: check["result"] for check in verification["checks"]}
    expected_status = "Verified" if profile["expected"] == "PASS" else "Verification failed"
    expected_recommendation = (
        "Eligible for approval, subject to lending criteria"
        if profile["expected"] == "PASS"
        else "Rejection or escalation according to lending policy"
    )
    if verification["status"] != expected_status:
        failures.append(f"status expected {expected_status}, got {verification['status']}")
    if verification["recommendation"] != expected_recommendation:
        failures.append(f"recommendation expected {expected_recommendation}, got {verification['recommendation']}")
    if profile["expected"] == "PASS":
        if any(result != "Pass" for result in actual.values()):
            failures.append("one or more successful checks did not pass")
    else:
        for check, result in expected_check_results(profile).items():
            if actual.get(check) != result:
                failures.append(f"{check} expected {result}, got {actual.get(check)}")
    return failures


def parser_checks() -> list[str]:
    tests = []
    txt = (
        "SYNTHETIC TEST DOCUMENT – NOT VALID FOR REAL LOAN APPLICATIONS\n"
        "Full Name = Karthik Sharma\n"
        "Date of Birth - 12-Aug-1992\n"
        "Employer Name | Northstar Analytics Pvt Ltd\n"
        "Monthly Gross Salary: INR 95,000\n"
        "Monthly Net Salary: Rs. 82,000/-\n"
        "Statement Period: 01 January 2026 to 30 June 2026\n"
        "Salary Credit January 2026: INR 82,000\n"
    ).encode("utf-8")
    extracted = app.extract(txt, "Flexible_Salary.txt", "Salary Slip")
    assert extracted["name"] == "Karthik Sharma"
    assert extracted["dob"] == "12-Aug-1992"
    assert extracted["employer"] == "Northstar Analytics Pvt Ltd"
    assert extracted["gross_salary"] == 95000
    assert extracted["net_salary"] == 82000
    assert extracted["statement_month_count"] == 6
    tests.append("TXT flexible labels and salary formats")

    csv_text = (
        "Field,Value\n"
        "Account Holder Name,Karthik Sharma\n"
        "Statement Period,01 January 2026 to 30 June 2026\n"
        "Salary Credit January 2026,INR 82,000\n"
    ).encode("utf-8")
    extracted = app.extract(csv_text, "Flexible_Bank.csv", "Bank Statement")
    assert extracted["account_holder"] == "Karthik Sharma"
    assert extracted["statement_month_count"] == 6
    assert extracted["salary_credits"][0]["amount"] == 82000
    tests.append("CSV key-value parsing")

    assert app.norm_date("12-Aug-1992") == "1992-08-12"
    assert app.names_match("Karthik S Sharma", "Karthik Sharma")
    assert app.entity_names_match("Northstar Analytics Pvt Ltd", "Northstar Analytics")
    tests.append("Date, name and employer normalization")

    missing = app.extract(b"", "Unreadable.pdf", "PAN")
    assert missing["text_available"] is False
    assert "machine-readable" in missing["extraction_error"]
    tests.append("Unreadable field explanation")
    return tests


def decision_matrix_checks() -> list[str]:
    tests = []
    pass_check = [{"check_type": "Identity name match", "result": "Pass"}]
    assert app.verification_decision(pass_check) == {
        "status": "Verified",
        "recommendation": "Eligible for approval, subject to lending criteria",
    }
    tests.append("All mandatory checks passed")

    unresolved = pass_check + [{"check_type": "Employer consistency", "result": "Unable to verify"}]
    assert app.verification_decision(unresolved)["status"] == "Partially verified"
    assert app.verification_decision(unresolved)["recommendation"] == "Manual review required"
    tests.append("Unable-to-verify check requires manual review")

    missing = [{"check_type": "Required documents", "result": "Needs attention", "evidence": {"required": {"PAN": 1}, "uploaded": {}}}]
    assert app.verification_decision(missing)["status"] == "Incomplete"
    assert app.verification_decision(missing)["recommendation"] == "Additional documents required"
    tests.append("Missing mandatory document is incomplete")

    critical = pass_check + [{"check_type": "Identity name match", "result": "Needs attention"}]
    assert app.verification_decision(critical)["status"] == "Verification failed"
    assert app.verification_decision(critical)["recommendation"] == "Rejection or escalation according to lending policy"
    tests.append("Confirmed critical discrepancy fails verification")

    warning = pass_check + [{"check_type": "Bank statement coverage", "result": "Needs attention"}]
    assert app.verification_decision(warning)["status"] == "Needs clarification"
    assert app.verification_decision(warning)["recommendation"] == "Manual review required"
    tests.append("Non-critical warning requires clarification")

    assert app.verification_decision([])["status"] == "Pending"
    assert app.verification_decision([])["recommendation"] == "Decision pending"
    tests.append("No verification checks remains pending")

    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("CREATE TABLE applications (id TEXT PRIMARY KEY, status TEXT NOT NULL)")
    connection.execute("CREATE TABLE checks (application_id TEXT, check_type TEXT, result TEXT, evidence_json TEXT)")
    connection.execute("INSERT INTO applications VALUES ('stale','Verified')")
    connection.execute("INSERT INTO checks VALUES ('stale','Employer consistency','Unable to verify','{}')")
    assert app.reconcile_application_decision(connection, "stale")["status"] == "Partially verified"
    assert connection.execute("SELECT status FROM applications WHERE id='stale'").fetchone()[0] == "Partially verified"
    connection.close()
    tests.append("Stale verified status is recalculated")
    return tests


def run() -> int:
    with tempfile.TemporaryDirectory(prefix="loandocverify-e2e-") as temp:
        data_dir = Path(temp) / "data"
        parser_tests = parser_checks()
        decision_tests = decision_matrix_checks()
        port = free_port()
        process = start_server(data_dir, port)
        invitation_tests = []
        results = []
        try:
            first_app = None
            first_code = None
            first_applicant = None
            for index, profile in enumerate(PROFILES):
                applicant = ApiClient(port)
                signup(applicant, profile["name"], profile["email"], "applicant")
                application = applicant.ok("POST", "/api/applications", application_payload(profile))
                app_id = application["id"]
                code = application["invitation_code"]
                if not code:
                    raise AssertionError(f"{profile['name']} application response omitted invitation_code")
                if index == 0:
                    first_app = app_id
                    first_code = code
                    first_applicant = applicant
                    invitation_tests.append("Code stored at application submission")

                folder = folder_for(profile)
                files = [
                    folder / "PAN.pdf",
                    folder / "Identity_Proof.pdf",
                    folder / "Salary_Slip_1.pdf",
                    folder / "Salary_Slip_2.pdf",
                    folder / "Salary_Slip_3.pdf",
                    folder / "Bank_Statement.pdf",
                    folder / "Employment_Proof.pdf",
                ]
                upload = applicant.ok("POST", f"/api/applications/{app_id}/documents", files=files)
                qualities = [item["quality"] for item in upload["uploaded"]]
                expected_qualities = ["Duplicate"] if profile["expected"] == "SHORT_COVERAGE_AND_DUPLICATE" else []
                if len(qualities) != 7 or (expected_qualities and qualities.count("Duplicate") != 1) or (not expected_qualities and any(item != "Readable" for item in qualities)):
                    raise AssertionError(f"{profile['name']} document upload status validation failed")
                dashboard = applicant.ok("GET", "/api/dashboard")
                if app_id not in {item["id"] for item in dashboard["applications"]}:
                    raise AssertionError(f"{profile['name']} application missing from applicant dashboard")
                if index == 0:
                    invitation_tests.append("Applicant dashboard refresh retains application")
                    invitation_tests.append("Document upload status validation")

                viewed = applicant.ok("GET", f"/api/applications/{app_id}")
                if viewed["invitation_code"] != code:
                    raise AssertionError(f"{profile['name']} stored code changed on applicant view")
                if index == 0:
                    invitation_tests.append("Applicant view returns stored code")
                shared = applicant.ok("POST", f"/api/applications/{app_id}/share-invite")
                if shared["code"] != code:
                    raise AssertionError(f"{profile['name']} share endpoint regenerated code")
                if index == 0:
                    invitation_tests.append("Share endpoint reuses stored code")

                applicant.ok("POST", "/api/auth/logout")
                login(applicant, profile["email"])
                viewed = applicant.ok("GET", f"/api/applications/{app_id}")
                if viewed["invitation_code"] != code:
                    raise AssertionError(f"{profile['name']} code changed after logout/login")
                if index == 0:
                    invitation_tests.append("Code remains after applicant logout/login")

                officer = ApiClient(port)
                officer_email = f"officer.{profile['slug'].lower()}@example.test"
                signup(officer, f"{profile['name']} Officer", officer_email, "officer")
                accepted = officer.ok("POST", "/api/application-invites/accept", {"code": f"  {code}  "})
                if accepted["application_id"] != app_id:
                    raise AssertionError(f"{profile['name']} officer accepted the wrong application")
                if index == 0:
                    invitation_tests.append("Whitespace-tolerant code paste")
                dashboard = officer.ok("GET", "/api/dashboard")
                if app_id not in {item["id"] for item in dashboard["applications"]}:
                    raise AssertionError(f"{profile['name']} application missing from officer dashboard")
                if index == 0:
                    invitation_tests.append("Officer dashboard refresh retains access")
                    invitation_tests.append("Different applicant and officer accounts")
                officer.ok("GET", f"/api/applications/{app_id}")
                verification = officer.ok("POST", f"/api/applications/{app_id}/verification/start")
                report = officer.ok("GET", f"/api/applications/{app_id}/verification/report")
                if report["application"]["id"] != app_id:
                    raise AssertionError(f"{profile['name']} verification report was for the wrong application")
                if report["application"]["recommendation"] != verification["recommendation"]:
                    raise AssertionError(f"{profile['name']} report recommendation contradicts verification")

                officer.ok("POST", "/api/auth/logout")
                login(officer, officer_email)
                dashboard = officer.ok("GET", "/api/dashboard")
                if app_id not in {item["id"] for item in dashboard["applications"]}:
                    raise AssertionError(f"{profile['name']} access was lost after officer logout/login")
                dashboard_app = next(item for item in dashboard["applications"] if item["id"] == app_id)
                if dashboard_app["status"] != verification["status"] or dashboard_app["recommendation"] != verification["recommendation"]:
                    raise AssertionError(f"{profile['name']} dashboard decision contradicts verification")
                if index == 0:
                    invitation_tests.append("Officer access retained after logout/login")

                case = officer.ok("GET", f"/api/applications/{app_id}")
                if case["status"] != verification["status"] or case["recommendation"] != verification["recommendation"]:
                    raise AssertionError(f"{profile['name']} application response contradicts verification")
                finding = case["checks"][0]
                decision = "Reviewed" if profile["expected"] == "PASS" else "Confirmed issue"
                officer.ok("POST", f"/api/applications/{app_id}/review/finding", {"finding_id": finding["id"], "decision": decision, "note": "Synthetic evidence reviewed."})
                if profile["expected"] != "PASS":
                    review = next(row for row in case["reviews"] if row["status"] == "Open")
                    officer.ok("POST", f"/api/admin/review-cases/{review['id']}/resolve", {"notes": "Manual review completed for synthetic discrepancy."})

                failures = assert_verification(profile, verification)
                (result_folder_for(profile) / "Actual_Verification_Results.txt").write_text(actual_text(profile, app_id, code, verification), encoding="utf-8")
                results.append({"profile": profile, "application_id": app_id, "code": code, "verification": verification, "failures": failures})

                if index == 0:
                    second = applicant.ok("POST", "/api/applications", application_payload(profile))
                    if second["invitation_code"] == code:
                        raise AssertionError("Separate applications for the same applicant received the same code")
                    second_upload = applicant.ok(
                        "POST",
                        f"/api/applications/{second['id']}/documents",
                        files=[folder / "PAN.pdf"],
                    )
                    if second_upload["uploaded"][0]["quality"] != "Readable":
                        raise AssertionError("Cross-application duplicate fixture was not readable")
                    officer.ok(
                        "POST",
                        "/api/application-invites/accept",
                        {"code": second["invitation_code"]},
                    )
                    second_verification = officer.ok("POST", f"/api/applications/{second['id']}/verification/start")
                    duplicate_check = next(
                        item for item in second_verification["checks"] if item["check_type"] == "Duplicate file check"
                    )
                    if duplicate_check["result"] != "Pass":
                        raise AssertionError("Identical PDF in another application was incorrectly treated as a duplicate")
                    invitation_tests.append("Separate applications receive separate codes")

            stop_server(process)
            process = start_server(data_dir, port)
            login(first_applicant, PROFILES[0]["email"])
            restarted = first_applicant.ok("GET", f"/api/applications/{first_app}")
            if restarted["invitation_code"] != first_code:
                raise AssertionError("Invitation code changed after server restart")
            invitation_tests.append("Code remains valid after server restart")

            applicant = ApiClient(port)
            signup(applicant, "Unauthorized Applicant", "unauthorized.applicant@example.test", "applicant")
            status, _ = applicant.request("POST", "/api/application-invites/accept", {"code": first_code})
            if status != 403:
                raise AssertionError("Applicant account accepted an officer invitation")
            invitation_tests.append("Unauthorized applicant access denied")

            officer = ApiClient(port)
            signup(officer, "Unauthorized Officer", "unauthorized.officer@example.test", "officer")
            status, _ = officer.request("POST", f"/api/applications/{first_app}/share-invite")
            if status != 403:
                raise AssertionError("Officer account created an applicant invitation")
            invitation_tests.append("Unauthorized officer code generation denied")

            failed = [result for result in results if result["failures"]]
            summary = [
                "# Test Results",
                "",
                f"Executed: {len(results)} applicants",
                f"Passed: {len(results) - len(failed)}",
                f"Failed: {len(failed)}",
                f"Invitation tests: {len(invitation_tests)}",
                f"Parser tests: {len(parser_tests)}",
                f"Decision tests: {len(decision_tests)}",
                "",
                "| Applicant | Expected | Actual | Result |",
                "| --- | --- | --- | --- |",
            ]
            for result in results:
                profile = result["profile"]
                expected = "Verified" if profile["expected"] == "PASS" else "Verification failed"
                actual = result["verification"]["status"]
                summary.append(f"| {profile['name']} | {expected} | {actual} | {'PASS' if not result['failures'] else 'FAIL'} |")
            summary += ["", "## Invitation code tests", ""]
            summary += [f"- PASS: {test}" for test in invitation_tests]
            summary += ["", "## Extraction parser tests", ""]
            summary += [f"- PASS: {test}" for test in parser_tests]
            summary += ["", "## Decision matrix tests", ""]
            summary += [f"- PASS: {test}" for test in decision_tests]
            (TEST_ROOT / "TEST_RESULTS.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
            create_zip()
            if failed:
                raise AssertionError("\n".join(f"{item['profile']['name']}: {', '.join(item['failures'])}" for item in failed))
            print(f"PASS: {len(results)} verification cases, {len(invitation_tests)} invitation checks, {len(parser_tests)} parser checks and {len(decision_tests)} decision checks")
            return 0
        finally:
            stop_server(process)


if __name__ == "__main__":
    raise SystemExit(run())
