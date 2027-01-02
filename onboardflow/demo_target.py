"""A stand-in for the customer's new system: uvicorn onboardflow.demo_target:app --port 8001"""

import os

from fastapi import FastAPI
from pydantic import BaseModel

from .adapters.database import Database


class Customer(BaseModel):
    name: str
    email: str
    plan: str
    phone: str | None = None
    signup_date: str | None = None


def create_target(db: Database) -> FastAPI:
    app = FastAPI(title="Demo target system")
    db.execute("CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, "
               "plan TEXT, phone TEXT, signup_date TEXT)")

    @app.put("/customers/{customer_id}")
    def put(customer_id: str, customer: Customer) -> dict:
        """PUT with the customer's own ID, so sending the same record again changes nothing."""
        new = not db.query("SELECT 1 FROM customers WHERE customer_id = ?", (customer_id,))
        db.execute("INSERT OR REPLACE INTO customers VALUES (?, ?, ?, ?, ?, ?)",
                   (customer_id, customer.name, customer.email, customer.plan, customer.phone, customer.signup_date))
        return {"created": new}

    @app.get("/customers")
    def everyone() -> list[dict]:
        names = ("customer_id", "name", "email", "plan", "phone", "signup_date")
        rows = db.query(f"SELECT {', '.join(names)} FROM customers ORDER BY customer_id")
        return [dict(zip(names, row, strict=True)) for row in rows]

    return app


def __getattr__(name: str):
    """Builds the app only when uvicorn asks for it, so importing this file creates no database."""
    if name == "app":
        return create_target(Database(os.getenv("ONBOARDFLOW_TARGET_DB", "target.db")))
    raise AttributeError(name)
