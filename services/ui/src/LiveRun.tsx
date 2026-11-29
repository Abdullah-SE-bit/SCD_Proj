// A run while it works or waits (USR-003): the working agent, its calls, the spend and any question for the student.
import { type SubmitEvent, useState } from "react";
import type { Question, RunView } from "./api";

const STEPS: Record<string, string> = {
  intake: "The critic is checking your input",
  request: "The critic is checking your input",
  debate: "The agents are debating ideas",
  validations: "Checking each surviving idea",
  evidence: "Searching for evidence",
  scorers: "The scorers are scoring your idea",
  verdict: "The verdict engine is deciding",
  challenge: "The skeptic and the critic are challenging the scores",
  stability: "The verdict engine is testing how stable the result is",
  card: "Writing the verdict card",
  done: "Finished",
  clarify: "Waiting for your answer",
  await_approval: "Waiting for your approval",
  stopped: "The run stopped",
  failed: "The run failed",
};

type Props = {
  view: RunView;
  busy: boolean;
  onAnswer: (answers: Record<string, string | number>) => void;
  onApprove: (approved: boolean) => void;
};

export function LiveRun({ view, busy, onAnswer, onApprove }: Props) {
  const { state, question, spend, usage } = view;
  // the steps are listed on their own, so the calls table leaves them out
  const calls = view.calls?.filter((c) => c.tool !== "transition");
  const steps = view.events.map((e) => e.to);
  return (
    <section aria-label="Run progress">
      <div aria-live="polite">
        <h2>{STEPS[state] ?? state}</h2>
      </div>
      {(state === "failed" || state === "stopped") && <p role="alert">{view.error}</p>}
      {state === "clarify" && question?.kind === "clarify" && (
        <Questions question={question} busy={busy} onAnswer={onAnswer} />
      )}
      {state === "await_approval" && question && "message" in question && (
        <>
          <p>{question.message}</p>
          <div className="actions">
            <button type="button" disabled={busy || !question.can_approve} onClick={() => onApprove(true)}>
              Approve
            </button>
            <button type="button" className="secondary" disabled={busy} onClick={() => onApprove(false)}>
              Do not approve
            </button>
          </div>
        </>
      )}
      {spend ? (
        <p>
          {state === "done" ? "Spent" : "Spent so far"}: {spend.tokens} tokens in {spend.model_calls} model{" "}
          {spend.model_calls === 1 ? "call" : "calls"}, US$
          {spend.cost_usd.toFixed(4)}. Pages fetched: {usage.used.pages} of {usage.caps.pages}.
        </p>
      ) : (
        <p>Call details and spend are unknown: the trace service did not answer.</p>
      )}
      <details open={state !== "done"}>
        <summary>Steps and calls</summary>
        <ol>
          {view.events.map((event, index) => (
            <li key={event.seq}>
              {STEPS[event.to] ?? event.to}
              {steps.indexOf(event.to) < index && " (again)"}
              {view.reused.includes(event.to) && " (reused from the earlier run)"}
            </li>
          ))}
        </ol>
        {calls && calls.length > 0 && (
          <div className="wide">
            <table>
              <thead>
                <tr>
                  {["Agent", "Call", "Model", "Time", "Tokens", "Cost", "Result"].map((name) => (
                    <th scope="col" key={name}>
                      {name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {calls.map((c, index) => (
                  // calls only ever get added to the end
                  // biome-ignore lint/suspicious/noArrayIndexKey: trace records have no id
                  <tr key={index}>
                    <th scope="row">{c.agent}</th>
                    <td>{c.tool ?? c.kind}</td>
                    <td>{c.model ?? "none"}</td>
                    <td>{c.latency_ms} ms</td>
                    <td>{c.tokens}</td>
                    <td>US${c.cost_usd.toFixed(4)}</td>
                    <td className={c.error ? "failed" : undefined}>{c.error ? `Failed: ${c.error}` : "Done"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </details>
    </section>
  );
}

function Questions({
  question,
  busy,
  onAnswer,
}: {
  question: Extract<Question, { kind: "clarify" }>;
  busy: boolean;
  onAnswer: Props["onAnswer"];
}) {
  const [values, setValues] = useState<Record<string, string>>({});
  const complete = question.questions.every((q) => values[q.field]);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    onAnswer(
      Object.fromEntries(
        question.questions.map((q) => [
          q.field,
          typeof q.choices[0] === "number" ? Number(values[q.field]) : values[q.field],
        ]),
      ),
    );
  }

  return (
    <form onSubmit={submit}>
      <p>The verdict depends on these, so the run waits for your answers.</p>
      {question.questions.map((q) => {
        const common = {
          id: `answer-${q.field}`,
          value: values[q.field] ?? "",
          onChange: (e: { target: { value: string } }) => setValues({ ...values, [q.field]: e.target.value }),
        };
        return (
          <div className="field" key={q.field}>
            <label htmlFor={common.id}>{q.question}</label>
            {typeof q.choices[0] === "number" ? (
              <>
                <input type="number" min="0" {...common} />
                <small>For example {q.choices.join(", ")}.</small>
              </>
            ) : (
              <select {...common}>
                <option value="">Choose one</option>
                {q.choices.map((choice) => (
                  <option key={choice} value={choice}>
                    {String(choice).replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            )}
          </div>
        );
      })}
      <button type="submit" disabled={busy || !complete}>
        Send answers
      </button>
    </form>
  );
}
