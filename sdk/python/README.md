# Cogniscope SDK

Python SDK for instrumenting AI agent runs and publishing trace telemetry to Cogniscope.

## Install

```bash
pip install -e .
```

## Quick Start

```python
from cogniscope_sdk import CogniscopeClient

client = CogniscopeClient(
    base_url="http://localhost:8000/api/v1",
    api_key="<your-cogniscope-api-key>",
)

run_id = client.start_trace(agent_name="planner-agent")

step_id = client.log_step(
    run_id=run_id,
    step_type="llm",
    name="plan",
    prompt="Create a plan",
    response="1) search, 2) summarize",
    model_name="gpt-4.1-mini",
    latency_ms=320,
)

client.record_tool_call(
    run_id=run_id,
    step_id=step_id,
    tool_name="web_search",
    input_payload={"query": "ai observability"},
    output_payload={"hits": 10},
    execution_time_ms=140,
)

client.end_trace(run_id=run_id, status="success")
```