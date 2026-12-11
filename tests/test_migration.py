from __future__ import annotations

import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def run() -> int:
    with tempfile.TemporaryDirectory(prefix="loandocverify-migration-") as temp:
        data_dir = Path(temp)
        db = data_dir / "loandocverify.sqlite3"
        connection = sqlite3.connect(db)
        try:
            connection.executescript(
                """
                CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE applications (id TEXT PRIMARY KEY, applicant_name TEXT NOT NULL, dob TEXT, phone TEXT, email TEXT, loan_type TEXT NOT NULL, requested_amount REAL, declared_income REAL, employer TEXT, employment_type TEXT, purpose TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL, owner_user_id TEXT NOT NULL);
                CREATE TABLE application_invites (
                    code_hash TEXT PRIMARY KEY,
                    application_id TEXT NOT NULL,
                    applicant_user_id TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    accepted_by TEXT,
                    accepted_at TEXT,
                    created_at TEXT NOT NULL
                );
                INSERT INTO users VALUES ('legacy-user','legacy@example.test','Legacy Applicant','unused','2026-01-01T00:00:00+00:00');
                INSERT INTO applications VALUES ('legacy-app','Legacy Applicant','1990-01-01',NULL,NULL,'Personal Loan',500000,50000,'Legacy Employer','Salaried','Test','Submitted','2026-01-01T00:00:00+00:00','legacy-user');
                INSERT INTO applications VALUES ('demo-rahul-sharma','Rahul Sharma','1994-06-12',NULL,NULL,'Personal Loan',500000,75000,'Northstar Analytics','Salaried','Home renovation','Submitted','2026-01-01T00:00:00+00:00','demo');
                INSERT INTO application_invites VALUES ('hash-one','legacy-app','legacy-user','2099-01-01T00:00:00+00:00',NULL,NULL,'2026-01-01T00:00:00+00:00');
                INSERT INTO application_invites VALUES ('hash-two','legacy-app','legacy-user','2099-01-01T00:00:00+00:00',NULL,NULL,'2026-01-02T00:00:00+00:00');
                """
            )
        finally:
            connection.close()

        env = os.environ.copy()
        env.update({"DATA_DIR": str(data_dir), "HOST": "127.0.0.1", "PORT": "18001", "LDV_NO_BROWSER": "1"})
        command = (
            "import app; app.init_db(); c=app.connect(); "
            "invite=app.ensure_invitation(c,'legacy-app','legacy-user'); c.commit(); "
            "print(invite['code'])"
        )
        output = subprocess.check_output([str(PYTHON), "-c", command], cwd=ROOT, env=env, text=True)
        code = output.strip().splitlines()[-1]
        assert len(code) == 16

        connection = sqlite3.connect(db)
        try:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(application_invites)")}
            assert "code" in columns
            assert connection.execute("SELECT COUNT(*) FROM application_invites WHERE application_id='legacy-app'").fetchone()[0] == 1
            indexes = {row[1] for row in connection.execute("PRAGMA index_list(application_invites)")}
            assert "idx_application_invites_application" in indexes
            assert "idx_application_invites_code" in indexes
            stored = connection.execute("SELECT code, code_hash FROM application_invites WHERE application_id='legacy-app'").fetchone()
            assert stored[0] == code
            assert stored[1]
        finally:
            connection.close()
    print("PASS: legacy invitation migration and code backfill")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
