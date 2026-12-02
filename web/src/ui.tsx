import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { Check, X, TriangleAlert, CircleHelp, ChevronDown } from "lucide-react";
import { publishedGate, runName } from "./api";
import type { Study, Run } from "./api";
export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: string;
  children: ReactNode;
}) {
  return (
    <span className={`badge ${tone}`}>
      {tone === "good" ? (
        <Check size={13} />
      ) : tone === "bad" ? (
        <X size={13} />
      ) : tone === "warn" ? (
        <TriangleAlert size={13} />
      ) : null}
      {children}
    </span>
  );
}

export function RunStatus({ study, run }: { study: Study; run: Run }) {
  if (!run.coverage_complete) return <Badge tone="warn">Incomplete</Badge>;
  if (run.provider === "rules") return <Badge>Baseline</Badge>;
  const pass = publishedGate(study, run)?.passed;
  return (
    <Badge tone={pass ? "good" : "bad"}>
      {pass ? "Meets policy" : "Fails policy"}
    </Badge>
  );
}

export function Panel({
  title,
  description,
  action,
  children,
  className = "",
}: {
  title?: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      {title && (
        <div className="panel-head">
          <div>
            <h2>{title}</h2>
            {description && <p>{description}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function SelectRun({
  label,
  value,
  onChange,
  runs,
}: {
  label: string;
  value: string;
  onChange: (id: string) => void;
  runs: Run[];
}) {
  return (
    <label className="field-label">
      {label}
      <span className="select-wrap">
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          {runs.map((r) => (
            <option value={r.id} key={r.id}>
              {runName(r)}
              {r.split !== "test" ? ` · ${r.split}` : ""}
              {!r.coverage_complete ? " · incomplete" : ""}
            </option>
          ))}
        </select>
        <ChevronDown size={15} />
      </span>
    </label>
  );
}

export function Notice({
  children,
  tone = "",
}: {
  children: ReactNode;
  tone?: string;
}) {
  return (
    <div className={`notice ${tone}`}>
      <CircleHelp size={17} />
      <span>{children}</span>
    </div>
  );
}

export function Code({ value }: { value: unknown }) {
  return (
    <pre className="code">
      {typeof value === "string" ? value : JSON.stringify(value, null, 2)}
    </pre>
  );
}

export function Drawer({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className="drawer"
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="drawer-inner">
        <header className="drawer-head">
          <div>
            <span className="eyebrow">EVIDENCE INSPECTOR</span>
            <h2>{title}</h2>
          </div>
          <button
            className="icon-button"
            aria-label="Close inspector"
            onClick={onClose}
          >
            <X size={20} />
          </button>
        </header>
        {children}
      </div>
    </dialog>
  );
}

export function PageTitle({
  kicker,
  title,
  description,
}: {
  kicker: string;
  title: string;
  description: string;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{kicker}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </div>
  );
}
