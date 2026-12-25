import { ApiError, getSignInContext } from "./api";

export const invalidContext = "Request origin or CSRF token is invalid";

export function sessionChannel() {
  return typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("lotline-session");
}

export function notifySessionChange() {
  const channel = sessionChannel();
  channel?.postMessage("check");
  channel?.close();
}

export async function accountEntry(
  signal: AbortSignal,
  submit: (headers: HeadersInit) => Promise<void>,
): Promise<void> {
  async function attempt() {
    const { csrf_token } = await getSignInContext({ signal });
    await submit({ "X-CSRF-Token": csrf_token });
  }

  try {
    await attempt();
  } catch (error) {
    // Another tab can set the context cookie during first-use initialization.
    // A context refusal precedes the action, so refreshing it is safe.
    if (!(error instanceof ApiError && error.status === 403 && error.detail === invalidContext)) {
      throw error;
    }
    await attempt();
  }
  notifySessionChange();
}
