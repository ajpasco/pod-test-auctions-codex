import { cookies } from "next/headers";
import Link from "next/link";
import { redirect } from "next/navigation";
import { ConfirmLink, ConfirmationNotice } from "../../../components/account/confirmation-form";
import styles from "../../../components/account/sign-in-form.module.css";
import { ApiError, getConfirmationRecipient, previewConfirmation } from "../../../lib/api";
import { webSettings } from "../../../lib/env";
import { readViewer, SESSION_COOKIE } from "../../../lib/session";

export default async function ConfirmPage({ searchParams }: {
  searchParams: Promise<{ token?: string | string[]; reason?: string | string[]; account?: string | string[] }>;
}) {
  const { token, reason, account } = await searchParams;
  const session = (await cookies()).get(SESSION_COOKIE)?.value;
  const viewer = await readViewer(session);
  const options = {
    origin: webSettings().apiHost,
    headers: viewer.state === "member" ? { Cookie: `${SESSION_COOKIE}=${session}` } : undefined,
  };
  const preview = typeof token === "string"
    ? await previewConfirmation({ token }, options).catch((error: unknown) => ({
        invalid: error instanceof ApiError && error.status === 410,
      }))
    : undefined;
  if (typeof token === "string" && preview && "auto_confirm" in preview) {
    return <ConfirmLink token={token} autoConfirm={preview.auto_confirm} />;
  }

  const invalid = preview && "invalid" in preview
    ? preview.invalid : token !== undefined || reason === "unavailable";
  const awaitingConfirmation = viewer.state === "member" && !viewer.member.confirmed;
  if (reason === "changed" || (reason === "joined" && (!awaitingConfirmation || viewer.member.id !== account))) {
    return <main className="stack">
      <h1>Check your account</h1>
      <p role="alert">Your account was created. Check your email to confirm it. The active session may have changed in another tab.</p>
      {viewer.state === "member"
        ? <Link href="/settings">Check signed-in email</Link>
        : <Link href="/sign-in">Sign in</Link>}
    </main>;
  }
  const recipient = awaitingConfirmation
    ? await getConfirmationRecipient(options).catch(() => null)
    : null;
  if (recipient) {
    return <ConfirmationNotice account={recipient.id} email={recipient.email} invalid={invalid} action={reason === "action"} />;
  }

  const unavailable = viewer.state === "unavailable" || awaitingConfirmation || (preview !== undefined && !invalid);
  if (!unavailable && !invalid) {
    redirect(viewer.state === "member" ? "/browse" : "/sign-in?continue=confirm");
  }
  return (
    <main className={styles.entryPage}>
      <h1>Unavailable confirmation</h1>
      <div className={styles.panel}>
        <div className="surface stack">
          <p className={`${styles.notice} error`} role="alert">
            {unavailable ? "That didn’t go through. Try again."
              : viewer.state === "member" ? "This confirmation link is unavailable."
              : "This confirmation link is unavailable. Sign in to request a new confirmation email."}
          </p>
          {viewer.state === "member"
            ? <Link className="action" href="/browse">Browse auctions</Link>
            : <Link className="action primary" href="/sign-in?continue=confirm">Sign in to resend</Link>}
        </div>
      </div>
    </main>
  );
}
