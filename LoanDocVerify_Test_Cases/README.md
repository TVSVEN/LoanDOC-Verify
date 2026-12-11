# LoanDocVerify Synthetic Test Cases

These files are synthetic demonstration records only. They are not valid for real loan applications.

Each applicant folder contains seven machine-readable PDF documents, matching TXT debug copies, applicant details, expected results, actual results, and intentional discrepancy notes for unsuccessful cases.

Run `python tests/generate_test_cases.py` to regenerate fixtures and `python tests/run_e2e_tests.py` to execute the isolated server workflow.
