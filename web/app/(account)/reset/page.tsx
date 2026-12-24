import Link from "next/link";

export default function ResetPage() {
  return (
    <main className="stack">
      <h1>Reset password</h1>
      <p>Password reset is unavailable.</p>
      <div className="actions"><Link className="action" href="/sign-in">Back to sign in</Link></div>
    </main>
  );
}
