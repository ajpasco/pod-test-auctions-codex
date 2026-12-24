import { cookies } from "next/headers";
import { getSessionEmail } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";

export default async function SettingsPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const member = await getSessionEmail({
    origin: webSettings().apiHost, headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  }).catch(() => null);
  return <main className="stack">
    <h1>Account</h1>
    {member ? <p className="surface">Email · {member.email}</p> : <p role="alert">That didn’t go through. Try again.</p>}
  </main>;
}
