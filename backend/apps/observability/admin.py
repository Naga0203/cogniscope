from django.contrib import admin

from .models import AgentRun, AgentStep, EvaluationResult, IngestAPIKey, Project, ToolCall, TraceEvent


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    search_fields = ("name", "slug")
    list_filter = ("is_active",)


@admin.register(IngestAPIKey)
class IngestAPIKeyAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "prefix", "is_active", "last_used_at", "created_at")
    search_fields = ("name", "project__name", "project__slug", "prefix")
    list_filter = ("is_active", "project")


@admin.register(AgentRun)
class AgentRunAdmin(admin.ModelAdmin):
    list_display = ("run_id", "project", "agent_name", "status", "start_time", "end_time", "total_cost_usd")
    search_fields = ("run_id", "agent_name", "project__slug")
    list_filter = ("status", "project")


@admin.register(AgentStep)
class AgentStepAdmin(admin.ModelAdmin):
    list_display = ("step_id", "run", "index", "step_type", "status", "latency_ms")
    search_fields = ("step_id", "run__run_id", "name", "model_name")
    list_filter = ("step_type", "status")


@admin.register(ToolCall)
class ToolCallAdmin(admin.ModelAdmin):
    list_display = ("tool_call_id", "run", "tool_name", "status", "execution_time_ms", "called_at")
    search_fields = ("tool_call_id", "run__run_id", "tool_name")
    list_filter = ("status", "tool_name")


@admin.register(EvaluationResult)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = ("evaluation_id", "run", "method", "score", "passed", "created_at")
    search_fields = ("evaluation_id", "run__run_id", "method")
    list_filter = ("method", "passed")


@admin.register(TraceEvent)
class TraceEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "run", "event_type", "received_at")
    search_fields = ("event_id", "event_type", "run__run_id")
    list_filter = ("event_type",)