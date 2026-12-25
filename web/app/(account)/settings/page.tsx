import { cookies } from "next/headers";
import { EmailPreferences } from "../../../components/account/email-preferences";
import { getPreferences, getSessionCsrf, getSessionEmail } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { SESSION_COOKIE } from "../../../lib/session";
import "./settings.css";

export default async function SettingsPage() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const options = {
    origin: webSettings().apiHost,
    headers: { Cookie: `${SESSION_COOKIE}=${token}` },
  };
  // Bind writes to the session that loaded this form, even across tab changes.
  const data = await Promise.all([
    getSessionEmail(options), getPreferences(options), getSessionCsrf(options),
  ]).catch(() => null);

  return (
    <main className="stack settings">
      <h1>Account and email settings</h1>
      <section className="surface stack">
        {data ? (
          <>
            <p className="identity">
              <span aria-hidden="true">{data[0].email.charAt(0).toUpperCase()}</span>
              <strong>{data[0].email}</strong>
            </p>
            <EmailPreferences key={data[0].email} initial={data[1]} csrf={data[2].csrf_token} />
          </>
        ) : (
          <>
            <p className="error" role="alert">That didn’t go through. Try again.</p>
            <a className="action" href="/settings">Try again</a>
          </>
        )}
      </section>
    </main>
  );
}
