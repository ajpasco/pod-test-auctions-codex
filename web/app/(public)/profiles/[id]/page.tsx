import { UnpaidCount } from "../../../../components/profile/unpaid-count";
import { ApiError, getProfile } from "../../../../lib/api";
import { webSettings } from "../../../../lib/env";

export default async function ProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let profile;
  try {
    profile = await getProfile(id, { origin: webSettings().apiHost });
  } catch (error) {
    const missing = error instanceof ApiError && [404, 422].includes(error.status);
    return (
      <main className="stack">
        <h1>{missing ? "Profile unavailable" : "That didn’t go through. Try again."}</h1>
        <div className="actions">
          {!missing && <a className="action" href={"/profiles/" + encodeURIComponent(id)}>Try again</a>}
          <a className="action" href="/browse">Back to Browse</a>
        </div>
      </main>
    );
  }
  const initials = profile.display_name.split(/\s+/).slice(0, 2).map(word => word[0]).join("").toUpperCase();
  return (
    <main className="stack">
      <h1>Public profile</h1>
      <section className="surface stack">
        <div className="actions" style={{ alignItems: "center" }}>
          <span aria-hidden="true" style={{ borderRadius: "50%", padding: 12, background: "var(--tint)" }}>{initials}</span>
          <h2>{profile.display_name}</h2>
        </div>
        <UnpaidCount count={profile.unpaid_count} />
      </section>
    </main>
  );
}
