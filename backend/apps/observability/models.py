import hashlib
import secrets
import uuid

from django.db import models
from django.utils import timezone


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"


class IngestAPIKey(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, related_name="api_keys", on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    prefix = models.CharField(max_length=16, db_index=True)
    key_hash = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = [("project", "name")]

    def __str__(self) -> str:
        return f"{self.project.slug}:{self.name}"

    @staticmethod
    def hash_key(raw_key: str) -> str:
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    @classmethod
    def create_for_project(cls, project: Project, name: str = "default"):
        raw_key = f"cog_{project.slug}_{secrets.token_urlsafe(32)}"
        key_hash = cls.hash_key(raw_key)
        prefix = raw_key[:16]
        instance = cls.objects.create(
            project=project,
            name=name,
            prefix=prefix,
            key_hash=key_hash,
        )
        return instance, raw_key


class AgentRun(models.Model):
    class RunStatus(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    run_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, related_name="runs", on_delete=models.CASCADE)
    agent_name = models.CharField(max_length=120)
    status = models.CharField(max_length=20, choices=RunStatus.choices, default=RunStatus.RUNNING)
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)
    total_latency_ms = models.PositiveIntegerField(null=True, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    total_cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_time"]
        indexes = [
            models.Index(fields=["project", "start_time"]),
            models.Index(fields=["status", "start_time"]),
        ]

    def __str__(self) -> str:
        return f"{self.run_id} ({self.agent_name})"


class AgentStep(models.Model):
    class StepType(models.TextChoices):
        PLANNER = "planner", "Planner"
        LLM = "llm", "LLM"
        RETRIEVAL = "retrieval", "Retrieval"
        TOOL = "tool", "Tool"
        MEMORY = "memory", "Memory"
        VALIDATOR = "validator", "Validator"
        RESPONSE = "response", "Response"
        SYSTEM = "system", "System"

    class StepStatus(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    step_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(AgentRun, related_name="steps", on_delete=models.CASCADE)
    index = models.PositiveIntegerField(default=0)
    parent_step = models.ForeignKey(
        "self",
        related_name="child_steps",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    step_type = models.CharField(max_length=20, choices=StepType.choices)
    name = models.CharField(max_length=160, blank=True)
    prompt = models.TextField(blank=True)
    response = models.TextField(blank=True)
    model_name = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=StepStatus.choices, default=StepStatus.SUCCESS)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["index", "created_at"]
        indexes = [
            models.Index(fields=["run", "index"]),
            models.Index(fields=["run", "step_type"]),
        ]

    def __str__(self) -> str:
        return f"{self.run.run_id}:{self.index}:{self.step_type}"


class ToolCall(models.Model):
    class ToolStatus(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"

    tool_call_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(AgentRun, related_name="tool_calls", on_delete=models.CASCADE)
    step = models.ForeignKey(
        AgentStep,
        related_name="tool_calls",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    tool_name = models.CharField(max_length=160)
    input_payload = models.JSONField(default=dict, blank=True)
    output_payload = models.JSONField(default=dict, blank=True)
    execution_time_ms = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=ToolStatus.choices, default=ToolStatus.SUCCESS)
    error_message = models.TextField(blank=True)
    called_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-called_at"]
        indexes = [
            models.Index(fields=["run", "called_at"]),
            models.Index(fields=["tool_name", "called_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.run.run_id}:{self.tool_name}"


class EvaluationResult(models.Model):
    evaluation_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(AgentRun, related_name="evaluations", on_delete=models.CASCADE)
    step = models.ForeignKey(
        AgentStep,
        related_name="evaluations",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    method = models.CharField(max_length=120)
    score = models.DecimalField(max_digits=5, decimal_places=4)
    passed = models.BooleanField(default=False)
    rationale = models.TextField(blank=True)
    evaluator_model = models.CharField(max_length=120, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["run", "method"]),
            models.Index(fields=["method", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.run.run_id}:{self.method}:{self.score}"


class TraceEvent(models.Model):
    event_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(AgentRun, related_name="events", on_delete=models.CASCADE, null=True, blank=True)
    event_type = models.CharField(max_length=80)
    payload = models.JSONField(default=dict, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
        indexes = [
            models.Index(fields=["event_type", "received_at"]),
            models.Index(fields=["run", "received_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.event_type}:{self.received_at.isoformat()}"