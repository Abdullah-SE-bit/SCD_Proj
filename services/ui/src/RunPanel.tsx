// Everything shown about one run: waiting, problems, live progress and, for a checked idea, its result.
import { ENDS } from "./api";
import { LiveRun } from "./LiveRun";
import { Result } from "./Result";
import type { Run } from "./useRun";

export function RunPanel({ run, starting }: { run: Run; starting: string }) {
  const { runId, view, busy, watching, problem, send } = run;
  const cutOff = runId && !watching && !busy && (!view || !ENDS.includes(view.state));
  const path = `/runs/${encodeURIComponent(runId)}`;
  return (
    <>
      {!view && (busy || watching) && <p role="status">{starting}</p>}
      {problem && <p role="alert">{problem}</p>}
      {cutOff && (
        <>
          <p>The live updates stopped before the run finished.</p>
          <button type="button" onClick={() => run.watch(runId)}>
            Watch again
          </button>
        </>
      )}
      {view && (
        <LiveRun
          view={view}
          busy={busy}
          onAnswer={(answers) => send(`${path}/answer`, { answers })}
          onApprove={(approved) => send(`${path}/approve`, { approved })}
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
