"use client";

import { useTransition } from "react";
import { useRouter } from "next/navigation";
import { useActionState } from "../lib/action-state";
import { ApiError, getSessionCsrf, unwatchLot, watchLot, type CatalogLot } from "../lib/api";

export function WatchToggle({ lot, compact = false }: { lot: CatalogLot; compact?: boolean }) {
  const router = useRouter();
  const [refreshing, startTransition] = useTransition();
  const { state, run } = useActionState<void>();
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
        disabled={pending}
        onClick={toggle}
      >
        <span aria-hidden="true">{pending ? "…" : lot.watching ? "♥" : "♡"}</span>
        {!compact && (pending ? "Updating…" : label)}
      </button>
      {state.phase === "failed" && <p className="error" role="alert">{state.message}</p>}
    </>
  );
}
