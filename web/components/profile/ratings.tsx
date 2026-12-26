import type { PublicProfile } from "../../lib/api";
import { formatCount } from "../../lib/format";

export function Ratings({ profile }: { profile: PublicProfile }) {
  const { rating_average: average, rating_count: count, comments } = profile;
  return (
    <>
      <dl>
        <dt>Average rating</dt>
        <dd>
          {average == null ? "No ratings yet" : (
            <>{formatCount(Math.round(average * 10) / 10)} of 5 · {formatCount(count)} {count === 1 ? "rating" : "ratings"}</>
          )}
        </dd>
        <dt>Unpaid orders</dt>
        <dd>{formatCount(profile.unpaid_count)}</dd>
      </dl>
      <h2>Latest comments</h2>
      {comments?.length ? comments.map((text, index) => (
        <p key={index} style={{ whiteSpace: "pre-wrap" }}>{text}</p>
      )) : <p className="muted">No comments yet.</p>}
    </>
  );
}
