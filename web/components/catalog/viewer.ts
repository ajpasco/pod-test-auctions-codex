import { cookies } from "next/headers";
import { getSessionCsrf } from "../../lib/api";
import { webSettings } from "../../lib/env";
import { readViewer, SESSION_COOKIE } from "../../lib/session";

export async function catalogContext() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  const viewer = await readViewer(token);
  const { apiHost, publicImageUrl } = webSettings();
  const options = {
    origin: apiHost,
    headers: viewer.state === "member" ? { Cookie: `${SESSION_COOKIE}=${token}` } : undefined,
  };
  return {
    viewer,
    publicImageUrl,
    options,
    async watchCsrf() {
      if (viewer.state === "signed-out") return undefined;
      if (viewer.state !== "member") return null;
      return getSessionCsrf(options).then(session => session.csrf_token).catch(() => null);
    },
  };
}
