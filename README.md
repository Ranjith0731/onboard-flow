# OnboardFlow

Moves a customer's messy spreadsheet into a new system. It suggests which column goes where, waits for a person to check, explains every bad row, and loads the rest.

[![CI](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml)

**Built with:** Python, LangGraph, FastAPI, SQLite, React, TypeScript. No API key is needed.

## Quick start

You need [Python 3.11+](https://www.python.org/downloads/), [Node 22+](https://nodejs.org/) and Git. You will use three terminals.

**Terminal 1: get the code, then start the demo "new system"** that receives the data

```bash
git clone https://github.com/Ranjith0731/onboard-flow
cd onboard-flow
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn onboardflow.demo_target:app --port 8001
```

**Terminal 2: the backend** (start in the `onboard-flow` folder)

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uvicorn onboardflow.main:app
```

**Terminal 3: the web app** (start in the `onboard-flow` folder)

```bash
cd web
npm ci
npm run dev
```

Open http://localhost:5173.

## Try it in two minutes

1. Choose the file `samples/customers.csv`.
2. Check the suggested columns and press **Load into target**.
3. You should see **3 created** and **4 rejected**, with the reason for each row: a bad email, a missing name, a repeated ID, and an impossible date with an unknown plan.
4. See what arrived at http://localhost:8001/customers.
5. Load the same file again: nothing is duplicated.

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

- **Suggests the mapping** by comparing column names and testing whether the values fit the field. Weak guesses are left blank for the person.
- **Nothing loads without approval.** The run pauses and is saved, so it is still there after a restart.
- **Explains every rejected row** with its spreadsheet row number and all its problems, so they can be fixed in one go.
- **Safe to repeat.** Records are sent with the customer's own ID, so loading a file twice creates no duplicates.
- **Recovers from failures.** A dropped connection is retried. If the new system stays down, you can try again later.

## Find your way around

| Folder or file | What is inside |
|---|---|
| `onboardflow/domain/` | Fields, column matching and CSV reading in plain Python |
| `onboardflow/ports.py` | The interfaces between the layers |
| `onboardflow/application/` | The import steps: suggest, review, clean, load |
| `onboardflow/adapters/` | Database and target system code |
| `onboardflow/api/` | The web endpoints |
| `onboardflow/container.py` | Where all the parts are connected |
| `web/src/` | The React web app |
| `samples/` | An example spreadsheet |
| `tests/` | Backend tests |

**Reading the code for the first time?** Open `ports.py`, then `container.py`, then `application/onboarding.py`. The design is explained in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Use the API directly

With the backend running, interactive API pages are at http://localhost:8000/docs. Or use `curl` (macOS or Linux):

```bash
curl localhost:8000/imports --data-binary @samples/customers.csv

# replace <id> with the id from the reply
curl localhost:8000/imports/<id>/mapping -H 'content-type: application/json' -d '{
  "customer_id": "Cust No", "name": "Full Name", "email": "E-mail Address",
  "phone": "Mobile", "signup_date": "Joined On", "plan": "Package"}'
```

## Run the checks

```bash
ruff check .                      # code style
pytest                            # backend tests
cd web && npm test && npm run build
```

## Limits

- Dates like 02/04/2025 are read day first.
- The target system is a demo with one fixed set of customer fields.
- There is no login, and files are limited to 5 MB.
- The column matching uses fixed rules, not a language model.

Built with the help of an AI coding assistant. MIT license.
