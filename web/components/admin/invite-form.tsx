"use client";

import Link from "next/link";
import { useRef, type FormEvent } from "react";
import { ApiError, getSessionCsrf, inviteMember } from "../../lib/api";
import { useActionState } from "../../lib/action-state";
import { ActionFeedback } from "../shared/action-feedback";
import styles from "./invite-form.module.css";

const invalidEmail = "Enter a valid email address.";

export function InviteForm() {
  const { state, run } = useActionState<string>();
  const submission = useRef<{ email: string; request_id: string } | null>(null);
  const pending = state.phase === "pending";
  const message = state.phase === "failed" ? state.message : undefined;
  const invalid = message === invalidEmail;
  const title = invalid ? "Invite member · Invalid email" : "Invite a member";

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email") ?? "");

    void run(async (signal) => {
      if (submission.current?.email !== email) {
        submission.current = { email, request_id: crypto.randomUUID() };
      }
      const { csrf_token } = await getSessionCsrf({ signal });
      try {
        await inviteMember(submission.current, { signal, headers: { "X-CSRF-Token": csrf_token } });
        return email;
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) submission.current = null;
        throw error;
      }
    });
  }

  return (
    <main className={styles.page}>
      <h1>{state.phase === "succeeded" ? "Invite sent" : title}</h1>
      <div className={styles.panel}>
        {state.phase === "succeeded" ? (
          <div className="surface stack">
            <p className={styles.success} role="status">Invite sent to {state.result}.</p>
            <p>Expires in seven days and can be used once.</p>
            <Link className="action" href="/admin/accounts">Back to Admin</Link>
          </div>
        ) : (
          <form className="surface stack" aria-label="Invite a member" method="post" onSubmit={submit} noValidate>
            <label htmlFor="invite-email">
              Email
              <small id="invite-hint" className={styles.hint}>Required · valid email · max 254 characters</small>
              <input
                id="invite-email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="newmember@example.test"
                required
                readOnly={pending}
                aria-invalid={invalid || undefined}
                aria-describedby={message ? "invite-hint invite-feedback" : "invite-hint"}
              />
            </label>
            {message && <p className="error" id="invite-feedback" role="alert">{message}</p>}
            <button className="action primary" type="submit" disabled={pending}>Send invite</button>
            <div className={styles.progress}>
              <ActionFeedback progress={pending ? "Sending invite…" : undefined} />
            </div>
          </form>
        )}
      </div>
    </main>
  );
}
