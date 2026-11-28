# Contributing to LazyType

## Development Setup

1. Create a Python 3.11 virtual environment inside the repo:
   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -e ".[dev]"
   ```
2. Run checks before committing:
   ```powershell
   ruff check src tests
   mypy src
   pytest -m "not hardware"
   ```

## Git Workflow

- `main`: stable, releasable.
- `develop`: integration branch.
- Feature/fix/chore branches: cut from `develop`, squash-merged back via PR.
- Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat(audio): ...`, `fix(inject): ...`, `docs:`, `test:`, `chore:`, `ci:`).
