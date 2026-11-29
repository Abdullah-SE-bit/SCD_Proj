import { type SubmitEvent, useEffect, useRef, useState } from "react";
import type { ApiError } from "./account";
import { ENDS, followRun, post, type RunView } from "./api";
import { LiveRun } from "./LiveRun";
import { Result } from "./Result";

export function CheckIdea({ token, onSignedOut }: { token: string; onSignedOut: () => void }) {
  const [idea, setIdea] = useState("");
  const [deep, setDeep] = useState(false);
  const [runId, setRunId] = useState("");
  const [view, setView] = useState<RunView>();
  const [busy, setBusy] = useState(false); // a request that starts or answers a run is on its way
  const [watching, setWatching] = useState(false);
  const [problem, setProblem] = useState("");
  const stream = useRef<AbortController>(undefined);
  useEffect(() => () => stream.current?.abort(), []);

  function fail(error: unknown) {
    if ((error as ApiError).status === 401) onSignedOut();
    else setProblem((error as Error).message);
  }

  async function watch(id: string) {
    stream.current?.abort();
    const mine = new AbortController();
    stream.current = mine;
    setRunId(id);
    setProblem("");
    setWatching(true);
    try {
      await followRun(token, id, setView, mine.signal);
    } catch (error) {
      if (!mine.signal.aborted) fail(error);
    }
    if (!mine.signal.aborted) setWatching(false);
  }

  /** Sends one request, then watches the run it started or continued. */
  async function send(path: string, body: object) {
    setBusy(true);
    setProblem("");
    try {
      const { run_id } = await post<{ run_id: string }>(token, path, body);
      setView(undefined);
      watch(run_id);
    } catch (error) {
      fail(error);
    }
    setBusy(false);
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    stream.current?.abort();
    setRunId("");
    setView(undefined);
    setWatching(false);
    send("/validate", { idea, deep });
  }

  const cutOff = runId && !watching && !busy && (!view || !ENDS.includes(view.state));
  const run = `/runs/${encodeURIComponent(runId)}`;

  return (
    <>
      <h1>Check a project idea</h1>
      <form onSubmit={submit}>
        <label htmlFor="idea">Your project idea</label>
        <textarea id="idea" rows={4} maxLength={2000} value={idea} onChange={(e) => setIdea(e.target.value)} />
        <label className="choice">
          <input type="checkbox" checked={deep} onChange={(e) => setDeep(e.target.checked)} />
          Search more deeply
        </label>
        <button type="submit" disabled={!idea.trim() || busy || watching}>
          Check this idea
        </button>
      </form>
      {!runId && !busy && !problem && <p>No result yet.</p>}
      {!view && (busy || watching) && <p role="status">Starting your check...</p>}
      {problem && <p role="alert">{problem}</p>}
      {cutOff && (
        <>
          <p>The live updates stopped before the run finished.</p>
          <button type="button" onClick={() => watch(runId)}>
            Watch again
          </button>
        </>
      )}
      {view && (
        <LiveRun
          view={view}
          busy={busy}
          onAnswer={(answers) => send(`${run}/answer`, { answers })}
          onApprove={(approved) => send(`${run}/approve`, { approved })}
        />
      )}
      {view?.card && (
        <Result
          key={view.run_id}
          card={view.card}
          busy={busy}
          onChange={(action, body) => send(`/ideas/${encodeURIComponent(view.card?.idea.idea_id ?? "")}/${action}`, body)}
        />
      )}
    </>
  );
}
