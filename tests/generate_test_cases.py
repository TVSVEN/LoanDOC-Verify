from __future__ import annotations

import os
import shutil
import zipfile
from pathlib import Path

from reportlab import __file__ as reportlab_file
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT = ROOT / "LoanDocVerify_Test_Cases"
WARNING = "SYNTHETIC TEST DOCUMENT – NOT VALID FOR REAL LOAN APPLICATIONS"


PROFILES = [
    {
        "slug": "Karthik_Sharma", "name": "Karthik Sharma", "dob": "1992-08-12", "gender": "Male",
        "email": "karthik.sharma@example.test", "phone": "+91 90000 11001", "address": "14 Lake View Road, Bengaluru 560001",
        "employment_type": "Salaried", "employer": "Northstar Analytics Pvt Ltd", "designation": "Senior Analyst",
        "joining_date": "2021-05-15", "gross_salary": 95000, "net_salary": 82000, "annual_income": 984000,
        "loan_amount": 750000, "tenure": 48, "purpose": "Home renovation",
        "pan": "KARTS1234H", "identity_number": "XXXX XXXX 1101", "expected": "PASS",
    },
    {
        "slug": "Arjun_Mehta", "name": "Arjun Mehta", "dob": "1990-11-03", "gender": "Male",
        "email": "arjun.mehta@example.test", "phone": "+91 90000 11002", "address": "22 Orchid Avenue, Pune 411001",
        "employment_type": "Salaried", "employer": "BluePeak Technologies", "designation": "Product Manager",
        "joining_date": "2019-08-19", "gross_salary": 120000, "net_salary": 103000, "annual_income": 1236000,
        "loan_amount": 1200000, "tenure": 60, "purpose": "Higher education",
        "pan": "ARJUM5678P", "identity_number": "XXXX XXXX 1102", "expected": "PASS",
    },
    {
        "slug": "Rahul_Verma", "name": "Rahul Verma", "dob": "1995-04-27", "gender": "Male",
        "email": "rahul.verma@example.test", "phone": "+91 90000 11003", "address": "7 Green Park, Jaipur 302001",
        "employment_type": "Salaried", "employer": "Cedar Labs India", "designation": "Software Engineer",
        "joining_date": "2022-02-07", "gross_salary": 78000, "net_salary": 68000, "annual_income": 816000,
        "loan_amount": 600000, "tenure": 36, "purpose": "Medical expenses",
        "pan": "RAHUV9012K", "identity_number": "XXXX XXXX 1103", "expected": "PASS",
    },
    {
        "slug": "Aditya_Rao", "name": "Aditya Rao", "dob": "1989-09-19", "gender": "Male",
        "email": "aditya.rao@example.test", "phone": "+91 90000 11004", "address": "31 River Side, Hyderabad 500001",
        "employment_type": "Salaried", "employer": "Orion Retail Solutions", "designation": "Regional Sales Lead",
        "joining_date": "2018-06-11", "gross_salary": 145000, "net_salary": 124000, "annual_income": 1488000,
        "loan_amount": 1500000, "tenure": 60, "purpose": "Vehicle purchase",
        "pan": "ADITY3456R", "identity_number": "XXXX XXXX 1104", "expected": "PASS",
    },
    {
        "slug": "Vikram_Iyer", "name": "Vikram Iyer", "dob": "1993-01-08", "gender": "Male",
        "email": "vikram.iyer@example.test", "phone": "+91 90000 11005", "address": "9 Temple Street, Chennai 600001",
        "employment_type": "Salaried", "employer": "Greenfield Infra", "designation": "Project Coordinator",
        "joining_date": "2020-10-05", "gross_salary": 105000, "net_salary": 90000, "annual_income": 1080000,
        "loan_amount": 900000, "tenure": 48, "purpose": "Home purchase",
        "pan": "VIKRI7890Y", "identity_number": "XXXX XXXX 1105", "expected": "PASS",
    },
    {
        "slug": "Thejas", "name": "Thejas", "dob": "1998-03-10", "gender": "Male",
        "email": "thejas@example.test", "phone": "+91 90000 11006", "address": "44 Sample Street, Bengaluru 560002",
        "employment_type": "Salaried", "employer": "Northstar Analytics Pvt Ltd", "designation": "Application Analyst",
        "joining_date": "2022-06-20", "gross_salary": 88000, "net_salary": 76000, "annual_income": 912000,
        "loan_amount": 700000, "tenure": 48, "purpose": "Home renovation",
        "pan": "THEJA1234S", "identity_number": "XXXX XXXX 1106", "expected": "PASS",
    },
    {
        "slug": "Rohan_Gupta", "name": "Rohan Gupta", "dob": "1992-02-02", "gender": "Male",
        "email": "rohan.gupta@example.test", "phone": "+91 90000 12001", "address": "18 Central Road, Lucknow 226001",
        "employment_type": "Salaried", "employer": "Sunrise Foods", "designation": "Operations Executive",
        "joining_date": "2021-01-18", "gross_salary": 85000, "net_salary": 73000, "annual_income": 876000,
        "loan_amount": 650000, "tenure": 36, "purpose": "Business expansion",
        "pan": "ROHAG2345N", "identity_number": "XXXX XXXX 1201", "expected": "IDENTITY_NAME_AND_DOB_MISMATCH",
        "identity_name": "Rohan Malhotra", "identity_dob": "1991-01-01",
    },
    {
        "slug": "Siddharth_Nair", "name": "Siddharth Nair", "dob": "1987-12-14", "gender": "Male",
        "email": "siddharth.nair@example.test", "phone": "+91 90000 12002", "address": "45 Coastline Road, Kochi 682001",
        "employment_type": "Salaried", "employer": "Harbor Logistics", "designation": "Finance Manager",
        "joining_date": "2017-03-27", "gross_salary": 110000, "net_salary": 82000, "declared_income": 95000, "annual_income": 984000,
        "loan_amount": 1100000, "tenure": 60, "purpose": "Debt consolidation",
        "pan": "SIDDN6789J", "identity_number": "XXXX XXXX 1202", "expected": "DECLARED_INCOME_MISMATCH",
    },
    {
        "slug": "Akash_Patel", "name": "Akash Patel", "dob": "1994-06-24", "gender": "Male",
        "email": "akash.patel@example.test", "phone": "+91 90000 12003", "address": "3 Market Square, Ahmedabad 380001",
        "employment_type": "Salaried", "employer": "Silverline Consulting", "designation": "Business Analyst",
        "joining_date": "2020-07-13", "gross_salary": 80000, "net_salary": 70000, "annual_income": 840000,
        "loan_amount": 700000, "tenure": 48, "purpose": "Wedding expenses",
        "pan": "AKASH0123T", "identity_number": "XXXX XXXX 1203", "expected": "BANK_CREDIT_MISMATCH",
        "bank_credit": 62000,
    },
    {
        "slug": "Varun_Reddy", "name": "Varun Reddy", "dob": "1991-07-09", "gender": "Male",
        "email": "varun.reddy@example.test", "phone": "+91 90000 12004", "address": "28 Hill View Colony, Hyderabad 500002",
        "employment_type": "Salaried", "employer": "BluePeak Technologies", "designation": "Engineering Lead",
        "joining_date": "2016-09-01", "gross_salary": 130000, "net_salary": 112000, "annual_income": 1344000,
        "loan_amount": 1300000, "tenure": 60, "purpose": "Home renovation",
        "pan": "VARUR4567M", "identity_number": "XXXX XXXX 1204", "expected": "EMPLOYER_MISMATCH",
        "document_employer": "Greenfield Infra",
    },
    {
        "slug": "Nikhil_Joshi", "name": "Nikhil Joshi", "dob": "1988-10-30", "gender": "Male",
        "email": "nikhil.joshi@example.test", "phone": "+91 90000 12005", "address": "10 Garden Lane, Delhi 110001",
        "employment_type": "Salaried", "employer": "Pioneer Manufacturing", "designation": "Plant Supervisor",
        "joining_date": "2015-04-20", "gross_salary": 100000, "net_salary": 86000, "annual_income": 1032000,
        "loan_amount": 950000, "tenure": 48, "purpose": "Family support",
        "pan": "NIKHJ8901C", "identity_number": "XXXX XXXX 1205", "expected": "SHORT_COVERAGE_AND_DUPLICATE",
    },
]


def date_label(value: str) -> str:
    from datetime import datetime
    return datetime.strptime(value, "%Y-%m-%d").strftime("%d-%b-%Y")


def document_lines(profile: dict, kind: str) -> list[str]:
    name = profile["name"]
    employer = profile.get("document_employer", profile["employer"])
    identity_name = profile.get("identity_name", name)
    identity_dob = profile.get("identity_dob", profile["dob"])
    lines = [WARNING]
    if kind == "PAN":
        lines += ["PAN Test Document", f"Full Name: {name}", f"Date of Birth: {date_label(profile['dob'])}", f"PAN Number: {profile['pan']}"]
    elif kind == "Identity":
        lines += ["Identity Proof Test Document", f"Full Name: {identity_name}", f"Date of Birth: {date_label(identity_dob)}", f"Identity Proof Number: {profile['identity_number']}"]
    elif kind.startswith("Salary"):
        month = kind.split("_", 1)[1]
        lines += ["Salary Slip Test Document", f"Employee Name: {name}", f"Employer Name: {employer}", f"Salary Month: {month}", f"Gross Salary: INR {profile['gross_salary']:,.0f}", f"Net Salary: INR {profile['net_salary']:,.0f}"]
    elif kind == "Bank":
        lines += ["Bank Statement Test Document", f"Account Holder Name: {name}", "Bank Name: Synthetic Example Bank"]
        if profile["slug"] == "Nikhil_Joshi":
            lines += ["Statement Period: 01 January 2026 to 31 March 2026"]
            months = ["January", "February", "March"]
        else:
            lines += ["Statement Period: 01 January 2026 to 30 June 2026"]
            months = ["January", "February", "March", "April", "May", "June"]
        credit = profile.get("bank_credit", profile["net_salary"])
        lines += [f"Salary Credit {month} 2026: INR {credit:,.0f}" for month in months]
    elif kind == "Employment":
        lines += ["Employment Proof Test Document", f"Employee Name: {name}", f"Employer Name: {employer}", f"Employment Type: {profile['employment_type']}", f"Designation: {profile['designation']}", f"Joining Date: {date_label(profile['joining_date'])}", "Employment Status: Active"]
    return lines


def write_pdf(path: Path, lines: list[str]) -> None:
    candidates = [
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arial.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path(reportlab_file).parent / "fonts" / "Vera.ttf",
    ]
    font_path = next((item for item in candidates if item.exists()), candidates[-1])
    if "Synthetic" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Synthetic", str(font_path)))
    page = canvas.Canvas(str(path), pagesize=(612, 792))
    page.setFont("Synthetic", 10)
    y = 750
    for line in lines:
        page.drawString(54, y, line)
        y -= 24
    page.save()


def write_txt(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def details_text(profile: dict) -> str:
    values = [
        ("Full name", profile["name"]), ("Date of birth", profile["dob"]), ("Gender", profile["gender"]),
        ("Email address", profile["email"]), ("Mobile number", profile["phone"]), ("Residential address", profile["address"]),
        ("Employment type", profile["employment_type"]), ("Employer name", profile["employer"]),
        ("Designation", profile["designation"]), ("Employment joining date", profile["joining_date"]),
        ("Monthly gross salary", profile["gross_salary"]), ("Monthly net salary", profile["net_salary"]),
        ("Declared monthly income", profile.get("declared_income", profile["net_salary"])),
        ("Annual income", profile["annual_income"]), ("Requested loan amount", profile["loan_amount"]),
        ("Loan tenure (months)", profile["tenure"]), ("Loan purpose", profile["purpose"]),
        ("PAN identifier", profile["pan"]), ("Identity proof identifier", profile["identity_number"]),
    ]
    return "\n".join(f"{label}: {value}" for label, value in values) + "\n"


def expected_text(profile: dict) -> str:
    if profile["expected"] == "PASS":
        return "Expected status: Verified\nSandbox approval recommendation: Eligible for approval, subject to lending criteria\nAll applicable verification checks: Pass\n"
    reasons = {
        "IDENTITY_NAME_AND_DOB_MISMATCH": "Identity name match: Needs attention\nDate of birth match: Needs attention",
        "DECLARED_INCOME_MISMATCH": "Declared vs payslip income: Needs attention",
        "BANK_CREDIT_MISMATCH": "Payslip vs bank credits: Needs attention",
        "EMPLOYER_MISMATCH": "Employer consistency: Needs attention",
        "SHORT_COVERAGE_AND_DUPLICATE": "Bank statement coverage: Needs attention\nDuplicate file check: Needs attention",
    }
    return f"Expected status: Verification failed\nSandbox approval recommendation: Rejection or escalation according to lending policy\n{reasons[profile['expected']]}\n"


def create_package(profile: dict) -> None:
    folder = TEST_ROOT / ("Successful_Applications" if profile["expected"] == "PASS" else "Unsuccessful_Applications") / profile["slug"]
    folder.mkdir(parents=True, exist_ok=True)
    kinds = ["PAN", "Identity", "Salary_January 2026", "Salary_February 2026", "Salary_March 2026", "Bank", "Employment"]
    filenames = ["PAN", "Identity_Proof", "Salary_Slip_1", "Salary_Slip_2", "Salary_Slip_3", "Bank_Statement", "Employment_Proof"]
    generated = {}
    for kind, filename in zip(kinds, filenames):
        lines = document_lines(profile, kind)
        pdf = folder / f"{filename}.pdf"
        txt = folder / f"{filename}.txt"
        write_pdf(pdf, lines)
        write_txt(txt, lines)
        generated[filename] = (pdf, txt)
    if profile["slug"] == "Nikhil_Joshi":
        shutil.copyfile(generated["Salary_Slip_2"][0], generated["Salary_Slip_3"][0])
        shutil.copyfile(generated["Salary_Slip_2"][1], generated["Salary_Slip_3"][1])
    (folder / "Applicant_Details.txt").write_text(details_text(profile), encoding="utf-8")
    (folder / "Expected_Verification_Results.txt").write_text(expected_text(profile), encoding="utf-8")
    (folder / "Actual_Verification_Results.txt").write_text("Pending execution of the isolated test environment.\n", encoding="utf-8")
    if profile["slug"] == "Thejas":
        (folder / "Sample_Document_List.txt").write_text(
            "Synthetic sample documents for Thejas\n\n"
            "1. PAN.pdf / PAN.txt\n"
            "2. Identity_Proof.pdf / Identity_Proof.txt\n"
            "3. Salary_Slip_1.pdf / Salary_Slip_1.txt\n"
            "4. Salary_Slip_2.pdf / Salary_Slip_2.txt\n"
            "5. Salary_Slip_3.pdf / Salary_Slip_3.txt\n"
            "6. Bank_Statement.pdf / Bank_Statement.txt\n"
            "7. Employment_Proof.pdf / Employment_Proof.txt\n\n"
            "All files are synthetic demonstration records and are not valid for real loan applications.\n",
            encoding="utf-8",
        )
    if profile["expected"] != "PASS":
        discrepancy = {
            "IDENTITY_NAME_AND_DOB_MISMATCH": "The identity proof intentionally uses Rohan Malhotra and 1991-01-01; the application and PAN use Rohan Gupta and 1992-02-02.",
            "DECLARED_INCOME_MISMATCH": "The application declares INR 95,000 monthly net income, while all salary slips show INR 82,000.",
            "BANK_CREDIT_MISMATCH": "The salary slips show INR 70,000 net salary, while bank statement credits show INR 62,000.",
            "EMPLOYER_MISMATCH": "The application and PAN identity use BluePeak Technologies, while salary slips and employment proof use Greenfield Infra.",
            "SHORT_COVERAGE_AND_DUPLICATE": "The bank statement covers January-March 2026 only, and Salary Slip 3 is byte-for-byte identical to Salary Slip 2.",
        }[profile["expected"]]
        (folder / "Intentional_Discrepancy.txt").write_text(discrepancy + "\n", encoding="utf-8")


def create_readme() -> None:
    (TEST_ROOT / "README.md").write_text(
        "# LoanDocVerify Synthetic Test Cases\n\n"
        "These files are synthetic demonstration records only. They are not valid for real loan applications.\n\n"
        "Each applicant folder contains seven machine-readable PDF documents, matching TXT debug copies, applicant details, expected results, actual results, and intentional discrepancy notes for unsuccessful cases.\n\n"
        "Run `python tests/generate_test_cases.py` to regenerate fixtures and `python tests/run_e2e_tests.py` to execute the isolated server workflow.\n",
        encoding="utf-8",
    )


def create_zip() -> None:
    zip_path = ROOT / "LoanDocVerify_Test_Cases.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in TEST_ROOT.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(ROOT))


def main() -> None:
    TEST_ROOT.mkdir(parents=True, exist_ok=True)
    for profile in PROFILES:
        create_package(profile)
    create_readme()
    (TEST_ROOT / "TEST_RESULTS.md").write_text("# Test Results\n\nPending execution.\n", encoding="utf-8")
    create_zip()
    print(f"Generated {len(PROFILES)} applicant packages in {TEST_ROOT}")


if __name__ == "__main__":
    main()
