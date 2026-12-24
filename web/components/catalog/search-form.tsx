"use client";

import { useEffect, useState, type ReactNode } from "react";

export function SearchForm({ children }: { children: ReactNode }) {
  const [pending, setPending] = useState(false);
  useEffect(() => {
    // A browser history restore can bring back the submitted form.
    const restore = () => setPending(false);
    window.addEventListener("pageshow", restore);
    return () => window.removeEventListener("pageshow", restore);
  }, []);
  return (
    <form action="/browse" method="get" onSubmit={() => setPending(true)}>
      {children}
      <div className="actions">
        <button className="action primary" disabled={pending}>
          {pending ? "Searching…" : "Search"}
        </button>
        <a href="/browse" className="action">
          Clear filters
        </a>
      </div>
    </form>
  );
}
