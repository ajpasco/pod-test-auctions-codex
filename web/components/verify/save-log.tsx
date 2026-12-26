"use client";

import { useActionState } from "../../lib/action-state";
import { downloadLog } from "../../lib/api";

export function SaveLog({ id, live }: { id: string; live: boolean }) {
  const { state, run } = useActionState<void>();
  async function save(signal: AbortSignal) {
    const log = await downloadLog(id, { signal });
    const file = new Blob([JSON.stringify(log, null, 2)], { type: "application/json" });
    const link = document.createElement("a");
    link.download = "lotline-" + id + ".json";
    link.href = URL.createObjectURL(file);
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <>
      <button className="action" disabled={state.phase === "pending"} onClick={() => run(save)}>
        {state.phase === "pending" ? "Saving…" : live ? "Save live log" : "Save log"}
      </button>
      {state.phase === "failed" && <p className="error" role="alert">{state.message}</p>}
    </>
  );
}
