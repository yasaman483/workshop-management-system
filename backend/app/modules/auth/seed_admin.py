
import argparse
import getpass
import os

from pydantic import ValidationError
from sqlalchemy import select

from app.modules.auth import service
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserRegister

CREATED = "created"
ALREADY_EXISTS = "already_exists"

DEFAULT_FIRST_NAME = "مدیر"
DEFAULT_LAST_NAME = "سامانه"


class SeedError(Exception):
    """seed can not continue"""

def run(db, *, phone, password, first_name=DEFAULT_FIRST_NAME, last_name=DEFAULT_LAST_NAME) -> str:
    data = UserRegister(first_name=first_name, last_name=last_name, phone=phone, password=password)

    existing = db.scalar(select(User).where(User.phone == data.phone))
    if existing is None:
        service.create_admin(db, data)
        return CREATED
    if existing.role == UserRole.ADMIN:
        return ALREADY_EXISTS
    raise SeedError("This phone number belongs to a non-admin account; refusing to change its role")


def main(argv=None, session_factory=None) -> int:
    parser = argparse.ArgumentParser(description="Create the first admin account")
    parser.add_argument("--phone", required=True)
    parser.add_argument("--first-name", default=DEFAULT_FIRST_NAME)
    parser.add_argument("--last-name", default=DEFAULT_LAST_NAME)
    args = parser.parse_args(argv)

    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Admin password: ")
        if password != getpass.getpass("Repeat password: "):
            print("Error: passwords do not match")
            return 1

    if session_factory is None:
        from app.db.session import SessionLocal

        session_factory = SessionLocal

    with session_factory() as db:
        try:
            status = run(
                db,
                phone=args.phone,
                password=password,
                first_name=args.first_name,
                last_name=args.last_name,
            )
        except ValidationError as exc:
            for error in exc.errors():
                field = ".".join(str(part) for part in error["loc"])
                print(f"Invalid {field}: {error['msg']}")
            return 1
        except SeedError as exc:
            print(f"Error: {exc}")
            return 1

    if status == CREATED:
        print("Admin account created.")
    else:
        print("Admin account already exists; nothing to do.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())