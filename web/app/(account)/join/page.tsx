import Link from "next/link";
import { RegistrationForm } from "../../../components/account/registration-form";
import styles from "../../../components/account/sign-in-form.module.css";
import { ApiError, previewInvite } from "../../../lib/api";
import { webSettings } from "../../../lib/env";

export default async function JoinPage({ searchParams }: {
  searchParams: Promise<{ token?: string | string[] }>;
}) {
  const { token } = await searchParams;
  const raw = typeof token === "string" ? token : "";
  const result = await previewInvite({ token: raw }, { origin: webSettings().apiHost }).catch((error: unknown) => {
    return {
      message: error instanceof ApiError && error.status === 410 && error.detail
        ? error.detail : "That didn’t go through. Try again.",
    };
  });

  if ("email" in result) return <RegistrationForm invitation={result} token={raw} />;
  return (
    <main className={styles.entryPage}>
      <h1>Unavailable invite</h1>
      <div className={styles.panel}>
        <div className="surface stack">
          <p className={`${styles.notice} error`} role="alert">{result.message}</p>
          <Link className="action" href="/sign-in">Sign in</Link>
        </div>
      </div>
    </main>
  );
}
