"use client";

import { useState } from "react";
import { useActionState } from "../../lib/action-state";
import { updatePreferences, type Preferences } from "../../lib/api";

const choices = [
  ["outbid", "Outbid"],
  ["ending_soon", "Ending in one hour"],
  ["lost", "Lost"],
  ["unsold", "Unsold"],
  ["payment_received", "Payment received"],
  ["unpaid", "Unpaid"],
] as const;

export function EmailPreferences({ initial, csrf }: { initial: Preferences; csrf: string }) {
  const [values, setValues] = useState(initial);
  const { state, run } = useActionState<Preferences>();
  const pending = state.phase === "pending";
  const failed = state.phase === "failed";
  const saved = state.phase === "succeeded" && state.result === values;

  function save() {
    void run(async (signal) => {
      await updatePreferences(values, { signal, headers: { "X-CSRF-Token": csrf } });
      return values;
    });
  }

  return (
    <form className="stack" aria-labelledby="auction-emails" onSubmit={(event) => {
      event.preventDefault();
      save();
    }}>
      <h2 id="auction-emails">Auction emails</h2>
      <div className="email-choices">
        {choices.map(([key, label]) => (
          <label key={key}>
            <input type="checkbox" name={key} checked={values[key]} disabled={pending}
              onChange={(event) => setValues({ ...values, [key]: event.target.checked })} />
            {label}
          </label>
        ))}
      </div>
      <p>Always sent · Won, Sold and Listing removed</p>
      {failed && <p role="alert" className="error">{state.message}</p>}
      <div className="actions">
        <button className="action primary" disabled={pending} type="submit">
          {pending ? "Saving…" : failed ? "Retry save" : "Save preferences"}
        </button>
      </div>
      <p role="status">{saved ? "Your email preferences were saved." : null}</p>
    </form>
  );
}
