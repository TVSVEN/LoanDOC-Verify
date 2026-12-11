# Ten Applicant Verification Results

This report records the individual isolated and live deployment tests for the five successful and five unsuccessful synthetic applicants.

## Isolated test environment

Command:

```sh
python tests/run_e2e_tests.py
```

| Applicant | Passed | Failed | Unresolved | Overall status | Final recommendation | Expected | Actual |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| Karthik Sharma | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Arjun Mehta | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Rahul Verma | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Aditya Rao | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Vikram Iyer | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Rohan Gupta | 8 | 2 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Siddharth Nair | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Akash Patel | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Varun Reddy | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Nikhil Joshi | 8 | 2 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |

## Live deployment

The live deployment at `https://loandocverify.onrender.com/` was tested with separate temporary synthetic applicant and officer accounts. The live application response and verification response were compared for every applicant.

| Applicant | Passed | Failed | Unresolved | Overall status | Final recommendation | Expected | Actual |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| Karthik Sharma | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Arjun Mehta | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Rahul Verma | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Aditya Rao | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Vikram Iyer | 10 | 0 | 0 | Verified | Eligible for approval, subject to lending criteria | Verified / Eligible | PASS |
| Rohan Gupta | 8 | 2 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Siddharth Nair | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Akash Patel | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Varun Reddy | 9 | 1 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |
| Nikhil Joshi | 8 | 2 | 0 | Verification failed | Rejection or escalation according to lending policy | Verification failed / Rejection | PASS |

## Result

- Isolated: 10/10 applicants matched expected status and recommendation.
- Live deployment: 10/10 applicants matched expected status and recommendation.
- Five successful applicants: 10/10 checks passed.
- Five unsuccessful applicants: only their intentional discrepancies failed.
- No successful applicant received unresolved checks.
- No unsuccessful applicant received an approval recommendation.
- The live applicant and officer application responses matched the verification response for every applicant.

## Remaining limitation

The Render free-plan filesystem is ephemeral. Restarting or redeploying the service can reset accounts, applications and uploaded files. The test accounts were temporary synthetic accounts and were not used for real lending decisions.
