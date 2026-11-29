// A finished run: the verdict card, what went into it, and the two ways to ask for a new one (USR-007, USR-008).
import { type SubmitEvent, useState } from "react";
import type { Card } from "./api";
import { evidenceName, VerdictCard } from "./VerdictCard";
import { DIMENSIONS, type Dimension, title } from "./verdict";

type Change = (action: "challenge" | "whatif", body: object) => void;

export function Result({ card, busy, onChange }: { card: Card; busy: boolean; onChange: Change }) {
  const { verdict, before_challenge: before, challenge, search, idea } = card;
  const assumed = Object.entries(card.assumed);
  const objections = [
    ...challenge.accepted.map((o) => ({ ...o, outcome: "counted" })),
    ...challenge.dropped.map((o) => ({
      ...o,
      outcome: `not counted: ${o.why}`,
    })),
  ];
  return (
    <>
      <p>
        {idea.saved ? `Saved to your history as version ${idea.version}.` : "This result was not saved to your history."}
      </p>
      <VerdictCard verdict={verdict} evidence={card.evidence} missing={card.abstained} />
      {assumed.length > 0 && (
        <p>
          Assumed because you did not say, with no effect on the verdict:{" "}
          {assumed.map(([field, value]) => `${field.replaceAll("_", " ")} ${String(value).replaceAll("_", " ")}`).join(", ")}
          .
        </p>
      )}
      {search.search_declined && <p>You declined further searching, so only what was already found was used.</p>}
      {search.problems.map((problem) => (
        <p key={problem}>Search problem: {problem}.</p>
      ))}

      <h2>Challenge</h2>
      {(before.verdict !== verdict.verdict || before.score !== verdict.score) && (
        <p>
          Before the challenge: {title(before.verdict)}, score {before.score}.
        </p>
      )}
      {objections.length === 0 && challenge.notes.length === 0 && <p>No objections were raised.</p>}
      <ul>
        {objections.map((o) => (
          <li key={`${o.dimension} ${o.text}`}>{`${DIMENSIONS[o.dimension]}: ${o.text} (${o.outcome})`}</li>
        ))}
        {challenge.notes.map((note) => (
          <li key={note}>{note}</li>
        ))}
      </ul>

      {verdict.scores.length > 0 && <Challenge card={card} busy={busy} onChange={onChange} />}
      <WhatIf card={card} busy={busy} onChange={onChange} />
    </>
  );
}

function Challenge({ card, busy, onChange }: { card: Card; busy: boolean; onChange: Change }) {
  const [dimension, setDimension] = useState<Dimension | "">("");
  const [text, setText] = useState("");
  const [cited, setCited] = useState<string[]>([]);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onChange("challenge", {
      run_id: card.run_id,
      objections: [{ dimension, text: text.trim(), evidence_ids: cited }],
    });
  }

  return (
    <form aria-label="Challenge a score" onSubmit={submit}>
      <h3>Challenge a score</h3>
      <p>The critic counts your claim only if the evidence you tick supports it.</p>
      <div className="field">
        <label htmlFor="dimension">Score to challenge</label>
        <select id="dimension" value={dimension} onChange={(e) => setDimension(e.target.value as Dimension | "")}>
          <option value="">Choose a score</option>
          {card.verdict.scores.map((s) => (
            <option key={s.dimension} value={s.dimension}>
              {DIMENSIONS[s.dimension]}
            </option>
          ))}
        </select>
      </div>
      <label htmlFor="claim">What is wrong with it</label>
      <textarea id="claim" rows={2} maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
      <fieldset>
        <legend>Evidence that shows it</legend>
        {card.evidence.map((item) => (
          <label className="choice" key={item.evidence_id}>
            <input
              type="checkbox"
              checked={cited.includes(item.evidence_id)}
              onChange={(e) =>
                setCited(e.target.checked ? [...cited, item.evidence_id] : cited.filter((id) => id !== item.evidence_id))
              }
            />
            {evidenceName(item)}
          </label>
        ))}
      </fieldset>
      <button type="submit" disabled={busy || !dimension || !text.trim() || cited.length === 0}>
        Challenge this score
      </button>
    </form>
  );
}

const NUMBERS = [
  ["hours_per_week", "New hours per week"],
  ["weeks_available", "New weeks available"],
  ["team_size", "New team size"],
] as const;

function WhatIf({ card, busy, onChange }: { card: Card; busy: boolean; onChange: Change }) {
  const [text, setText] = useState(card.idea.text);
  const [values, setValues] = useState<Record<string, string>>({});
  const profile = Object.fromEntries(NUMBERS.flatMap(([field]) => (values[field] ? [[field, Number(values[field])]] : [])));
  const edited = text.trim() !== "" && text.trim() !== card.idea.text;
  const changed = edited || Object.keys(profile).length > 0;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onChange("whatif", {
      run_id: card.run_id,
      ...(edited && { text: text.trim() }),
      ...(Object.keys(profile).length > 0 && { profile }),
    });
  }

  return (
    <form aria-label="Try a change" onSubmit={submit}>
      <h3>Try a change</h3>
      <p>Change the idea or your time and team to get a new version. Your saved profile stays as it is.</p>
      <label htmlFor="changed-idea">Changed idea</label>
      <textarea id="changed-idea" rows={4} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} />
      {NUMBERS.map(([field, name]) => (
        <div className="field" key={field}>
          <label htmlFor={field}>{name}</label>
          <input
            id={field}
            type="number"
            min={field === "team_size" ? 1 : 0}
            placeholder="Unchanged"
            value={values[field] ?? ""}
            onChange={(e) => setValues({ ...values, [field]: e.target.value })}
          />
        </div>
      ))}
      <button type="submit" disabled={busy || !changed}>
        Check the changed idea
      </button>
    </form>
  );
}
