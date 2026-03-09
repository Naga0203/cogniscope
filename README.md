# Cogniscope

Cogniscope is an observability and debugging platform for AI agent systems.

This MVP includes:
- Django + DRF ingestion/query API
- PostgreSQL data model for runs, steps, tools, and evaluations
- Celery worker for asynchronous evaluation tasks
- Python telemetry SDK
- Next.js dashboard with run search and workflow graph visualization

## Repository Layout

- `backend/` Django API, models, Celery tasks
- `frontend/` Next.js dashboard
- `sdk/python/` installable telemetry SDK
- `docker-compose.yml` local full-stack orchestration

## Quick Start (Docker)

1. Copy environment template:
   - `cp .env.example .env`
2. Start services:
   - `docker compose up --build`
3. Create a project and ingest API key:
   - `docker compose exec backend python manage.py create_project --name "Cogniscope Demo" --slug cogniscope-demo --key-name demo`
4. Open dashboard:
   - `http://localhost:3000`
5. Backend API:
   - `http://localhost:8000/api/v1/`

## Local Development (Without Docker)

### Backend

1. `cd backend`
2. `py -m venv .venv`
3. `.\.venv\Scripts\activate`
4. `pip install -r requirements.txt`
5. Set env vars from `.env.example`
6. `python manage.py makemigrations observability`
7. `python manage.py migrate`
8. `python manage.py runserver`

### Frontend

1. `cd frontend`
2. `npm install`
3. `npm run dev`

### SDK

1. `cd sdk/python`
2. `pip install -e .`

Note: `.env.example` is optimized for local development (`localhost`). Docker services override hostnames automatically in `docker-compose.yml` so containers can still talk to each other.

## Core API Endpoints

Ingestion (API key required):
- `POST /api/v1/ingest/traces/start`
- `POST /api/v1/ingest/traces/{run_id}/steps`
- `POST /api/v1/ingest/traces/{run_id}/tools`
- `POST /api/v1/ingest/traces/{run_id}/evaluations`
- `POST /api/v1/ingest/traces/{run_id}/end`

Dashboard reads:
- `GET /api/v1/runs/`
- `GET /api/v1/runs/{run_id}/`
- `GET /api/v1/metrics/overview/`
- `GET /api/v1/health/`

Evaluation worker trigger:
- `POST /api/v1/runs/{run_id}/evaluate/`

## Telemetry SDK Example

```python
from cogniscope_sdk import CogniscopeClient

client = CogniscopeClient(
    base_url="http://localhost:8000/api/v1",
    api_key="<project-api-key>",
)

run_id = client.start_trace(agent_name="planner-agent")
step_id = client.log_step(
    run_id=run_id,
    step_type="llm",
    name="plan",
    prompt="Create a plan",
    response="1. Retrieve context\n2. Draft answer",
    model_name="gpt-4.1-mini",
    latency_ms=290,
)

client.record_tool_call(
    run_id=run_id,
    step_id=step_id,
    tool_name="search",
    input_payload={"query": "agent observability"},
    output_payload={"hits": 12},
    execution_time_ms=110,
)

client.end_trace(run_id=run_id, status="success")
```

## Notes

- The backend stores API keys hashed (SHA-256).
- The worker ships with a baseline heuristic evaluation task.
- This MVP is designed for observability workflows, not model training or LLM hosting.
- Licensing: MIT (`LICENSE`).
