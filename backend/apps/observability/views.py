import uuid
from decimal import Decimal

from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import APIKeyAuthentication
from .models import AgentRun, AgentStep, EvaluationResult, Project, ToolCall, TraceEvent
from .permissions import HasValidAPIKey
from .serializers import (
    AgentRunDetailSerializer,
    AgentRunEndSerializer,
    AgentRunListSerializer,
    AgentRunStartSerializer,
    AgentStepCreateSerializer,
    EvaluationCreateSerializer,
    ToolCallCreateSerializer,
)
from .tasks import evaluate_run_quality


def _get_run_for_project(project: Project, run_id: uuid.UUID) -> AgentRun:
    run = get_object_or_404(AgentRun, run_id=run_id)
    if run.project_id != project.id:
        raise ValueError("Run does not belong to the authenticated project.")
    return run

class TraceStartIngestView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [HasValidAPIKey]

    def post(self, request):
        serializer = AgentRunStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        project = request.auth.project
        run_id = payload.get("run_id", uuid.uuid4())
        run = AgentRun.objects.filter(run_id=run_id).first()

        if run and run.project_id != project.id:
            return Response(
                {"detail": "run_id already exists in another project."},
                status=status.HTTP_403_FORBIDDEN,
            )

        created = False
        if run is None:
            created = True
            run = AgentRun.objects.create(
                run_id=run_id,
                project=project,
                agent_name=payload["agent_name"],
                status=payload.get("status", AgentRun.RunStatus.RUNNING),
                start_time=payload.get("started_at", timezone.now()),
                metadata=payload.get("metadata", {}),
            )
        else:
            run.agent_name = payload.get("agent_name", run.agent_name)
            run.status = payload.get("status", run.status)
            run.start_time = payload.get("started_at", run.start_time)
            if "metadata" in payload:
                run.metadata = {**run.metadata, **payload["metadata"]}
            run.save()

        TraceEvent.objects.create(
            run=run,
            event_type="trace_started",
            payload={"agent_name": run.agent_name, "status": run.status},
        )

        return Response(
            {
                "run_id": str(run.run_id),
                "project_slug": project.slug,
                "created": created,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

class TraceStepIngestView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [HasValidAPIKey]

    def post(self, request, run_id):
        serializer = AgentStepCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            run = _get_run_for_project(request.auth.project, run_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        parent_step = None
        if payload.get("parent_step_id"):
            parent_step = get_object_or_404(AgentStep, step_id=payload["parent_step_id"], run=run)

        step = AgentStep.objects.create(
            step_id=payload.get("step_id", uuid.uuid4()),
            run=run,
            index=payload.get("index", 0),
            parent_step=parent_step,
            step_type=payload["step_type"],
            name=payload.get("name", ""),
            prompt=payload.get("prompt", ""),
            response=payload.get("response", ""),
            model_name=payload.get("model_name", ""),
            status=payload.get("status", AgentStep.StepStatus.SUCCESS),
            latency_ms=payload.get("latency_ms"),
            input_tokens=payload.get("input_tokens", 0),
            output_tokens=payload.get("output_tokens", 0),
            total_tokens=payload.get("total_tokens", 0),
            cost_usd=payload.get("cost_usd", Decimal("0")),
            started_at=payload.get("started_at", timezone.now()),
            finished_at=payload.get("finished_at"),
            metadata=payload.get("metadata", {}),
        )

        TraceEvent.objects.create(
            run=run,
            event_type="step_recorded",
            payload={
                "step_id": str(step.step_id),
                "index": step.index,
                "step_type": step.step_type,
                "status": step.status,
            },
        )

        return Response(
            {
                "run_id": str(run.run_id),
                "step_id": str(step.step_id),
            },
            status=status.HTTP_201_CREATED,
        )

class TraceToolCallIngestView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [HasValidAPIKey]

    def post(self, request, run_id):
        serializer = ToolCallCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            run = _get_run_for_project(request.auth.project, run_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        step = None
        if payload.get("step_id"):
            step = get_object_or_404(AgentStep, step_id=payload["step_id"], run=run)

        tool_call = ToolCall.objects.create(
            tool_call_id=payload.get("tool_call_id", uuid.uuid4()),
            run=run,
            step=step,
            tool_name=payload["tool_name"],
            input_payload=payload.get("input_payload", {}),
            output_payload=payload.get("output_payload", {}),
            execution_time_ms=payload.get("execution_time_ms"),
            status=payload.get("status", ToolCall.ToolStatus.SUCCESS),
            error_message=payload.get("error_message", ""),
            called_at=payload.get("called_at", timezone.now()),
        )

        TraceEvent.objects.create(
            run=run,
            event_type="tool_call_recorded",
            payload={
                "tool_call_id": str(tool_call.tool_call_id),
                "tool_name": tool_call.tool_name,
                "status": tool_call.status,
            },
        )

        return Response(
            {
                "run_id": str(run.run_id),
                "tool_call_id": str(tool_call.tool_call_id),
            },
            status=status.HTTP_201_CREATED,
        )

class TraceEndIngestView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [HasValidAPIKey]

    def post(self, request, run_id):
        serializer = AgentRunEndSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            run = _get_run_for_project(request.auth.project, run_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        ended_at = payload.get("ended_at", timezone.now())
        run.end_time = ended_at
        run.status = payload.get("status", run.status)

        step_aggregates = run.steps.aggregate(
            step_input_tokens=Sum("input_tokens"),
            step_output_tokens=Sum("output_tokens"),
            step_total_tokens=Sum("total_tokens"),
            step_total_cost=Sum("cost_usd"),
        )

        run.input_tokens = payload.get("input_tokens", step_aggregates.get("step_input_tokens") or 0)
        run.output_tokens = payload.get("output_tokens", step_aggregates.get("step_output_tokens") or 0)
        run.total_tokens = payload.get("total_tokens", step_aggregates.get("step_total_tokens") or 0)
        run.total_cost_usd = payload.get("total_cost_usd", step_aggregates.get("step_total_cost") or Decimal("0"))

        if payload.get("total_latency_ms") is not None:
            run.total_latency_ms = payload["total_latency_ms"]
        elif run.start_time and run.end_time:
            run.total_latency_ms = int((run.end_time - run.start_time).total_seconds() * 1000)

        if "error_message" in payload:
            run.error_message = payload.get("error_message", "")

        if "metadata" in payload:
            run.metadata = {**run.metadata, **payload["metadata"]}

        run.save()

        TraceEvent.objects.create(
            run=run,
            event_type="trace_finished",
            payload={
                "status": run.status,
                "total_tokens": run.total_tokens,
                "total_cost_usd": str(run.total_cost_usd),
            },
        )

        return Response(
            {
                "run_id": str(run.run_id),
                "status": run.status,
                "total_tokens": run.total_tokens,
                "total_cost_usd": str(run.total_cost_usd),
            },
            status=status.HTTP_200_OK,
        )

class EvaluationIngestView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [HasValidAPIKey]

    def post(self, request, run_id):
        serializer = EvaluationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            run = _get_run_for_project(request.auth.project, run_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)

        step = None
        if payload.get("step_id"):
            step = get_object_or_404(AgentStep, step_id=payload["step_id"], run=run)

        evaluation = EvaluationResult.objects.create(
            run=run,
            step=step,
            method=payload["method"],
            score=payload["score"],
            passed=payload.get("passed", False),
            rationale=payload.get("rationale", ""),
            evaluator_model=payload.get("evaluator_model", ""),
            metadata=payload.get("metadata", {}),
        )

        return Response(
            {
                "run_id": str(run.run_id),
                "evaluation_id": str(evaluation.evaluation_id),
            },
            status=status.HTTP_201_CREATED,
        )

class AgentRunListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = AgentRunListSerializer
    queryset = AgentRun.objects.select_related("project")
    filterset_fields = ["project__slug", "agent_name", "status"]
    search_fields = ["agent_name", "run_id"]
    ordering_fields = ["start_time", "end_time", "total_tokens", "total_cost_usd", "total_latency_ms"]
    ordering = ["-start_time"]


class AgentRunDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = AgentRunDetailSerializer
    lookup_field = "run_id"
    queryset = AgentRun.objects.select_related("project").prefetch_related(
        "steps",
        "steps__tool_calls",
        "tool_calls",
        "evaluations",
    )


class MetricsOverviewView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = AgentRun.objects.all()

        project_slug = request.query_params.get("project")
        if project_slug:
            queryset = queryset.filter(project__slug=project_slug)

        aggregates = queryset.aggregate(
            total_runs=Count("run_id"),
            successful_runs=Count("run_id", filter=Q(status=AgentRun.RunStatus.SUCCESS)),
            failed_runs=Count("run_id", filter=Q(status=AgentRun.RunStatus.FAILED)),
            running_runs=Count("run_id", filter=Q(status=AgentRun.RunStatus.RUNNING)),
            avg_latency_ms=Avg("total_latency_ms"),
            total_tokens=Sum("total_tokens"),
            total_cost_usd=Sum("total_cost_usd"),
        )

        total_runs = aggregates.get("total_runs") or 0
        failed_runs = aggregates.get("failed_runs") or 0
        failure_rate = round((failed_runs / total_runs), 4) if total_runs else 0

        since_24h = timezone.now() - timezone.timedelta(hours=24)
        runs_last_24h = queryset.filter(start_time__gte=since_24h).count()

        daily = (
            queryset.annotate(date=TruncDate("start_time"))
            .values("date")
            .annotate(
                runs=Count("run_id"),
                tokens=Sum("total_tokens"),
                cost=Sum("total_cost_usd"),
            )
            .order_by("-date")[:14]
        )

        return Response(
            {
                "total_runs": total_runs,
                "successful_runs": aggregates.get("successful_runs") or 0,
                "failed_runs": failed_runs,
                "running_runs": aggregates.get("running_runs") or 0,
                "failure_rate": failure_rate,
                "avg_latency_ms": aggregates.get("avg_latency_ms") or 0,
                "total_tokens": aggregates.get("total_tokens") or 0,
                "total_cost_usd": str(aggregates.get("total_cost_usd") or Decimal("0")),
                "runs_last_24h": runs_last_24h,
                "daily": list(daily),
            }
        )



class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "timestamp": timezone.now().isoformat(),
            },
            status=status.HTTP_200_OK,
        )

class RunEvaluationTriggerView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, run_id):
        run = get_object_or_404(AgentRun, run_id=run_id)
        task = evaluate_run_quality.delay(str(run.run_id))
        return Response(
            {
                "run_id": str(run.run_id),
                "task_id": task.id,
                "status": "queued",
            },
            status=status.HTTP_202_ACCEPTED,
        )

