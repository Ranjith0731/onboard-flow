"""Create or update an account: python -m onboardflow.create_user <email> <role>"""

import sys
from getpass import getpass

from .config import Settings
from .container import ROLES, build_auth


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[2] not in ROLES:
        raise SystemExit(f"Usage: python -m onboardflow.create_user <email> <{'|'.join(ROLES)}>")
    build_auth(Settings.from_env()).register(sys.argv[1], getpass("Password: "), sys.argv[2])
    print("Saved")


if __name__ == "__main__":
    main()
