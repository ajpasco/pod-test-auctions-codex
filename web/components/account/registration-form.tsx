"use client";

import Link from "next/link";
import type { FormEvent } from "react";
import { accountEntry } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import { getConfirmationRecipient, join, type InvitePreview } from "../../lib/api";
import { formatLocalTime } from "../../lib/format";
import { ActionFeedback } from "../shared/action-feedback";
import styles from "./sign-in-form.module.css";

const unavailable = "Try signing in or ask an admin for a new invite.";
const fields = {
  display_name: ["Enter 2–30 letters, numbers or spaces.", "This name is already taken."],
  email: ["Enter a valid email address.", "Enter the email address on your invite."],
  password: ["Enter 12–128 characters."],
  repeat_password: ["Passwords must match."],
};

type Field = keyof typeof fields;

export function RegistrationForm({ invitation, token }: { invitation: InvitePreview; token: string }) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending";
  const message = state.phase === "failed" ? state.message : undefined;
  const invalidField = (Object.keys(fields) as Field[]).find((field) => message && fields[field].includes(message));

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {
      token,
      display_name: String(form.get("display_name") ?? ""),
      email: String(form.get("email") ?? ""),
      password: String(form.get("password") ?? ""),
      repeat_password: String(form.get("repeat_password") ?? ""),
    };

    void run(async (signal) => {
      await accountEntry(signal, (headers) => join(payload, { signal, headers }));
      const active = await getConfirmationRecipient({ signal }).catch(() => null);
      const matches = active?.email.toLowerCase() === payload.email.trim().toLowerCase();
      window.location.replace(matches && active ? `/confirm?reason=joined&account=${active.id}` : "/confirm?reason=changed");
    });
  }

  function field(name: Field, label: string, hint: string, autoComplete: string, type = "text") {
    const invalid = invalidField === name;
    return (
      <label htmlFor={name}>
        {label}
        <small className={styles.hint} id={`${name}-hint`}>{hint}</small>
        <input
          id={name}
          name={name}
          type={type}
          autoComplete={autoComplete}
          required
          defaultValue={name === "email" ? invitation.email : undefined}
          aria-invalid={invalid || undefined}
          aria-describedby={invalid ? `${name}-hint ${name}-error` : `${name}-hint`}
        />
        {invalid && <span className="error" role="alert" id={`${name}-error`}>{message}</span>}
      </label>
    );
  }

  return (
    <main className={styles.entryPage}>
      <h1 id="join-heading">{invalidField ? "Sign-up validation" : "Join by invite"}</h1>
      <div className={styles.panel}>
        <form className="surface stack" aria-labelledby="join-heading" method="post" onSubmit={submit} noValidate>
          <p className={styles.notice}>
            Invite for {invitation.email} · Expires {formatLocalTime(invitation.expires_at, "UTC")}
          </p>
          {field("display_name", "Display name", "Required · 2–30 letters, numbers or spaces", "nickname")}
          {field("email", "Email", "Required · valid email · max 254 characters", "email", "email")}
          {field("password", "Password", "Required · 12–128 characters", "new-password", "password")}
          {field("repeat_password", "Repeat password", "Required · 12–128 characters", "new-password", "password")}
          {message && !invalidField && <p className={`${styles.notice} error`} role="alert">{message}</p>}
          <button className="action primary" disabled={pending} type="submit">Create account</button>
          {message === unavailable && <Link className="action" href="/sign-in">Sign in</Link>}
          <div className={styles.progress}>
            <ActionFeedback progress={pending ? "Creating account…" : undefined} />
          </div>
        </form>
      </div>
    </main>
  );
}
