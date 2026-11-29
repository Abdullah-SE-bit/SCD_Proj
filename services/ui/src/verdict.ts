// The parts of contracts/schemas/verdict.schema.json that the UI shows. The UI displays them; it never
// computes a verdict.
export type Dimension = "demand_pain" | "competition" | "differentiation" | "feasibility" | "risk" | "learning";

export type Verdict = {
  verdict: "GO" | "PIVOT" | "NO-GO" | "INSUFFICIENT_EVIDENCE";
  stability: "STABLE" | "BORDERLINE";
  score: number;
  confidence: number;
  gates: Record<"evidence" | "feasibility" | "risk" | "duplicate", "pass" | "fail">;
  weights: Record<Dimension, number>;
  thresholds: { T_go: number; T_no: number; floor: number };
  scores: {
    dimension: Dimension;
    score: number;
    confidence: number;
    evidence_ids: string[];
    reason: string;
  }[];
  weakest_dimension: Dimension | null;
  what_would_make_go: {
    change: string;
    new_score: number;
    new_verdict: string;
  }[];
  sensitivity: { runs: number; flipped: number };
  // M11 also says why; the contract lists these as extras
  reasons?: string[];
  gate_reasons?: Partial<Record<"evidence" | "feasibility" | "risk" | "duplicate", string>>;
  flips?: { change: string; verdict: string; score: number }[];
};

export type Evidence = {
  evidence_id: string;
  source: string;
  url: string;
  quote: string;
};
export type Missing = { dimension: Dimension; reason: string };

export const DIMENSIONS: Record<Dimension, string> = {
  demand_pain: "Demand and pain",
  competition: "Competition",
  differentiation: "Differentiation",
  feasibility: "Feasibility",
  risk: "Risk",
  learning: "Learning",
};
export const title = (verdict: Verdict["verdict"]) =>
  verdict === "INSUFFICIENT_EVIDENCE" ? "Insufficient evidence" : verdict;
