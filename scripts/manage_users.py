"""Create and manage application users.

Usage:
    python scripts/manage_users.py list
    python scripts/manage_users.py add nour --role clinician --display-name "Nour"
    python scripts/manage_users.py add admin --role admin
    python scripts/manage_users.py passwd nour
    python scripts/manage_users.py delete nour

The password is prompted for and never echoed. ``--password`` exists for
scripted setup but is discouraged: it lands in your shell history and in the
process list, where other users on the machine can read it.
"""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config as app_config  # noqa: E402
from app.auth import ALL_ROLES, ROLE_ADMIN, ROLE_CLINICIAN, ROLE_LABELS, UserStore  # noqa: E402

MIN_PASSWORD_LENGTH = 8


def prompt_password(confirm: bool = True) -> str:
    password = getpass.getpass("Password: ")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise SystemExit(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if confirm and password != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    return password


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List users and their roles")

    add = sub.add_parser("add", help="Create a user")
    add.add_argument("username")
    add.add_argument("--role", default=ROLE_CLINICIAN, choices=list(ALL_ROLES))
    add.add_argument("--display-name", default=None)
    add.add_argument("--password", default=None,
                     help="Discouraged -- visible in shell history and process list")
    add.add_argument("--overwrite", action="store_true", help="Replace an existing user")

    pw = sub.add_parser("passwd", help="Change a user's password")
    pw.add_argument("username")
    pw.add_argument("--password", default=None, help="Discouraged; see 'add'")

    dl = sub.add_parser("delete", help="Delete a user")
    dl.add_argument("username")

    args = parser.parse_args()
    store = UserStore(app_config.USERS_FILE)

    if args.command == "list":
        users = store.list_users()
        if not users:
            print("No users yet. Create the first administrator with:")
            print("  python scripts/manage_users.py add admin --role admin")
            return
        width = max(len(u.username) for u in users)
        print(f"{'USERNAME'.ljust(width)}  ROLE           DISPLAY NAME")
        for u in users:
            print(f"{u.username.ljust(width)}  {ROLE_LABELS.get(u.role, u.role):<13}  {u.display_name}")
        return

    if args.command == "add":
        if args.password:
            print("WARNING: --password is visible in shell history and the process list.",
                  file=sys.stderr)
            password = args.password
        else:
            password = prompt_password()
        try:
            user = store.add_user(args.username, password, args.role,
                                   display_name=args.display_name, overwrite=args.overwrite)
        except ValueError as exc:
            raise SystemExit(f"Error: {exc}")
        print(f"Created {user.username} ({ROLE_LABELS.get(user.role, user.role)}) "
              f"-- display name {user.display_name!r}")
        if user.role != ROLE_ADMIN and not any(u.role == ROLE_ADMIN for u in store.list_users()):
            print("\nNote: there is no administrator yet. Training and promotion will be "
                  "unavailable until you create one:")
            print("  python scripts/manage_users.py add admin --role admin")
        return

    if args.command == "passwd":
        existing = store.get(args.username)
        if existing is None:
            raise SystemExit(f"No such user: {args.username}")
        password = args.password or prompt_password()
        store.add_user(existing.username, password, existing.role,
                        display_name=existing.display_name, overwrite=True)
        print(f"Password updated for {existing.username}.")
        return

    if args.command == "delete":
        try:
            removed = store.delete_user(args.username)
        except ValueError as exc:
            raise SystemExit(f"Error: {exc}")
        print(f"Deleted {args.username}." if removed else f"No such user: {args.username}")
        return


if __name__ == "__main__":
    main()
