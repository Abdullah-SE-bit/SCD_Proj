// One run being started, watched and answered. Used for a checked idea and for a search for ideas.
import { useEffect, useRef, useState } from "react";
import type { ApiError } from "./account";
import { followRun, post, type RunView } from "./api";

export function useRun(token: string, onSignedOut: () => void) {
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

  function clear() {
    stream.current?.abort();
    setRunId("");
    setView(undefined);
    setWatching(false);
    setProblem("");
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

  return { runId, view, busy, watching, problem, clear, watch, send };
}

export type Run = ReturnType<typeof useRun>;
