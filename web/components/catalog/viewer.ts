import { cookies } from "next/headers";
import { webSettings } from "../../lib/env";
import { readViewer, SESSION_COOKIE } from "../../lib/session";

export async function catalogContext() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const viewer = await readViewer(token);
  const { apiHost, publicImageUrl } = webSettings();
  return {
    viewer,
    publicImageUrl,
    options: {
      origin: apiHost,
      headers: viewer.state === "member" ? { Cookie: `${SESSION_COOKIE}=${token}` } : undefined,
    },
  };
}
