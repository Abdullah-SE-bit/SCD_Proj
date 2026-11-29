// Ideas for a student (USR-002): ask, watch the debate and the checks, read the ranked ideas, open a card.
import { type SubmitEvent, useState } from "react";
import type { Discovery, Found, Point } from "./api";
import { RunPanel } from "./RunPanel";
import { useRun } from "./useRun";
import { Cited } from "./VerdictCard";
import { type Evidence, title } from "./verdict";

export function Discover({ token, onSignedOut }: { token: string; onSignedOut: () => void }) {
  const [niche, setNiche] = useState("");
  const search = useRun(token, onSignedOut);
  const opened = useRun(token, onSignedOut);
  const found = search.view?.discover;

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    search.clear();
    opened.clear();
    search.send("/discover", niche.trim() ? { niche: niche.trim() } : {});
  }

  return (
    <>
      <h1>Find project ideas</h1>
      <form onSubmit={submit}>
        <p>
          Ideas are built from complaints found in the collected data, fitted to your saved profile, argued over and then
          each checked. This takes several minutes.
        </p>
        <label htmlFor="niche">Niche (optional)</label>
        <input id="niche" maxLength={100} value={niche} onChange={(e) => setNiche(e.target.value)} />
        <button type="submit" disabled={search.busy || search.watching}>
          Find ideas for me
        </button>
      </form>
      {!search.runId && !search.busy && !search.problem && <p>No ideas yet.</p>}
      <RunPanel run={search} starting="Starting your search..." />
      {found && (
        <Ranked
          found={found}
          onOpen={(runId) => {
            opened.clear();
            opened.watch(runId);
          }}
        />
      )}
      {(opened.runId || opened.problem) && (
        <section aria-label="Opened idea">
          <h2>{found?.ideas.find((idea) => idea.run_id === opened.runId)?.title ?? "Changed idea"}</h2>
          <RunPanel run={opened} starting="Opening the card..." />
        </section>
      )}
    </>
  );
}

function Ranked({ found, onOpen }: { found: Discovery; onOpen: (runId: string) => void }) {
  return (
    <section aria-label="Ideas found">
      <h2>{found.complete ? "Ideas, best first" : "Ideas that survived the debate"}</h2>
      {found.ideas.length === 0 && <p>No idea survived the debate. Try another niche, or change your profile.</p>}
      <ol className="ranked" aria-label="Ideas">
        {found.ideas.map((idea) => (
          <Idea key={idea.title} idea={idea} evidence={found.evidence} onOpen={onOpen} />
        ))}
      </ol>
      {found.dropped.length > 0 && (
        <details>
          <summary>Dropped in the debate ({found.dropped.length})</summary>
          <ul>
            {found.dropped.map((d) => (
              <li key={`${d.round} ${d.title}`}>{`${d.title}: ${d.why}`}</li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

function Judgement({ idea: { verdict, state, error } }: { idea: Found }) {
  if (!verdict) {
    if (state === "waiting") return <p>Waiting to be checked.</p>;
    if (state === "checking") return <p>Being checked now.</p>;
    return <p>Not judged: {error}</p>;
  }
  const score = verdict.verdict === "INSUFFICIENT_EVIDENCE" ? "" : `, score ${verdict.score}`;
  return (
    <p>
      <strong className={verdict.verdict}>{title(verdict.verdict)}</strong>
      {`${score}: ${verdict.reason}`}
    </p>
  );
}

function Idea({ idea, evidence, onOpen }: { idea: Found; evidence: Evidence[]; onOpen: (runId: string) => void }) {
  const runId = idea.state === "waiting" || idea.state === "checking" ? null : idea.run_id;
  return (
    <li>
      <h3>{idea.title}</h3>
      <Judgement idea={idea} />
      <p>{idea.text}</p>
      <p>{`Niche: ${idea.niche}. Estimated effort: ${idea.effort_hours} hours.`}</p>
      <h4>Complaints it answers</h4>
      <ul>
        {idea.gaps.map((gap) => (
          <li key={gap.evidence_id}>
            <Cited id={gap.evidence_id} item={gap} />
          </li>
        ))}
      </ul>
      <Points name="What users complain about" points={idea.complaints} evidence={evidence} />
      <Points name="What existing products lack" points={idea.missing_features} evidence={evidence} />
      <Points name="Objections that stood" points={idea.objections} evidence={evidence} />
      {runId && (
        <button type="button" className="secondary" onClick={() => onOpen(runId)}>
          Open the card for {idea.title}
        </button>
      )}
    </li>
  );
}

function Points({ name, points, evidence }: { name: string; points: Point[]; evidence: Evidence[] }) {
  if (points.length === 0) return null;
  return (
    <>
      <h4>{name}</h4>
      <ul>
        {points.map((point) => (
          <li key={point.text}>
            {point.text}
            {point.evidence_ids.map((id) => (
              <Cited key={id} id={id} item={evidence.find((item) => item.evidence_id === id)} />
            ))}
          </li>
        ))}
      </ul>
    </>
  );
}
