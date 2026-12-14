"""Administration : python -m app.cli <commande>

create-admin <email> <nom> | reset-password <identifiant> | load-samples <email>
"""

import argparse
import getpass
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import build_engine
from app.core.errors import ApiError
from app.modules.users.models import User
from app.modules.users.service import audit, create_admin, find_user, set_password
from app.samples import load_samples


def main() -> int:
    parser = argparse.ArgumentParser(prog="edunova")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="créer un super administrateur")
    admin.add_argument("email")
    admin.add_argument("full_name")
    reset = commands.add_parser("reset-password", help="remplacer un mot de passe oublié")
    reset.add_argument("identifier", help="e-mail ou nom d'utilisateur")
    samples = commands.add_parser("load-samples", help="ajouter des cours en brouillon")
    samples.add_argument("email", help="e-mail d'un enseignant")
    args = parser.parse_args()

    if args.command == "load-samples":
        with Session(build_engine(Settings())) as db:
            teacher = db.scalar(select(User).where(User.email == args.email.lower()))
            if teacher is None or teacher.role != "teacher":
                print("Aucun enseignant avec cet e-mail.", file=sys.stderr)
                return 1
            print(f"{load_samples(db, teacher)} cours créés en brouillon, avec leur devoir.")
        return 0

    password = getpass.getpass("Mot de passe (10 caractères minimum) : ")
    if len(password) < 10 or password != getpass.getpass("Confirmation : "):
        print("Mot de passe trop court ou confirmation différente.", file=sys.stderr)
        return 1
    with Session(build_engine(Settings())) as db:
        if args.command == "reset-password":
            user = find_user(db, args.identifier)
            if user is None:
                print("Aucun compte avec cet identifiant.", file=sys.stderr)
                return 1
            set_password(db, user, password)
            audit(db, "cli.password_reset", None, str(user.id))
            db.commit()
            print("Mot de passe remplacé.")
            return 0
        try:
            create_admin(db, args.email, password, args.full_name)
        except ApiError as exc:
            print(exc.message, file=sys.stderr)
            return 1
    print("Administrateur créé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
