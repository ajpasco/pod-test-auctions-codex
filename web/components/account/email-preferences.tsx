"use client";

import { useEffect, useRef, useState } from "react";
import { useActionState } from "../../lib/action-state";
import { updatePreferences, type Preferences } from "../../lib/api";
import { SignOutButton } from "./sign-out-button";

const choices = [
  ["outbid", "Outbid"],
  ["ending_soon", "Ending within one hour"],
  ["lost", "Lost"],
  ["unsold", "Unsold"],
  ["payment_received", "Payment received"],
  ["unpaid", "Unpaid"],
] as const;

function initials(name: string) {
  const words = name.trim().split(/\s+/);
  const first = Array.from(words[0])[0];
  const last = words.length > 1 ? Array.from(words[words.length - 1])[0] : "";
  return (first + last).toUpperCase();
}

type Props = { displayName: string; initial: Preferences; csrf: string };

export function EmailPreferences({ displayName, initial, csrf }: Props) {
  const [values, setValues] = useState(initial);
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending";
  const failed = state.phase === "failed";
  const saved = state.phase === "succeeded";
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (failed || saved) heading.current?.focus();
  }, [failed, saved]);

  function save() {
    void run((signal) =>
      updatePreferences(values, { signal, headers: { "X-CSRF-Token": csrf } }),
    );
  }

  return (
    <>
      <main className="stack preferences">
        <h1 ref={heading} tabIndex={-1} id="preferences-title">
          {saved ? "Email preferences saved" :
            failed ? "Email preferences could not be saved" : "Account and email settings"}
        </h1>
        {saved ? (
          <section className="surface stack">
            <p className="notice" role="status">Your email preferences were saved.</p>
            <a className="action" href="/settings">Back to Settings</a>
          </section>
        ) : (
          <form
            className="surface stack"
            aria-labelledby={failed ? "preferences-title" : "auction-emails"}
            onSubmit={(event) => {
              event.preventDefault();
              save();
            }}
          >
            {failed ? (
              <p role="alert" className="notice error">{state.message}</p>
            ) : (
              <>
                <p className="identity">
                  <span aria-hidden="true">{initials(displayName)}</span>
                  <strong>{displayName}</strong>
                </p>
                <h2 id="auction-emails">Auction emails</h2>
              </>
            )}
            <div className="email-choices">
              {choices.map(([key, label]) => (
                <label key={key}>
                  <input
                    type="checkbox"
                    name={key}
                    checked={values[key]}
                    disabled={pending}
                    onChange={(event) => setValues({ ...values, [key]: event.target.checked })}
                  />
                  {label}
                </label>
              ))}
              <p>Always sent · Won, Sold and Listing removed</p>
            </div>
            <div className={failed ? "stack" : "actions"}>
              <button className="action primary" disabled={pending} type="submit">
                {pending ? "Saving…" : failed ? "Retry save" : "Save preferences"}
              </button>
              {!failed && <SignOutButton />}
            </div>
          </form>
        )}
      </main>
      {!failed && !saved && (
        <aside className="preferences account-removal" aria-labelledby="removal-title">
          <form className="surface stack" action="/settings/delete" method="get">
            <h2 id="removal-title">Account deletion</h2>
            <p>Review what happens to your bids, listings and orders before you decide.</p>
            <button className="action">Delete account</button>
          </form>
        </aside>
      )}
    </>
  );
}
