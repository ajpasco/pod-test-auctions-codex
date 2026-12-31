"use client";

import Link from "next/link";
import type { FormEvent } from "react";
import { accountEntry } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import { ApiError, getConfirmationRecipient, join, type InvitePreview } from "../../lib/api";
import { formatLocalTime } from "../../lib/format";
import { ActionFeedback } from "../shared/action-feedback";
import styles from "./sign-in-form.module.css";

const unavailable = "Try signing in or ask an admin for a new invite.";
const fields = ["display_name", "email", "password", "repeat_password"] as const;
type Field = typeof fields[number];
type FieldErrors = Partial<Record<Field, string>>;

export function RegistrationForm({ invitation, token }: { invitation: InvitePreview; token: string }) {
  const { state, run } = useActionState<FieldErrors>();
  const pending = state.phase === "pending";
  const message = state.phase === "failed" ? state.message : undefined;
  const errors = state.phase === "succeeded" ? state.result : {};
  const firstInvalid = fields.find((field) => errors[field]);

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
      try {
        await accountEntry(signal, (headers) => {
          const requestHeaders = new Headers(headers);
          requestHeaders.set("X-Field-Errors", "true");
          return join(payload, { signal, headers: requestHeaders });
        });
      } catch (error) {
        if (error instanceof ApiError) {
          if (error.status === 422 && error.fields && fields.some((field) => error.fields?.[field])) {
            return error.fields;
          }
          if (error.status === 409 && error.detail === "This name is already taken.") {
            return { display_name: error.detail };
          }
        }
        throw error;
      }
      const active = await getConfirmationRecipient({ signal }).catch(() => null);
      const matches = active?.email.toLowerCase() === payload.email.trim().toLowerCase();
      window.location.replace(matches && active ? `/confirm?reason=joined&account=${active.id}` : "/confirm?reason=changed");
      return {};
    });
  }

  function field(name: Field, label: string, hint: string, autoComplete: string, type = "text") {
    const error = errors[name];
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
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${name}-hint ${name}-error` : `${name}-hint`}
        />
        {error && (
          <span className="error" role={name === firstInvalid ? "alert" : undefined} id={`${name}-error`}>
            {error}
          </span>
        )}
      </label>
    );
  }

  return (
    <main className={styles.entryPage}>
      <h1 id="join-heading">{firstInvalid ? "Sign-up validation" : "Join by invite"}</h1>
      <div className={styles.panel}>
        <form className="surface stack" aria-labelledby="join-heading" method="post" onSubmit={submit} noValidate>
          <p className={styles.notice}>
            Invite for {invitation.email}{!firstInvalid && ` · Expires ${formatLocalTime(invitation.expires_at, "UTC")}`}
          </p>
          {field("display_name", "Display name", "Required · 2–30 letters, numbers or spaces", "nickname")}
          {field("email", "Email", "Required · valid email · max 254 characters", "email", "email")}
          {field("password", "Password", "Required · 12–128 characters", "new-password", "password")}
          {field("repeat_password", "Repeat password", "Required · 12–128 characters", "new-password", "password")}
          {message && <p className={`${styles.notice} error`} role="alert">{message}</p>}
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
