import type { PublicProfile } from "../../lib/api";
import { formatCount } from "../../lib/format";
import { UnpaidCount } from "./unpaid-count";

export function Ratings({ profile }: { profile: PublicProfile }) {
  const { rating_average: average, rating_count: count, comments } = profile;
  return (
    <>
      <dl className="actions" style={{ justifyContent: "space-between", margin: 0 }}>
        <dt>Average rating</dt>
        <dd style={{ margin: 0, fontWeight: 650 }}>
          {average == null ? "No ratings yet" : (
            <>{formatCount(Math.round(average * 10) / 10)} of 5 · {formatCount(count)} {count === 1 ? "rating" : "ratings"}</>
          )}
        </dd>
      </dl>
      <UnpaidCount count={profile.unpaid_count} />
      <h2>Latest comments</h2>
      {comments?.length ? comments.map((text, index) => (
        <p key={index} style={{ whiteSpace: "pre-wrap" }}>{text}</p>
      )) : <p className="muted">No comments yet.</p>}
    </>
  );
}
