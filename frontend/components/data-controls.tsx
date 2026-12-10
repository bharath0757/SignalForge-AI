"use client";

import { Button } from "@/components/ui/button";
import type { DataSource, Research } from "@/lib/contracts";
import { dateLabel } from "@/lib/utils";

export function DataControls({
  data,
  busy,
  marketEnabled,
  onSelect,
}: {
  data: Research | null;
  busy: boolean;
  marketEnabled: boolean;
  onSelect: (source: DataSource) => void;
}) {
  return (
    <section className="panel" aria-labelledby="market-data-title">
      <div className="section-heading">
        <div>
          <h2 id="market-data-title">Indian market research</h2>
          <p>
            Retrieve current available Indian market history, official
            disclosures and news. Prices are daily closes, not streaming quotes.
          </p>
        </div>
        <div className="button-row">
          <Button
            disabled={busy || !marketEnabled}
            onClick={() => onSelect("market")}
          >
            Fetch market research
          </Button>
          <Button
            variant="outline"
            disabled={busy}
            onClick={() => onSelect("synthetic")}
          >
            Use synthetic demo
          </Button>
        </div>
      </div>
      {!marketEnabled && (
        <p className="small">
          The operator has not enabled external market retrieval on this server.
        </p>
      )}
      {data?.data_mode === "imported" && (
        <>
          <p className="small">
            Retrieved {dateLabel(data.retrieved_at)}. Snapshots are reused for
            up to 15 minutes. Sources can be delayed or unavailable; unverified
            news has zero forecast weight.
          </p>
          <ul>
            {data.source_status.map((source) => (
              <li key={source.source}>
                <strong>
                  {source.source}: {source.status}
                </strong>{" "}
                — {source.detail} ({source.documents} documents)
              </li>
            ))}
          </ul>
          <details>
            <summary>Market observation sources</summary>
            <ul>
              {data.price_sources.map((source) => (
                <li key={source.symbol}>
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {source.symbol} adjusted close history
                  </a>{" "}
                  · {dateLabel(source.as_of)}
                </li>
              ))}
            </ul>
          </details>
        </>
      )}
    </section>
  );
}
