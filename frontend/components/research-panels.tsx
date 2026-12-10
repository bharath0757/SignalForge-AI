"use client";
import dynamic from "next/dynamic";
import {
  ArrowUpRight,
  CheckCircle2,
  ShieldCheck,
  Volume2,
  Square,
  FileText,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Evidence, Research } from "@/lib/contracts";
import { dateLabel, number, percent } from "@/lib/utils";
const PriceChart = dynamic(() => import("./price-chart"), {
  ssr: false,
  loading: () => (
    <div
      className="chart skeleton"
      role="progressbar"
      aria-label="Loading chart"
    />
  ),
});

export function Overview({
  data,
  onEvidence,
  onCompany,
}: {
  data: Research;
  onEvidence: (card: Evidence) => void;
  onCompany: (symbol: string) => void;
}) {
  const selected = data.forecasts.find(
    (f) => f.symbol === data.selected_symbol,
  )!;
  const company = data.companies.find(
    (c) => c.symbol === data.selected_symbol,
  )!;
  return (
    <>
      <div className="metrics-row">
        <div>
          <span>Benchmark outperformance</span>
          <strong>{percent(selected.probability)}</strong>
          <small>Next 20 trading sessions · model estimate</small>
          <small>
            Direction: {selected.direction}. Conditional on the observations
            shown below.
          </small>
        </div>
        <div>
          <span>Verified evidence</span>
          <strong>
            {data.evidence.length}
            <em> source spans</em>
          </strong>
          <small>Original passages, checked character by character</small>
        </div>
        <div>
          <span>Paper portfolio cash</span>
          <strong>{percent(data.portfolio.cash)}</strong>
          <small>{data.portfolio.profile.risk} simulation</small>
        </div>
      </div>
      <div className="research-grid">
        <section className="panel performance">
          <div className="section-heading">
            <div>
              <h2>{company.name}</h2>
              <p>
                {company.symbol} · {company.sector}
              </p>
            </div>
            <span className="badge">Rebased to 100</span>
          </div>
          <div className="chart-legend">
            <span>
              <i className="line-key" />
              Company
            </span>
            <span>
              <i className="line-key benchmark" />
              Benchmark
            </span>
          </div>
          <PriceChart prices={data.prices} />
          <details className="table-details">
            <summary>View historical values</summary>
            <div className="table-scroll">
              <table>
                <caption>
                  Sampled historical observations, every fifth session
                </caption>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Company</th>
                    <th>Benchmark</th>
                  </tr>
                </thead>
                <tbody>
                  {data.prices.map((p) => (
                    <tr key={p.date}>
                      <td>{dateLabel(p.date)}</td>
                      <td>{number(p.company)}</td>
                      <td>{number(p.benchmark)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </section>
        <aside className="research-note">
          <ShieldCheck size={25} aria-hidden="true" />
          <h2>The research view</h2>
          <p className="thesis">{data.debate.judgment}</p>
          <p>
            Three viewpoints. One evidence trail.{" "}
            {data.debate.mode === "deterministic"
              ? "This run uses deterministic analysis; Gemini is not involved."
              : "This run includes Gemini analysis."}
          </p>
          <a href="#debate" className="text-link">
            Review the debate <ArrowUpRight size={16} aria-hidden="true" />
          </a>
          <hr />
          <h3>What would change our mind?</h3>
          <p>{data.debate.change_our_mind}</p>
        </aside>
      </div>
      <div className="research-grid">
        <section className="panel">
          <div className="section-heading">
            <h2>Research universe</h2>
            <span className="muted small">
              {data.companies.length} companies · 5 sectors
            </span>
          </div>
          <div className="table-scroll">
            <table>
              <caption className="sr-only">Select a company to analyze</caption>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Sector</th>
                  <th>Probability</th>
                  <th>Research</th>
                </tr>
              </thead>
              <tbody>
                {data.companies.map((c) => (
                  <tr
                    key={c.symbol}
                    className={
                      c.symbol === data.selected_symbol ? "selected-row" : ""
                    }
                  >
                    <td>
                      <strong>{c.symbol}</strong>
                      <span className="cell-sub">{c.name}</span>
                    </td>
                    <td>{c.sector}</td>
                    <td>
                      {percent(
                        data.forecasts.find((f) => f.symbol === c.symbol)!
                          .probability,
                      )}
                    </td>
                    <td>
                      <Button
                        variant="ghost"
                        onClick={() => onCompany(c.symbol)}
                        aria-label={`Analyze ${c.symbol}`}
                      >
                        <ArrowUpRight size={18} aria-hidden="true" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
        <section className="panel">
          <div className="section-heading">
            <h2>Evidence brief</h2>
            <CheckCircle2 size={18} aria-hidden="true" />
          </div>
          {data.evidence.length ? (
            data.evidence.slice(0, 3).map((card) => (
              <button
                className="evidence-quote"
                key={card.id}
                onClick={() => onEvidence(card)}
              >
                <span className="badge success">Verified quotation</span>
                <q>{card.quote}</q>
                <span className="text-link">
                  Inspect source passage{" "}
                  <FileText size={15} aria-hidden="true" />
                </span>
              </button>
            ))
          ) : (
            <p>
              No admitted sources for this company. Estimates rely on price
              history only.
            </p>
          )}
        </section>
      </div>
    </>
  );
}

export function DebatePanel({
  data,
  onEvidence,
}: {
  data: Research;
  onEvidence: (card: Evidence) => void;
}) {
  return (
    <>
      <div className="section-heading">
        <div>
          <h2>Different views. Shared evidence.</h2>
          <p>Interpretations stay separate from quoted facts.</p>
        </div>
        <span className="badge">{data.debate.mode} analysis</span>
      </div>
      <div className="agent-grid">
        {data.debate.arguments.map((a, i) => (
          <section
            className={`panel agent agent-${a.viewpoint}`}
            key={a.viewpoint}
          >
            <span className="agent-number">{i + 1}</span>
            <h3>{a.viewpoint}</h3>
            <span className="badge">{a.assessment}</span>
            <p>
              {
                (
                  {
                    bull: "The strongest supported growth case.",
                    bear: "Downside and balance-sheet risks.",
                    skeptic:
                      "Source quality, contradictions and missing context.",
                    judge: data.debate.judgment,
                  } as Record<string, string>
                )[a.viewpoint]
              }
            </p>
            <h4>Evidence considered</h4>
            {a.evidence_ids.length ? (
              a.evidence_ids.map((id) => {
                const card = data.evidence.find((c) => c.id === id);
                return card ? (
                  <button
                    className="citation"
                    key={id}
                    onClick={() => onEvidence(card)}
                  >
                    {card.quote}
                  </button>
                ) : null;
              })
            ) : (
              <p className="muted">Insufficient supporting evidence.</p>
            )}
            <p className="small">
              Uncertainty: {a.uncertainty.replaceAll("_", " ")}
            </p>
          </section>
        ))}
      </div>
      <div className="notice">
        {data.debate.disagreement
          ? "The evidence contains both opportunities and risks. Disagreement is preserved."
          : "Limited evidence is not proof of consensus."}{" "}
        Model confidence cannot override source admission or portfolio
        constraints.
      </div>
    </>
  );
}

export function EvidencePanel({
  data,
  onEvidence,
}: {
  data: Research;
  onEvidence: (card: Evidence) => void;
}) {
  return (
    <>
      <div className="section-heading">
        <div>
          <h2>Follow every claim to its source</h2>
          <p>
            Admission checks provenance. Span verification checks quotation
            fidelity.
          </p>
        </div>
        <span className="badge success">
          {data.rejected_claims} rejected quotations this run
        </span>
      </div>
      <div className="evidence-grid">
        {data.evidence.map((c) => (
          <section className="panel" key={c.id}>
            <span className="badge success">Verified span</span>
            <blockquote>{c.quote}</blockquote>
            <p className="small muted">
              {c.stance} interpretation · {c.document_id}
            </p>
            <Button variant="outline" onClick={() => onEvidence(c)}>
              Inspect original passage
            </Button>
          </section>
        ))}
      </div>
      {!data.evidence.length && (
        <p className="notice">
          No verified evidence is available. Add permitted documents and rerun
          analysis.
        </p>
      )}
      <section className="panel">
        <h2>Trust Gate audit</h2>
        <div className="table-scroll">
          <table>
            <caption>All source-admission decisions in this dataset</caption>
            <thead>
              <tr>
                <th>Document</th>
                <th>Status</th>
                <th>Reason</th>
                <th>Weight</th>
              </tr>
            </thead>
            <tbody>
              {data.trust.map((g) => (
                <tr key={g.document_id}>
                  <td>{g.document_id}</td>
                  <td>
                    <span
                      className={`badge ${g.weight ? "success" : "warning"}`}
                    >
                      {g.status}
                    </span>
                  </td>
                  <td>{g.reasons.join("; ")}</td>
                  <td>{g.weight}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

export function PortfolioPanel({ data }: { data: Research }) {
  const p = data.portfolio;
  return (
    <>
      <div className="metrics-row">
        <div>
          <span>Cash reserve</span>
          <strong>{percent(p.cash)}</strong>
          <small>Zero assumed cash yield</small>
        </div>
        <div>
          <span>Estimated annual volatility</span>
          <strong>{percent(p.annual_volatility)}</strong>
          <small>Historical covariance estimate</small>
        </div>
        <div>
          <span>Risk checks</span>
          <strong className="check-label">
            {p.constraints_passed ? "Passed" : "Failed"}
          </strong>
          <small>{p.status.replaceAll("_", " ")}</small>
        </div>
      </div>
      <div className="research-grid">
        <section className="panel">
          <h2>Paper allocation</h2>
          <div className="allocation-bar" aria-hidden="true">
            {p.positions
              .filter((x) => x.weight > 0)
              .map((x, i) => (
                <span
                  key={x.symbol}
                  style={{
                    width: percent(x.weight, 6),
                    backgroundColor: [
                      "#1d4ed8",
                      "#0369a1",
                      "#0f766e",
                      "#6d28d9",
                    ][i % 4],
                  }}
                />
              ))}
          </div>
          <table>
            <caption>Weights including cash; no trades are placed</caption>
            <thead>
              <tr>
                <th>Position</th>
                <th>Sector</th>
                <th>Weight</th>
              </tr>
            </thead>
            <tbody>
              {p.positions
                .filter((x) => x.weight > 0)
                .map((x) => (
                  <tr key={x.symbol}>
                    <td>{x.symbol}</td>
                    <td>{x.sector}</td>
                    <td>{percent(x.weight)}</td>
                  </tr>
                ))}
              <tr>
                <td>Cash</td>
                <td>Reserve</td>
                <td>{percent(p.cash)}</td>
              </tr>
            </tbody>
          </table>
        </section>
        <section className="panel">
          <h2>Your simulation constraints</h2>
          <p>
            Historical drawdown:{" "}
            <strong>{percent(p.drawdown.max_drawdown)}</strong> against a{" "}
            {percent(p.drawdown.limit)} limit across {p.drawdown.observations}{" "}
            sessions.
          </p>
          <p className="small">
            {p.drawdown.method} Exposure retained:{" "}
            {percent(p.drawdown.exposure_scale)}.
          </p>
          <dl className="facts">
            {Object.entries(p.constraints).map(([key, value]) => (
              <div key={key}>
                <dt>{key.replaceAll("_", " ")}</dt>
                <dd>{percent(value)}</dd>
              </div>
            ))}
          </dl>
          <p className="small">
            Beginner profiles receive smaller positions and more cash. Horizons
            below six months retain at least 70% cash.
          </p>
        </section>
      </div>
      <section className="panel">
        <h2>Stress laboratory</h2>
        <p>
          Hypothetical losses at current weights. These are not expected
          returns.
        </p>
        <div className="stress-list">
          {p.stress_tests.map((t) => (
            <div key={t.scenario}>
              <span>{t.scenario}</span>
              <strong>{percent(t.return)}</strong>
              <meter
                min={0}
                max={0.2}
                value={Math.abs(t.return)}
                aria-label={`${t.scenario} absolute loss`}
              />
            </div>
          ))}
        </div>
      </section>
      <p className="disclosure">{p.disclosure}</p>
    </>
  );
}

export function EvaluationPanel({ data }: { data: Research }) {
  return (
    <>
      <div className="section-heading">
        <div>
          <h2>Reproducible, not overstated</h2>
          <p>
            Historical evaluation for {data.selected_symbol}. Lower Brier score
            is better.
          </p>
        </div>
        <span className="badge warning">{data.data_mode} data</span>
      </div>
      <div className="metrics-row">
        <div>
          <span>Walk-forward Brier</span>
          <strong>
            {data.evaluation.brier === null
              ? "N/A"
              : data.evaluation.brier.toFixed(4)}
          </strong>
          <small>
            {data.evaluation.samples} non-overlapping evaluation windows
          </small>
        </div>
        <div>
          <span>Always 50% baseline</span>
          <strong>0.2500</strong>
          <small>No claim of future outperformance</small>
        </div>
        <div>
          <span>Provider calls</span>
          <strong>{data.metrics.calls}</strong>
          <small>
            {data.metrics.input_tokens + data.metrics.output_tokens} reported
            tokens
          </small>
        </div>
      </div>
      <section className="panel">
        <h2>Reliability table</h2>
        <table>
          <caption>
            Predicted probabilities compared with observed frequencies
          </caption>
          <thead>
            <tr>
              <th>Probability band</th>
              <th>Samples</th>
              <th>Mean prediction</th>
              <th>Observed frequency</th>
            </tr>
          </thead>
          <tbody>
            {data.evaluation.reliability.map((r) => (
              <tr key={r.range}>
                <td>{r.range}</td>
                <td>{r.count}</td>
                <td>{percent(r.mean_probability)}</td>
                <td>{percent(r.observed_frequency)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="notice">
          A small synthetic sample demonstrates the evaluation pipeline. It does
          not validate live forecasting skill or imply an evaluator score.
        </p>
      </section>
      <section className="panel">
        <h2>Run provenance</h2>
        <dl className="facts">
          <div>
            <dt>Data source</dt>
            <dd>{data.data_source}</dd>
          </div>
          <div>
            <dt>Observation cutoff</dt>
            <dd>{dateLabel(data.as_of)}</dd>
          </div>
          <div>
            <dt>Run ID</dt>
            <dd>{data.run_id}</dd>
          </div>
          <div>
            <dt>Server elapsed time</dt>
            <dd>{number(data.elapsed_ms)} ms</dd>
          </div>
          <div>
            <dt>Estimated provider cost</dt>
            <dd>
              {data.metrics.estimated_usd === null
                ? "Unknown"
                : `$${data.metrics.estimated_usd.toFixed(5)}`}
            </dd>
          </div>
        </dl>
        <p className="small">
          {data.metrics.cost_note}. No future labels enter training; current
          documents are excluded from historical evaluation.
        </p>
      </section>
    </>
  );
}

export function Explanation({
  data,
  onMessage,
}: {
  data: Research;
  onMessage: (s: string) => void;
}) {
  function speak() {
    if (!("speechSynthesis" in window)) {
      onMessage(
        "Audio is unavailable in this browser. The full explanation is shown below.",
      );
      return;
    }
    const language = { en: "en-IN", hi: "hi-IN", te: "te-IN" }[data.language];
    const voice = speechSynthesis
      .getVoices()
      .find((v) => v.lang.startsWith(data.language));
    if (!voice) {
      onMessage(
        "No matching voice is installed. Use the written explanation or install a voice in your operating system.",
      );
      return;
    }
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(
      `${data.explanation.title}. ${data.explanation.summary} ${data.explanation.risk}`,
    );
    utterance.lang = language;
    utterance.voice = voice;
    utterance.onerror = () =>
      onMessage(
        "Audio could not play. The written explanation remains available.",
      );
    speechSynthesis.speak(utterance);
    onMessage("Reading the explanation. Use Stop audio to end playback.");
  }
  return (
    <section className="explanation">
      <div lang={data.language}>
        <h2>{data.explanation.title}</h2>
        <p>{data.explanation.summary}</p>
        <p className="small">{data.explanation.risk}</p>
      </div>
      <div className="button-row">
        <Button variant="outline" onClick={speak}>
          <Volume2 size={16} aria-hidden="true" />
          Read explanation
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            if ("speechSynthesis" in window) speechSynthesis.cancel();
            onMessage("Audio stopped.");
          }}
        >
          <Square size={14} aria-hidden="true" />
          Stop audio
        </Button>
      </div>
    </section>
  );
}
