import Link from "next/link";

export default function AdministrationPage() {
  return (
    <main className="stack">
      <h1>Administration</h1>
      <div className="surface actions">
        <Link className="action primary" href="/admin/invites">Invite member</Link>
      </div>
    </main>
  );
}
