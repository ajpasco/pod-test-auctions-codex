"use client";

import Link from "next/link";
import { downloadLiveLog } from "../../lib/live";
import { useActionState } from "../../lib/action-state";
import { downloadLog } from "../../lib/api";

export function EndedLog({ id }: { id: string }) {
  return (
    <div role="status">
      This auction is no longer live.{" "}
      <Link className="action" prefetch={false} href={"/verify/lots/" + id}>View public log</Link>
    </div>
  );
}

export function SaveLog({ id, live }: { id: string; live: boolean }) {
  const { state, run } = useActionState<"ended" | void>();
  async function save(signal: AbortSignal) {
    const log = live ? await downloadLiveLog(id, signal) : await downloadLog(id, { signal });
    if (!log) return "ended" as const;
    const file = new Blob([JSON.stringify(log, null, 2)], { type: "application/json" });
    const link = document.createElement("a");
    link.download = "lotline-" + id + ".json";
    link.href = URL.createObjectURL(file);
    link.click();
    URL.revokeObjectURL(link.href);
  }

  if (live && state.phase === "succeeded" && state.result === "ended") {
    return <EndedLog id={id} />;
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
