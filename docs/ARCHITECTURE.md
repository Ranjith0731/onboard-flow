# Architecture

## Layers

![Layers of the application](images/architecture.svg)

Dependencies point inward. `domain` is pure Python, and `application` knows the adapters only through
the interfaces in `ports.py`.

## SOLID, and where to see it

| Principle | Where |
|---|---|
| Single responsibility | `read_csv` parses, `mapping` suggests and converts, `HttpTarget` sends, `api` only speaks HTTP |
| Open/closed | A new field is one entry in `FIELDS`; the workflow and web form pick it up |
| Liskov substitution | Any `TargetSystem` works, including the fake network in the tests |
| Interface segregation | `TargetSystem` has one method |
| Dependency inversion | `container.py` chooses real classes; the web app receives its API as a prop |

## Request flow

1. `POST /imports` parses the file, suggests a mapping and pauses for a person.
2. `GET /imports/{id}` returns the same review after a page reload.
3. `POST /imports/{id}/mapping` claims the import, cleans the rows and loads them.

## Sign-in and roles

- Passwords are stored as salted `scrypt` hashes.
- A session is a random token that lasts 8 hours. Only its hash is stored, and signing out deletes it.
- Five wrong passwords lock that email for 15 minutes. The trade-off: someone can lock another person out on purpose.
- Changing or resetting a password ends every session of that user.
- A reset code is random, stored only as a hash, lasts 30 minutes and works once. An administrator creates it with a command, so no email service is needed. To email codes later, send the result of `issue_reset_code`, and add a limit on how often one can be requested.
- The server checks the role on every protected endpoint. The web app only hides what you cannot use.

## Design decisions

| Problem | Decision | Trade-off |
|---|---|---|
| Two people confirm the same import | The queue claims it with one conditional `UPDATE` | The loser gets a 409 |
| The process dies while loading | The claim expires after 60 seconds | A very long load needs a longer lease or a heartbeat |
| The network drops | Three attempts with growing pauses | Slower failure |
| The target stays down | The import goes back to the queue and resumes at the load step | The confirmed mapping cannot be changed then |
| The same data is sent twice | `PUT` with the customer's own ID | The target must support it |

## Growing it

| When | Change |
|---|---|
| Large files | Store the file in object storage, keep only its key in the run, and load in batches on a worker |
| Several target systems | Add one `TargetSystem` adapter and field list per system |
| More than one API server | Move runs and queue to PostgreSQL |
| Real users | Single sign-on, emailed reset codes and HTTPS |
