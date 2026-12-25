"use client";

import { useState } from "react";
import { ACTION_FAILURE, useActionState } from "../../lib/action-state";
import { getSessionCsrf, listAdminAccounts, updateAdminAccount, type AdminAccount } from "../../lib/api";

export function AccountSearch({ initial }: { initial: AdminAccount[] | null }) {
  const [query, setQuery] = useState("");
  const [selected, select] = useState<AdminAccount | null>(null);
  const { state, run } = useActionState<AdminAccount[]>();
  const pending = state.phase === "pending";
  const rows = state.phase === "idle" ? initial : state.phase === "succeeded" ? state.result : null;
  const error = state.phase === "failed" ? state.message : state.phase === "idle" && !initial ? ACTION_FAILURE : null;

  function search(q: string) {
    setQuery(q);
    void run(signal => listAdminAccounts({ q }, { signal }));
  }

  function change(account: AdminAccount) {
    void run(async signal => {
      const { csrf_token } = await getSessionCsrf({ signal });
      await updateAdminAccount(account.id, { suspended: !account.suspended, revision: account.revision }, {
        signal, headers: { "X-CSRF-Token": csrf_token },
      });
      select(null);
      return listAdminAccounts({ q: query }, { signal });
    });
  }

  function back() {
    if (pending) return;
    select(null);
    search(query);
  }

  if (selected) {
    const restore = selected.suspended;
    const name = selected.display_name ?? selected.email;
    return (
      <section className="surface stack" onKeyDown={event => { if (event.key === "Escape") back(); }}>
        <h2>Confirm account {restore ? "restoration" : "suspension"}</h2>
        <p>{restore ? `Restore access for ${name}?` : `Suspend ${name}? This account will lose access to member actions.`}</p>
        {selected.display_name && <p className="muted">{selected.email}</p>}
        {pending && <p role="status">Updating account…</p>}
        {error && <p role="alert" className="error">{error}</p>}
        <div className="actions">
          <button className="action" autoFocus disabled={pending} onClick={back}>Back</button>
          <button className="action primary" disabled={pending} onClick={() => change(selected)}>
            {restore ? "Restore account" : "Suspend account"}
          </button>
        </div>
      </section>
    );
  }

  return (
    <section id="accounts" className="surface stack" style={{ maxInlineSize: "100%" }}>
      <h2>Suspend or restore an account</h2>
      <form className="actions" method="post" style={{ alignItems: "end" }}
        onSubmit={event => { event.preventDefault(); search(query); }}>
        <label style={{ flex: "1 1 17rem" }}>Find account
          <small className="muted">Optional · max 100 characters</small>
          <input type="search" placeholder="Name or email" value={query} readOnly={pending}
            onChange={event => setQuery(event.target.value)} aria-invalid={error === "Enter up to 100 characters"} />
        </label>
        <button className="action primary" disabled={pending}>Search</button>
      </form>
      {pending && <p role="status">Loading accounts…</p>}
      {error && <p role="alert" className="error">{error}</p>}
      {rows?.length === 0 && <div className="stack">
        <p role="status">No listings or accounts match this search.</p>
        <button className="action" onClick={() => search("")}>Clear search</button>
      </div>}
      {rows?.map(account => (
        <article key={account.id} className="actions" style={{ alignItems: "center", borderTop: "1px solid var(--line)", paddingTop: 16 }}>
          <div style={{ flex: "1 1 14rem", minWidth: 0 }}>
            <p><strong>{account.display_name ?? account.email} · {account.suspended ? "Suspended" : "Active"}</strong></p>
            {account.display_name && <p className="muted">{account.email}</p>}
          </div>
          <button className="action" onClick={() => select(account)}>
            {account.suspended ? "Restore access" : "Suspend access"}
          </button>
        </article>
      ))}
    </section>
  );
}
