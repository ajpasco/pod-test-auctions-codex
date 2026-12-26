"use client";

import { useEffect, useState, type ReactNode } from "react";

type SearchFormProps = {
  children: ReactNode;
  expanded: boolean;
  status: string;
  sort: string;
  statuses: Record<string, string>;
  sorts: Record<string, string>;
};

export function SearchForm({ children, expanded, status, sort, statuses, sorts }: SearchFormProps) {
  const [selected, setSelected] = useState(status);
  const [pending, setPending] = useState(false);
  useEffect(() => {
    // A browser history restore can bring back the submitted form.
    const restore = () => setPending(false);
    window.addEventListener("pageshow", restore);
    return () => window.removeEventListener("pageshow", restore);
  }, []);
  return (
    <form action="/browse" method="get" onSubmit={() => setPending(true)}>
      <details
        open={expanded}
        onToggle={(event) => {
          const panel = event.currentTarget;
          if (panel.open && panel.contains(document.activeElement)) {
            panel.scrollIntoView({ block: "nearest" });
          }
        }}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            event.currentTarget.open = false;
            event.currentTarget.querySelector("summary")?.focus();
          }
        }}
      >
        <summary>Search, filter and sort</summary>
        <div className="filters">
          {children}
          <label>
            Status
            <select name="status" value={selected} onChange={event => setSelected(event.target.value)}>
              {Object.entries(statuses).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Sort
            <select name="sort" defaultValue={sort}>
              {Object.entries(sorts).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label className="hour-filter">
            <input
              type="checkbox"
              checked={selected === "ending"}
              onChange={event => setSelected(event.target.checked ? "ending" : "live")}
            />
            Ends within one hour
          </label>
          <div className="actions">
            <button className="action primary" disabled={pending}>
              {pending ? "Searching…" : "Search"}
            </button>
            <a href="/browse" className="action">
              Clear filters
            </a>
          </div>
        </div>
      </details>
    </form>
  );
}
