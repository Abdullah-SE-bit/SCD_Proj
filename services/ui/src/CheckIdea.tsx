import { type SubmitEvent, useState } from "react";
import { RunPanel } from "./RunPanel";
import { useRun } from "./useRun";

export function CheckIdea({ token, onSignedOut }: { token: string; onSignedOut: () => void }) {
  const [idea, setIdea] = useState("");
  const [deep, setDeep] = useState(false);
  const run = useRun(token, onSignedOut);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    run.clear();
    run.send("/validate", { idea, deep });
  }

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
        <button type="submit" disabled={!idea.trim() || run.busy || run.watching}>
          Check this idea
        </button>
      </form>
      {!run.runId && !run.busy && !run.problem && <p>No result yet.</p>}
      <RunPanel run={run} starting="Starting your check..." />
    </>
  );
}
