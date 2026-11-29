import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import example from "../../../contracts/schemas/examples/verdict.valid.json";
import { VerdictCard } from "./VerdictCard";
import type { Verdict } from "./verdict";

const verdict = example as Verdict;
const title = () => screen.getByRole("heading", { level: 2 });

afterEach(cleanup);

test("shows the verdict, its stability, the score against both thresholds and the confidence", () => {
  render(<VerdictCard verdict={verdict} />);
  expect(title().textContent).toBe("GO");
  expect(screen.getByText("Borderline: 3 of 14 sensitivity checks changed the verdict.")).toBeTruthy();
  expect(
    screen.getByRole("img", {
      name: "Score 70.5 of 100. Lower threshold 50, GO threshold 70.",
    }),
  ).toBeTruthy();
  expect(screen.getByText("Confidence: 74%")).toBeTruthy();
});

test("lists the four gates and six dimension scores with weight, reason and evidence", () => {
  render(<VerdictCard verdict={verdict} />);
  const gates = within(screen.getByRole("list", { name: "Gates" })).getAllByRole("listitem");
  expect(gates.map((gate) => gate.textContent)).toEqual([
    "Evidence: pass",
    "Feasibility: pass",
    "Risk: pass",
    "Duplicate: pass",
  ]);
  expect(screen.getAllByRole("row")).toHaveLength(7); // header and six dimensions
  const row = screen.getByRole("row", { name: /^Feasibility/ });
  for (const text of ["4 of 5", "25%", "Short explanation that cites the ids above", "card_8f21#c2"]) {
    expect(row.textContent).toContain(text);
  }
  expect(screen.getByText("Weakest dimension: Competition. Score floor: 1.5.")).toBeTruthy();
});

test("says what would make it GO", () => {
  render(<VerdictCard verdict={verdict} />);
  expect(screen.getByText("Narrow to X segment: score 73.5, GO")).toBeTruthy();
});

test("abstains without showing a score", () => {
  render(
    <VerdictCard
      verdict={{
        ...verdict,
        verdict: "INSUFFICIENT_EVIDENCE",
        scores: [],
        weakest_dimension: null,
      }}
    />,
  );
  expect(title().textContent).toBe("Insufficient evidence");
  expect(screen.getByText("There was not enough evidence to give a score.")).toBeTruthy();
  expect(screen.queryByRole("img")).toBeNull();
  expect(screen.queryByRole("table")).toBeNull();
});

const evidence = [
  {
    evidence_id: "card_8f21#c2",
    source: "github",
    url: "https://example.org/repo",
    quote: "Students ask for a planner",
  },
  {
    evidence_id: "card_77a1#c0",
    source: "hackernews",
    url: "javascript:alert(1)",
    quote: "A bad address",
  },
];

test("links each score to its evidence, but only to web addresses", () => {
  render(<VerdictCard verdict={verdict} evidence={evidence} />);
  const row = screen.getByRole("row", { name: /^Feasibility/ });
  const links = within(row).getAllByRole("link");
  expect(links.map((link) => link.getAttribute("href"))).toEqual(["https://example.org/repo"]);
  expect(links[0].textContent).toBe("github: Students ask for a planner");
  expect(row.textContent).toContain("hackernews: A bad address");
});

test("gives the reason for each gate and lists the checks that flipped the verdict", () => {
  const flips = [{ change: "risk weight 10 to 12", verdict: "PIVOT" as const, score: 69.4 }];
  render(
    <VerdictCard
      verdict={{
        ...verdict,
        gate_reasons: { evidence: "4 sources on 2 platforms" },
        flips,
      }}
    />,
  );
  expect(screen.getByRole("list", { name: "Gates" }).textContent).toContain("4 sources on 2 platforms");
  expect(screen.getByText("risk weight 10 to 12: PIVOT, score 69.4")).toBeTruthy();
});

test("names the missing evidence instead of guessing a verdict", () => {
  render(
    <VerdictCard
      verdict={{
        ...verdict,
        verdict: "INSUFFICIENT_EVIDENCE",
        scores: [],
        weakest_dimension: null,
        what_would_make_go: [],
        reasons: ["needs 3 sources on 2 platforms, found 1"],
      }}
      missing={[
        {
          dimension: "competition",
          reason: "no evidence about other products",
        },
      ]}
    />,
  );
  expect(screen.getByText("needs 3 sources on 2 platforms, found 1")).toBeTruthy();
  expect(screen.getByText("Competition: no evidence about other products")).toBeTruthy();
  expect(screen.queryByRole("img")).toBeNull();
});
