"""Trusted local recovery: print a single-use browser link, never a password."""
import argparse
from pathlib import Path
import sys
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import func, select
from app.database import SessionLocal
from app.models import Employee
from app.services.auth import issue_password_reset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--public-url", default="http://localhost:8501")
    args = parser.parse_args()
    with SessionLocal() as db:
        employee = db.scalar(select(Employee).where(func.lower(Employee.email) == args.email.strip().lower()))
        if employee is None:
            raise SystemExit("Login account not found; no account changed.")
        reset = issue_password_reset(db, employee.id)
    print("Private, single-use password reset link; expires in 30 minutes:")
    print(args.public_url.rstrip("/") + "/?" + urlencode({"setup": reset["token"]}))


if __name__ == "__main__":
    main()
