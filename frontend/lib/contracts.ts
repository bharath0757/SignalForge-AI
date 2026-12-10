export type DataSource = "synthetic" | "market";
export type Profile = {
  risk: "conservative" | "balanced" | "aggressive";
  horizon_months: number;
  experience: "beginner" | "experienced";
  language: "en" | "hi" | "te";
};
export type Evidence = {
  id: string;
  document_id: string;
  symbol: string;
  quote: string;
  start: number;
  end: number;
  url: string;
  stance: string;
};
export type Document = {
  id: string;
  title: string;
  text: string;
  url: string;
  publisher: string;
  published_at: string;
  synthetic: boolean;
};
export type Forecast = {
  symbol: string;
  probability: number;
  quant_probability: number;
  evidence_nudge: number;
  method: string;
  training_samples: number;
  evidence_count: number;
  features: Record<string, number>;
  uncertainty: string;
  direction: "outperform" | "underperform" | "uncertain";
  evidence_ids: string[];
};
export type Portfolio = {
  drawdown: {
    max_drawdown: number;
    limit: number;
    passed: boolean;
    exposure_scale: number;
    observations: number;
    method: string;
  };
  cash: number;
  annual_volatility: number;
  positions: { symbol: string; sector: string; weight: number }[];
  sector_weights: Record<string, number>;
  constraints: Record<string, number>;
  constraints_passed: boolean;
  status: string;
  stress_tests: { scenario: string; return: number }[];
  disclosure: string;
  profile: Profile;
};
export type Gate = {
  document_id: string;
  status: string;
  reasons: string[];
  weight: number;
};
export type Debate = {
  arguments: {
    viewpoint: string;
    evidence_ids: string[];
    assessment: string;
    uncertainty: string;
  }[];
  mode: string;
  live_roles: string[];
  judgment: string;
  change_our_mind: string;
  disagreement: boolean;
};
export type Research = {
  source_status: {
    source: string;
    status: string;
    documents: number;
    detail: string;
  }[];
  price_sources: {
    symbol: string;
    url: string;
    as_of: string;
    field: string;
  }[];
  evidence_cutoff: string;
  run_id: string;
  as_of: string;
  data_mode: string;
  data_source: string;
  retrieved_at: string;
  selected_symbol: string;
  freshness: { stale: boolean; age_days: number };
  companies: {
    symbol: string;
    name: string;
    sector: string;
    latest_close: number;
  }[];
  prices: { date: string; company: number; benchmark: number }[];
  forecasts: Forecast[];
  portfolio: Portfolio;
  evidence: Evidence[];
  documents: Document[];
  trust: Gate[];
  debate: Debate;
  language: "en" | "hi" | "te";
  explanation: { title: string; summary: string; risk: string };
  evaluation: {
    brier: number | null;
    baseline_brier: number | null;
    samples: number;
    reliability: {
      range: string;
      count: number;
      mean_probability: number;
      observed_frequency: number;
    }[];
  };
  metrics: {
    calls: number;
    cache_hits: number;
    failures: number;
    input_tokens: number;
    output_tokens: number;
    estimated_usd: number | null;
    cost_note: string;
  };
  rejected_claims: number;
  elapsed_ms: number;
};
export type Shock = {
  verification: string;
  evidence: Evidence[];
  documents: Document[];
  debate: Debate;
  scenario: string;
  gate: Gate;
  affected_symbols: string[];
  diff: { symbol: string; before: number; after: number; delta: number }[];
  before_portfolio: Portfolio;
  after_portfolio: Portfolio;
  explanation: string;
  event: Document;
  steps: string[];
};
export const defaultProfile: Profile = {
  risk: "conservative",
  horizon_months: 12,
  experience: "beginner",
  language: "en",
};
