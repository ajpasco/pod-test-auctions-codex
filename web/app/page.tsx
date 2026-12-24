import { cookies } from "next/headers";
import { exampleMessage } from "../lib/example";

export default async function Home() {
  const message = await exampleMessage((await cookies()).get("lotline_session")?.value);

  return (
    <main>
      <h1>Lotline</h1>
      <p>{message}</p>
    </main>
  );
}
