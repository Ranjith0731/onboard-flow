"""Demo target system: a small REST API that stores customers."""

import os
import sqlite3

from fastapi import FastAPI
from pydantic import BaseModel


class Customer(BaseModel):
    name: str
    email: str
    plan: str
    phone: str | None = None
    signup_date: str | None = None


def create_target(path: str = ":memory:") -> FastAPI:
    app = FastAPI(title="Demo target system")
    db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, "
               "plan TEXT, phone TEXT, signup_date TEXT)")

    @app.put("/customers/{customer_id}")
    def put(customer_id: str, customer: Customer) -> dict:
        """PUT with the customer's own ID, so sending the same record again changes nothing."""
        new = db.execute("SELECT 1 FROM customers WHERE customer_id = ?", (customer_id,)).fetchone() is None
        db.execute("INSERT OR REPLACE INTO customers VALUES (?, ?, ?, ?, ?, ?)",
                   (customer_id, customer.name, customer.email, customer.plan, customer.phone, customer.signup_date))
        return {"created": new}

    @app.get("/customers")
    def everyone() -> list[dict]:
        rows = db.execute("SELECT * FROM customers ORDER BY customer_id")
        names = [c[0] for c in rows.description]
        return [dict(zip(names, r, strict=True)) for r in rows]

    return app


app = create_target(os.getenv("ONBOARDFLOW_TARGET_DB", "target.db")) if os.getenv("ONBOARDFLOW_TARGET") else None
