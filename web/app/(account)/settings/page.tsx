import { PendingDeletion } from "../../../components/account/delete-account";
import { EmailPreferences } from "../../../components/account/email-preferences";
import { catalogContext } from "../../../components/catalog/viewer";
import {
  getPreferences,
  getProfile,
  getSessionCsrf,
} from "../../../lib/api";
import { memberDeletionStatus } from "../../../lib/deletion-status";
import "./settings.css";
import "./deletion.css";

export default async function SettingsPage() {
  const { viewer, options } = await catalogContext();
  const member = viewer.state === "member" ? viewer.member : null;
  // Keep reads and the write token tied to the session that loaded this form.
  const data =
    member &&
    (await Promise.all([
      getPreferences(options),
      getSessionCsrf(options),
      memberDeletionStatus(member.id, options),
    ]).catch(() => null));

  if (!member || !data)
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

  const [preferences, session, deletion] = data;
  if (deletion.state === "pending")
    return (
      <main className="stack deletion-page">
        <h1>Settings · Deletion pending</h1>
        <PendingDeletion key={member.id} member={member.id} initial={deletion} />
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
