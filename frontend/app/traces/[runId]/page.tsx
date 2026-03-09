import Link from "next/link";

import { WorkflowGraph } from "@/components/workflow-graph";
import { APIError, getRun, type RunDetail } from "@/lib/api";

type RunPageProps = {
  params: Promise<{
    runId: string;
  }>;
};

function usd(value: string): string {
  return `$${Number(value || 0).toFixed(4)}`;
}

function ms(value: number | null): string {
  if (value == null) {
    return "-";
  }
  return `${value.toLocaleString()} ms`;
}

function statusClass(status: string): string {
  switch (status) {
    case "success":
      return "badge success";
    case "failed":
      return "badge failed";
    case "running":
      return "badge running";
    default:
      return "badge cancelled";
  }
}

export default async function RunPage({ params }: RunPageProps) {
  const { runId } = await params;

  let run: RunDetail | null = null;
  let loadError: string | null = null;

  try {
    run = await getRun(runId);
  } catch (error) {
    if (error instanceof APIError) {
      loadError = error.message;
    } else if (error instanceof Error) {
      loadError = error.message;
    } else {
      loadError = "Unknown error while loading run details.";
    }
  }

  if (!run) {
    return (
      <main>
        <header className="topbar">
          <div className="title-block">
            <p>
              <Link href="/">Back to dashboard</Link>
            </p>
            <h1>Run {runId}</h1>
          </div>
        </header>

        <div className="error-card">
          Unable to load this run from the backend API. {loadError}
        </div>
      </main>
    );
  }

  return (
    <main>
      <header className="topbar">
        <div className="title-block">
          <p>
            <Link href="/">Back to dashboard</Link>
          </p>
          <h1>Run {run.run_id}</h1>
          <p>{run.agent_name}</p>
        </div>
      </header>

      <section className="metrics-grid">
        <article className="metric-card panel">
          <div className="label">Status</div>
          <div className="value">
            <span className={statusClass(run.status)}>{run.status}</span>
          </div>
        </article>
        <article className="metric-card panel">
          <div className="label">Duration</div>
          <div className="value">{ms(run.total_latency_ms)}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Input Tokens</div>
          <div className="value">{run.input_tokens.toLocaleString()}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Output Tokens</div>
          <div className="value">{run.output_tokens.toLocaleString()}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Cost</div>
          <div className="value">{usd(run.total_cost_usd)}</div>
        </article>
      </section>

      {run.error_message && <div className="error-card">{run.error_message}</div>}

      <WorkflowGraph steps={run.steps} />

      <section className="two-col" style={{ marginTop: "1rem" }}>
        <div className="panel" style={{ padding: "0.9rem" }}>
          <h2>Execution Steps</h2>
          <div className="step-grid" style={{ marginTop: "0.8rem" }}>
            {run.steps.map((step) => (
              <article key={step.step_id} className="step-card">
                <h3>
                  {step.index}. {step.name || step.step_type}
                </h3>
                <div className="kv">
                  <span>Type: {step.step_type}</span>
                  <span>Status: {step.status}</span>
                  <span>Latency: {ms(step.latency_ms)}</span>
                  <span>Model: {step.model_name || "-"}</span>
                  <span>Tokens: {step.total_tokens}</span>
                </div>
                {step.prompt && (
                  <div>
                    <h4>Prompt</h4>
                    <pre className="text-block">{step.prompt}</pre>
                  </div>
                )}
                {step.response && (
                  <div>
                    <h4>Response</h4>
                    <pre className="text-block">{step.response}</pre>
                  </div>
                )}
              </article>
            ))}
            {run.steps.length === 0 && <div className="empty-card">No steps captured.</div>}
          </div>
        </div>

        <div className="panel" style={{ padding: "0.9rem" }}>
          <h2>Tool Calls and Evaluations</h2>
          <div style={{ marginTop: "0.8rem" }}>
            {run.tool_calls.map((call) => (
              <article key={call.tool_call_id} className="step-card">
                <h3>{call.tool_name}</h3>
                <div className="kv">
                  <span>Status: {call.status}</span>
                  <span>Duration: {ms(call.execution_time_ms)}</span>
                </div>
                <pre className="text-block">{JSON.stringify(call.input_payload, null, 2)}</pre>
              </article>
            ))}
            {run.tool_calls.length === 0 && <div className="empty-card">No tool calls captured.</div>}

            <div style={{ marginTop: "0.9rem" }}>
              {run.evaluations.map((evaluation) => (
                <article key={evaluation.evaluation_id} className="step-card">
                  <h3>{evaluation.method}</h3>
                  <div className="kv">
                    <span>Score: {evaluation.score}</span>
                    <span>Passed: {evaluation.passed ? "Yes" : "No"}</span>
                    <span>Evaluator: {evaluation.evaluator_model || "-"}</span>
                  </div>
                  {evaluation.rationale && <pre className="text-block">{evaluation.rationale}</pre>}
                </article>
              ))}
              {run.evaluations.length === 0 && <div className="empty-card">No evaluations captured.</div>}
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
