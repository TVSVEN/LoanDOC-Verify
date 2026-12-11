# LoanDocVerify Fixes and Testing Report

## Execution summary

- Invitation code persistence and validation were fixed.
- Document extraction was expanded for flexible labels, separators, dates, currency formats, CSV files, statement ranges, name variations and employer normalization.
- Eleven isolated synthetic applicant packages were generated.
- A PDF-only package was generated for every sample name.
- The complete isolated server workflow was executed.
- Legacy database migration was tested.
- Final test result: **37 passed, 0 failed**.

## 1. Invitation code root cause

The previous implementation generated a new code for every `share-invite` request, stored only the SHA-256 hash in `application_invites`, and did not store the exact code value. The applicant UI therefore had no durable source for the code after a refresh, logout/login or server restart. The database also lacked a per-application uniqueness constraint, so an application could accumulate multiple invite rows.

The previous flow could work for a code copied immediately from the current modal, but it was not a persistent one-code-per-application design. It was especially fragile when the applicant revisited the application or the server restarted.

### Implemented fix

- A single invitation code is created when an application is submitted successfully.
- The exact code and its hash are stored against the application.
- `share-invite` returns the existing stored code instead of generating another code.
- The applicant application response includes the stored code only for the owning applicant.
- The applicant overview and application detail views display the stored code.
- A copy button copies the exact input value.
- Officer validation trims leading/trailing whitespace and removes accidental hyphens/spaces.
- `application_invites.application_id` is unique.
- `application_invites.code` is unique when populated.
- Existing `application_invites` rows are de-duplicated during startup.
- Existing legacy rows with no stored code are assigned one code once during the migration.
- Officer access remains in `application_access` after the code is accepted.

The migration cannot recover an old exact code from a hash-only legacy row. For those legacy rows, the migration creates one replacement code once and stores it. Future requests reuse that code.

## 2. Document extraction root causes

The previous extractor was a small set of exact regular expressions:

- It expected `Label: value` and did not support `=`, `-`, `|`, tabs or double spaces.
- It did not normalize underscores in uploaded filenames.
- Salary parsing expected a narrow `Net Salary: ₹...` shape and did not handle `INR`, `Rs.`, `/-`, gross/net labels or alternate separators.
- Bank credit parsing required a specific `Salary Credit Month YYYY: amount` pattern.
- Statement periods were extracted as text but never converted to start/end dates or month counts.
- Date parsing supported only a few formats.
- Applicant names used raw normalized containment, which did not handle middle initials.
- Employer matching used simple substring containment and did not remove legal suffixes.
- CSV files were treated as raw text, so key/value CSV rows were not converted to field labels.
- PDF extraction failures were silently converted to no text without a useful field-level explanation.

### Implemented fix

- Added flexible field extraction for full name, employee name, account holder, DOB, employer, gross salary, net salary and statement period.
- Added support for colon, equals, hyphen, slash, pipe, tabs and whitespace separators.
- Added currency parsing for `₹`, `Rs.`, `INR`, commas and `/-`.
- Added bank salary-credit extraction with month/year normalization.
- Added statement start/end date parsing and inclusive month-count calculation.
- Added date parsing for ISO, slash, dash, month-name and month-year formats.
- Added name normalization with first-name and middle-initial variation handling.
- Added employer normalization that removes common legal suffixes.
- Added CSV key/value and header-row conversion.
- Added filename normalization for underscores and hyphens.
- Added explicit `extraction_error` for unreadable PDF/text input.
- Verification explanations now identify missing/unreadable name, DOB, employer, salary, bank credit or statement evidence.
- Bank coverage now uses parsed statement month count and observed salary-credit months.

## 2A. Overall status and recommendation root cause

The backend's `verify()` function calculated the status using only `"Needs attention"` checks:

```python
status='Incomplete' if missing else ('Needs clarification' if findings or old_review_case else 'Verified')
```

This ignored `"Unable to verify"` results. It also allowed an old open review case to influence status and did not calculate or return a final recommendation.

Consequences:

- Applications with mandatory unresolved checks could be marked `Verified`.
- The frontend had no backend recommendation field to display.
- Dashboard, application response and report could show inconsistent outcomes.
- Rerunning verification could retain stale status behavior.

### Implemented decision fix

- Added one `verification_decision()` function used by verification runs and existing application reads.
- Added `reconcile_application_decision()` so existing applications are recalculated from persisted checks.
- Status and recommendation now derive from actual check results.
- `"Unable to verify"` produces `Partially verified / Manual review required`.
- Missing mandatory documents produce `Incomplete / Additional documents required`.
- Confirmed critical discrepancies produce `Verification failed / Rejection or escalation according to lending policy`.
- Non-critical warnings produce `Needs clarification / Manual review required`.
- No checks produce `Pending / Decision pending`.
- Dashboard, application response, report PDF and frontend now expose the same recommendation.
- Old `Verified` status with unresolved checks is recalculated when the application is read.
- Unreadable evidence now produces `Unable to verify`, rather than a confirmed discrepancy.
- A payslip/bank comparison cannot pass when one side lacks readable evidence.
- PAN format is now `Unable to verify` if a PAN document exists but no PAN value was extracted.

## 3. Database changes

Database schema:

- `application_invites.code TEXT`
- Unique index `idx_application_invites_application` on `application_id`
- Partial unique index `idx_application_invites_code` on `code`

Startup migration:

- Adds `code` to legacy `application_invites` tables.
- Removes duplicate invite rows for the same application, retaining the latest row.
- Creates the per-application and per-code indexes.
- Existing legacy rows are assigned a code when `ensure_invitation` is called.

The migration was tested with a legacy table containing:

- No `code` column.
- Two invite rows for the same application.
- A legacy application and user.

Result: the migration added the column, removed the duplicate, created both indexes and backfilled one valid code.

## 4. Modified files

- `app.py`
  - Persistent invitation-code helper.
  - Application submission code creation.
  - Owner-only code response.
  - Flexible extraction and date parsing.
  - Name/employer normalization.
  - Improved verification explanations and coverage.
- `database/schema.sql`
  - Persistent code column and unique indexes.
- `frontend/app.js`
  - Stored-code display.
  - Exact copy action.
  - Stored-code reuse in the applicant UI.
- `tests/generate_test_cases.py`
  - Ten applicant profile and fixture generator.
- `tests/run_e2e_tests.py`
  - Isolated server workflow, parser checks, decision matrix and stale-status reconciliation.
- `tests/test_migration.py`
  - Legacy database migration test.
- `LoanDocVerify_Test_Cases/`
  - Generated applicant packages.
- `LoanDocVerify_Test_Cases.zip`

PDF-only deliverable:

- `LoanDocVerify_PDF_Samples/`
- `LoanDocVerify_PDF_Samples.zip`

The PDF-only deliverable contains exactly 77 PDFs: seven documents for each of the eleven sample names. It contains no TXT files or other supporting files.
  - Complete test-case archive.
- `FIXES_AND_TESTING_REPORT.md`
  - This report.

## 5. Synthetic test packages

Location:

- `LoanDocVerify_Test_Cases/Successful_Applications/`
- `LoanDocVerify_Test_Cases/Unsuccessful_Applications/`
- `LoanDocVerify_Test_Cases.zip`

Each applicant folder contains:

- Seven machine-readable PDF documents.
- Seven matching TXT debug copies.
- `Applicant_Details.txt`
- `Expected_Verification_Results.txt`
- `Actual_Verification_Results.txt`
- An intentional discrepancy explanation for unsuccessful applicants.

The generated documents contain the exact synthetic warning:

`SYNTHETIC TEST DOCUMENT – NOT VALID FOR REAL LOAN APPLICATIONS`

## 6. Verification test results

The isolated test server used a temporary `DATA_DIR`, separate accounts and a separate SQLite database.

| Applicant | Expected | Actual | Result |
| --- | --- | --- | --- |
| Karthik Sharma | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Arjun Mehta | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Rahul Verma | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Aditya Rao | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Vikram Iyer | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Thejas | Verified / Eligible for approval | Verified / Eligible for approval | PASS |
| Rohan Gupta | Verification failed / Rejection or escalation | Verification failed / Rejection or escalation | PASS |
| Siddharth Nair | Verification failed / Rejection or escalation | Verification failed / Rejection or escalation | PASS |
| Akash Patel | Verification failed / Rejection or escalation | Verification failed / Rejection or escalation | PASS |
| Varun Reddy | Verification failed / Rejection or escalation | Verification failed / Rejection or escalation | PASS |
| Nikhil Joshi | Verification failed / Rejection or escalation | Verification failed / Rejection or escalation | PASS |

Thejas PDF-only package:

- The seven PDF files in `LoanDocVerify_PDF_Samples/Successful_Applications/Thejas/` were uploaded to an isolated synthetic Thejas account.
- All applicable verification checks passed.
- The actual status was `Verified`.
- The sandbox approval recommendation was `Eligible for approval, subject to lending criteria`.
- The local database did not contain an existing account named Thejas, so no existing production record was modified.

## 12A. Live deployed verification

The live deployment at `https://loandocverify.onrender.com/` was tested after the approved GitHub push and Render auto-deploy.

All-pass Thejas test:

- Seven PDF-only Thejas documents were uploaded.
- All 10 checks returned `Pass`.
- Application status: `Verified`.
- Recommendation: `Eligible for approval, subject to lending criteria`.
- Applicant and officer application responses returned the same status and recommendation.

Unresolved-evidence test:

- Thejas PDFs were uploaded to an application with missing employer and declared-income evidence.
- Employer consistency and Declared vs payslip income returned `Unable to verify`.
- Duplicate file check returned `Pass`.
- Application status: `Partially verified`.
- Recommendation: `Manual review required`.
- Applicant and officer responses agreed.

Critical-discrepancy test:

- Rohan Gupta PDFs were uploaded with the application profile.
- Identity name match and Date of birth match returned `Needs attention`.
- Application status: `Verification failed`.
- Recommendation: `Rejection or escalation according to lending policy`.
- Applicant and officer responses agreed.

This confirms that the live deployment no longer produces a misleading `Verified`/approval outcome for unresolved checks.

Individual unsuccessful findings:

- Rohan Gupta: identity name mismatch and DOB mismatch detected.
- Siddharth Nair: declared income vs payslip income mismatch detected.
- Akash Patel: payslip net salary vs bank credit mismatch detected.
- Varun Reddy: employer mismatch detected.
- Nikhil Joshi: three-month statement coverage and duplicate file detected.

Decision matrix:

- All mandatory checks passed: `Verified / Eligible for approval, subject to lending criteria`.
- One mandatory check unable: `Partially verified / Manual review required`.
- Missing mandatory document: `Incomplete / Additional documents required`.
- Confirmed critical discrepancy: `Verification failed / Rejection or escalation according to lending policy`.
- Non-critical warning: `Needs clarification / Manual review required`.
- No checks: `Pending / Decision pending`.
- Stale `Verified` status with an unresolved check: recalculated to `Partially verified`.

## 7. Invitation code test results

The following 14 checks passed:

- Code stored at application submission.
- Applicant dashboard refresh retains the application.
- Document upload status validation.
- Applicant view returns the stored code.
- Share endpoint reuses the stored code.
- Code remains after applicant logout/login.
- Whitespace-tolerant code paste.
- Officer dashboard refresh retains access.
- Different applicant and officer accounts.
- Officer access retained after logout/login.
- Separate applications for the same applicant receive separate codes.
- Code remains valid after server restart.
- Unauthorized applicant access denied.
- Unauthorized officer code generation denied.

## 7A. End-to-end workflow coverage

The isolated server test executed:

- Applicant registration and login.
- Personal, loan, employment and income detail submission.
- Seven-document upload and document status validation.
- Application submission and invitation-code generation.
- Applicant dashboard refresh, logout and login.
- Loan officer registration and login.
- Invitation-code acceptance with leading/trailing whitespace.
- Application retrieval and officer dashboard refresh.
- Verification start and report generation.
- Human finding assessment and review-case resolution.
- Officer access retention after logout/login.
- Server restart and code reuse.
- Multiple applications for the same applicant.
- Separate applicant and officer accounts.

## 8. Parser and migration test results

Parser checks passed:

- TXT flexible labels and salary formats.
- CSV key/value parsing.
- Date, name and employer normalization.
- Unreadable field explanation.

Migration check passed:

- Legacy invite migration and code backfill.

## 9. Test counts

- Verification cases: 11 passed, 0 failed.
- Invitation checks: 14 passed, 0 failed.
- Parser checks: 4 passed, 0 failed.
- Decision checks: 7 passed, 0 failed.
- Migration checks: 1 passed, 0 failed.
- Total: **37 passed, 0 failed**.

## 10. Commands

Generate fixtures:

```sh
python tests/generate_test_cases.py
```

Run isolated parser, invitation and verification workflow:

```sh
python tests/run_e2e_tests.py
```

Run legacy database migration test:

```sh
python tests/test_migration.py
```

Run the application locally:

```sh
python -m pip install -r requirements.txt
python app.py
```

Run with Docker:

```sh
docker compose up --build -d
```

## 11. Deployment instructions

The approved GitHub push and Render auto-deploy were performed.

The live deployment was verified using temporary synthetic applicant/officer accounts. The Render free-plan filesystem remains ephemeral, so a restart or redeploy can reset accounts, applications and uploads.

Before updating a deployed website:

1. Review and approve the changed files.
2. Commit and push to the deployment branch only after approval.
3. Rebuild/redeploy the service.
4. Preserve the existing data volume or persistent disk.
5. Run the health check at `/healthz`.
6. Run the isolated test script against a separate test database before production use.

The existing Render free-plan configuration uses temporary filesystem storage. It cannot preserve a database or invitation code across a sleep, restart or redeploy. A durable Render disk or external database is required for persistent deployed records. The local Docker setup uses a named volume and preserves data across container restarts.

## 12. Remaining limitations

- Image OCR is not implemented; image-only documents remain unreadable.
- Invitation codes expire after 24 hours, as shown by the UI.
- The free Render plan is ephemeral and cannot preserve the database across restarts.
- The system remains a synthetic demonstration and is not a production lending or fraud determination system.
- Legacy hash-only invitation rows cannot recover the exact old code; the migration creates one replacement code once.
