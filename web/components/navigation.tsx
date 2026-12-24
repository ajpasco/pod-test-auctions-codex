import Link from "next/link";
import { features } from "../lib/feature-availability";

export function Navigation() {
  const links = Object.values(features).filter((feature) => feature.enabled);
  if (!links.length) return null;
  return (
    <nav className="actions" aria-label="Main navigation">
      {links.map(({ href, label }) => <Link className="action" key={href} href={href}>{label}</Link>)}
    </nav>
  );
}
