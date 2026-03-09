import Link from "next/link";

import { APIError, getMetrics, getRuns, type MetricsOverview, type RunSummary } from "@/lib/api";

type DashboardProps = {
  searchParams: Promise<{
    q?: string;
    status?: string;
    project?: string;
  }>;
};

const EMPTY_METRICS: MetricsOverview = {
  total_runs: 0,
  successful_runs: 0,
  failed_runs: 0,
  running_runs: 0,
  failure_rate: 0,
  avg_latency_ms: 0,
  total_tokens: 0,
  total_cost_usd: "0",
  runs_last_24h: 0,
  daily: [],
};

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

function usd(value: string): string {
  return `$${Number(value || 0).toFixed(4)}`;
}

function ms(value: number | null): string {
  if (value == null) {
    return "-";
  }
  return `${value.toLocaleString()} ms`;
}

export default async function DashboardPage({ searchParams }: DashboardProps) {
  const resolved = await searchParams;
  const q = resolved.q ?? "";
  const status = resolved.status ?? "";
  const project = resolved.project ?? "";

  let metrics: MetricsOverview = EMPTY_METRICS;
  let runs: RunSummary[] = [];
  let loadError: string | null = null;

  try {
    [metrics, runs] = await Promise.all([
      getMetrics(project || undefined),
      getRuns({ q: q || undefined, status: status || undefined, project: project || undefined }),
    ]);
  } catch (error) {
    if (error instanceof APIError) {
      loadError = error.message;
    } else if (error instanceof Error) {
      loadError = error.message;
    } else {
      loadError = "Unknown error while loading dashboard data.";
    }
  }

  return (
    <main>
      <header className="topbar">
        <div className="title-block">
          <h1>Cogniscope</h1>
          <p>Observe, debug, and optimize multi-step AI agent workflows.</p>
        </div>
      </header>

      {loadError && (
        <div className="error-card">
          Unable to load data from the backend API. {loadError}
        </div>
      )}

      <form className="panel filter-form" method="get">
        <input name="q" defaultValue={q} placeholder="Search by run id or agent" />
        <select name="status" defaultValue={status}>
          <option value="">All statuses</option>
          <option value="running">Running</option>
          <option value="success">Success</option>
          <option value="failed">Failed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <input name="project" defaultValue={project} placeholder="Project slug" />
        <button type="submit">Apply Filters</button>
      </form>

      <section className="metrics-grid">
        <article className="metric-card panel">
          <div className="label">Total Runs</div>
          <div className="value">{metrics.total_runs.toLocaleString()}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Failure Rate</div>
          <div className="value">{(metrics.failure_rate * 100).toFixed(2)}%</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Avg Latency</div>
          <div className="value">{ms(Math.round(metrics.avg_latency_ms || 0))}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Tokens</div>
          <div className="value">{metrics.total_tokens.toLocaleString()}</div>
        </article>
        <article className="metric-card panel">
          <div className="label">Total Cost</div>
          <div className="value">{usd(metrics.total_cost_usd)}</div>
        </article>
      </section>

      <section className="panel table-wrap">
        <table className="runs-table">
          <thead>
            <tr>
              <th>Run</th>
              <th>Agent</th>
              <th>Status</th>
              <th>Start</th>
              <th>Latency</th>
              <th>Tokens</th>
              <th>Cost</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.run_id}>
                <td className="mono">
                  <Link href={`/traces/${run.run_id}`}>{run.run_id.slice(0, 8)}</Link>
                </td>
                <td>{run.agent_name}</td>
                <td>
                  <span className={statusClass(run.status)}>{run.status}</span>
                </td>
                <td>{new Date(run.start_time).toLocaleString()}</td>
                <td>{ms(run.total_latency_ms)}</td>
                <td>{run.total_tokens.toLocaleString()}</td>
                <td>{usd(run.total_cost_usd)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {runs.length === 0 && <div className="empty-card">No runs found for the selected filters.</div>}
      </section>
    </main>
  );
}
