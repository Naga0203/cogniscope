from django.urls import path

from .views import (
    AgentRunDetailView,
    AgentRunListView,
    EvaluationIngestView,
    HealthCheckView,
    MetricsOverviewView,
    RunEvaluationTriggerView,
    TraceEndIngestView,
    TraceStartIngestView,
    TraceStepIngestView,
    TraceToolCallIngestView,
)

urlpatterns = [
    path("ingest/traces/start", TraceStartIngestView.as_view(), name="ingest-trace-start"),
    path("ingest/traces/<uuid:run_id>/steps", TraceStepIngestView.as_view(), name="ingest-trace-step"),
    path("ingest/traces/<uuid:run_id>/tools", TraceToolCallIngestView.as_view(), name="ingest-trace-tool"),
    path("ingest/traces/<uuid:run_id>/end", TraceEndIngestView.as_view(), name="ingest-trace-end"),
    path("ingest/traces/<uuid:run_id>/evaluations", EvaluationIngestView.as_view(), name="ingest-trace-evaluation"),
    path("runs/", AgentRunListView.as_view(), name="run-list"),
    path("runs/<uuid:run_id>/", AgentRunDetailView.as_view(), name="run-detail"),
    path("runs/<uuid:run_id>/evaluate/", RunEvaluationTriggerView.as_view(), name="run-evaluate"),
    path("metrics/overview/", MetricsOverviewView.as_view(), name="metrics-overview"),
    path("health/", HealthCheckView.as_view(), name="health"),
]
