import { cookies } from "next/headers";
import Link from "next/link";
import { RemoveRating } from "../../../../components/admin/remove-rating";
import { ApiError, getAdminRating } from "../../../../lib/api";
import { webSettings } from "../../../../lib/env";
import { SESSION_COOKIE } from "../../../../lib/session";
import "../../../(public)/profiles/ratings.css";

export default async function ReviewRatingPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  let rating;
  try {
    rating = await getAdminRating(id, {
      origin: webSettings().apiHost, headers: { Cookie: `${SESSION_COOKIE}=${token}` },
    });
  } catch (error) {
    const missing = error instanceof ApiError && [404, 422].includes(error.status);
    return (
      <main className="stack">
        <h1>{missing ? "Rating unavailable" : "That didn’t go through. Try again."}</h1>
        {missing && <p>It may already have been removed.</p>}
        <div className="actions">
          {!missing && <a className="action" href={"/admin/ratings/" + encodeURIComponent(id)}>Try again</a>}
          <Link className="action" href="/admin/ratings">Back to ratings</Link>
        </div>
      </main>
    );
  }
  return (
    <main className="stack rating-page">
      <h1>Remove an abusive rating</h1>
      <RemoveRating rating={rating} />
    </main>
  );
}
