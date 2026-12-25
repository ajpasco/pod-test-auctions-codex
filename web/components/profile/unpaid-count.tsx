import { formatCount } from "../../lib/format";

export function UnpaidCount({ count }: { count: number }) {
  return (
    <dl className="actions" style={{ justifyContent: "space-between", margin: 0 }}>
      <dt>Unpaid orders</dt>
      <dd style={{ margin: 0, fontWeight: 650 }}>{formatCount(count)}</dd>
    </dl>
  );
}
