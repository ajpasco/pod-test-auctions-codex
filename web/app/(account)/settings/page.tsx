import { cookies } from "next/headers";
import { PendingDeletion } from "../../../components/account/delete-account";
import { EmailPreferences } from "../../../components/account/email-preferences";
import {
  getDeletionStatus,
  getPreferences,
  getProfile,
  getSession,
  getSessionCsrf,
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
    getSession(options),
    getPreferences(options),
    getSessionCsrf(options),
    getDeletionStatus(options),
  ]).catch(() => null);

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

  const [member, preferences, session, deletion] = data;
  if (deletion.state === "pending")
    return (
      <main className="stack deletion-page">
        <h1>Settings · Deletion pending</h1>
        <PendingDeletion member={member.id} initial={deletion} />
      </main>
    );

  const profile = await getProfile(member.id, options).catch(() => null);
  return (
    <EmailPreferences
      key={member.id}
      displayName={profile?.display_name ?? "Lotline member"}
      initial={preferences}
      csrf={session.csrf_token}
    />
  );
}
