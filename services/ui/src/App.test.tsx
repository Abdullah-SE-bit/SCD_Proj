import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import verdict from "../../../contracts/schemas/examples/verdict.valid.json";
import { App } from "./App";

const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const sse = (name: string, data: unknown) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
const stream = (...views: unknown[]) => new Response(`: waiting\n\n${views.map((v) => sse("progress", v)).join("")}`);

const view = (state: string, more: object = {}) => ({
  run_id: "r1",
  state,
  question: null,
  events: [{ seq: 1, from: "intake", to: state, at: "2026-11-29T10:00:00.000+00:00" }],
  reused: [],
  error: null,
  usage: {
    caps: { tokens: 20000, pages: 20, steps: 30, cost_usd: 1 },
    used: { tokens: 0, pages: 1, steps: 0, cost_usd: 0 },
  },
  card: null,
  calls: [],
  spend: { tokens: 0, cost_usd: 0, model_calls: 0 },
  ...more,
});

const card = (more: object = {}) => ({
  run_id: "r1",
  idea: { idea_id: "idea_5", version: 1, saved: true, text: "A study planner" },
  verdict,
  before_challenge: { verdict: "GO", score: 70.5 },
  challenge: { accepted: [], dropped: [], notes: [] },
  abstained: [],
  evidence: [
    {
      evidence_id: "card_8f21#c2",
      source: "github",
      url: "https://example.org/repo",
      quote: "Students ask for a planner",
    },
  ],
  search: { scouted: [], problems: [], search_declined: false },
  assumed: {},
  ...more,
});

// answers by "METHOD path"; each route may be a list, used one answer at a time
function api(routes: Record<string, (() => Response)[]>) {
  const fetch = vi.fn(async (path: string, init?: RequestInit) => {
    const queue = routes[`${init?.method ?? "GET"} ${path}`];
    const next = queue && queue.length > 1 ? queue.shift() : queue?.[0];
    return next ? next() : reply({ error: "unknown" }, 404);
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const sent = (fetch: ReturnType<typeof api>, path: string) =>
  JSON.parse(fetch.mock.calls.find((call) => call[0] === path)?.[1]?.body as string);

function submit(idea = "A study planner") {
  sessionStorage.setItem("token", "t0");
  render(<App />);
  type("Your project idea", idea);
  press("Check this idea");
}

const started = { "POST /api/validate": [() => reply({ run_id: "r1" })] };

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});

test("asks to sign in before checking an idea", () => {
  render(<App />);
  expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByLabelText("Your project idea")).toBeNull();
});

test("starts empty and cannot send a blank idea", () => {
  sessionStorage.setItem("token", "t0");
  render(<App />);
  expect(screen.getByText("No result yet.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Check this idea" })).toHaveProperty("disabled", true);
});

test("shows the working agent, its calls and the spend while the run goes on, then the card", async () => {
  let send: (chunk: string) => void = () => {};
  let close = () => {};
  const open = new ReadableStream({
    start(controller) {
      send = (chunk) => controller.enqueue(new TextEncoder().encode(chunk));
      close = () => controller.close();
    },
  });
  const fetch = api({
    ...started,
    "GET /api/runs/r1/events": [() => new Response(open)],
  });
  sessionStorage.setItem("token", "t0");
  render(<App />);
  type("Your project idea", "A study planner");
  fireEvent.click(screen.getByLabelText("Search more deeply"));
  press("Check this idea");

  const call = {
    agent: "validators",
    kind: "llm_call",
    tool: "score",
    model: "scorer-1",
    latency_ms: 840,
    cost_usd: 0.0021,
    tokens: 1234,
    error: null,
    ts: "2026-11-29T10:00:01Z",
  };
  const message = sse(
    "progress",
    view("scorers", {
      calls: [{ ...call, agent: "orchestrator", kind: "tool_call", tool: "transition" }, call],
      spend: { tokens: 1234, cost_usd: 0.0021, model_calls: 1 },
    }),
  );
  await vi.waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
  send(message.slice(0, 20)); // a message may arrive in pieces
  send(message.slice(20));
  expect(
    await screen.findByRole("heading", {
      name: "The scorers are scoring your idea",
    }),
  ).toBeTruthy();
  expect(screen.queryByRole("row", { name: /^orchestrator/ })).toBeNull(); // step changes are in the list of steps
  const row = screen.getByRole("row", { name: /^validators/ });
  for (const text of ["score", "scorer-1", "840 ms", "1234"]) expect(row.textContent).toContain(text);
  expect(screen.getByText("Spent so far: 1234 tokens in 1 model call, US$0.0021. Pages fetched: 1 of 20.")).toBeTruthy();

  send(sse("progress", view("done", { card: card() })));
  close();
  expect((await screen.findByRole("article", { name: "Verdict card" })).textContent).toContain("GO");
  expect(sent(fetch, "/api/validate")).toEqual({
    idea: "A study planner",
    deep: true,
  });
  expect(fetch.mock.calls[1][1]?.headers).toEqual({
    Authorization: "Bearer t0",
  });
});

test("asks the missing questions and sends the answers", async () => {
  const question = {
    kind: "clarify",
    questions: [
      {
        field: "hours_per_week",
        question: "How many hours a week can each team member give it?",
        choices: [5, 15, 30],
      },
      {
        field: "goal",
        question: "What is it for?",
        choices: ["startup", "portfolio", "course_project"],
      },
    ],
  };
  const fetch = api({
    ...started,
    "GET /api/runs/r1/events": [() => stream(view("clarify", { question })), () => stream(view("done", { card: card() }))],
    "POST /api/runs/r1/answer": [() => reply({ run_id: "r1", state: "intake" })],
  });
  submit();
  await screen.findByLabelText("How many hours a week can each team member give it?");
  type("How many hours a week can each team member give it?", "8");
  type("What is it for?", "portfolio");
  press("Send answers");
  await screen.findByRole("article", { name: "Verdict card" });
  expect(sent(fetch, "/api/runs/r1/answer")).toEqual({
    answers: { hours_per_week: 8, goal: "portfolio" },
  });
});

test("shows what needs approval and sends the decision", async () => {
  const question = {
    kind: "approval",
    can_approve: true,
    message: "a deep search needs 107 pages (limit 20)",
  };
  const fetch = api({
    ...started,
    "GET /api/runs/r1/events": [
      () => stream(view("await_approval", { question })),
      () => stream(view("stopped", { error: "stopped at the budget" })),
    ],
    "POST /api/runs/r1/approve": [() => reply({ run_id: "r1", state: "stopped" })],
  });
  submit();
  expect(await screen.findByText("a deep search needs 107 pages (limit 20)")).toBeTruthy();
  press("Do not approve");
  expect((await screen.findByRole("alert")).textContent).toContain("stopped at the budget");
  expect(sent(fetch, "/api/runs/r1/approve")).toEqual({ approved: false });
});

test("cannot approve what is above the hard limit", async () => {
  const question = {
    kind: "approval",
    can_approve: false,
    message: "above the hard limit",
  };
  api({
    ...started,
    "GET /api/runs/r1/events": [() => stream(view("await_approval", { question }))],
  });
  submit();
  expect(await screen.findByRole("button", { name: "Approve" })).toHaveProperty("disabled", true);
});

test("reports a failed step, the failed call and an unknown spend", async () => {
  api({
    ...started,
    "GET /api/runs/r1/events": [
      () =>
        stream(
          view("failed", {
            error: "the scorers are unavailable; try again later",
            calls: null,
            spend: null,
          }),
        ),
    ],
  });
  submit();
  expect((await screen.findByRole("alert")).textContent).toContain("the scorers are unavailable");
  expect(screen.getByText("Call details and spend are unknown: the trace service did not answer.")).toBeTruthy();
});

test("offers to watch again when the live updates stop early", async () => {
  api({
    ...started,
    "GET /api/runs/r1/events": [() => stream(view("evidence")), () => stream(view("done", { card: card() }))],
  });
  submit();
  expect(await screen.findByText("The live updates stopped before the run finished.")).toBeTruthy();
  press("Watch again");
  await screen.findByRole("article", { name: "Verdict card" });
});

test("says when the run can no longer be read", async () => {
  api({
    ...started,
    "GET /api/runs/r1/events": [() => new Response(sse("lost", { error: "unknown run" }))],
  });
  submit();
  expect((await screen.findByRole("alert")).textContent).toContain("unknown run");
});

test("shows the API's reason when it refuses", async () => {
  api({
    "POST /api/validate": [() => reply({ error: "save your profile first" }, 409)],
  });
  submit();
  expect((await screen.findByRole("alert")).textContent).toContain("save your profile first");
});

test("says so when the API cannot be reached", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
  submit();
  expect((await screen.findByRole("alert")).textContent).toContain("could not be reached");
});

test("returns to sign-in when the token is no longer accepted", async () => {
  api({ "POST /api/validate": [() => reply({ error: "log in first" }, 401)] });
  submit();
  expect(await screen.findByText("Your sign-in ended. Sign in again.")).toBeTruthy();
});

test("challenges a score with cited evidence and follows the new run", async () => {
  const fetch = api({
    ...started,
    "GET /api/runs/r1/events": [() => stream(view("done", { card: card() }))],
    "POST /api/ideas/idea_5/challenge": [() => reply({ run_id: "r2" })],
    "GET /api/runs/r2/events": [
      () =>
        stream(
          view("done", {
            run_id: "r2",
            card: card({
              run_id: "r2",
              idea: {
                idea_id: "idea_5",
                version: 2,
                saved: true,
                text: "A study planner",
              },
              challenge: {
                accepted: [],
                dropped: [
                  {
                    dimension: "risk",
                    text: "The data is private",
                    why: "its evidence does not support it",
                  },
                ],
                notes: [],
              },
            }),
          }),
        ),
    ],
  });
  submit();
  const form = await screen.findByRole("form", { name: "Challenge a score" });
  expect(within(form).getByRole("button", { name: "Challenge this score" })).toHaveProperty("disabled", true);
  type("Score to challenge", "risk");
  type("What is wrong with it", "The data is private");
  fireEvent.click(within(form).getByRole("checkbox", { name: /Students ask for a planner/ }));
  press("Challenge this score");
  expect(await screen.findByText(/Saved to your history as version 2/)).toBeTruthy();
  expect(screen.getByText("Risk: The data is private (not counted: its evidence does not support it)")).toBeTruthy();
  expect(sent(fetch, "/api/ideas/idea_5/challenge")).toEqual({
    run_id: "r1",
    objections: [
      {
        dimension: "risk",
        text: "The data is private",
        evidence_ids: ["card_8f21#c2"],
      },
    ],
  });
});

test("applies a change and receives the next version", async () => {
  const fetch = api({
    ...started,
    "GET /api/runs/r1/events": [() => stream(view("done", { card: card() }))],
    "POST /api/ideas/idea_5/whatif": [() => reply({ run_id: "r2" })],
    "GET /api/runs/r2/events": [
      () =>
        stream(
          view("done", {
            run_id: "r2",
            card: card({
              idea: {
                idea_id: "idea_5",
                version: 2,
                saved: true,
                text: "A study planner",
              },
            }),
          }),
        ),
    ],
  });
  submit();
  const form = await screen.findByRole("form", { name: "Try a change" });
  const button = within(form).getByRole("button", {
    name: "Check the changed idea",
  });
  expect(button).toHaveProperty("disabled", true);
  type("New hours per week", "20");
  fireEvent.click(button);
  expect(await screen.findByText(/Saved to your history as version 2/)).toBeTruthy();
  expect(sent(fetch, "/api/ideas/idea_5/whatif")).toEqual({
    run_id: "r1",
    profile: { hours_per_week: 20 },
  });
});
