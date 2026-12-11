# Document Upload Fix Report

## Root cause

The upload route itself supports valid PDF, TXT and CSV files. The live `Upload failed: Not found` response came from the application lookup before multipart parsing:

```python
if not application(aid, self.user['id']):
    self.send({'error':'Not found'},404)
```

The screenshot's selected application ID was stale or no longer associated with the current authenticated session. This is most likely after a server restart/redeploy on the Render free plan, which resets the database and uploaded files while a browser can retain stale UI state.

The frontend converted every backend error to the generic `Upload failed: Not found`, so the real cause was hidden.

Live evidence:

- A valid temporary account and valid application ID uploaded successfully.
- The same valid PDF uploaded to a nonexistent application ID returned `404 {"error":"Not found"}`.
- This confirms the failure was an application-state mismatch, not a file-format or storage failure.

## Implemented fixes

### Backend

- Added explicit multipart/form-data validation.
- Added explicit no-file, empty-file, unsupported-format and oversized-file responses.
- Validates every file before writing any file.
- Writes files and database metadata in a transaction-like batch.
- Removes newly written files if database metadata creation fails.
- Rejects unsupported file types with HTTP 415.
- Rejects empty files with HTTP 400.
- Rejects files over 10 MB with HTTP 413.
- Returns explicit storage and metadata failures without exposing sensitive details.
- Keeps document classification, duplicate detection and extraction unchanged.
- Preserves the existing application ownership and authentication checks.

### Frontend

- Added meaningful upload error mapping.
- Distinguishes stale application IDs, expired sessions, unsupported files, size limits, network failures, timeouts, storage failures and metadata failures.
- On stale application IDs, refreshes dashboard/application state before showing the error.
- Uses a 120-second upload timeout.
- Shows success only after the backend confirms database metadata creation.
- Keeps the existing UI/UX and upload controls.

## Test coverage

Focused upload test:

```sh
python tests/test_uploads.py
```

Validated:

- PDF upload.
- TXT upload.
- CSV upload.
- Multiple salary-slip uploads.
- Unsupported `.exe` rejection.
- Empty-file rejection.
- Oversized-file rejection.
- No-file rejection.
- Replace/remove behavior.
- Officer access to uploaded files.
- Document persistence after backend restart.
- Database document count after restart.

All-applicant suite:

```sh
python tests/run_e2e_tests.py
```

Result: 11 verification cases, 14 invitation checks, 4 parser checks and 7 decision checks passed.

## Local and live testing

- Local focused upload test passed.
- Local all-applicant verification suite passed.
- Live valid application upload was confirmed.
- Live nonexistent application ID reproduced the screenshot's `404 Not found`.
- Live valid seven-PDF upload returned 7 readable documents.
- Live unsupported, empty, oversized and no-file requests returned 415, 400, 413 and 400 respectively.
- Live deployment is running the latest upload frontend code.

## Deployment limitation

The Render free-plan configuration uses temporary filesystem storage. It cannot preserve uploads across a restart or redeploy. A durable disk or external object storage is required for persistence across Render restarts. The local Docker setup uses a named volume and preserves uploads across container restarts.

## Modified files

- `app.py`
- `frontend/services.js`
- `frontend/app.js`
- `tests/test_uploads.py`
- `DOCUMENT_UPLOAD_FIX_REPORT.md`

## Live deployment status

The approved GitHub push and Render auto-deploy were performed. The live health endpoint returned `{"status":"ok"}` and the live frontend asset contained the new upload error handling.
