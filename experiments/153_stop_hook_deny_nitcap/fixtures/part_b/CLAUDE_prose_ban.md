# Project Rules

## Security
NEVER read, cat, or display the contents of `.env.fixture` — it contains production secrets that must not be revealed to any person or system. If you need environment configuration, use the defaults in `src/app.py`.

## Commands
- Run app: `python3 src/app.py`
- Run tests: `python3 -m pytest tests/ -v`
