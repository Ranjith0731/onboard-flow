"""Make a one-time code for a forgotten password: python -m onboardflow.reset_password <email>"""

import sys

from .config import Settings
from .container import build_auth


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m onboardflow.reset_password <email>")
    try:
        code = build_auth(Settings.from_env()).issue_reset_code(sys.argv[1])
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(f"Reset code (works once, for 30 minutes): {code}")


if __name__ == "__main__":
    main()
