export type RunSummary = {
  run_id: string;
  project_id: string;
  agent_name: string;
  status: "running" | "success" | "failed" | "cancelled";
  start_time: string;
  end_time: string | null;
  total_latency_ms: number | null;
  total_tokens: number;
  total_cost_usd: string;
};

export type ToolCall = {
  tool_call_id: string;
  step_id: string | null;
  tool_name: string;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  execution_time_ms: number | null;
  status: string;
  error_message: string;
  called_at: string;
};

export type AgentStep = {
  step_id: string;
  index: number;
  parent_step_id: string | null;
  step_type: string;
  name: string;
  prompt: string;
  response: string;
  model_name: string;
  status: string;
  latency_ms: number | null;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: string;
  started_at: string;
  finished_at: string | null;
  metadata: Record<string, unknown>;
  tool_calls: ToolCall[];
};

export type Evaluation = {
  evaluation_id: string;
  step_id: string | null;
  method: string;
  score: string;
  passed: boolean;
  rationale: string;
  evaluator_model: string;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type RunDetail = {
  run_id: string;
  project_id: string;
  agent_name: string;
  status: string;
  start_time: string;
  end_time: string | null;
  total_latency_ms: number | null;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  total_cost_usd: string;
  error_message: string;
  metadata: Record<string, unknown>;
  steps: AgentStep[];
  tool_calls: ToolCall[];
  evaluations: Evaluation[];
  created_at: string;
  updated_at: string;
};

export type MetricsOverview = {
  total_runs: number;
  successful_runs: number;
  failed_runs: number;
  running_runs: number;
  failure_rate: number;
  avg_latency_ms: number;
  total_tokens: number;
  total_cost_usd: string;
  runs_last_24h: number;
  daily: Array<{
    date: string;
    runs: number;
    tokens: number;
    cost: string;
  }>;
};

const API_URL = process.env.NEXT_PUBLIC_COGNISCOPE_API_URL ?? "http://localhost:8000/api/v1";

export class APIError extends Error {
  status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = "APIError";
    this.status = status;
  }
}

async function apiFetch<T>(path: string): Promise<T> {
  let response: Response;

  try {
    response = await fetch(`${API_URL}${path}`, {
      cache: "no-store",
    });
  } catch (error) {
    const detail = error instanceof Error ? error.message : "Unknown network error";
    throw new APIError(`Unable to reach Cogniscope API at ${API_URL}. ${detail}`);
  }

  if (!response.ok) {
    const responseText = await response.text();
    const compactBody = responseText.trim().replace(/\s+/g, " ").slice(0, 180);
    const detail = compactBody ? ` - ${compactBody}` : "";

    throw new APIError(`API ${response.status} ${response.statusText}${detail}`, response.status);
  }

  return (await response.json()) as T;
}

export async function getMetrics(project?: string): Promise<MetricsOverview> {
  const query = project ? `?project=${encodeURIComponent(project)}` : "";
  return apiFetch<MetricsOverview>(`/metrics/overview/${query}`);
}

export async function getRuns(params: {
  q?: string;
  status?: string;
  project?: string;
  ordering?: string;
} = {}): Promise<RunSummary[]> {
  const query = new URLSearchParams();

  if (params.q) {
    query.set("search", params.q);
  }
  if (params.status) {
    query.set("status", params.status);
  }
  if (params.project) {
    query.set("project__slug", params.project);
  }
  if (params.ordering) {
    query.set("ordering", params.ordering);
  }

  const suffix = query.toString() ? `?${query.toString()}` : "";
  return apiFetch<RunSummary[]>(`/runs/${suffix}`);
}

export async function getRun(runId: string): Promise<RunDetail> {
  return apiFetch<RunDetail>(`/runs/${runId}/`);
}
