"use client";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import {
  Activity,
  LayoutDashboard,
  MessagesSquare,
  ShieldCheck,
  PieChart,
  FlaskConical,
  ChartNoAxesCombined,
  Download,
  RefreshCw,
  Search,
  ArrowUpRight,
  ChevronRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { EvidenceViewer } from "@/components/evidence-viewer";
import {
  Overview,
  DebatePanel,
  EvidencePanel,
  PortfolioPanel,
  EvaluationPanel,
  Explanation,
} from "@/components/research-panels";
import { ShockPanel } from "@/components/shock-panel";
import { api } from "@/lib/api";
import {
  defaultProfile,
  type Evidence,
  type Profile,
  type Research,
} from "@/lib/contracts";
import { dateLabel } from "@/lib/utils";

const navigation = [
  { id: "overview", label: "Research overview", icon: LayoutDashboard },
  { id: "debate", label: "Agent debate", icon: MessagesSquare },
  { id: "evidence", label: "Evidence & trust", icon: ShieldCheck },
  { id: "portfolio", label: "Paper portfolio", icon: PieChart },
  { id: "shock", label: "Market Shock lab", icon: FlaskConical },
  { id: "evaluation", label: "Evaluation & costs", icon: ChartNoAxesCombined },
];
const subscribe = (callback: () => void) => {
  window.addEventListener("hashchange", callback);
  return () => window.removeEventListener("hashchange", callback);
};
const getHash = () =>
  navigation.some((n) => n.id === location.hash.slice(1))
    ? location.hash.slice(1)
    : "overview";

export default function Dashboard() {
  const section = useSyncExternalStore(subscribe, getHash, () => "overview");
  const [data, setData] = useState<Research | null>(null);
  const [profile, setProfile] = useState<Profile>(defaultProfile);
  const [symbol, setSymbol] = useState("DEMO01");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [card, setCard] = useState<Evidence | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<{
    answer: string;
    evidence: Evidence[];
  } | null>(null);
  const [asking, setAsking] = useState(false);
  const [exporting, setExporting] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  const load = useCallback(async (nextSymbol: string, nextProfile: Profile) => {
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    setBusy(true);
    setError("");
    setMessage("Checking sources and calculating research…");
    setAnswer(null);
    setCard(null);
    try {
      const result = await api<Research>(
        "research",
        { symbol: nextSymbol, profile: nextProfile },
        abort.signal,
      );
      setData(result);
      setSymbol(nextSymbol);
      setMessage(
        `Research ready for ${nextSymbol}. ${result.evidence.length} verified evidence spans.`,
      );
    } catch (e) {
      if (!abort.signal.aborted) {
        setError(
          e instanceof Error ? e.message : "Analysis failed. Retry shortly.",
        );
        setMessage("Research could not be updated.");
      }
    } finally {
      if (!abort.signal.aborted) setBusy(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    api<{ default_symbol?: string }>("health")
      .then((h) => {
        if (active) void load(h.default_symbol || "DEMO01", defaultProfile);
      })
      .catch(() => {
        if (active) void load("DEMO01", defaultProfile);
      });
    return () => {
      active = false;
      controller.current?.abort();
      if ("speechSynthesis" in window) speechSynthesis.cancel();
    };
  }, [load]);

  async function download(kind: "forecasts" | "portfolio") {
    if (!data) return;
    setExporting(true);
    setError("");
    try {
      const response = await fetch(`/api/export/${kind}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          symbol: data.selected_symbol,
          profile: data.portfolio.profile,
        }),
      });
      if (!response.ok)
        throw new Error(
          "Export failed. Retry when the research service is available.",
        );
      const url = URL.createObjectURL(await response.blob());
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download =
        kind === "forecasts" ? "forecasts.csv" : "portfolio.json";
      anchor.click();
      URL.revokeObjectURL(url);
      setMessage(`${kind} export downloaded.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  }

  async function ask(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!data) return;
    setAsking(true);
    setError("");
    try {
      setAnswer(
        await api("ask", {
          symbol: data.selected_symbol,
          profile: data.portfolio.profile,
          question,
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Question failed. Retry.");
    } finally {
      setAsking(false);
    }
  }

  const activeNav = navigation.find((n) => n.id === section)!;
  const dirty =
    data && JSON.stringify(profile) !== JSON.stringify(data.portfolio.profile);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to research
      </a>
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="SignalForge AI home">
          <span className="brand-mark">
            <Activity size={24} aria-hidden="true" />
          </span>
          <span>
            SignalForge<span className="brand-ai">AI</span>
            <small>Evidence before conviction</small>
          </span>
        </a>
        <nav aria-label="Research workspace">
          {navigation.map((item) => (
            <a
              href={`#${item.id}`}
              key={item.id}
              aria-current={section === item.id ? "page" : undefined}
              onClick={() => setTimeout(() => heading.current?.focus(), 0)}
            >
              <item.icon size={19} aria-hidden="true" />
              {item.label}
              {section === item.id && (
                <ChevronRight
                  size={15}
                  className="nav-arrow"
                  aria-hidden="true"
                />
              )}
            </a>
          ))}
        </nav>
        <div className="sidebar-footer">
          <ShieldCheck size={21} aria-hidden="true" />
          <strong>A research desk, with guardrails.</strong>
          <p>
            Source-backed analysis.
            <br />
            Paper portfolios only.
          </p>
          <span>GB Solutions</span>
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <span>
            Workspace <ChevronRight size={14} aria-hidden="true" />{" "}
            <strong>{activeNav.label}</strong>
          </span>
          <span className="badge">
            <span className="status-dot" />
            {data?.data_mode === "imported"
              ? "Imported market data"
              : "Synthetic offline demo"}
          </span>
        </header>
        <main id="main" aria-busy={busy}>
          <div className="page-heading">
            <div>
              <h1 ref={heading} tabIndex={-1}>
                {section === "overview" ? "Find the signal." : activeNav.label}
              </h1>
              <p>
                {section === "overview"
                  ? "Clearer research. Traceable evidence. A more considered view."
                  : "One research workflow, with every decision open to inspection."}
              </p>
            </div>
            <div className="button-row">
              <Button
                variant="outline"
                disabled={busy || exporting || !data}
                onClick={() =>
                  download(section === "portfolio" ? "portfolio" : "forecasts")
                }
              >
                <Download size={16} aria-hidden="true" />
                {exporting
                  ? "Exporting…"
                  : section === "portfolio"
                    ? "Export portfolio"
                    : "Export forecasts"}
              </Button>
              <Button disabled={busy} onClick={() => load(symbol, profile)}>
                <RefreshCw size={16} aria-hidden="true" />
                {busy ? "Analyzing…" : "Run research"}
              </Button>
            </div>
          </div>
          <div className="data-notice">
            <ShieldCheck size={18} aria-hidden="true" />
            <p>
              {data?.data_mode === "imported"
                ? "Imported provider data. Check source terms and observation dates before use."
                : "Demonstration data: every company, price and filing is synthetic. These are not real market forecasts."}
              {data && (
                <>
                  {" "}
                  Observation cutoff: <strong>
                    {dateLabel(data.as_of)}
                  </strong>.{" "}
                  {data.freshness.stale
                    ? "Data is stale."
                    : "Within the four-day freshness window."}
                </>
              )}
            </p>
          </div>
          <form
            className="profile-bar"
            onSubmit={(e) => {
              e.preventDefault();
              void load(symbol, profile);
            }}
          >
            <div>
              <label htmlFor="company">Company</label>
              <select
                id="company"
                name="company"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
              >
                {data ? (
                  data.companies.map((c) => (
                    <option value={c.symbol} key={c.symbol}>
                      {c.symbol} · {c.sector}
                    </option>
                  ))
                ) : (
                  <option value="DEMO01">DEMO01</option>
                )}
              </select>
            </div>
            <div>
              <label htmlFor="risk">Risk comfort</label>
              <select
                id="risk"
                name="risk"
                value={profile.risk}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    risk: e.target.value as Profile["risk"],
                  })
                }
              >
                <option value="conservative">Conservative</option>
                <option value="balanced">Balanced</option>
                <option value="aggressive">Aggressive</option>
              </select>
            </div>
            <div>
              <label htmlFor="horizon">Horizon</label>
              <select
                id="horizon"
                name="horizon"
                value={profile.horizon_months}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    horizon_months: Number(e.target.value),
                  })
                }
              >
                <option value={3}>3 months</option>
                <option value={12}>12 months</option>
                <option value={36}>3 years</option>
              </select>
            </div>
            <div>
              <label htmlFor="experience">Experience</label>
              <select
                id="experience"
                name="experience"
                value={profile.experience}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    experience: e.target.value as Profile["experience"],
                  })
                }
              >
                <option value="beginner">First-time investor</option>
                <option value="experienced">Experienced</option>
              </select>
            </div>
            <div>
              <label htmlFor="language">Explanation</label>
              <select
                id="language"
                name="language"
                value={profile.language}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    language: e.target.value as Profile["language"],
                  })
                }
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी</option>
                <option value="te">తెలుగు</option>
              </select>
            </div>
            <Button type="submit" variant="outline" disabled={busy}>
              Apply context
            </Button>
          </form>
          {dirty || (data && symbol !== data.selected_symbol) ? (
            <p className="notice">
              Context changed. Apply context to update the results below.
            </p>
          ) : null}
          <p className="status-message" role="status" aria-live="polite">
            {message}
          </p>
          {error && (
            <div role="alert" className="error-box">
              {error}{" "}
              <Button variant="outline" onClick={() => load(symbol, profile)}>
                Retry research
              </Button>
            </div>
          )}
          {data ? (
            <div className={busy ? "results pending" : "results"}>
              {section === "overview" && (
                <Overview
                  data={data}
                  onEvidence={setCard}
                  onCompany={(s) => load(s, profile)}
                />
              )}
              {section === "debate" && (
                <DebatePanel data={data} onEvidence={setCard} />
              )}
              {section === "evidence" && (
                <EvidencePanel data={data} onEvidence={setCard} />
              )}
              {section === "portfolio" && <PortfolioPanel data={data} />}
              {section === "shock" && (
                <ShockPanel
                  key={`${data.run_id}`}
                  symbol={data.selected_symbol}
                  profile={data.portfolio.profile}
                />
              )}
              {section === "evaluation" && <EvaluationPanel data={data} />}
              <Explanation data={data} onMessage={setMessage} />
              {section === "overview" && (
                <section className="panel ask-panel">
                  <div>
                    <Search size={23} aria-hidden="true" />
                    <h2>Ask the evidence</h2>
                    <p>
                      Find supporting passages in the selected company’s
                      admitted sources.
                    </p>
                  </div>
                  <form onSubmit={ask}>
                    <label htmlFor="question">Your research question</label>
                    <div className="question-row">
                      <input
                        id="question"
                        name="question"
                        autoComplete="off"
                        minLength={3}
                        maxLength={500}
                        required
                        value={question}
                        onChange={(e) => setQuestion(e.target.value)}
                        placeholder="What does the source say about revenue?…"
                      />
                      <Button type="submit" disabled={asking}>
                        {asking ? "Searching…" : "Find evidence"}
                        <ArrowUpRight size={16} aria-hidden="true" />
                      </Button>
                    </div>
                  </form>
                  <div aria-live="polite">
                    {answer && (
                      <>
                        <p>{answer.answer}</p>
                        {answer.evidence.map((c) => (
                          <button
                            className="citation"
                            key={c.id}
                            onClick={() => setCard(c)}
                          >
                            {c.quote}
                          </button>
                        ))}
                      </>
                    )}
                  </div>
                </section>
              )}
            </div>
          ) : busy ? (
            <div className="loading-state">
              <Activity size={36} aria-hidden="true" />
              <h2>Building your research view…</h2>
              <p>
                Checking sources, estimating probabilities and applying risk
                constraints.
              </p>
            </div>
          ) : (
            <div className="empty-state">
              <h2>Research is unavailable</h2>
              <p>Start the backend service, then choose Retry research.</p>
            </div>
          )}
          <footer className="footer">
            <span>SignalForge AI · GB Solutions</span>
            <p>
              Educational research and paper simulation. No recommendations,
              trade execution or guaranteed outcomes.
            </p>
            <a
              href="https://github.com/bharath0757/SignalForge-AI"
              target="_blank"
              rel="noopener noreferrer"
            >
              Inspect the methodology
            </a>
          </footer>
        </main>
      </div>
      <EvidenceViewer
        card={card}
        documents={data?.documents || []}
        onClose={() => setCard(null)}
      />
    </div>
  );
}
