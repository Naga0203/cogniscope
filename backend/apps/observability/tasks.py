from decimal import Decimal

from celery import shared_task

from .models import AgentRun, AgentStep, EvaluationResult


@shared_task
def evaluate_run_quality(run_id: str) -> dict:
    """
    Simple baseline evaluation for MVP:
    - penalizes failed runs
    - rewards a non-empty final response
    """
    run = AgentRun.objects.get(run_id=run_id)
    last_response_step = (
        AgentStep.objects.filter(run=run, step_type=AgentStep.StepType.RESPONSE)
        .order_by("-index", "-created_at")
        .first()
    )

    score = Decimal("0.2")

    if run.status == AgentRun.RunStatus.SUCCESS:
        score += Decimal("0.4")

    if last_response_step and last_response_step.response.strip():
        score += Decimal("0.4")

    score = min(score, Decimal("1.0"))
    passed = score >= Decimal("0.6")

    evaluation = EvaluationResult.objects.create(
        run=run,
        step=last_response_step,
        method="baseline_heuristic",
        score=score,
        passed=passed,
        rationale="Heuristic score based on run success and final response presence.",
        evaluator_model="internal-baseline",
    )

    return {
        "run_id": str(run.run_id),
        "evaluation_id": str(evaluation.evaluation_id),
        "score": str(score),
        "passed": passed,
    }