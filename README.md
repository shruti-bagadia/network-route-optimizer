# Network Route Optimizer

REST API that models a network of servers as a directed graph and finds the
lowest-latency route between two servers.

- Requirements: [docs/requirements.md](docs/requirements.md)
- Design decisions: [docs/decisions.md](docs/decisions.md)

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements-dev.txt
```

## Run the API

```bash
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

Data is stored in `network.db` (SQLite) in the project root. Set `DATABASE_URL` to use a different database.

## Run tests

```bash
pytest
```
