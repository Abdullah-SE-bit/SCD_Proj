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

const gap = {
  evidence_id: "card_3a#c0",
  source: "hackernews",
  url: "https://example.org/gap",
  quote: "I wish revision plans moved with my exams",
};

const idea = (title: string, more: object = {}) => ({
  title,
  text: `${title} is a revision tool`,
  niche: "study",
  effort_hours: 80,
  round: 1,
  complaints: [{ text: "Plans go stale", evidence_ids: ["card_3a#c0"] }],
  missing_features: [],
  objections: [{ text: "Calendars already do this", evidence_ids: ["card_3a#c0"], fatal: false }],
  gaps: [gap],
  run_id: "c1",
  state: "done",
  error: null,
  verdict: { verdict: "GO", score: 72, reason: "every gate passed" },
  ...more,
});

const discovery = (ideas: object[], complete = true) => ({
  complete,
  rounds: 2,
  niches: [{ name: "study", title: "Study tools", label: "rising" }],
  dropped: [{ title: "Copycat", round: 1, why: "a product of this name exists" }],
  evidence: [gap],
  ideas,
});

function discover(...views: object[]) {
  const fetch = api({
    "POST /api/discover": [() => reply({ run_id: "r1" })],
    "GET /api/runs/r1/events": [() => stream(...views)],
    "GET /api/runs/c1/events": [() => stream(view("done", { run_id: "c1", card: card({ run_id: "c1" }) }))],
  });
  sessionStorage.setItem("token", "t0");
  render(<App />);
  press("Find ideas");
  press("Find ideas for me");
  return fetch;
}

const ranking = () => screen.findByRole("list", { name: "Ideas" });

test("asks for ideas in general or in a niche", async () => {
  const fetch = api({ "POST /api/discover": [() => reply({ run_id: "r1" })] });
  sessionStorage.setItem("token", "t0");
  render(<App />);
  press("Find ideas");
  expect(screen.getByText("No ideas yet.")).toBeTruthy();
  type("Niche (optional)", " study tools ");
  press("Find ideas for me");
  await vi.waitFor(() => expect(sent(fetch, "/api/discover")).toEqual({ niche: "study tools" }));
});

test("lists the ideas as the API ranked them, each with a verdict, a reason and its gap evidence", async () => {
  const fetch = discover(
    view("done", {
      discover: discovery([
        idea("Planner"),
        idea("Quizzer", { run_id: "c2", verdict: { verdict: "NO-GO", score: 31, reason: "risk is below the floor of 2" } }),
        idea("Mystery", {
          run_id: "c3",
          gaps: [{ ...gap, url: "javascript:alert(1)" }],
          verdict: { verdict: "INSUFFICIENT_EVIDENCE", score: 40, reason: "2 sources; 3 are needed" },
        }),
      ]),
    }),
  );
  const items = within(await ranking()).getAllByRole("listitem").filter((li) => li.parentElement?.className === "ranked");
  expect(items.map((li) => li.querySelector("h3")?.textContent)).toEqual(["Planner", "Quizzer", "Mystery"]);
  expect(items[0].textContent).toContain("GO, score 72: every gate passed");
  expect(items[1].textContent).toContain("NO-GO, score 31: risk is below the floor of 2");
  expect(items[2].textContent).toContain("Insufficient evidence: 2 sources; 3 are needed");
  expect(items[2].textContent).not.toContain("score 40");
  for (const text of ["Plans go stale", "Calendars already do this", "80 hours"]) expect(items[0].textContent).toContain(text);
  const link = within(items[0]).getAllByRole("link", { name: /I wish revision plans/ })[0];
  expect(link.getAttribute("href")).toBe("https://example.org/gap");
  expect(items[2].querySelector('a[href^="javascript"]')).toBeNull();
  expect(screen.getByText("Copycat: a product of this name exists")).toBeTruthy();
  expect(sent(fetch, "/api/discover")).toEqual({});
});

test("opens an idea's verdict card with the forms to challenge and change it", async () => {
  discover(view("done", { discover: discovery([idea("Planner")]) }));
  await ranking();
  press("Open the card for Planner");
  expect(await screen.findByRole("article", { name: "Verdict card" })).toBeTruthy();
  expect(screen.getByRole("form", { name: "Try a change" })).toBeTruthy();
});

test("shows which idea is being checked while the run goes on", async () => {
  discover(
    view("validations", {
      discover: discovery(
        [
          idea("Planner"),
          idea("Quizzer", { run_id: "c2", state: "checking", verdict: null }),
          idea("Mystery", { run_id: null, state: "waiting", verdict: null }),
        ],
        false,
      ),
    }),
  );
  const list = await ranking();
  expect(screen.getByRole("heading", { name: "Checking each surviving idea" })).toBeTruthy();
  expect(list.textContent).toContain("Being checked now.");
  expect(list.textContent).toContain("Waiting to be checked.");
  expect(screen.queryByRole("button", { name: "Open the card for Quizzer" })).toBeNull();
});

test("says why an idea could not be judged", async () => {
  discover(
    view("done", {
      discover: discovery([idea("Planner", { state: "failed", error: "the scorers are unavailable", verdict: null })]),
    }),
  );
  expect((await ranking()).textContent).toContain("Not judged: the scorers are unavailable");
});

test("says when no idea survived the debate", async () => {
  discover(view("done", { discover: discovery([]) }));
  expect(await screen.findByText(/No idea survived the debate/)).toBeTruthy();
  expect(screen.getByText("Copycat: a product of this name exists")).toBeTruthy();
});

test("shows why a search for ideas failed", async () => {
  discover(view("failed", { error: "no niche with stated gaps matches" }));
  expect((await screen.findByRole("alert")).textContent).toContain("no niche with stated gaps matches");
});
