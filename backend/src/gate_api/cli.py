"""Admin command line. Usage: ``python -m gate_api.cli create-admin --username admin``.

The password is asked for interactively, or read from stdin with ``--password-stdin``.
"""

import argparse
import getpass
import sys

from pydantic import TypeAdapter, ValidationError

from gate_api import db as database
from gate_api.schemas.users import UserCreate
from gate_api.services import users as user_service


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords do not match")
    return password


def create_admin(username: str, password: str, display_name: str | None) -> int:
    try:
        data = TypeAdapter(UserCreate).validate_python(
            {
                "username": username,
                "password": password,
                "display_name": display_name,
                "role": "admin",
            }
        )
    except ValidationError as exc:
        print(f"Invalid input: {exc.errors()[0]['loc'][0]}: {exc.errors()[0]['msg']}")
        return 1
    with database.session_factory()() as db:
        try:
            user = user_service.create_user(db, **data.model_dump())
        except user_service.UserError as exc:
            print(exc)
            return 1
        db.commit()
        print(f"Created admin '{user.username}' (id {user.id})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gate_api.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("create-admin", help="Create an admin user")
    p.add_argument("--username", required=True)
    p.add_argument("--display-name")
    p.add_argument("--password-stdin", action="store_true", help="Read the password from stdin")
    args = parser.parse_args(argv)

    if args.command == "create-admin":
        password = _read_password(args.password_stdin)
        return create_admin(args.username, password, args.display_name)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
