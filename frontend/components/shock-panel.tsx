"use client";
import { useState } from "react";
import { FlaskConical, ShieldCheck, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { Profile, Shock } from "@/lib/contracts";
import { percent } from "@/lib/utils";
export function ShockPanel({
  symbol,
  profile,
}: {
  symbol: string;
  profile: Profile;
}) {
  const [scenario, setScenario] = useState("rate_hike");
  const [text, setText] = useState("");
  const [result, setResult] = useState<Shock | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function run(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await api<Shock>("shock", { symbol, profile, scenario, text }));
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
            Run a hypothetical event through the same trust and risk controls.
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
            <option value="custom">Your own untrusted feed item</option>
          </select>
          {scenario === "custom" ? (
            <>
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
                User input cannot assign itself trusted status. It is treated as
                unverified source material.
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
            <div className="table-scroll">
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
    </>
  );
}
