import { cookies } from "next/headers";
import { SampleRecordForm } from "../components/shared/sample-record-form";
import { exampleMessage } from "../lib/example";

export default async function Home() {
  const message = await exampleMessage((await cookies()).get("lotline_session")?.value);

  return (
    <main className="stack">
      <h1>Lotline</h1>
      <p>{message}</p>
      <SampleRecordForm />
    </main>
  );
}
