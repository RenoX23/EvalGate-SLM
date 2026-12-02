import { useMemo, useState } from "react";
import { Search, Braces } from "lucide-react";
import type { Study, CaseRow } from "../api";
import {
  Panel,
  Badge,
  SelectRun,
  PageTitle,
  Notice,
  Drawer,
  Code,
} from "../ui";
import { useCases } from "../hooks";
function Cases({
  study,
  runId,
  setRunId,
}: {
  study: Study;
  runId: string;
  setRunId: (id: string) => void;
}) {
  const { rows, error, loading } = useCases(runId),
    [search, setSearch] = useState(""),
    [status, setStatus] = useState("all"),
    [slice, setSlice] = useState("all"),
    [page, setPage] = useState(0),
    [detail, setDetail] = useState<CaseRow | null>(null);
  const filtered = useMemo(
    () =>
      rows.filter(
        (r) =>
          (slice === "all" || r.slice === slice) &&
          (status === "all" ||
            (status === "unattempted" && !r.attempted) ||
            (status === "correct" && r.score?.joint_correct) ||
            (status === "failed" && r.attempted && !r.score?.joint_correct)) &&
          `${r.id} ${r.text} ${r.expected.intent}`
            .toLowerCase()
            .includes(search.toLowerCase()),
      ),
    [rows, search, status, slice],
  );
  const currentPage = Math.min(
      page,
      Math.max(0, Math.ceil(filtered.length / 12) - 1),
    ),
    shown = filtered.slice(currentPage * 12, currentPage * 12 + 12);
  const changeRun = (id: string) => {
    setRunId(id);
    setPage(0);
  };
  return (
    <>
      <PageTitle
        kicker="EVIDENCE, CASE BY CASE"
        title="Look beyond the percentage"
        description="Inspect the message, expected fields and exact output behind every score."
      />
      <Panel>
        <div className="case-toolbar">
          <SelectRun
            label="Recorded run"
            value={runId}
            onChange={changeRun}
            runs={study.runs}
          />
          <label className="search-field">
            <Search size={17} />
            <input
              placeholder="Search messages, IDs, intents…"
              aria-label="Search cases"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <label className="field-label">
            Outcome
            <select
              aria-label="Filter outcome"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(0);
              }}
            >
              {[
                ["all", "All outcomes"],
                ["failed", "Failures"],
                ["correct", "Correct"],
                ["unattempted", "Not attempted"],
              ].map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                </option>
              ))}
            </select>
          </label>
          <label className="field-label">
            Slice
            <select
              aria-label="Filter slice"
              value={slice}
              onChange={(e) => {
                setSlice(e.target.value);
                setPage(0);
              }}
            >
              {["all", "normal", "edge", "adversarial", "drift"].map((s) => (
                <option key={s} value={s}>
                  {s === "all" ? "All slices" : s}
                </option>
              ))}
            </select>
          </label>
        </div>
        {error ? (
          <Notice tone="error">{error}</Notice>
        ) : loading ? (
          <p className="empty-state">Loading case evidence…</p>
        ) : (
          <>
            <div className="table-scroll">
              <table className="cases-table">
                <thead>
                  <tr>
                    <th>Case / support message</th>
                    <th>Expected intent</th>
                    <th>Slice</th>
                    <th>Outcome</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {shown.map((row) => (
                    <tr key={row.id}>
                      <td>
                        <button
                          className="case-open"
                          onClick={() => setDetail(row)}
                        >
                          <span className="case-id">{row.id}</span>
                          <span className="message-preview">
                            {row.text || "(Empty message)"}
                          </span>
                        </button>
                      </td>
                      <td>{row.expected.intent.replace("_", " ")}</td>
                      <td>
                        <span className="slice-label">{row.slice}</span>
                      </td>
                      <td>
                        {!row.attempted ? (
                          <Badge tone="warn">Not attempted</Badge>
                        ) : row.score?.joint_correct ? (
                          <Badge tone="good">Correct</Badge>
                        ) : (
                          <Badge tone="bad">
                            {row.error === "invalid_output"
                              ? "JSON rejected"
                              : row.error
                                ? "Provider error"
                                : "Mismatch"}
                          </Badge>
                        )}
                      </td>
                      <td>
                        <button
                          className="icon-button"
                          aria-label={`Inspect ${row.id}`}
                          onClick={() => setDetail(row)}
                        >
                          <Braces size={18} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!filtered.length && (
              <div className="empty-state">
                <Search size={24} />
                <h3>No cases match these filters</h3>
                <p>Try a different phrase, slice or outcome.</p>
              </div>
            )}
            <div className="table-pagination">
              <span>
                {filtered.length ? currentPage * 12 + 1 : 0}–
                {Math.min((currentPage + 1) * 12, filtered.length)} of{" "}
                {filtered.length} cases
              </span>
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
                  disabled={(currentPage + 1) * 12 >= filtered.length}
                  onClick={() => setPage(currentPage + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </Panel>
      {detail && (
        <Drawer title={detail.id} onClose={() => setDetail(null)}>
          <div className="detail-tags">
            <Badge>{detail.slice}</Badge>
            <Badge
              tone={
                !detail.attempted
                  ? "warn"
                  : detail.score?.joint_correct
                    ? "good"
                    : "bad"
              }
            >
              {!detail.attempted
                ? "Not attempted"
                : detail.score?.joint_correct
                  ? "Exact match"
                  : "Failed case"}
            </Badge>
          </div>
          <h3>Customer message</h3>
          <div className="message-box">{detail.text || "(Empty message)"}</div>
          <h3>Expected output</h3>
          <Code value={detail.expected} />
          <h3>Recorded output</h3>
          {detail.raw ? (
            <Code value={detail.raw} />
          ) : (
            <Notice tone="warning">
              {!detail.attempted
                ? "No request was sent. The original batch stopped before this case."
                : detail.error === "invalid_output"
                  ? "The API rejected generated JSON. No failed generation or private reasoning was retained."
                  : "No output was returned. The provider failure remains recorded."}
            </Notice>
          )}
          {detail.score?.failures.length ? (
            <>
              <h3>Failure categories</h3>
              <div className="detail-tags">
                {detail.score.failures.map((f) => (
                  <Badge tone="bad" key={f}>
                    {f.replaceAll("_", " ")}
                  </Badge>
                ))}
              </div>
            </>
          ) : null}
          <h3>Request evidence</h3>
          <dl className="detail-list">
            <div>
              <dt>Scenario group</dt>
              <dd>{detail.scenario}</dd>
            </div>
            <div>
              <dt>Adapter duration</dt>
              <dd>
                {detail.elapsed_seconds == null
                  ? "Not attempted"
                  : `${detail.elapsed_seconds.toFixed(3)} s`}
              </dd>
            </div>
            <div>
              <dt>Input / output tokens</dt>
              <dd>
                {detail.input_tokens ?? "Unknown"} /{" "}
                {detail.output_tokens ?? "Unknown"}
              </dd>
            </div>
          </dl>
          <p className="small-note">
            Adapter duration includes client pacing. It is not a measure of
            model-only speed.
          </p>
        </Drawer>
      )}
    </>
  );
}

export default Cases;
