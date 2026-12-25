import { readFile } from "node:fs/promises";
import { CancellationExample } from "../../../../../components/verify/result-checks";
import "../[id]/verification.css";

export default async function ExamplePage({ searchParams }: {
  searchParams: Promise<{ failed?: string }>;
}) {
  const sample = await readFile("lib/verify/leica-cancellation-failed-sample.json", "utf8");
  return <CancellationExample sample={sample} initiallyFailed={(await searchParams).failed === "1"} />;
}
