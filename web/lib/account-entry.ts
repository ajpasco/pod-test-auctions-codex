import { ApiError, getSignInContext } from "./api";

const invalidContext = "Request origin or CSRF token is invalid";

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
}
