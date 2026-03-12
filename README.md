# Top Scorers

A small Python application that reads a CSV file of test scores, identifies the top scorer(s), persists every record to a SQLite database, and exposes the data through a RESTful API.

---

## Project Structure

```
top-scorers/
├── app/
│   ├── __init__.py
│   ├── api.py          # FastAPI REST endpoints
│   ├── csv_parser.py   # Custom CSV parser (no stdlib csv module)
│   ├── database.py     # SQLite persistence layer
│   └── scorer.py       # Core top-scorers business logic
├── tests/
│   └── test_all.py     # pytest unit tests
├── main.py             # CLI entry point
├── TestData.csv        # Sample data
├── requirements.txt
└── README.md
```

---

## Requirements

- Python 3.10+

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Running the CLI

```bash
python main.py TestData.csv
```

Expected output for the provided `TestData.csv`:

```
George Of The Jungle
Sipho Lolo

Score: 78
```

The program also writes every record to `scores.db` (created automatically).

---

## Running the API

```bash
uvicorn app.api:app --reload
```

The API will be available at `http://127.0.0.1:8000`.  
Interactive docs (Swagger UI) are at `http://127.0.0.1:8000/docs`.

### Authentication

All endpoints require the header `X-API-Key: changeme-supersecret-key`.

> In production this value should be loaded from an environment variable or secrets manager — never committed to source control.

### Endpoints

#### `POST /scores`
Add a new score.

```bash
curl -X POST http://localhost:8000/scores \
  -H "X-API-Key: changeme-supersecret-key" \
  -H "Content-Type: application/json" \
  -d '{"first_name": "Alice", "second_name": "Smith", "score": 95}'
```

#### `GET /scores/top`
Retrieve the top scorer(s).

```bash
curl http://localhost:8000/scores/top \
  -H "X-API-Key: changeme-supersecret-key"
```

#### `GET /scores/{first_name}/{second_name}`
Retrieve a specific person's score.

```bash
curl http://localhost:8000/scores/Sipho/Lolo \
  -H "X-API-Key: changeme-supersecret-key"
```

---

## Running Tests

```bash
pytest tests/ -v
```

All 16 tests should pass.

---

## Design Choices & Assumptions

### Custom CSV Parser
The brief explicitly forbids standard CSV-parsing libraries. The custom parser in `csv_parser.py` handles:
- Quoted fields (e.g. `"Of The Jungle"`)
- Commas embedded inside quoted fields
- Escaped double-quotes (`""` → `"`)
- Both Windows (`\r\n`) and Unix (`\n`) line endings

### Project Architecture
The code is split into four focused modules so each concern can be tested and evolved independently:

| Module | Responsibility |
|--------|---------------|
| `csv_parser.py` | Raw string → list of dicts |
| `scorer.py` | Business logic: find top score, format output |
| `database.py` | All SQLite I/O |
| `api.py` | HTTP interface |

`main.py` is a thin orchestrator that wires them together for the CLI.

### Database
SQLite was chosen for simplicity — zero-config, file-based, and ships with Python. The schema mirrors the CSV columns:

```sql
CREATE TABLE scores (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name  TEXT    NOT NULL,
    second_name TEXT    NOT NULL,
    score       INTEGER NOT NULL
);
```

For a production system this would be replaced with PostgreSQL or another server-grade RDBMS.

### API Security
The current implementation uses a static API key passed in the `X-API-Key` header. This is a reasonable starting point for internal tools.

For a production deployment the following steps would be taken:

1. **Environment variable** — move the key out of source code into an env var (`API_KEY`) loaded at startup.
2. **HTTPS only** — enforce TLS at the load-balancer/reverse-proxy layer so the key is never sent in plain text.
3. **OAuth2 / JWT** — replace the static key with short-lived JWTs issued by an identity provider (e.g. Auth0, Azure AD, AWS Cognito). Each token carries scopes so read-only clients cannot call the `POST` endpoint.
4. **Rate limiting** — apply per-client rate limits at the API gateway layer to prevent brute-force key enumeration.
5. **Audit logging** — log every authenticated request with the caller identity and timestamp for later review.

### Cloud Hosting (If Required)

| Component | AWS choice | Rationale |
|-----------|-----------|-----------|
| API | AWS Lambda + API Gateway (or ECS Fargate) | Serverless for low traffic; Fargate for sustained load. Both integrate with ALB for TLS termination. |
| Database | Amazon RDS (PostgreSQL) | Managed, highly available, automatic backups, easy to scale vertically. |
| Secrets | AWS Secrets Manager | Stores the API key / DB credentials; rotates them automatically. |
| UI | React SPA hosted on S3 + CloudFront | Static assets are cheap and fast globally. CloudFront handles HTTPS. |
| Auth | Amazon Cognito | Managed user pool; issues JWT tokens; integrates with API Gateway authorisers. |
| CI/CD | GitHub Actions → ECR → ECS | Push to `main` triggers build, image push, and rolling deployment. |

This stack keeps operational overhead low while remaining easy to evolve — e.g. swapping Lambda for ECS when the service needs persistent connections, or adding an ElastiCache layer if read-heavy query patterns emerge.

### Assumptions
- `Score` values are integers in the range 0–100.
- The CSV always has the three columns `First Name`, `Second Name`, `Score` as its first row.
- Running `main.py` multiple times appends rather than upserts — a deliberate choice to keep the loader idempotent-free and simple; a production ingestion pipeline would add a unique constraint or upsert logic.
