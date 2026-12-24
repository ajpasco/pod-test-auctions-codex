"use client";

import { useId, useRef, type ReactNode } from "react";

export function HelpDialog({ title, children }: { title: string; children: ReactNode }) {
  const titleId = useId();
  const dialog = useRef<HTMLDialogElement>(null);

  return (
    <>
      <button className="action" type="button" onClick={(event) => {
        event.currentTarget.focus();
        dialog.current?.showModal();
      }}>
        {title}
      </button>
      <dialog ref={dialog} aria-labelledby={titleId}>
        <div className="stack">
          <h2 id={titleId}>{title}</h2>
          {children}
          <button className="action" type="button" onClick={() => dialog.current?.close()}>Close</button>
        </div>
      </dialog>
    </>
  );
}
