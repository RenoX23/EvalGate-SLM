import { useState, useEffect } from "react";
import {
  Activity,
  ArrowLeftRight,
  ClipboardList,
  ShieldCheck,
  FlaskConical,
  GitBranch,
  Layers,
  Menu,
  Moon,
  Sun,
  CircleHelp,
  TriangleAlert,
} from "lucide-react";
import { api } from "./api";
import type { Study } from "./api";
import { Drawer, Code, Notice, Badge } from "./ui";
import Overview from "./pages/Overview";
import Compare from "./pages/Compare";
import Cases from "./pages/Cases";
import GateLab from "./pages/GateLab";
import Playground from "./pages/Playground";
import "./App.css";
const pages = [
  { id: "overview", title: "Overview", icon: Activity },
  { id: "compare", title: "Compare runs", icon: ArrowLeftRight },
  { id: "cases", title: "Case explorer", icon: ClipboardList },
  { id: "gate", title: "Release gate", icon: ShieldCheck },
  { id: "playground", title: "Playground", icon: FlaskConical },
] as const;
type Page = (typeof pages)[number]["id"];
const pageFromHash = (): Page =>
  pages.find((p) => `#${p.id}` === location.hash)?.id ?? "overview";

function App() {
  const [study, setStudy] = useState<Study | null>(null),
    [error, setError] = useState(""),
    [page, setPage] = useState<Page>(pageFromHash);
  const [selected, setSelected] = useState("120b-v1-test"),
    [caseRun, setCaseRun] = useState("120b-v1-test"),
    [notes, setNotes] = useState(false),
    [navOpen, setNavOpen] = useState(false);
  const [theme, setTheme] = useState(() => {
    try {
      return (
        localStorage.getItem("evalgate-theme") ??
        (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
      );
    } catch {
      return "light";
    }
  });
  useEffect(() => {
    api<Study>("/study")
      .then(setStudy)
      .catch((e) => setError(e.message));
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("evalgate-theme", theme);
    } catch {
      /* Browser storage can be disabled. */
    }
  }, [theme]);
  useEffect(() => {
    const handler = () => {
      setPage(pageFromHash());
      setNavOpen(false);
    };
    addEventListener("hashchange", handler);
    return () => removeEventListener("hashchange", handler);
  }, []);
  const navigate = (destination: Page) => {
    location.hash = destination;
    setPage(destination);
    setNavOpen(false);
  };
  const inspectRun = (id: string) => {
    setCaseRun(id);
    navigate("cases");
  };
  const title = pages.find((p) => p.id === page)!.title;
  return (
    <div className="app-shell">
      {navOpen && (
        <button
          className="nav-backdrop"
          aria-label="Close navigation"
          onClick={() => setNavOpen(false)}
        />
      )}
      <aside className={`sidebar ${navOpen ? "nav-open" : ""}`}>
        <a className="brand" href="#overview" aria-label="EvalGate overview">
          <span className="brand-mark">
            <svg viewBox="0 0 32 32" aria-hidden="true">
              <path d="M6 4h20v6M26 22v6H6V4M11 16l4 4 9-10" />
            </svg>
          </span>
          <span>
            EvalGate<span className="brand-sub">Evaluation workspace</span>
          </span>
        </a>
        <div className="study-switch">
          <Layers size={17} />
          <div>
            <strong>Support triage</strong>
            <span>Study v1 · recorded</span>
          </div>
          <Badge>v1</Badge>
        </div>
        <span className="nav-heading">WORKSPACE</span>
        <nav aria-label="Main navigation">
          {pages.map((p) => (
            <a
              href={`#${p.id}`}
              key={p.id}
              className={page === p.id ? "active" : ""}
              aria-current={page === p.id ? "page" : undefined}
            >
              <p.icon size={19} />
              {p.title}
              {p.id === "playground" && <span className="nav-tag">LAB</span>}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="collection-note">
            <span className="status-dot" />
            <strong>Evidence, not assumptions</strong>
            <p>
              788 requests recorded.
              <br />
              No automatic retries.
            </p>
          </div>
          <a
            className="repo-link"
            href="https://github.com/RenoX23/EvalGate-SLM"
            target="_blank"
            rel="noreferrer"
          >
            <GitBranch size={18} />
            Source & methodology
          </a>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-button mobile-menu"
              aria-label="Toggle navigation"
              aria-expanded={navOpen}
              onClick={() => setNavOpen(!navOpen)}
            >
              <Menu size={20} />
            </button>
            <span>Evaluation</span>
            <span className="crumb-separator">/</span>
            <strong>{title}</strong>
          </div>
          <div className="topbar-actions">
            <span className="recorded-label">
              <span className="status-dot" />
              Recorded study
            </span>
            <button
              className="icon-button"
              aria-label={
                theme === "dark"
                  ? "Switch to light mode"
                  : "Switch to dark mode"
              }
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            >
              {theme === "dark" ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <button
              className="icon-button"
              aria-label="Study methodology"
              onClick={() => setNotes(true)}
            >
              <CircleHelp size={19} />
            </button>
            <span className="avatar" aria-label="EvalGate workspace">
              EG
            </span>
          </div>
        </header>
        <main id="main-content">
          {error ? (
            <div role="alert" className="load-state">
              <TriangleAlert />
              <h1>Unable to load the study</h1>
              <p>{error}</p>
              <button className="button" onClick={() => location.reload()}>
                Try again
              </button>
            </div>
          ) : !study ? (
            <div className="load-state" role="status">
              <span className="spinner" />
              <h1>Loading the evidence</h1>
              <p>Verifying recorded runs and dataset integrity…</p>
            </div>
          ) : (
            <>
              {page === "overview" && (
                <Overview
                  study={study}
                  selected={selected}
                  setSelected={setSelected}
                  inspect={inspectRun}
                  gate={() => navigate("gate")}
                />
              )}
              {page === "compare" && (
                <Compare study={study} inspect={inspectRun} />
              )}
              {page === "cases" && (
                <Cases study={study} runId={caseRun} setRunId={setCaseRun} />
              )}
              {page === "gate" && <GateLab study={study} />}
              {page === "playground" && <Playground study={study} />}
              <footer className="page-footer">
                <span>
                  EvalGate-SLM <span className="footer-divider">/</span>{" "}
                  Synthetic support-triage study
                </span>
                <span>200 held-out rows · 50 scenario groups</span>
              </footer>
            </>
          )}
        </main>
      </div>
      {notes && (
        <Drawer title="About this study" onClose={() => setNotes(false)}>
          <p className="drawer-lead">
            A release decision should be explainable all the way down to the
            individual case.
          </p>
          <Notice>
            These are authored synthetic fixtures. A passing aggregate policy is
            not proof of production readiness or security.
          </Notice>
          <h3>What was recorded</h3>
          <p>
            788 requests across two hosted open-weight models and three prompt
            strategies. One direct-prompt run stopped after 92 attempts; its
            remaining 108 cases were not sent or retried.
          </p>
          <h3>What is held constant</h3>
          <p>
            The dataset, task, labels and generation settings were frozen before
            held-out comparisons. Related variants stay within their scenario
            group.
          </p>
          <h3>What is not claimed</h3>
          <p>
            No fine-tuning, calibrated confidence routing, actual billing, or
            production accuracy. Unknown measurements remain unknown.
          </p>
          <h3>Dataset fingerprint</h3>
          <Code value={study?.dataset_sha256} />
          <a
            className="text-link"
            href="https://github.com/RenoX23/EvalGate-SLM/blob/main/docs/results.md"
            target="_blank"
            rel="noreferrer"
          >
            Read the full methodology on GitHub
          </a>
        </Drawer>
      )}
    </div>
  );
}

export default App;
