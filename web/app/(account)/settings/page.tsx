import { cookies } from "next/headers";
import { PendingDeletion } from "../../../components/account/delete-account";
import { EmailPreferences } from "../../../components/account/email-preferences";
import {
  getDeletionStatus,
  getSession,
  getPreferences,
  getSessionCsrf,
  getSessionEmail,
} from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";
import "./settings.css";
import "./deletion.css";

export default async function SettingsPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const options = {
    origin: webSettings().apiHost,
    headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  };
  // Bind writes to the session that loaded this form, even across tab changes.
  const data = await Promise.all([
    getSessionEmail(options),
    getPreferences(options),
    getSessionCsrf(options),
    getDeletionStatus(options),
    getSession(options),
  ]).catch(() => null);

  if (data && data[3].state === "pending")
    return (
      <main className="stack deletion-page">
        <h1>Settings · Deletion pending</h1>
        <PendingDeletion member={data[4].id} initial={data[3]} />
      </main>
    );
  if (!data)
    return (
      <main className="stack">
        <p className="error" role="alert">
          That didn’t go through. Try again.
        </p>
        <a className="action" href="/settings">
          Try again
        </a>
      </main>
    );
  const [member, preferences, session] = data;
  return (
    <>
      <main className="stack settings">
        <h1>Account and email settings</h1>
        <section className="surface stack">
          <p className="identity">
            <span aria-hidden="true">
              {member.email.charAt(0).toUpperCase()}
            </span>
            <strong>{member.email}</strong>
          </p>
          <EmailPreferences
            key={member.email}
            initial={preferences}
            csrf={session.csrf_token}
          />
        </section>
      </main>
      <aside
        className="settings account-removal"
        aria-labelledby="removal-title"
      >
        <form className="surface stack" action="/settings/delete" method="get">
          <h2 id="removal-title">Account deletion</h2>
          <p>
            Review what happens to your bids, listings and orders before you
            decide.
          </p>
          <button className="action">Delete account</button>
        </form>
      </aside>
    </>
  );
}
