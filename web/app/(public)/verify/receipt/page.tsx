import { ReceiptLookup } from "../../../../components/verify/receipt-lookup";
import { webSettings } from "../../../../lib/env";
import "./receipt.css";

export default async function ReceiptPage({
  searchParams,
}: {
  searchParams: Promise<{ code?: string }>;
}) {
  const query = await searchParams;
  const code = Array.isArray(query.code) ? query.code[0] : query.code;
  return (
    <main className="stack">
      <h1>Check a receipt</h1>
      <ReceiptLookup key={code} initial={code} apiHost={webSettings().apiHost} />
    </main>
  );
}
