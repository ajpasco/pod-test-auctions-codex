"use client";

import Link from "next/link";
import type { FormEvent, ReactNode } from "react";
import { accountEntry } from "../../lib/account-entry";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import { completePasswordReset, requestPasswordReset } from "../../lib/api";
import { ActionFeedback } from "../shared/action-feedback";
import styles from "./sign-in-form.module.css";

const unavailable = "Request a new reset link.";
const errors = {
  email: "Enter a valid email address.",
  password: "Enter 12–128 characters.",
  repeat_password: "Passwords must match.",
};

function Panel({ heading, children }: { heading: string; children: ReactNode }) {
  return (
    <main className={styles.entryPage} style={{ minBlockSize: "100dvh" }}>
      <h1>{heading}</h1>
      <div className={styles.panel}>
        <div className="surface stack">{children}</div>
      </div>
    </main>
  );
}

export function ResetUnavailable({ retry = false }: { retry?: boolean }) {
  return (
    <Panel heading={retry ? "Set a new password" : "Unavailable reset link"}>
      <p className={`${styles.notice} error`} role="alert">{retry ? ACTION_FAILURE : unavailable}</p>
      {retry
        ? <button className="action" onClick={() => window.location.reload()}>Try again</button>
        : <Link className="action" href="/reset">Send a new link</Link>}
    </Panel>
  );
}

export function ResetForm({ token }: { token?: string }) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending";
  const message = state.phase === "failed" ? state.message : undefined;
  if (message === unavailable) return <ResetUnavailable />;
  if (!token && state.phase === "succeeded") {
    return (
      <Panel heading="Password reset requested">
        <p>If an account uses this email, a reset link will arrive shortly.</p>
        <Link className="action" href="/sign-in">Back to sign in</Link>
      </Panel>
    );
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void run(async (signal) => {
      await accountEntry(signal, (headers) => token
        ? completePasswordReset({
            token,
            password: String(data.get("password")),
            repeat_password: String(data.get("repeat_password")),
          }, { headers, signal })
        : requestPasswordReset({ email: String(data.get("email")) }, { headers, signal }));
      if (token) window.location.replace("/sign-in");
    });
  }

  function field(name: keyof typeof errors, label: string) {
    const email = name === "email";
    const invalid = message === errors[name];
    return (
      <label htmlFor={name}>
        {label}
        <small id={`${name}-hint`} className={styles.hint}>
          {email ? "Required · valid email · max 254 characters" : "Required · 12–128 characters"}
        </small>
        <input
          id={name}
          name={name}
          type={email ? "email" : "password"}
          autoComplete={email ? "email" : "new-password"}
          required
          aria-invalid={invalid || undefined}
          aria-describedby={invalid ? `${name}-hint ${name}-error` : `${name}-hint`}
        />
        {invalid && <span className="error" role="alert" id={`${name}-error`}>{message}</span>}
      </label>
    );
  }

  const formName = token ? "Set a new password" : "Request a password reset";
  const heading = message === errors.email ? "Password reset · Invalid email"
    : message === errors.repeat_password ? "Password reset · Passwords differ"
    : formName;

  return (
    <Panel heading={heading}>
      <form className="stack" aria-label={formName} method="post" onSubmit={submit} noValidate>
        {token ? (
          <>
            {field("password", "New password")}
            {field("repeat_password", "Repeat new password")}
          </>
        ) : field("email", "Email")}
        {message && !Object.values(errors).includes(message) && (
          <p className={`${styles.notice} error`} role="alert">{message}</p>
        )}
        <button className="action primary" type="submit" disabled={pending || state.phase === "succeeded"}>
          {token ? "Save password" : "Send reset link"}
        </button>
        <div className={styles.progress}>
          <ActionFeedback progress={pending ? (token ? "Saving password…" : "Sending link…") : undefined} />
        </div>
      </form>
    </Panel>
  );
}
