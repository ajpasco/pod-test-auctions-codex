"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { features } from "../lib/feature-availability";

// Client navigation retains the current document's connect-src. Entering or
// leaving the upload page needs a document with the destination's policy.
export function PolicyLink(props: { href: string; className: string; children: ReactNode }) {
  const selling = usePathname() === features.sell.href;
  return selling !== (props.href === features.sell.href) ? <a {...props} /> : <Link {...props} />;
}
