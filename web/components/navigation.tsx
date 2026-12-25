import { cookies } from "next/headers";
import { PolicyLink } from "./policy-link";
import { features } from "../lib/feature-availability";
import { readViewer, SESSION_COOKIE } from "../lib/session";
import { SignOutButton } from "./account/sign-out-button";

export async function Navigation() {
  const viewer = await readViewer((await cookies()).get(SESSION_COOKIE)?.value);
  const publicFeatures = [features.browse, features.verifyReceipt, features.sell];
  const available = viewer.state === "member"
    ? [
        ...publicFeatures,
        features.watchlist,
        features.myBids,
        features.sellerListings,
        features.receipts,
        features.orders,
        { ...features.settings, label: "Account" },
        ...(viewer.member.is_admin ? [features.admin] : []),
      ]
    : [...publicFeatures, features.signIn];

  return (
    <nav className="actions" aria-label="Main navigation">
      {viewer.state === "suspended" && <p role="alert" className="error">This account is suspended.</p>}
      {available.filter(({ enabled }) => enabled).map(({ href, label }) => (
        <PolicyLink className="action" key={href} href={href}>{label}</PolicyLink>
      ))}
      {viewer.state === "member" && <SignOutButton />}
    </nav>
  );
}
