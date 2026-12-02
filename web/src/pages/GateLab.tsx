import { useState } from "react";
import {
  ShieldCheck,
  Play,
  RotateCcw,
  Download,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { api } from "../api";
import type { Study, Gate } from "../api";
import { Panel, Badge, SelectRun, PageTitle, Notice } from "../ui";
function GateLab({ study }: { study: Study }) {
  const runs = study.runs.filter((r) => r.split === "test"),
    [baseline, setBaseline] = useState("20b-v2-test"),
    [candidate, setCandidate] = useState("20b-v3-test"),
    [joint, setJoint] = useState(90),
    [schema, setSchema] = useState(99),
    [drop, setDrop] = useState(0),
    [result, setResult] = useState<{ signature: string; data: Gate } | null>(
      null,
    ),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const signature = [baseline, candidate, joint, schema, drop].join("/"),
    active = result?.signature === signature ? result.data : null,
    relaxed = joint < 90 || schema < 99 || drop > 0;
  const evaluate = async () => {
    setBusy(true);
    setError("");
    try {
      const data = await api<Gate>("/gate", {
        baseline,
        candidate,
        min_joint: joint / 100,
        min_schema: schema / 100,
        max_drop: drop / 100,
      });
      setResult({ signature, data });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const download = () => {
    if (!active) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(active, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "evalgate-policy-comparison.json";
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <>
      <PageTitle
        kicker="EVIDENCE BEFORE RELEASE"
        title="Test the release policy"
        description="Change the requirements. Recompute the verdict. Keep the published results intact."
      />
      <Notice>
        This workbench scores recorded outputs. It sends no model requests and
        never changes the published default verdicts.
      </Notice>
      <div className="gate-grid">
        <Panel
          title="Policy configuration"
          action={
            <Badge tone={relaxed ? "warn" : "neutral"}>
              {relaxed ? "Relaxed policy" : "Default thresholds"}
            </Badge>
          }
        >
          <div className="stack-fields">
            <SelectRun
              label="Baseline"
              value={baseline}
              onChange={setBaseline}
              runs={runs}
            />
            <SelectRun
              label="Candidate"
              value={candidate}
              onChange={setCandidate}
              runs={runs}
            />
          </div>
          {[
            {
              label: "Minimum joint exact match",
              value: joint,
              set: setJoint,
              suffix: "%",
            },
            {
              label: "Minimum schema validity",
              value: schema,
              set: setSchema,
              suffix: "%",
            },
            {
              label: "Maximum allowed regression",
              value: drop,
              set: setDrop,
              suffix: "pp",
            },
          ].map((control) => (
            <div className="policy-control" key={control.label}>
              <div>
                <label>{control.label}</label>
                <div className="number-field">
                  <input
                    type="number"
                    aria-label={control.label}
                    min={0}
                    max={100}
                    step={0.5}
                    value={control.value}
                    onChange={(e) => {
                      const n = e.target.valueAsNumber;
                      if (Number.isFinite(n))
                        control.set(Math.min(100, Math.max(0, n)));
                    }}
                  />
                  <span>{control.suffix}</span>
                </div>
              </div>
              <input
                type="range"
                aria-label={`${control.label} slider`}
                min={0}
                max={100}
                step={0.5}
                value={control.value}
                onChange={(e) => control.set(Number(e.target.value))}
              />
            </div>
          ))}
          <div className="fixed-policy">
            <ShieldCheck size={18} />
            <p>
              <strong>Evidence requirements stay fixed</strong>
              <br />
              200 held-out rows · 50 scenario groups · complete coverage
            </p>
          </div>
          <div className="button-row">
            <button
              className="button primary"
              onClick={evaluate}
              disabled={busy}
            >
              {busy ? <span className="spinner" /> : <Play size={16} />}Evaluate
              gate
            </button>
            <button
              className="button"
              onClick={() => {
                setJoint(90);
                setSchema(99);
                setDrop(0);
              }}
            >
              <RotateCcw size={15} />
              Reset
            </button>
          </div>
        </Panel>
        <Panel
          title="Decision report"
          description="Computed by the same Python gate used in CI."
          action={
            active && (
              <button
                className="icon-button"
                aria-label="Export gate report"
                onClick={download}
              >
                <Download size={18} />
              </button>
            )
          }
        >
          {error && <Notice tone="error">{error}</Notice>}
          {active ? (
            <>
              <div className={`gate-result ${active.passed ? "good" : "bad"}`}>
                {active.passed ? (
                  <CheckCircle2 size={38} />
                ) : (
                  <XCircle size={38} />
                )}
                <h3>
                  {active.passed
                    ? "Meets this policy"
                    : "Blocked by this policy"}
                </h3>
                <p>
                  {active.policy_relaxed
                    ? "This result uses relaxed requirements. Published verdicts are unchanged."
                    : "The recorded evidence was evaluated against the default thresholds."}
                </p>
              </div>
              {active.reasons.length ? (
                <ul className="reason-list">
                  {active.reasons.map((r) => (
                    <li key={r}>
                      <XCircle size={16} />
                      {r}
                    </li>
                  ))}
                </ul>
              ) : (
                <Notice>
                  All configured conditions are met. Synthetic-test approval
                  does not establish production readiness or security.
                </Notice>
              )}
              <div className="evidence-flow">
                <span>Saved outputs</span>
                <i />
                <span>Strict scoring</span>
                <i />
                <strong>{active.passed ? "Meets policy" : "Blocked"}</strong>
              </div>
            </>
          ) : (
            <div className="gate-empty">
              <ShieldCheck size={48} />
              <h3>A verdict you can explain</h3>
              <p>
                Select two configurations and evaluate the policy to see exactly
                which conditions pass or fail.
              </p>
              <div className="evidence-flow">
                <span>Evidence</span>
                <i />
                <span>Policy</span>
                <i />
                <strong>Decision</strong>
              </div>
            </div>
          )}
        </Panel>
      </div>
    </>
  );
}

export default GateLab;
