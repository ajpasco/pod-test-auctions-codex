"use client";

import { useTransition } from "react";
import { useRouter } from "next/navigation";
import { useActionState } from "../lib/action-state";
import { ApiError, getSessionCsrf, unwatchLot, watchLot, type CatalogLot } from "../lib/api";

type WatchToggleProps = { lot: CatalogLot; compact?: boolean; hidden?: boolean };

export function WatchToggle({ lot, compact = false, hidden = false }: WatchToggleProps) {
  const router = useRouter();
  const [refreshing, startTransition] = useTransition();
  const { state, run } = useActionState<void>();
  if (hidden) return null;
  const pending = refreshing || state.phase === "pending";
  const label = lot.watching ? "Unwatch" : "Watch";

  function toggle() {
    void run(async (signal) => {
      try {
        const { csrf_token } = await getSessionCsrf({ signal });
        const update = lot.watching ? unwatchLot : watchLot;
        await update(lot.id, { signal, headers: { "X-CSRF-Token": csrf_token } });
        startTransition(() => router.refresh());
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          router.push("/sign-in");
          return;
        }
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
