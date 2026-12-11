# Test Results

Executed: 11 applicants
Passed: 11
Failed: 0
Invitation tests: 14
Parser tests: 4
Decision tests: 7

| Applicant | Expected | Actual | Result |
| --- | --- | --- | --- |
| Karthik Sharma | Verified | Verified | PASS |
| Arjun Mehta | Verified | Verified | PASS |
| Rahul Verma | Verified | Verified | PASS |
| Aditya Rao | Verified | Verified | PASS |
| Vikram Iyer | Verified | Verified | PASS |
| Thejas | Verified | Verified | PASS |
| Rohan Gupta | Verification failed | Verification failed | PASS |
| Siddharth Nair | Verification failed | Verification failed | PASS |
| Akash Patel | Verification failed | Verification failed | PASS |
| Varun Reddy | Verification failed | Verification failed | PASS |
| Nikhil Joshi | Verification failed | Verification failed | PASS |

## Invitation code tests

- PASS: Code stored at application submission
- PASS: Applicant dashboard refresh retains application
- PASS: Document upload status validation
- PASS: Applicant view returns stored code
- PASS: Share endpoint reuses stored code
- PASS: Code remains after applicant logout/login
- PASS: Whitespace-tolerant code paste
- PASS: Officer dashboard refresh retains access
- PASS: Different applicant and officer accounts
- PASS: Officer access retained after logout/login
- PASS: Separate applications receive separate codes
- PASS: Code remains valid after server restart
- PASS: Unauthorized applicant access denied
- PASS: Unauthorized officer code generation denied

## Extraction parser tests

- PASS: TXT flexible labels and salary formats
- PASS: CSV key-value parsing
- PASS: Date, name and employer normalization
- PASS: Unreadable field explanation

## Decision matrix tests

- PASS: All mandatory checks passed
- PASS: Unable-to-verify check requires manual review
- PASS: Missing mandatory document is incomplete
- PASS: Confirmed critical discrepancy fails verification
- PASS: Non-critical warning requires clarification
- PASS: No verification checks remains pending
- PASS: Stale verified status is recalculated
