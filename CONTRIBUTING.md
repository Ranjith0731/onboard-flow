# Contributing

## How a change moves

1. **Requirement.** Add or update a story in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md).
2. **Design.** If the change affects the layers or a trade-off, update [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
3. **Branch** from `main`: `feature/...`, `fix/...`, `docs/...` or `chore/...`.
4. **Build and test.** Write the test with the code.
5. **Pull request.** Fill in the checklist. CI must pass.
6. **Merge** into `main` and add a line to [CHANGELOG.md](CHANGELOG.md).

## Set up

Follow "Quick start without Docker" in the [README](README.md). Before you push:

```bash
ruff check . && mypy && pytest --cov
cd web && npm test && npm run build
```

## Code rules

- Dependencies point inward: `domain` imports no other layer, and `application` does not import `adapters`.
- A new outside system gets an interface in `onboardflow/ports.py` and a class in `onboardflow/adapters/`.
- Only `onboardflow/container.py` chooses real classes.
- The API checks input and roles. Business decisions live in `application` and `domain`.
- Never commit passwords, keys, databases or real customer data.

## Commit messages

Start with the kind of change: `feat:`, `fix:`, `docs:`, `chore:`, `test:` or `refactor:`.
