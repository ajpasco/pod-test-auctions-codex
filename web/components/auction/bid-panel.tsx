import { type ReactNode, useId } from "react";

export function BidPanel({
  heading,
  children,
  footer,
}: {
  heading: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  const headingId = useId();
  return (
    <section className="bid-panel stack" aria-labelledby={headingId}>
      <h2 id={headingId}>{heading}</h2>
      <div className="bid-body stack">
        <div className="surface stack">{children}</div>
        {footer && <div className="bid-footer stack">{footer}</div>}
      </div>
    </section>
  );
}

// Also used on the public verification route, outside the lot detail layout.
export function BidNotice({
  tone,
  children,
}: {
  tone?: "success" | "warning" | "error";
  children: ReactNode;
}) {
  return (
    <p
      role={tone === "error" ? "alert" : "status"}
      style={{
        background: "var(--tint)",
        padding: "12px 16px",
        borderRadius: 8,
        color: tone === "error" ? "var(--link)" : tone && `var(--${tone})`,
        fontWeight: tone && 650,
      }}
    >
      {children}
    </p>
  );
}
