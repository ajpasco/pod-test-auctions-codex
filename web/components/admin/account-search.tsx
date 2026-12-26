"use client";

import { useRef, useState, type ReactNode } from "react";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import { getSessionCsrf, listAdminAccounts, updateAdminAccount, type AdminAccount } from "../../lib/api";

export function AccountSearch({ initial, children }: { initial: AdminAccount[] | null; children: ReactNode }) {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const [returnTarget, setReturnTarget] = useState<{ id: string; focus: boolean }>();
  const [selected, select] = useState<AdminAccount | null>(null);
  const { state, run } = useActionState<AdminAccount[]>();
  const pending = state.phase === "pending";
  const rows = state.phase === "idle" ? initial : state.phase === "succeeded" ? state.result : null;
  const error = state.phase === "failed" ? state.message : state.phase === "idle" && !initial ? ACTION_FAILURE : null;

  function search(q: string) {
    setSubmittedQuery(q);
    setReturnTarget(undefined);
    void run(signal => listAdminAccounts({ q }, { signal }));
  }

  function clearSearch() {
    if (query === submittedQuery) setQuery("");
    search("");
  }

  function returnToResults(id: string, signal: AbortSignal) {
    setReturnTarget({ id, focus: true });
    select(null);
    return listAdminAccounts({ q: submittedQuery }, { signal });
  }

  function change(account: AdminAccount) {
    void run(async signal => {
      const { csrf_token } = await getSessionCsrf({ signal });
      await updateAdminAccount(account.id, { suspended: !account.suspended, revision: account.revision }, {
        signal, headers: { "X-CSRF-Token": csrf_token },
      });
      return returnToResults(account.id, signal);
    });
  }

  function back() {
    if (pending || !selected) return;
    void run(signal => returnToResults(selected.id, signal));
  }

  if (selected) {
    const restore = selected.suspended;
    const name = selected.display_name ?? selected.email;
    return (
      <>
        <h1>Confirm account {restore ? "restoration" : "suspension"}</h1>
        <section className="surface stack" onKeyDown={event => { if (event.key === "Escape") back(); }}>
          <p id="account-decision">{restore ? `Restore access for ${name}?` : `Suspend ${name}? This account will lose access to member actions.`}</p>
          {pending && <p role="status">Updating account…</p>}
          {error && <p role="alert" className="error">{error}</p>}
          <div className="actions">
            <button className="action" autoFocus aria-describedby="account-decision" disabled={pending} onClick={back}>Back</button>
            <button className="action primary" aria-describedby="account-decision" disabled={pending} onClick={() => change(selected)}>
              {restore ? "Restore account" : "Suspend account"}
            </button>
          </div>
        </section>
      </>
    );
  }

  if (submittedQuery && rows?.length === 0) {
    return (
      <>
        <h1>No admin matches</h1>
        <section className="surface stack">
          <p role="status">No listings or accounts match this search.</p>
          <button className="action" autoFocus onClick={clearSearch}>Clear search</button>
        </section>
      </>
    );
  }

  return (
    <>
      {children}
      <h2 id="accounts">Suspend or restore an account</h2>
      <section className="surface stack">
        <form className="actions" method="post"
          onSubmit={event => { event.preventDefault(); search(query); }}>
          <label>Find account
            <small className="muted">Optional · max 100 characters</small>
            <input ref={input} type="search" autoFocus={pending} placeholder="Name or email" value={query} readOnly={pending}
              onBlur={() => setReturnTarget(target => target && { ...target, focus: false })}
              onChange={event => setQuery(event.target.value)} aria-invalid={error === "Enter up to 100 characters"} />
          </label>
          <button className="action primary" disabled={pending}>Search</button>
        </form>
        {pending && <p role="status">Loading accounts…</p>}
        {error && <p role="alert" className="error">{error}</p>}
        {error && returnTarget && (
          <button className="action" onClick={() => {
            input.current?.focus();
            void run(signal => returnToResults(returnTarget.id, signal));
          }}>Retry last search</button>
        )}
        {rows?.length === 0 && <p role="status">No listings or accounts match this search.</p>}
        {rows?.map(account => (
          <article key={account.id} className="actions account-row">
            <div>
              <p>{account.display_name ?? account.email} · {account.suspended ? "Suspended" : "Active"}</p>
              {account.display_name && <p className="muted">{account.email}</p>}
            </div>
            <button className="action" autoFocus={returnTarget?.focus && account.id === returnTarget.id} onClick={() => select(account)}>
              {account.suspended ? "Restore access" : "Suspend access"}
            </button>
          </article>
        ))}
      </section>
    </>
  );
}
