import { Ratings } from "../../../../components/profile/ratings";
import { ApiError, getProfile } from "../../../../lib/api";
import { webSettings } from "../../../../lib/env";
import "../ratings.css";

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
    <main className="stack rating-page">
      <h1>Public profile</h1>
      <section className="surface stack rating-card">
        <p className="actions">
          <span className="profile-initials" aria-hidden="true">{initials}</span>
          <strong>{profile.display_name}</strong>
        </p>
        <Ratings profile={profile} />
      </section>
    </main>
  );
}
