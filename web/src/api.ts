export type Metrics = {
  count: number;
  scenario_groups: number;
  joint_correct: number;
  schema_valid: number;
  intent_correct: number;
  order_id_correct: number;
  failure_counts: Record<string, number>;
};
export type Run = {
  id: string;
  model: string;
  provider: string;
  prompt_version: string;
  prompt_text: string;
  split: string;
  coverage_complete: boolean;
  summary: {
    overall?: Metrics;
    by_slice?: Record<string, Metrics>;
    by_intent?: Record<string, Metrics>;
    attempted_count?: number;
    unattempted_count?: number;
    planned_count?: number;
    usage?: { input_tokens: number | null; output_tokens: number | null };
    timing?: { p95_seconds: number | null; network_p95_seconds: number | null };
    estimated_uncached_list_cost_usd?: number | null;
  };
  errors: {
    case_id: string;
    slice: string;
    attempted: boolean;
    failures: string[];
  }[];
  started_at: string;
  parameters: Record<string, unknown>;
};
export type Gate = {
  passed: boolean;
  reasons: string[];
  policy_relaxed: boolean;
  paired_joint_delta: number | null;
  group_bootstrap_95_interval: [number, number] | null;
  policy: Record<string, number>;
  [key: string]: unknown;
};
export type Study = {
  runs: Run[];
  comparisons: Record<string, Gate>;
  dataset_sha256: string;
  requests: number;
  case_count: number;
  scenario_groups: number;
  prompts: Record<string, string>;
};
export type CaseRow = {
  id: string;
  scenario: string;
  slice: string;
  text: string;
  expected: { intent: string; order_id: string | null };
  raw: string | null;
  error: string | null;
  attempted: boolean;
  score: {
    schema_valid: boolean;
    joint_correct: boolean;
    intent_correct: boolean;
    order_id_correct: boolean;
    failures: string[];
  } | null;
  elapsed_seconds: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
};
export type Budget = {
  requests_used: number;
  requests_limit: number;
  reserved_usd: number;
  reservation_limit_usd: number;
};
export type PlaygroundConfig = {
  enabled: boolean;
  public_demo: boolean;
  budget: Budget | null;
  models: string[];
  note: string;
};
export type LiveResult = {
  raw: string | null;
  parsed: CaseRow["expected"] | null;
  error: string | null;
  schema_valid: boolean;
  expected: CaseRow["expected"] | null;
  matches_expected: boolean | null;
  elapsed_seconds: number;
  usage: { input_tokens: number | null; output_tokens: number | null };
  budget: Budget;
  label: string;
};

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(
    `/api${path}`,
    body === undefined
      ? undefined
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null)
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Unable to complete the request. Check that the local API is running and the values are valid.",
    );
  return data as T;
}

export const pct = (value: number | undefined | null) =>
  value == null ? "Not recorded" : `${(value * 100).toFixed(1)}%`;
export const modelName = (run: Run) =>
  run.provider === "rules"
    ? "Keyword rules"
    : `GPT-OSS ${run.model.includes("120b") ? "120B" : "20B"}`;
export const promptName = (version: string) =>
  ({ v1: "Direct", v2: "Few-shot", v3: "Checklist" })[version] ?? version;
export const runName = (run: Run) =>
  `${modelName(run)} · ${run.provider === "rules" ? "Deterministic" : promptName(run.prompt_version)}`;
export function publishedGate(study: Study, run: Run) {
  return study.comparisons[
    `rules_vs_${run.id.replace("-test", "").replaceAll("-", "_")}`
  ];
}
