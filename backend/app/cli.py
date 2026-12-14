"""Administrasi akun dari terminal.

python -m app.cli create-admin EMAIL    # password ditanyakan, tidak lewat argumen
python -m app.cli set-role EMAIL admin|user
"""

import argparse
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.database.session import get_engine
from app.models import Role
from app.schemas.auth import PASSWORD_MAX, PASSWORD_MIN, RegisterRequest
from app.services import auth as auth_service


def create_admin(db: Session, email: str, password: str) -> None:
    data = RegisterRequest(email=email, password=password)
    auth_service.create_user(db, data.email, data.password, Role.ADMIN)
    db.commit()


def change_role(db: Session, email: str, role: Role) -> None:
    user = auth_service.find_user(db, email)
    if user is None:
        raise AppError(404, "not_found", "Email tidak terdaftar.")
    auth_service.set_role(db, user, role)
    db.commit()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create-admin").add_argument("email")
    role_parser = commands.add_parser("set-role")
    role_parser.add_argument("email")
    role_parser.add_argument("role", choices=[r.value for r in Role])
    args = parser.parse_args(argv)

    try:
        with Session(get_engine()) as db:
            if args.command == "create-admin":
                password = getpass.getpass(f"Password ({PASSWORD_MIN}-{PASSWORD_MAX} karakter): ")
                if password != getpass.getpass("Ulangi password: "):
                    print("Password tidak sama.", file=sys.stderr)
                    return 1
                create_admin(db, args.email, password)
            else:
                change_role(db, args.email, Role(args.role))
    except ValidationError as exc:
        # Hanya nama field dan pesan; nilai input tidak dicetak.
        for error in exc.errors():
            print(f"{error['loc'][0]}: {error['msg']}", file=sys.stderr)
        return 1
    except AppError as exc:
        print(exc.message, file=sys.stderr)
        return 1
    print("Berhasil.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
