// A run as the gateway shows it, and the calls that start, watch, answer and change one. Nothing is computed here.
import { ApiError, call } from "./account";
import type { Dimension, Evidence, Missing, Verdict } from "./verdict";

export type Objection = {
  dimension: Dimension;
  text: string;
  evidence_ids: string[];
};

export type Card = {
  run_id: string;
  idea: { idea_id: string; version: number; saved: boolean; text: string };
  verdict: Verdict;
  before_challenge: { verdict: Verdict["verdict"]; score: number };
  challenge: {
    accepted: Objection[];
    dropped: (Objection & { why: string })[];
    notes: string[];
  };
  abstained: Missing[];
  evidence: Evidence[];
  search: { scouted: string[]; problems: string[]; search_declined: boolean };
  assumed: Record<string, string | number>;
};

export type Question =
  | {
      kind: "clarify";
      questions: {
        field: string;
        question: string;
        choices: (string | number)[];
      }[];
    }
  | { kind?: "approval"; message: string; can_approve: boolean };

export type Call = {
  agent: string;
  kind: string;
  tool: string | null;
  model: string | null;
  ts: string;
  latency_ms: number;
  cost_usd: number;
  tokens: number;
  error: string | null;
};

export type Point = { text: string; evidence_ids: string[] };

export type Found = {
  title: string;
  text: string;
  niche: string;
  effort_hours: number;
  gaps: Evidence[];
  complaints: Point[];
  missing_features: Point[];
  objections: Point[];
  run_id: string | null;
  state: string;
  error: string | null;
  verdict: { verdict: Verdict["verdict"]; score: number; reason: string } | null;
};

// the ideas of a search, in the order the API ranked them once it is complete
export type Discovery = {
  complete: boolean;
  dropped: { title: string; round: number; why: string }[];
  evidence: Evidence[];
  ideas: Found[];
};

export type RunView = {
  run_id: string;
  state: string;
  question: Question | null;
  events: { seq: number; to: string }[];
  reused: string[];
  error: string | null;
  usage: { caps: { pages: number }; used: { pages: number } };
  card: Card | null;
  discover?: Discovery | null;
  calls: Call[] | null;
  spend: { tokens: number; cost_usd: number; model_calls: number } | null;
};

// the run is over or waits for the student
export const ENDS = ["done", "stopped", "failed", "clarify", "await_approval"];

export const post = <T>(token: string, path: string, body: unknown) => call<T>(path, { token, method: "POST", body });

/** Reads the run's server-sent events until the gateway closes them. EventSource cannot send the sign-in token. */
export async function followRun(token: string, runId: string, onView: (view: RunView) => void, signal: AbortSignal) {
  const response = await fetch(`/api/runs/${encodeURIComponent(runId)}/events`, {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  }).catch(() => {
    throw new ApiError("The API could not be reached.", 0);
  });
  if (!response.ok || !response.body) {
    const body = await response.json().catch(() => null);
    throw new ApiError(body?.error ?? `The API answered ${response.status}`, response.status);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read().catch(() => {
      throw new ApiError("The live updates were interrupted.", 0);
    });
    if (done || signal.aborted) return;
    buffer += decoder.decode(value, { stream: true });
    const messages = buffer.split("\n\n");
    buffer = messages.pop() ?? "";
    for (const message of messages) {
      const [, name, data] = message.match(/^event: (\w+)\ndata: (.*)$/) ?? []; // heartbeats do not match
      if (name === "lost") throw new ApiError(JSON.parse(data).error, 404);
      if (name === "progress") onView(JSON.parse(data));
    }
  }
}
