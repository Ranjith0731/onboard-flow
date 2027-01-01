"""The target system's fields: how to recognise each one, and how to clean and check its values."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime


def _id(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value):
        raise ValueError("use letters, digits, - or _")
    return value.upper()


def _name(value: str) -> str:
    return " ".join(value.split())


def _email(value: str) -> str:
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValueError("not an email address")
    return value.lower()


def _phone(value: str) -> str:
    digits = re.sub(r"[\s()+-]", "", value)
    if not re.fullmatch(r"\d{10,15}", digits):
        raise ValueError("needs 10 to 15 digits")
    return digits


def _date(value: str) -> str:
    """Accepts 2025-04-02, and day first for 02/04/2025."""
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            continue
    raise ValueError("not a real date")


def _plan(value: str) -> str:
    if value.lower() not in {"basic", "pro", "enterprise"}:
        raise ValueError("must be basic, pro or enterprise")
    return value.lower()


@dataclass(frozen=True)
class Field:
    names: tuple[str, ...]
    clean: Callable[[str], str]
    required: bool = True


FIELDS = {
    "customer_id": Field(("customer id", "cust no", "customer number", "client id", "id"), _id),
    "name": Field(("name", "full name", "customer name", "client name"), _name),
    "email": Field(("email", "e mail", "email address", "mail"), _email),
    "phone": Field(("phone", "mobile", "phone number", "contact number"), _phone, required=False),
    "signup_date": Field(("signup date", "joined on", "created", "start date", "registered"), _date, required=False),
    "plan": Field(("plan", "package", "subscription", "tier"), _plan),
}
