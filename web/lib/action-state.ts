import { useRef, useState } from "react";
import { ApiError } from "./api";

export const ACTION_FAILURE = "That didn’t go through. Try again.";
const ACTION_TIMEOUT_MS = 10_000;

type ActionState<T> =
  | { phase: "idle" | "pending" }
  | { phase: "failed"; message: string }
  | { phase: "succeeded"; result: T };

export function useActionState<T>() {
  const [state, setState] = useState<ActionState<T>>({ phase: "idle" });
  const active = useRef(false);

  async function run(action: (signal: AbortSignal) => Promise<T>) {
    if (active.current) return;
    active.current = true;
    setState({ phase: "pending" });

    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const deadline = new Promise<never>((_, reject) => {
      timer = setTimeout(() => {
        reject(new Error(ACTION_FAILURE));
        controller.abort();
      }, ACTION_TIMEOUT_MS);
    });
    try {
      const result = await Promise.race([action(controller.signal), deadline]);
      setState({ phase: "succeeded", result });
    } catch (error) {
      const message = error instanceof ApiError && error.detail ? error.detail : ACTION_FAILURE;
      setState({ phase: "failed", message });
    } finally {
      clearTimeout(timer);
      active.current = false;
    }
  }

  return { state, run };
}
