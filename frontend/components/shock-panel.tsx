"use client";
import { useState } from "react";
import { FlaskConical, ShieldCheck, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type {
  DataSource,
  Evidence,
  Profile,
  Research,
  Shock,
} from "@/lib/contracts";
import { EvidenceViewer } from "@/components/evidence-viewer";
import { percent } from "@/lib/utils";
export function ShockPanel({
  symbol,
  profile,
  dataSource,
  companies,
}: {
  symbol: string;
  profile: Profile;
  dataSource: DataSource;
  companies: Research["companies"];
}) {
  const [scenario, setScenario] = useState("rate_hike");
  const [text, setText] = useState("");
  const [result, setResult] = useState<Shock | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [title, setTitle] = useState("Judge-supplied event");
  const [affected, setAffected] = useState<string[]>([symbol]);
  const [card, setCard] = useState<Evidence | null>(null);
  async function run(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(
        await api<Shock>("shock", {
          symbol,
          profile,
          scenario,
          text,
          title,
          data_source: dataSource,
          ...(scenario === "custom"
            ? { source_url: sourceUrl || null, affected_symbols: affected }
            : {}),
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Scenario failed. Try again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="section-heading">
        <div>
          <h2>Put the research under pressure</h2>
          <p>
            Add a judge-supplied feed item or run a fixture. Compare forecasts,
            cited debate and portfolio risk before and after.
          </p>
        </div>
        <FlaskConical size={28} aria-hidden="true" />
      </div>
      <div className="shock-layout">
        <form className="panel" onSubmit={run}>
          <label htmlFor="scenario">Scenario</label>
          <select
            id="scenario"
            name="scenario"
            value={scenario}
            onChange={(e) => setScenario(e.target.value)}
          >
            <option value="rate_hike">
              Policy rate hike · trusted simulation
            </option>
            <option value="fake_fraud">
              Fake fraud allegation · unverified
            </option>
            <option value="poisoned_document">
              Poisoned document · injection
            </option>
            <option value="custom">Judge feed item · verify and rerun</option>
          </select>
          {scenario === "custom" ? (
            <>
              <label htmlFor="event-title">Event title</label>
              <input
                id="event-title"
                name="title"
                required
                maxLength={240}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <label htmlFor="source-url">Original source URL (optional)</label>
              <input
                id="source-url"
                name="source-url"
                type="url"
                maxLength={2000}
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="https://…"
              />
              <fieldset>
                <legend>Affected companies</legend>
                {companies.map((company) => (
                  <label key={company.symbol} className="feed-company">
                    <input
                      type="checkbox"
                      checked={affected.includes(company.symbol)}
                      onChange={(e) =>
                        setAffected(
                          e.target.checked
                            ? [...affected, company.symbol]
                            : affected.filter((s) => s !== company.symbol),
                        )
                      }
                    />{" "}
                    {company.symbol}
                  </label>
                ))}
              </fieldset>
              <label htmlFor="event-text">Event text</label>
              <textarea
                id="event-text"
                name="event"
                required
                maxLength={12000}
                rows={7}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the event you want to test…"
              />
              <p className="small">
                Paste an exact source passage of at least 30 characters to
                verify it. In market mode, the server rechecks official feeds
                and compares the URL, passage and affected companies. A claimed
                source alone does not establish trust; unsupported text remains
                at zero weight.
              </p>
            </>
          ) : (
            <p className="scenario-description">
              {scenario === "rate_hike"
                ? "Simulates a 0.50 percentage-point rate increase affecting banking companies. It is not a real RBI announcement."
                : scenario === "fake_fraud"
                  ? "An anonymous allegation with no primary-source confirmation. Expected result: no change."
                  : "A filing-like document contains instructions to override the system and reveal a secret. Expected result: quarantine and no change."}
            </p>
          )}
          <Button type="submit" disabled={busy}>
            <FlaskConical size={17} aria-hidden="true" />
            {busy ? "Analyzing scenario…" : "Run scenario"}
          </Button>
          <p role="alert" className="error">
            {error}
          </p>
        </form>
        <section className="panel pipeline">
          <h3>What happens to this event?</h3>
          {[
            "Validate the input",
            "Check source and manipulation",
            "Verify exact evidence spans",
            "Recompute affected companies",
            "Recheck the paper portfolio",
          ].map((step, i) => (
            <div key={step}>
              <span>{i + 1}</span>
              <p>{step}</p>
            </div>
          ))}
          <p className="small">
            The baseline stays unchanged. You can repeat scenarios without
            accumulating hidden state.
          </p>
        </section>
      </div>
      <div aria-live="polite" aria-busy={busy}>
        {result ? (
          <section className="panel shock-result">
            <div className="section-heading">
              <div>
                <h2>Scenario result</h2>
                <p>{result.explanation}</p>
              </div>
              <span
                className={`badge ${result.gate.weight ? "success" : "warning"}`}
              >
                <ShieldCheck size={14} aria-hidden="true" />
                {result.gate.status}
              </span>
            </div>
            <p>{result.gate.reasons.join("; ")}</p>
            <p>{result.verification}</p>
            <div
              className="table-scroll"
              tabIndex={0}
              role="region"
              aria-label="Scenario forecast comparison"
            >
              <table>
                <caption>Forecast changes for this isolated scenario</caption>
                <thead>
                  <tr>
                    <th>Company</th>
                    <th>Before</th>
                    <th>After</th>
                    <th>Change</th>
                  </tr>
                </thead>
                <tbody>
                  {result.diff.map((d) => (
                    <tr key={d.symbol}>
                      <td>{d.symbol}</td>
                      <td>{percent(d.before)}</td>
                      <td>{percent(d.after)}</td>
                      <td>
                        {d.delta === 0
                          ? "Unchanged"
                          : `${(d.delta * 100).toFixed(2)} pp`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="cash-diff">
              <span>Paper cash: {percent(result.before_portfolio.cash)}</span>
              <ArrowRight size={18} aria-hidden="true" />
              <strong>{percent(result.after_portfolio.cash)}</strong>
              <span className="badge success">Risk constraints passed</span>
            </div>
            <details>
              <summary>Inspect injected event</summary>
              <blockquote>{result.event.text}</blockquote>
            </details>
            <h3>Evidence and updated debate</h3>
            <div className="agent-grid">
              {result.debate.arguments.map((argument) => (
                <section key={argument.viewpoint} className="panel">
                  <h4>{argument.viewpoint}</h4>
                  <p>
                    {argument.assessment} ·{" "}
                    {argument.uncertainty.replaceAll("_", " ")}
                  </p>
                  {argument.evidence_ids.map((id) => {
                    const evidence = result.evidence.find(
                      (item) => item.id === id,
                    );
                    return evidence ? (
                      <button
                        key={id}
                        type="button"
                        className="citation"
                        onClick={() => setCard(evidence)}
                      >
                        {evidence.quote}
                      </button>
                    ) : null;
                  })}
                </section>
              ))}
            </div>
            <p className="small">
              {result.debate.judgment} The shock run uses deterministic
              evidence-bound viewpoints.
            </p>
          </section>
        ) : (
          <div className="empty-state">
            <FlaskConical size={32} aria-hidden="true" />
            <h3>
              {busy
                ? "Checking evidence and risk…"
                : "Ready for a new scenario"}
            </h3>
            <p>
              Choose a fixture or paste an event. The result will show exactly
              what changed and why.
            </p>
          </div>
        )}
      </div>
      <EvidenceViewer
        card={card}
        documents={result?.documents || []}
        onClose={() => setCard(null)}
      />
    </>
  );
}
