import { ApiError, getExample } from "./api";
import { webSettings } from "./env";
import { recordWebError } from "./monitoring";

export async function exampleMessage(session: string | undefined): Promise<string> {
  const signIn = "Sign in to view your sample record.";
  if (!session || !/^[A-Za-z\d_-]{43}$/.test(session)) return signIn;

  const start = performance.now();
  try {
    const result = await getExample({
      origin: webSettings().apiHost,
      headers: { Cookie: `lotline_session=${session}` },
    });
    return result.title;
  } catch (error) {
    if (error instanceof ApiError && [401, 404].includes(error.status)) return signIn;
    recordWebError("request_failed", crypto.randomUUID(), Math.round(performance.now() - start));
    return "That didn’t go through. Try again.";
  }
}
