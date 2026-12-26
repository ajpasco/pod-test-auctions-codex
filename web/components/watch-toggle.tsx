"use client";

import { createContext, useContext, useEffect, useState, useTransition, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useActionState } from "../lib/action-state";
import { getSessionCsrf, unwatchLot, watchLot, type CatalogLot } from "../lib/api";
import { sessionDenied, watchBidSession } from "../lib/live";

// A visitor can sign in. Withhold personal actions if the session is unavailable.
const WatchCsrf = createContext<string | null | undefined>(null);

export function WatchSession({ csrf, monitor = true, children }: {
  csrf: string | null | undefined;
  monitor?: boolean;
  children: ReactNode;
}) {
  const [changed, setChanged] = useState(false);
  useEffect(() => {
    if (monitor && csrf !== null) {
      return watchBidSession(csrf, () => {
        setChanged(true);
        window.location.reload();
      });
    }
  }, [csrf, monitor]);

  if (changed) return <main role="status">Your session changed. Reloading…</main>;
  return <WatchCsrf.Provider value={csrf}>{children}</WatchCsrf.Provider>;
}

type WatchToggleProps = { lot: CatalogLot; compact?: boolean; hidden?: boolean };

export function WatchToggle({ lot, compact = false, hidden = false }: WatchToggleProps) {
  const csrf = useContext(WatchCsrf);
  const router = useRouter();
  const [refreshing, startTransition] = useTransition();
  const { state, run } = useActionState<void>();
  if (hidden || csrf === null) return null;
  const pending = refreshing || state.phase === "pending";
  const label = lot.watching ? "Unwatch" : "Watch";

  function toggle() {
    if (!csrf) return router.push("/sign-in");
    void run(async (signal) => {
      try {
        const { csrf_token } = await getSessionCsrf({ signal });
        // A click can beat the cross-tab notification. Never adopt a new session here.
        if (csrf_token !== csrf) return window.location.reload();
        const update = lot.watching ? unwatchLot : watchLot;
        await update(lot.id, { signal, headers: { "X-CSRF-Token": csrf } });
        startTransition(() => router.refresh());
      } catch (error) {
        if (sessionDenied(error)) return window.location.reload();
        throw error;
      }
    });
  }

  return (
    <>
      <button
        type="button"
        className={"action watch-toggle" + (compact ? " compact" : "")}
        aria-label={label + " " + lot.title}
        aria-pressed={lot.watching}
        aria-busy={pending}
        disabled={pending}
        onClick={toggle}
      >
        {pending ? <span aria-hidden="true">…</span> : (
          <svg aria-hidden="true" viewBox="0 0 24 24" className="catalog-icon">
            <path d="M12 20s-7.5-4.7-8.7-9.1A4.7 4.7 0 0 1 12 7a4.7 4.7 0 0 1 8.7 3.9C19.5 15.3 12 20 12 20Z" />
          </svg>
        )}
        {!compact && (pending ? "Updating…" : label)}
      </button>
      {state.phase === "failed" && <p className="error" role="alert">{state.message}</p>}
    </>
  );
}
