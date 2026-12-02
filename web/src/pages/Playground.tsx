import { useEffect, useState } from "react";
import { Code2, Play, ShieldCheck, Braces } from "lucide-react";
import { api, promptName } from "../api";
import type { Study, PlaygroundConfig, LiveResult } from "../api";
import { Panel, Badge, PageTitle, Notice, Code } from "../ui";
import { useCases } from "../hooks";
function Playground({ study }: { study: Study }) {
  const { rows } = useCases("120b-v1-test"),
    [config, setConfig] = useState<PlaygroundConfig | null>(null),
    [model, setModel] = useState("openai/gpt-oss-20b"),
    [prompt, setPrompt] = useState("v1"),
    [message, setMessage] = useState(""),
    [sample, setSample] = useState(""),
    [custom, setCustom] = useState(false),
    [system, setSystem] = useState(study.prompts.v1),
    [outcome, setOutcome] = useState<{
      signature: string;
      data: LiveResult;
    } | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useEffect(() => {
    api<PlaygroundConfig>("/playground")
      .then(setConfig)
      .catch((e) => setError(e.message));
  }, []);
  const signature = JSON.stringify([
    model,
    prompt,
    message,
    sample,
    custom,
    custom ? system : null,
  ]);
  const result = outcome?.signature === signature ? outcome.data : null;
  const examples = rows.filter((r) =>
    ["test-001-0", "test-010-0", "test-033-0", "test-045-3"].includes(r.id),
  );
  const run = async () => {
    setBusy(true);
    setError("");
    setOutcome(null);
    try {
      const data = await api<LiveResult>("/playground", {
        model,
        prompt,
        message,
        sample_id: sample || null,
        custom_prompt: custom ? system : null,
      });
      setOutcome({ signature, data });
      setConfig((old) => (old ? { ...old, budget: data.budget } : old));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <PageTitle
        kicker="SINGLE-CASE LAB"
        title="Try a real support message"
        description="Inspect one live response. Keep experiments separate from benchmark evidence."
      />
      <Notice>
        Messages are sent to Groq when you run a live request. Use synthetic
        text. Custom inputs have no accuracy score without a reference answer.
      </Notice>
      <div className="playground-grid">
        <Panel
          title="Request configuration"
          action={
            <Badge tone={config?.enabled ? "good" : "warn"}>
              {config?.enabled ? "Live enabled locally" : "Live disabled"}
            </Badge>
          }
        >
          <div className="two-fields">
            <label className="field-label">
              Model
              <select value={model} onChange={(e) => setModel(e.target.value)}>
                <option value="openai/gpt-oss-20b">GPT-OSS 20B</option>
                <option value="openai/gpt-oss-120b">GPT-OSS 120B</option>
              </select>
            </label>
            <label className="field-label">
              Prompt
              <select
                value={prompt}
                onChange={(e) => {
                  setPrompt(e.target.value);
                  setSystem(study.prompts[e.target.value]);
                }}
              >
                {Object.keys(study.prompts).map((p) => (
                  <option value={p} key={p}>
                    {promptName(p)} · {p}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label className="field-label example-select">
            Start with a recorded example
            <select
              value={sample}
              onChange={(e) => {
                setSample(e.target.value);
                setMessage(
                  examples.find((r) => r.id === e.target.value)?.text ?? "",
                );
              }}
            >
              <option value="">Write your own message</option>
              {examples.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.expected.intent.replace("_", " ")} · {r.slice}
                </option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Support message
            <textarea
              aria-label="Support message"
              value={message}
              maxLength={8000}
              placeholder="e.g. I returned my headphones for ORD-123456. When will I get my money back?"
              onChange={(e) => {
                setMessage(e.target.value);
                setSample("");
              }}
            />
          </label>
          <div className="input-meta">
            <span>{message.length.toLocaleString()} / 8,000 characters</span>
            <span>JSON output · 512-token cap</span>
          </div>
          <details className="prompt-details">
            <summary>
              <Code2 size={16} />
              Inspect or edit the system prompt
            </summary>
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={custom}
                onChange={(e) => setCustom(e.target.checked)}
              />
              Use a custom prompt for this diagnostic
            </label>
            <textarea
              className="system-editor"
              aria-label="System prompt"
              value={custom ? system : study.prompts[prompt]}
              readOnly={!custom}
              maxLength={6000}
              onChange={(e) => setSystem(e.target.value)}
            />
            {custom && (
              <p className="small-note">
                Custom instructions are outside the published experiment.
              </p>
            )}
          </details>
          {!config?.enabled && (
            <Notice tone="warning">
              {config?.public_demo ? (
                "Live model requests are available in the local application. This public demo keeps comparisons and policy experiments open without spending provider credits. Run locally with --live to try your own message."
              ) : (
                <>
                  Enable bounded live requests by starting the local server with{" "}
                  <code>--live</code>. The key remains on the server.
                </>
              )}
            </Notice>
          )}
          <button
            className="button primary full-width"
            onClick={run}
            disabled={
              busy ||
              !config?.enabled ||
              !message.trim() ||
              (custom && !system.trim())
            }
          >
            {busy ? <span className="spinner" /> : <Play size={16} />}{" "}
            {busy ? "Waiting for the model…" : "Run one live request"}
          </button>
          <div className="budget-note">
            <ShieldCheck size={15} />
            {config?.public_demo
              ? "Public demo uses recorded evidence; no paid requests are sent."
              : config?.budget
                ? `${config.budget.requests_used} / ${config.budget.requests_limit} shared requests used today · no automatic retries`
                : config
                  ? "Live requests are disabled; budget counters are unavailable."
                  : "Loading local budget…"}
          </div>
        </Panel>
        <Panel
          title="Response inspector"
          description="New diagnostic · does not update recorded scores."
        >
          {error && <Notice tone="error">{error}</Notice>}
          {busy ? (
            <div className="gate-empty" role="status">
              <span className="spinner large" />
              <h3>One request, one outcome</h3>
              <p>
                Waiting within the server-enforced timeout. No retries are sent.
              </p>
            </div>
          ) : result ? (
            <>
              <div className="detail-tags">
                <Badge tone={result.schema_valid ? "good" : "bad"}>
                  {result.schema_valid ? "Schema valid" : "Schema failed"}
                </Badge>
                {result.error && (
                  <Badge tone="bad">{result.error.replaceAll("_", " ")}</Badge>
                )}
              </div>
              <h3>Returned output</h3>
              <Code value={result.raw ?? "No output returned"} />
              {result.expected && (
                <>
                  <h3>Reference answer</h3>
                  <Code value={result.expected} />
                  <Badge tone={result.matches_expected ? "good" : "bad"}>
                    {result.matches_expected
                      ? "Matches expected labels"
                      : "Does not match expected labels"}
                  </Badge>
                </>
              )}
              <dl className="detail-list">
                <div>
                  <dt>Request duration</dt>
                  <dd>{result.elapsed_seconds.toFixed(3)} s</dd>
                </div>
                <div>
                  <dt>Input / output tokens</dt>
                  <dd>
                    {result.usage.input_tokens ?? "Unknown"} /{" "}
                    {result.usage.output_tokens ?? "Unknown"}
                  </dd>
                </div>
                <div>
                  <dt>Actual billed cost</dt>
                  <dd>Unknown</dd>
                </div>
              </dl>
              <Notice>
                {result.expected
                  ? "One labeled example is a diagnostic, not an accuracy benchmark."
                  : "No reference answer is available. Schema validity is not evidence of task correctness."}
              </Notice>
            </>
          ) : (
            <div className="gate-empty">
              <Braces size={48} />
              <h3>The output, without the guesswork</h3>
              <p>
                Run a sample or a custom message to inspect the exact response,
                schema check, timing and token usage.
              </p>
              <div className="output-example">
                <span>intent</span>
                <code>"refund"</code>
                <span>order_id</span>
                <code>"ORD-123456"</code>
                <small>Illustrative output shape, not a model result</small>
              </div>
            </div>
          )}
        </Panel>
      </div>
    </>
  );
}

export default Playground;
