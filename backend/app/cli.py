"""Commandes d'administration : python -m app.cli create-admin <email> <nom>"""

import argparse
import getpass
import sys

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import build_engine
from app.core.errors import ApiError
from app.modules.users.service import create_admin


def main() -> int:
    parser = argparse.ArgumentParser(prog="edunova")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="créer un super administrateur")
    admin.add_argument("email")
    admin.add_argument("full_name")
    args = parser.parse_args()

    password = getpass.getpass("Mot de passe (10 caractères minimum) : ")
    if len(password) < 10 or password != getpass.getpass("Confirmation : "):
        print("Mot de passe trop court ou confirmation différente.", file=sys.stderr)
        return 1
    with Session(build_engine(Settings())) as db:
        try:
            create_admin(db, args.email, password, args.full_name)
        except ApiError as exc:
            print(exc.message, file=sys.stderr)
            return 1
    print("Administrateur créé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
