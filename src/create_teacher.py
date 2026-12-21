"""Add a teacher account to the local JSON credential store."""

import argparse
import getpass
import json
import os

from auth import TEACHERS_FILE, create_password_record


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a teacher login")
    parser.add_argument("username", help="Username assigned to the teacher")
    args = parser.parse_args()

    if not args.username.strip():
        parser.error("Username cannot be empty")

    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if not password:
        parser.error("Password cannot be empty")
    if password != confirmation:
        parser.error("Passwords do not match")

    try:
        data = json.loads(TEACHERS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = {"teachers": []}
    except (OSError, ValueError) as error:
        parser.error(f"Cannot read {TEACHERS_FILE}: {error}")

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, list):
        parser.error(f"{TEACHERS_FILE} must contain a 'teachers' list")
    if any(
        isinstance(teacher, dict) and teacher.get("username") == args.username
        for teacher in teachers
    ):
        parser.error(f"Teacher account {args.username!r} already exists")

    teachers.append(create_password_record(args.username, password))
    TEACHERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TEACHERS_FILE.write_text(
        json.dumps({"teachers": teachers}, indent=2) + "\n", encoding="utf-8"
    )
    if os.name == "posix":
        TEACHERS_FILE.chmod(0o600)
    print(f"Teacher account {args.username!r} saved to {TEACHERS_FILE}")


if __name__ == "__main__":
    main()
