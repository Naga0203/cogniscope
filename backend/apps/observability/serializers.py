from rest_framework import serializers

from .models import AgentRun, AgentStep, EvaluationResult, ToolCall


class AgentRunStartSerializer(serializers.Serializer):
    run_id = serializers.UUIDField(required=False)
    agent_name = serializers.CharField(max_length=120)
    status = serializers.ChoiceField(choices=AgentRun.RunStatus.choices, default=AgentRun.RunStatus.RUNNING)
    started_at = serializers.DateTimeField(required=False)
    metadata = serializers.JSONField(required=False)


class AgentRunEndSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=AgentRun.RunStatus.choices, default=AgentRun.RunStatus.SUCCESS)
    ended_at = serializers.DateTimeField(required=False)
    total_latency_ms = serializers.IntegerField(required=False, min_value=0)
    input_tokens = serializers.IntegerField(required=False, min_value=0)
    output_tokens = serializers.IntegerField(required=False, min_value=0)
    total_tokens = serializers.IntegerField(required=False, min_value=0)
    total_cost_usd = serializers.DecimalField(required=False, max_digits=12, decimal_places=6)
    error_message = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False)


class AgentStepCreateSerializer(serializers.Serializer):
    step_id = serializers.UUIDField(required=False)
    index = serializers.IntegerField(required=False, min_value=0, default=0)
    parent_step_id = serializers.UUIDField(required=False, allow_null=True)
    step_type = serializers.ChoiceField(choices=AgentStep.StepType.choices)
    name = serializers.CharField(required=False, allow_blank=True, max_length=160)
    prompt = serializers.CharField(required=False, allow_blank=True)
    response = serializers.CharField(required=False, allow_blank=True)
    model_name = serializers.CharField(required=False, allow_blank=True, max_length=120)
    status = serializers.ChoiceField(choices=AgentStep.StepStatus.choices, default=AgentStep.StepStatus.SUCCESS)
    latency_ms = serializers.IntegerField(required=False, min_value=0)
    input_tokens = serializers.IntegerField(required=False, min_value=0, default=0)
    output_tokens = serializers.IntegerField(required=False, min_value=0, default=0)
    total_tokens = serializers.IntegerField(required=False, min_value=0, default=0)
    cost_usd = serializers.DecimalField(required=False, max_digits=12, decimal_places=6, default=0)
    started_at = serializers.DateTimeField(required=False)
    finished_at = serializers.DateTimeField(required=False, allow_null=True)
    metadata = serializers.JSONField(required=False)


class ToolCallCreateSerializer(serializers.Serializer):
    tool_call_id = serializers.UUIDField(required=False)
    step_id = serializers.UUIDField(required=False, allow_null=True)
    tool_name = serializers.CharField(max_length=160)
    input_payload = serializers.JSONField(required=False)
    output_payload = serializers.JSONField(required=False)
    execution_time_ms = serializers.IntegerField(required=False, min_value=0)
    status = serializers.ChoiceField(choices=ToolCall.ToolStatus.choices, default=ToolCall.ToolStatus.SUCCESS)
    error_message = serializers.CharField(required=False, allow_blank=True)
    called_at = serializers.DateTimeField(required=False)


class EvaluationCreateSerializer(serializers.Serializer):
    step_id = serializers.UUIDField(required=False, allow_null=True)
    method = serializers.CharField(max_length=120)
    score = serializers.DecimalField(max_digits=5, decimal_places=4)
    passed = serializers.BooleanField(required=False, default=False)
    rationale = serializers.CharField(required=False, allow_blank=True)
    evaluator_model = serializers.CharField(required=False, allow_blank=True, max_length=120)
    metadata = serializers.JSONField(required=False)


class ToolCallSerializer(serializers.ModelSerializer):
    class Meta:
        model = ToolCall
        fields = [
            "tool_call_id",
            "step_id",
            "tool_name",
            "input_payload",
            "output_payload",
            "execution_time_ms",
            "status",
            "error_message",
            "called_at",
        ]


class AgentStepSerializer(serializers.ModelSerializer):
    tool_calls = ToolCallSerializer(many=True, read_only=True)

    class Meta:
        model = AgentStep
        fields = [
            "step_id",
            "index",
            "parent_step_id",
            "step_type",
            "name",
            "prompt",
            "response",
            "model_name",
            "status",
            "latency_ms",
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "cost_usd",
            "started_at",
            "finished_at",
            "metadata",
            "tool_calls",
        ]


class EvaluationResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvaluationResult
        fields = [
            "evaluation_id",
            "step_id",
            "method",
            "score",
            "passed",
            "rationale",
            "evaluator_model",
            "metadata",
            "created_at",
        ]


class AgentRunListSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentRun
        fields = [
            "run_id",
            "project_id",
            "agent_name",
            "status",
            "start_time",
            "end_time",
            "total_latency_ms",
            "total_tokens",
            "total_cost_usd",
        ]


class AgentRunDetailSerializer(serializers.ModelSerializer):
    steps = AgentStepSerializer(many=True, read_only=True)
    tool_calls = ToolCallSerializer(many=True, read_only=True)
    evaluations = EvaluationResultSerializer(many=True, read_only=True)

    class Meta:
        model = AgentRun
        fields = [
            "run_id",
            "project_id",
            "agent_name",
            "status",
            "start_time",
            "end_time",
            "total_latency_ms",
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "total_cost_usd",
            "error_message",
            "metadata",
            "steps",
            "tool_calls",
            "evaluations",
            "created_at",
            "updated_at",
        ]