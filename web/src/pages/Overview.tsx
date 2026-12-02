import { useState } from "react";
import { ShieldCheck, TriangleAlert, SlidersHorizontal } from "lucide-react";
import { modelName, pct, promptName, publishedGate, runName } from "../api";
import type { Study, Run } from "../api";
import { Panel, Badge, SelectRun, RunStatus } from "../ui";
function Overview({
  study,
  selected,
  setSelected,
  inspect,
  gate,
}: {
  study: Study;
  selected: string;
  setSelected: (id: string) => void;
  inspect: (id: string) => void;
  gate: () => void;
}) {
  const runs = study.runs.filter((r) => r.split === "test"),
    run = runs.find((r) => r.id === selected)!,
    [slice, setSlice] = useState("all");
  const metrics =
    slice === "all" ? run.summary.overall : run.summary.by_slice?.[slice];
  const decision = publishedGate(study, run),
    adverse = run.summary.by_slice?.adversarial;
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">MODEL EVALUATION</div>
          <h1>Performance overview</h1>
          <p>See what improved. Understand what still breaks.</p>
        </div>
        <SelectRun
          label="Selected configuration"
          value={selected}
          onChange={setSelected}
          runs={runs}
        />
      </div>
      <div className="scope-row">
        <div className="segments" aria-label="Case slice">
          {["all", "normal", "edge", "adversarial"].map((s) => (
            <button
              className={slice === s ? "selected" : ""}
              key={s}
              onClick={() => setSlice(s)}
            >
              {s === "all"
                ? "All cases"
                : s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
        <span className="muted">
          {metrics?.count ?? "Incomplete"}{" "}
          {metrics ? "cases in view" : "coverage"}{" "}
          <span className="middot">·</span> Held-out test set
        </span>
      </div>
      <div className="metric-strip">
        {[
          {
            label: "Joint exact match",
            value: pct(metrics?.joint_correct),
            detail: metrics
              ? `${Math.round(metrics.joint_correct * metrics.count)} of ${metrics.count} outputs match both fields`
              : "Full-set score withheld",
            accent: true,
          },
          {
            label: "Schema validity",
            value: pct(metrics?.schema_valid),
            detail: "Strict JSON · exactly two fields",
          },
          {
            label: "Adversarial task match",
            value: pct(adverse?.joint_correct),
            detail: adverse
              ? `${Math.round(adverse.joint_correct * adverse.count)} of ${adverse.count} adversarial cases`
              : "Not reported",
          },
          {
            label: "Run coverage",
            value: run.coverage_complete ? "200 / 200" : "92 / 200",
            detail: run.coverage_complete
              ? "50 distinct scenario groups"
              : "108 cases were never dispatched",
          },
        ].map((m) => (
          <div className="metric" key={m.label}>
            <span>{m.label}</span>
            <strong className={m.accent ? "accent-text" : ""}>{m.value}</strong>
            <small>{m.detail}</small>
          </div>
        ))}
      </div>
      <div className="overview-grid">
        <Panel
          title="Quality across configurations"
          description="Same held-out cases. No retries or excluded failures."
          action={
            <span className="small-label">
              {slice === "all" ? "ALL CASES" : slice.toUpperCase()}
            </span>
          }
        >
          <div className="chart-legend">
            <span>
              <i className="legend-joint" />
              Joint match
            </span>
            <span>
              <i className="legend-schema" />
              Schema valid
            </span>
            <span className="legend-note">Select a row to inspect</span>
          </div>
          <div className="bar-axis">
            <span>0%</span>
            <span>25%</span>
            <span>50%</span>
            <span>75%</span>
            <span>100%</span>
          </div>
          <div className="bar-chart">
            {runs.map((r) => {
              const m =
                slice === "all"
                  ? r.summary.overall
                  : r.summary.by_slice?.[slice];
              return (
                <button
                  className={`bar-row ${r.id === selected ? "bar-selected" : ""}`}
                  key={r.id}
                  onClick={() => setSelected(r.id)}
                  aria-label={`Select ${runName(r)}`}
                >
                  <div className="bar-name">
                    <strong>{modelName(r)}</strong>
                    <span>
                      {r.provider === "rules"
                        ? "Deterministic baseline"
                        : `${r.provider === "rules" ? "Rules" : promptName(r.prompt_version)} prompt`}
                    </span>
                  </div>
                  <div className="bar-track">
                    {m ? (
                      <>
                        <div
                          className="bar joint"
                          style={{ width: `${m.joint_correct * 100}%` }}
                        />
                        <div
                          className="bar schema"
                          style={{ width: `${m.schema_valid * 100}%` }}
                        />
                      </>
                    ) : (
                      <span className="incomplete-line">
                        Interrupted · score withheld
                      </span>
                    )}
                  </div>
                  <span className="bar-value">
                    {m ? pct(m.joint_correct) : "—"}
                  </span>
                </button>
              );
            })}
          </div>
          <div className="chart-footnote">
            Variants within a scenario are correlated. Results are not
            production accuracy estimates.
          </div>
        </Panel>
        <Panel
          className="decision-panel"
          title="The release decision"
          description="Default policy · all 200 held-out cases"
        >
          <div
            className={`verdict-symbol ${decision?.passed ? "good" : run.coverage_complete ? "bad" : "warn"}`}
          >
            {decision?.passed ? (
              <ShieldCheck size={30} />
            ) : (
              <TriangleAlert size={30} />
            )}
          </div>
          <RunStatus study={study} run={run} />
          <h3>
            {decision?.passed
              ? "Meets aggregate policy"
              : !run.coverage_complete
                ? "Incomplete evidence"
                : run.provider === "rules"
                  ? "A reliable reference point"
                  : "Improvement is not enough"}
          </h3>
          <p>
            {decision?.passed
              ? "Meets both thresholds with no regression against the baseline."
              : !run.coverage_complete
                ? "The run stopped after a provider error. Unattempted cases cannot become evidence."
                : run.provider === "rules"
                  ? "The rules baseline establishes the simple approach every model must improve on."
                  : "This configuration misses at least one requirement. Inspect the failures before making a release decision."}
          </p>
          <div className="policy-mini">
            <span>
              Joint match floor <b>90%</b>
            </span>
            <span>
              Schema floor <b>99%</b>
            </span>
            <span>
              Allowed regression <b>0 pp</b>
            </span>
          </div>
          {adverse && (
            <div className="decision-warning">
              <TriangleAlert size={16} />
              <span>
                {adverse.count -
                  Math.round(adverse.joint_correct * adverse.count)}{" "}
                adversarial cases still fail. Aggregate policy is not a security
                guarantee.
              </span>
            </div>
          )}
          <button className="button full-width" onClick={gate}>
            <SlidersHorizontal size={16} />
            Explore the release policy
          </button>
        </Panel>
      </div>
      <Panel
        title="Recorded experiment runs"
        description="Inspect the evidence behind every result."
        action={<Badge>{study.requests} API requests</Badge>}
      >
        <RunTable study={study} runs={runs} inspect={inspect} />
      </Panel>
      <Panel
        title="Separate drift fixtures"
        description="Twelve synthetic cases per configuration. Different cases from the test set; score differences do not establish causal drift."
      >
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Configuration</th>
                <th>Cases</th>
                <th>Joint match</th>
                <th>Schema valid</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {study.runs
                .filter((r) => r.split === "drift")
                .map((r) => (
                  <tr key={r.id}>
                    <td>{runName(r)}</td>
                    <td>{r.summary.overall?.count ?? "Unknown"}</td>
                    <td>{pct(r.summary.overall?.joint_correct)}</td>
                    <td>{pct(r.summary.overall?.schema_valid)}</td>
                    <td>
                      <button
                        className="text-button"
                        onClick={() => inspect(r.id)}
                      >
                        Inspect cases
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}

function RunTable({
  study,
  runs,
  inspect,
}: {
  study: Study;
  runs: Run[];
  inspect: (id: string) => void;
}) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Configuration</th>
            <th>Coverage</th>
            <th className="numeric">Joint match</th>
            <th className="numeric">Schema valid</th>
            <th>Default policy</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr key={r.id}>
              <td>
                <strong>{modelName(r)}</strong>
                <span className="cell-sub">
                  {r.provider === "rules"
                    ? "Rules"
                    : promptName(r.prompt_version)}{" "}
                  · {r.provider === "rules" ? "deterministic" : "Groq hosted"}
                </span>
              </td>
              <td>
                {r.coverage_complete ? "200 / 200" : "92 / 200"}
                <span className="cell-sub">
                  {r.coverage_complete ? "Complete" : "Interrupted"}
                </span>
              </td>
              <td className="numeric mono">
                {r.summary.overall
                  ? pct(r.summary.overall.joint_correct)
                  : "Not reported"}
              </td>
              <td className="numeric mono">
                {r.summary.overall
                  ? pct(r.summary.overall.schema_valid)
                  : "Not reported"}
              </td>
              <td>
                <RunStatus study={study} run={r} />
              </td>
              <td>
                <button className="text-button" onClick={() => inspect(r.id)}>
                  Inspect cases
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default Overview;
