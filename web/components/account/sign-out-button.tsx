"use client";

import type { ReactNode } from "react";
import { ApiError, getSessionCsrf, signOut } from "../../lib/api";
import { notifySessionChange } from "../../lib/account-entry";
import { useActionState } from "../../lib/action-state";
import { ActionFeedback } from "../shared/action-feedback";

export function SignOutButton({ children = "Sign out" }: { children?: ReactNode }) {
  const { state, run } = useActionState<void>();
  const pending = state.phase === "pending";

  function endSession() {
    void run(async (signal) => {
      try {
        const { csrf_token } = await getSessionCsrf({ signal });
        await signOut({ signal, headers: { "X-CSRF-Token": csrf_token } });
      } catch (error) {
        if (!(error instanceof ApiError && error.status === 401)) throw error;
      }
      notifySessionChange();
      // Load a fresh document after the session cookie changes.
      window.location.replace(new URL("/browse", window.location.origin));
    });
  }

  return (
    <div>
      <button className="action" type="button" disabled={pending} onClick={endSession}>
        {children}
      </button>
      <ActionFeedback
        progress={pending ? "Signing out…" : undefined}
        error={state.phase === "failed" ? state.message : undefined}
      />
    </div>
  );
}
