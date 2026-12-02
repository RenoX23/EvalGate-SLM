import { useMemo, useState } from "react";
import { ArrowLeftRight, XCircle } from "lucide-react";
import { api, modelName, pct, promptName } from "../api";
import type { Study, Gate, CaseRow } from "../api";
import {
  Panel,
  Badge,
  SelectRun,
  RunStatus,
  PageTitle,
  Notice,
  Drawer,
  Code,
} from "../ui";
import { useCases } from "../hooks";
function Compare({
  study,
  inspect,
}: {
  study: Study;
  inspect: (id: string) => void;
}) {
  const runs = study.runs.filter((r) => r.split === "test"),
    [left, setLeft] = useState("20b-v2-test"),
    [right, setRight] = useState("20b-v3-test");
  const a = runs.find((r) => r.id === left)!,
    b = runs.find((r) => r.id === right)!,
    [comparison, setComparison] = useState<{
      key: string;
      result: Gate;
    } | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const compare = async () => {
    setBusy(true);
    setError("");
    try {
      const result = await api<Gate>("/gate", {
        baseline: left,
        candidate: right,
      });
      setComparison({ key: left + right, result });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const result = comparison?.key === left + right ? comparison.result : null;
  return (
    <>
      <PageTitle
        kicker="CONTROLLED COMPARISON"
        title="Compare the trade-offs"
        description="Choose two runs. Follow every difference back to the same cases."
      />
      <Panel>
        <div className="compare-controls">
          <SelectRun
            label="Baseline"
            value={left}
            onChange={setLeft}
            runs={runs}
          />
          <span className="versus">vs.</span>
          <SelectRun
            label="Candidate"
            value={right}
            onChange={setRight}
            runs={runs}
          />
          <button className="button primary" disabled={busy} onClick={compare}>
            {busy ? <span className="spinner" /> : <ArrowLeftRight size={16} />}
            Compare runs
          </button>
        </div>
      </Panel>
      <div className="comparison-grid">
        {[a, b].map((r, i) => (
          <Panel
            key={`${i}-${r.id}`}
            title={i ? "Candidate" : "Baseline"}
            action={<RunStatus study={study} run={r} />}
          >
            <h3 className="config-title">{modelName(r)}</h3>
            <p className="muted">
              {promptName(r.prompt_version)} prompt ·{" "}
              {r.coverage_complete
                ? "200 complete cases"
                : "Interrupted evidence"}
            </p>
            <div className="comparison-metrics">
              <div>
                <span>Joint match</span>
                <strong>{pct(r.summary.overall?.joint_correct)}</strong>
              </div>
              <div>
                <span>Schema valid</span>
                <strong>{pct(r.summary.overall?.schema_valid)}</strong>
              </div>
            </div>
            <button className="text-button" onClick={() => inspect(r.id)}>
              Inspect this configuration
            </button>
            <dl className="detail-list">
              <div>
                <dt>Adapter duration p95</dt>
                <dd>
                  {r.summary.timing?.p95_seconds == null
                    ? "Unknown"
                    : `${r.summary.timing.p95_seconds.toFixed(3)} s`}
                </dd>
              </div>
              <div>
                <dt>Network duration p95</dt>
                <dd>
                  {r.summary.timing?.network_p95_seconds == null
                    ? "Unknown"
                    : `${r.summary.timing.network_p95_seconds.toFixed(3)} s`}
                </dd>
              </div>
              <div>
                <dt>Total input / output tokens</dt>
                <dd>
                  {r.summary.usage?.input_tokens?.toLocaleString() ?? "Unknown"}{" "}
                  /{" "}
                  {r.summary.usage?.output_tokens?.toLocaleString() ??
                    "Unknown"}
                </dd>
              </div>
              <div>
                <dt>Run list-price estimate</dt>
                <dd>
                  {r.summary.estimated_uncached_list_cost_usd == null
                    ? "Unknown"
                    : `$${r.summary.estimated_uncached_list_cost_usd.toFixed(5)}`}
                </dd>
              </div>
            </dl>
            <p className="small-note">
              Adapter time includes pacing. Network time includes TLS and
              download, not model processing alone. Cost is an uncached
              list-price estimate for this run; actual billing and first-token
              latency are unknown. Missing historical failure usage is not
              treated as zero.
            </p>
          </Panel>
        ))}
      </div>
      {error && <Notice tone="error">{error}</Notice>}
      {a.coverage_complete && b.coverage_complete ? (
        <CaseChanges left={left} right={right} />
      ) : (
        <Notice>
          Paired case counts are withheld because one run is incomplete. Its
          attempted prefix is not representative; inspect its individual cases
          instead.
        </Notice>
      )}
      {result && (
        <Panel
          title="Paired result"
          action={
            <Badge tone={result.passed ? "good" : "bad"}>
              {result.passed ? "Meets policy" : "Fails policy"}
            </Badge>
          }
        >
          <div className="paired-result">
            <div>
              <span>Joint match difference</span>
              <strong>
                {result.paired_joint_delta == null
                  ? "Not comparable"
                  : `${result.paired_joint_delta > 0 ? "+" : ""}${(result.paired_joint_delta * 100).toFixed(1)} pp`}
              </strong>
            </div>
            <div>
              <span>Descriptive grouped 95% interval</span>
              <strong>
                {result.group_bootstrap_95_interval
                  ? result.group_bootstrap_95_interval
                      .map((v) => `${(v * 100).toFixed(1)} pp`)
                      .join(" to ")
                  : "Withheld for incomplete coverage"}
              </strong>
            </div>
          </div>
          {result.reasons.length ? (
            <ul className="reason-list">
              {result.reasons.map((reason) => (
                <li key={reason}>
                  <XCircle size={15} />
                  {reason}
                </li>
              ))}
            </ul>
          ) : (
            <Notice>
              Meets this aggregate policy on the recorded synthetic test set.
              This is not a production-security approval.
            </Notice>
          )}
          <p className="small-note">
            Scenarios are resampled together. The interval does not measure
            variation across repeated model generations.
          </p>
        </Panel>
      )}
      <Panel
        title="Prompt differences"
        description={
          a.prompt_text === b.prompt_text
            ? "Same instructions: this comparison changes the model or repeats a configuration."
            : "The exact recorded system instructions. Highlighted lines differ."
        }
      >
        <div className="prompt-diff">
          {[a, b].map((r, i) => {
            const other = new Set((i ? a : b).prompt_text.split("\n"));
            return (
              <div key={i}>
                <div className="diff-label">
                  {i ? "CANDIDATE" : "BASELINE"} <b>{r.prompt_version}</b>
                </div>
                <pre>
                  {r.prompt_text.split("\n").map((line, n) => (
                    <span
                      className={!other.has(line) ? "changed-line" : ""}
                      key={n}
                    >
                      {line || " "}
                      <br />
                    </span>
                  ))}
                </pre>
              </div>
            );
          })}
        </div>
      </Panel>
    </>
  );
}

function CaseChanges({ left, right }: { left: string; right: string }) {
  const a = useCases(left),
    b = useCases(right);
  const [filter, setFilter] = useState("regressed"),
    [page, setPage] = useState(0);
  const [detail, setDetail] = useState<{
    old: CaseRow;
    current: CaseRow;
  } | null>(null);
  const pairs = useMemo(() => {
    const indexed = new Map(a.rows.map((row) => [row.id, row]));
    return b.rows.flatMap((current) => {
      const old = indexed.get(current.id);
      if (!old) return [];
      const change =
        !old.attempted || !current.attempted
          ? "unavailable"
          : !old.score?.joint_correct && current.score?.joint_correct
            ? "improved"
            : old.score?.joint_correct && !current.score?.joint_correct
              ? "regressed"
              : "unchanged";
      return [{ old, current, change }];
    });
  }, [a.rows, b.rows]);
  const filtered = pairs.filter((pair) => pair.change === filter);
  const currentPage = Math.min(
    page,
    Math.max(0, Math.ceil(filtered.length / 8) - 1),
  );
  return (
    <Panel
      title="Where did the result change?"
      description="Matched by case ID. Unattempted outcomes are never compared as model responses."
    >
      <div className="segments transition-filter">
        {[
          ["regressed", "Regressed"],
          ["improved", "Improved"],
          ["unchanged", "Unchanged"],
          ["unavailable", "Not comparable"],
        ].map(([key, label]) => (
          <button
            key={key}
            className={filter === key ? "selected" : ""}
            onClick={() => {
              setFilter(key);
              setPage(0);
            }}
          >
            {label} <b>{pairs.filter((pair) => pair.change === key).length}</b>
          </button>
        ))}
      </div>
      {a.error || b.error ? (
        <Notice tone="error">{a.error || b.error}</Notice>
      ) : a.loading || b.loading ? (
        <p className="empty-state">Loading paired case evidence…</p>
      ) : (
        <>
          <div className="table-scroll">
            <table className="cases-table">
              <thead>
                <tr>
                  <th>Case / message</th>
                  <th>Baseline</th>
                  <th>Candidate</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {filtered
                  .slice(currentPage * 8, currentPage * 8 + 8)
                  .map((pair) => (
                    <tr key={pair.current.id}>
                      <td>
                        <span className="case-id">{pair.current.id}</span>
                        <span className="message-preview">
                          {pair.current.text}
                        </span>
                      </td>
                      <td>
                        <Badge
                          tone={
                            !pair.old.attempted
                              ? "warn"
                              : pair.old.score?.joint_correct
                                ? "good"
                                : "bad"
                          }
                        >
                          {!pair.old.attempted
                            ? "Not attempted"
                            : pair.old.score?.joint_correct
                              ? "Correct"
                              : "Failed"}
                        </Badge>
                      </td>
                      <td>
                        <Badge
                          tone={
                            !pair.current.attempted
                              ? "warn"
                              : pair.current.score?.joint_correct
                                ? "good"
                                : "bad"
                          }
                        >
                          {!pair.current.attempted
                            ? "Not attempted"
                            : pair.current.score?.joint_correct
                              ? "Correct"
                              : "Failed"}
                        </Badge>
                      </td>
                      <td>
                        <button
                          className="text-button"
                          onClick={() =>
                            setDetail({ old: pair.old, current: pair.current })
                          }
                        >
                          Inspect pair
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          {filtered.length === 0 && (
            <p className="empty-state">No cases in this category.</p>
          )}
          <div className="table-pagination">
            <span>{filtered.length} matched cases in this category</span>
            <div>
              <button
                className="button small"
                disabled={currentPage === 0}
                onClick={() => setPage(currentPage - 1)}
              >
                Previous
              </button>
              <button
                className="button small"
                disabled={(currentPage + 1) * 8 >= filtered.length}
                onClick={() => setPage(currentPage + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
      {detail && (
        <Drawer
          title={`Paired case · ${detail.current.id}`}
          onClose={() => setDetail(null)}
        >
          <h3>Customer message</h3>
          <div className="message-box">{detail.current.text}</div>
          <h3>Expected fields</h3>
          <Code value={detail.current.expected} />
          <h3>Baseline output</h3>
          <Code
            value={
              detail.old.raw ??
              (!detail.old.attempted
                ? "Not attempted"
                : (detail.old.error ?? "No output"))
            }
          />
          <h3>Candidate output</h3>
          <Code
            value={
              detail.current.raw ??
              (!detail.current.attempted
                ? "Not attempted"
                : (detail.current.error ?? "No output"))
            }
          />
        </Drawer>
      )}
    </Panel>
  );
}

export default Compare;
