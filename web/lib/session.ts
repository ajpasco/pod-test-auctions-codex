import { ApiError, getSession, type SessionMember } from "./api";
import { webSettings } from "./env";

export const SESSION_COOKIE = "lotline_session";

type Viewer =
  | { state: "member"; member: SessionMember }
  | { state: "signed-out" | "suspended" | "unavailable" };

export async function readViewer(token: string | undefined): Promise<Viewer> {
  if (!token || !/^[A-Za-z\d_-]{43}$/.test(token)) return { state: "signed-out" };
  try {
    const member = await getSession({
      origin: webSettings().apiHost,
      headers: { Cookie: `${SESSION_COOKIE}=${token}` },
    });
    return { state: "member", member };
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.status === 401) return { state: "signed-out" };
      if (error.status === 403) return { state: "suspended" };
    }
    return { state: "unavailable" };
  }
}
