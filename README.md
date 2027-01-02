# OnboardFlow

Moves a customer's messy spreadsheet into a new system. It suggests which column goes where, waits for a person to check, explains every bad row, and loads the rest.

[![CI](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/Ranjith0731/onboard-flow/actions/workflows/ci.yml)

**Built with:** Python, LangGraph, FastAPI, SQLite, React, TypeScript. No API key is needed.

## Quick start with Docker

If you have [Docker](https://docs.docker.com/get-docker/), one command starts everything:

```bash
git clone https://github.com/Ranjith0731/onboard-flow
cd onboard-flow
docker compose up --build
```

Open http://localhost:8080. Stop with Ctrl+C. `docker compose down -v` also deletes the data.

**Port 8080 not available?** Windows sometimes reserves it. Pick another port, then open that one instead (here http://localhost:8090). In PowerShell:

```powershell
$env:WEB_PORT = "8090"
docker compose up --build
```

On macOS or Linux: `WEB_PORT=8090 docker compose up --build`

## Quick start without Docker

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

**Windows PowerShell blocks a script?** If activating `.venv` or running `npm` says that running scripts is disabled, run this once in that terminal and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Sign in

The demo accounts all use the password `demo-pass-123`.

| Email | Can |
|---|---|
| operator@example.com | Upload and load customer files |

These accounts are for your own computer only. Anywhere else, set `ONBOARDFLOW_DEMO_USERS=0` before the first start and create real accounts:

```bash
python -m onboardflow.create_user you@company.com operator
```

## Passwords

- **Change it:** sign in and press **Change password**.
- **Forgot it:** an administrator makes a one-time code, which works for 30 minutes. With Docker running, open a second terminal in the project folder:

  ```bash
  docker compose exec api python -m onboardflow.reset_password operator@example.com
  ```

  Without Docker, run `python -m onboardflow.reset_password operator@example.com` with `.venv` active. Then press **Forgot password?** on the sign-in screen and enter the code.

Either way, that user is signed out everywhere.

## Try it in two minutes

1. Sign in as `operator@example.com`, then choose the file `samples/customers.csv`.
2. Check the suggested columns and press **Load into target**.
3. You should see **3 created** and **4 rejected**, with the reason for each row: a bad email, a missing name, a repeated ID, and an impossible date with an unknown plan.
4. See what arrived at http://localhost:8001/customers.
5. Load the same file again: nothing is duplicated.

## How it works

![How OnboardFlow imports a file](docs/images/flow.svg)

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

With the backend running, interactive API pages are at http://localhost:8000/docs. Or use `curl` (macOS or Linux). First sign in and keep the token:

```bash
TOKEN=$(curl -s localhost:8000/auth/login -H 'content-type: application/json' \
  -d '{"email": "operator@example.com", "password": "demo-pass-123"}' | python -c 'import sys,json;print(json.load(sys.stdin)["token"])')
```

```bash
curl localhost:8000/imports -H "authorization: Bearer $TOKEN" --data-binary @samples/customers.csv

# replace <id> with the id from the reply
curl localhost:8000/imports/<id>/mapping -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{
  "customer_id": "Cust No", "name": "Full Name", "email": "E-mail Address",
  "phone": "Mobile", "signup_date": "Joined On", "plan": "Package"}'
```

## Run the checks

```bash
ruff check .                      # code style
mypy                              # types
pytest --cov                      # backend tests and coverage
cd web && npm test && npm run build
```

## Limits

- Dates like 02/04/2025 are read day first.
- The target system is a demo with one fixed set of customer fields.
- There is no HTTPS, and reset codes are handed over by an administrator, not emailed. Files are limited to 5 MB.
- The column matching uses fixed rules, not a language model.

## Project documents

- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [How to contribute](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

Built with the help of an AI coding assistant. MIT license.
