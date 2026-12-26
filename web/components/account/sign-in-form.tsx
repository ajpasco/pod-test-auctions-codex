"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { signIn } from "../../lib/api";
import { accountEntry } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import { ActionFeedback } from "../shared/action-feedback";
import { SignOutButton } from "./sign-out-button";
import styles from "./sign-in-form.module.css";

const incorrect = "Email or password is incorrect.";
const suspended = "This account is suspended.";
const paused = "Try signing in again in 15 minutes.";

export function SignInForm({ suspendedSession, confirmationRecovery = false }: {
  suspendedSession: boolean;
  confirmationRecovery?: boolean;
}) {
  const { state, run } = useActionState<void>();
  const [retrying, setRetrying] = useState(false);
  const pending = state.phase === "pending";
  const message = state.phase === "failed" && !retrying ? state.message : undefined;
  const restricted = suspendedSession || message === suspended;
  const heading = restricted ? "Account suspended"
    : message === paused ? "Sign-in paused"
    : message === incorrect ? "Sign-in failure"
    : confirmationRecovery ? "Sign in to resend confirmation" : "Sign in";

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRetrying(false);
    const fields = new FormData(event.currentTarget);
    const email = String(fields.get("email") ?? "");
    const password = String(fields.get("password") ?? "");

    void run(async (signal) => {
      await accountEntry(signal, (headers) => signIn({ email, password }, { signal, headers }));
      window.location.replace(confirmationRecovery ? "/confirm?reason=action" : "/browse");
    });
  }

  return (
    <main className={styles.entryPage} style={{ minBlockSize: "100dvh" }}>
      <h1 id="sign-in-heading" className={confirmationRecovery || message === incorrect ? undefined : styles.panel}>
        {heading}
      </h1>
      <div className={styles.panel}>
        {restricted ? (
          <div className="surface stack">
            <p className={`${styles.notice} error`} role="alert">{suspended}</p>
            {suspendedSession
              ? <SignOutButton>Browse signed out</SignOutButton>
              : <Link className="action" href="/browse">Browse signed out</Link>}
          </div>
        ) : message === paused ? (
          <div className="surface stack">
            <p className={`${styles.notice} ${styles.warning}`} role="alert">{paused}</p>
            <button className="action primary" type="button" onClick={() => setRetrying(true)}>
              Try signing in again
            </button>
            <Link className="action" href="/reset">Reset password</Link>
          </div>
        ) : (
          <form className="surface stack" aria-labelledby="sign-in-heading" method="post" onSubmit={submit} noValidate>
            <label>
              Email
              <small className={styles.hint}>Required · valid email · max 254 characters</small>
              <input name="email" type="email" autoComplete="email" required />
            </label>
            <label>
              Password
              <small className={styles.hint}>Required · 12–128 characters</small>
              <input name="password" type="password" autoComplete="current-password" required />
            </label>
            {message && <p className={`${styles.notice} error`} role="alert">{message}</p>}
            <div className={confirmationRecovery || message === incorrect ? "stack" : "actions"}>
              <button className="action primary" type="submit" disabled={pending}>Sign in</button>
              <Link className="action" href="/reset">Forgot password?</Link>
            </div>
            <div className={styles.progress}>
              <ActionFeedback progress={pending ? "Signing in…" : undefined} />
            </div>
          </form>
        )}
      </div>
    </main>
  );
}
