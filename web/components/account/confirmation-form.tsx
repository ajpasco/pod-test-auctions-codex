"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { accountEntry } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import { ApiError, confirmEmail, getSessionCsrf, resendConfirmation } from "../../lib/api";
import { ActionFeedback } from "../shared/action-feedback";
import styles from "./sign-in-form.module.css";

export function ConfirmationNotice({ account, email, invalid, action }: {
  account: string;
  email: string;
  invalid: boolean;
  action: boolean;
}) {
  const { state, run } = useActionState<void>();
  const sent = state.phase === "succeeded";
  const pending = state.phase === "pending";
  const heading = sent ? "Confirmation email sent again" : invalid ? "Unavailable confirmation"
    : action ? "Confirm your email to bid or sell" : "Confirm your email";

  function resend() {
    void run(async (signal) => {
      const { csrf_token } = await getSessionCsrf({ signal });
      await resendConfirmation({ account }, { signal, headers: { "X-CSRF-Token": csrf_token } });
    });
  }

  const resendButton = (
    <button className={action || invalid ? "action primary" : "action"} disabled={pending} onClick={resend}>
      Resend confirmation
    </button>
  );
  return (
    <main className={styles.entryPage}>
      <h1>{heading}</h1>
      <div className={styles.panel}>
        <div className="surface stack">
          {sent ? (
            <p className={`${styles.notice} ${styles.success}`} role="status">Check {email} for your new confirmation link.</p>
          ) : invalid ? (
            <p className={`${styles.notice} error`} role="alert">This confirmation link is unavailable. Request a new confirmation email.</p>
          ) : action ? (
            <p className={styles.notice}>Confirm {email} to place a bid or list an item.</p>
          ) : (
            <p>Check {email} for a confirmation link. After confirming, you can bid and sell.</p>
          )}
          <div className="actions">
            {!sent && (action || invalid) && resendButton}
            <Link className="action" href="/browse">{action && !sent ? "Back to Browse" : "Browse auctions"}</Link>
            {!sent && !action && !invalid && resendButton}
          </div>
          {(pending || state.phase === "failed") && (
            <ActionFeedback progress={pending ? "Sending confirmation…" : undefined}
              error={state.phase === "failed" ? state.message : undefined} />
          )}
        </div>
      </div>
    </main>
  );
}

export function ConfirmLink({ token, autoConfirm }: { token: string; autoConfirm: boolean }) {
  const { state, run } = useActionState<void>();
  const started = useRef(false);

  function submit() {
    void run(async (signal) => {
      try {
        await accountEntry(signal, (headers) => confirmEmail({ token }, { signal, headers }));
      } catch (error) {
        if (error instanceof ApiError && error.status === 410) {
          window.location.replace("/confirm?reason=unavailable");
          return;
        }
        throw error;
      }
      window.location.replace("/browse");
    });
  }

  useEffect(() => {
    if (autoConfirm && !started.current) {
      started.current = true;
      submit();
    }
  });

  return (
    <main className={styles.entryPage}>
      <h1>Confirm your Lotline email</h1>
      <div className={styles.panel}>
        <div className="surface stack">
          <p>Confirm this address to start bidding and selling.</p>
          <button className="action primary" disabled={state.phase === "pending"} onClick={submit}>Confirm email</button>
          {(state.phase === "pending" || state.phase === "failed") && (
            <ActionFeedback progress={state.phase === "pending" ? "Confirming email…" : undefined}
              error={state.phase === "failed" ? state.message : undefined} />
          )}
        </div>
      </div>
    </main>
  );
}
