"use client";

import { useEffect, useState, type ReactNode } from "react";

export function SearchForm({ children, expanded }: { children: ReactNode; expanded: boolean }) {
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
