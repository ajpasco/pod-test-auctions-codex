"use client";

import type { FormEvent } from "react";
import { useActionState } from "../../lib/action-state";
import { getExample } from "../../lib/api";
import { ActionFeedback } from "./action-feedback";
import { HelpDialog } from "./help-dialog";

type RecordPreview = { title: string; label: string; display: string; attachment?: string };

export function SampleRecordForm() {
  const { state, run } = useActionState<RecordPreview>();
  const pending = state.phase === "pending";

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const file = values.get("attachment");
    void run(async (signal) => ({
      title: (await getExample({ signal })).title,
      label: String(values.get("label") ?? "").trim(),
      display: String(values.get("display")),
      attachment: file instanceof File ? file.name : undefined,
    }));
  }

  return (
    <section className="surface stack" aria-label="Sample record preview">
      <div>
        <HelpDialog title="About this example">
          <p>Check which sample record your session can read. The label, display and attachment stay in this browser.</p>
        </HelpDialog>
      </div>
      <form className="stack" onSubmit={submit}>
        <label>Record label<input type="text" name="label" maxLength={120} /></label>
        <label>Display<select name="display" defaultValue="standard">
          <option value="standard">Standard</option>
          <option value="compact">Compact</option>
        </select></label>
        <label>Attachment<input type="file" name="attachment" /></label>
        <ActionFeedback
          progress={pending ? "Checking sample record…" : state.phase === "succeeded" ? state.result.title : undefined}
          error={state.phase === "failed" ? state.message : undefined}
        />
        <div>
          <button className="action primary" type="submit" disabled={pending}>Check sample record</button>
        </div>
      </form>
      {state.phase === "succeeded" && (state.result.label || state.result.attachment) && (
        <div className={state.result.display === "compact" ? "muted" : "stack"}>
          {state.result.label && <p>{state.result.label}</p>}
          {state.result.attachment && <p>{state.result.attachment}</p>}
        </div>
      )}
    </section>
  );
}
