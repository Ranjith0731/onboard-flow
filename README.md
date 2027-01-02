# OnboardFlow

Moves a customer's messy spreadsheet into a new system. It suggests which column goes where, waits for a person to check, explains every bad row, and loads the rest.

[![CI](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml)

## Architecture

Layered backend (domain, ports, application, adapters, api) and a React and TypeScript web app. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## How it works

```mermaid
flowchart LR
  C[CSV file] --> S[Suggest mapping]
  S --> P[Person checks]
  P -- mapping cannot work --> P
  P --> V[Clean and check rows]
  V --> L[Load through REST API]
  V --> B[Rejected rows with reasons]
```

- **Suggests the mapping** by comparing column names and by testing whether the values fit the field. Weak guesses are left blank for the person.
- **Nothing loads without approval.** The run pauses with LangGraph's `interrupt()` and is saved in SQLite, so it survives a restart.
- **Explains every rejected row** with its spreadsheet row number and all its problems, so the customer can fix them in one go.
- **Safe to repeat.** Records are sent with `PUT` and the customer's own ID, so loading the same file twice creates no duplicates. Dropped connections are retried.

## Run it

Needs Python 3.11 or newer.

```bash
git clone https://github.com/Ranjith0731/onboard-flow && cd onboard-flow
pip install -e ".[dev]"
uvicorn onboardflow.demo_target:app --port 8001 &   # demo target system
uvicorn onboardflow.main:app
```

The web app (needs Node 22), in a second terminal:

```bash
cd web && npm ci && npm run dev    # http://localhost:5173
```

```bash
curl localhost:8000/imports --data-binary @samples/customers.csv
# check the suggestion, then confirm it with the id from the reply
curl localhost:8000/imports/<id>/mapping -H 'content-type: application/json' -d '{
  "customer_id": "Cust No", "name": "Full Name", "email": "E-mail Address",
  "phone": "Mobile", "signup_date": "Joined On", "plan": "Package"}'
curl localhost:8001/customers
```

The sample file has 7 rows: 3 load, and 4 are rejected for a bad email, a missing name, a repeated ID, and an impossible date with an unknown plan.

## Limits

- Dates like 02/04/2025 are read day first.
- The target system is a demo with one fixed set of customer fields.
- There is no login, and files are limited to 5 MB.
- The mapping uses fixed rules, not a language model.

Built with the help of an AI coding assistant. MIT license.
