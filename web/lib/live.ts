import {
  ApiError,
  downloadLog,
  getBidTerms,
  getLiveLot,
  getSessionCsrf,
  type CatalogLot,
  type LotDetail,
  type BidTerms,
} from "./api";
import { sessionChannel } from "./account-entry";

// A live control can outlast settlement. Only an explicit visit to the
// public record should fetch the reveals in that case.
export async function downloadLiveLog(id: string, signal: AbortSignal) {
  try {
    return await downloadLog(id, { signal, headers: { "X-Live-Only": "true" } });
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) return null;
    throw error;
  }
}

// A quiet lot may receive no socket frames while the cookie changes in another
// tab. Notifications are hints only. Never adopt a new token for an old form.
export function watchBidSession(csrf: string | undefined, changed: () => void) {
  const channel = sessionChannel();
  let request: AbortController;
  async function check() {
    request?.abort();
    request = new AbortController();
    const { signal } = request;
    try {
      const current = await getSessionCsrf({ signal });
      if (!signal.aborted && current.csrf_token !== csrf) changed();
    } catch (error) {
      // A network interruption alone must not discard a same-session retry.
      if (!signal.aborted && csrf && sessionDenied(error)) changed();
    }
  }
  function restore() {
    if (document.visibilityState === "visible") void check();
  }
  channel?.addEventListener("message", check);
  window.addEventListener("focus", check);
  window.addEventListener("pageshow", check);
  document.addEventListener("visibilitychange", restore);
  void check();
  return () => {
    request.abort();
    channel?.close();
    window.removeEventListener("focus", check);
    window.removeEventListener("pageshow", check);
    document.removeEventListener("visibilitychange", restore);
  };
}

export function sessionDenied(error: unknown) {
  return error instanceof ApiError && [401, 403].includes(error.status);
}

// The previous API omits edit IDs. An absent ID matches only another
// absent ID, never a recorded seller edit.
export function sameListingEdit(
  a: string | null | undefined,
  b: string | null | undefined,
) {
  return (a ?? null) === (b ?? null);
}

type Snapshot = Pick<
  LotDetail,
  "bid_count" | "current_price_cents" | "ends_at"
>;

export type LiveView = {
  clock: () => number;
  lot: LotDetail;
  terms: BidTerms | null;
  reconnecting: boolean;
  pending: boolean;
  extended: boolean;
};

function open(lot: CatalogLot) {
  return lot.status === "live" || lot.status === "scheduled";
}

export function resultPending(lot: LotDetail) {
  return open(lot) && lot.deadline_passed;
}

export function mergeBidTerms(lot: LotDetail, terms: BidTerms | null) {
  if (!terms) return { lot, extendedPastCutoff: false };
  // Never pair a newer public count with an older private position.
  // A seller edit can leave both the bid count and status unchanged.
  if (
    terms.bid_count < lot.bid_count ||
    terms.status !== lot.status ||
    !sameListingEdit(terms.edit_id, lot.edit_id)
  ) return null;

  // A timely bid can commit between the public cutoff check and the
  // private read. Only the terms describe eligibility for the new deadline.
  const extendedPastCutoff =
    resultPending(lot) &&
    terms.bid_count > lot.bid_count &&
    Date.parse(terms.ends_at) > Date.parse(lot.ends_at);
  return {
    extendedPastCutoff,
    lot: {
      ...lot,
      bid_count: terms.bid_count,
      current_price_cents: terms.current_price_cents,
      ends_at: terms.ends_at,
      starts_at: terms.starts_at,
      title: terms.title,
      deadline_passed: lot.deadline_passed && !extendedPastCutoff,
      can_bid: extendedPastCutoff ? !terms.unavailable : lot.can_bid,
    },
  };
}

// Project a database sample forward using elapsed time only. The estimate
// drives the countdown and schedules reads, never a decision to end bidding.
export function lotClock(asOf: string) {
  const origin = Date.parse(asOf) - performance.now();
  return () => origin + performance.now();
}

function nextBoundary(lot: LotDetail, clock: () => number, refresh: () => void) {
  const scheduled = lot.status === "scheduled";
  const target = Date.parse(scheduled ? lot.starts_at : lot.ends_at);
  if (!resultPending(lot) && (!scheduled || target > Date.parse(lot.as_of))) {
    return window.setTimeout(refresh, Math.max(0, target - clock()));
  }
}

export type CardLot = CatalogLot & { reconnecting?: boolean; pending?: boolean };

// Cards share the public stream and cutoff reads with detail. Never overwrite
// the page's watch state or adopt permissions from a background refresh.
export function followCard(apiHost: string, initial: CatalogLot, render: (lot: CardLot) => void) {
  if (!open(initial)) return () => {};
  let card: CardLot = initial;
  let current: LotDetail | undefined;
  let boundary: number | undefined;
  let clock: () => number;

  function update(lot: LotDetail) {
    current = lot;
    const { bid_count, current_price_cents, ends_at, starts_at, start_price_cents, status } = lot;
    card = {
      ...initial,
      title: lot.title,
      category: lot.category,
      bid_count, current_price_cents, ends_at, starts_at, start_price_cents, status,
      pending: resultPending(lot),
    };
    render(card);
    clearTimeout(boundary);
    if (open(lot)) boundary = nextBoundary(lot, clock, updates.refresh);
    else updates.stop();
  }

  const updates = followUpdates(apiHost, initial.id, async signal => {
    const lot = await getLiveLot(initial.id, { signal });
    if (signal.aborted || lot.bid_count < card.bid_count) return false;
    clock = lotClock(lot.as_of);
    update(lot);
    return true;
  }, () => render({ ...card, reconnecting: true }), {
    isBidder: () => false,
    lot: () => current,
    update,
  });

  return () => {
    clearTimeout(boundary);
    updates.stop();
  };
}

// One subscription per detail view. Each connection owns its timers and HTTP
// requests, so a late response from an old socket cannot revive an old view.
export function followLot(
  apiHost: string,
  initial: LiveView,
  bidder: boolean,
  render: (view: LiveView) => void,
  sessionChanged?: () => void,
) {
  const id = initial.lot.id;
  let view = initial;
  let boundary: number | undefined;
  let disposed = false;
  let updates: ReturnType<typeof followUpdates> | undefined;

  function update(lot: LotDetail, terms: BidTerms | null) {
    // Even a newer sample can lag the projection while private terms load.
    // Keep the elapsed time for both display and cutoff reads. An earlier
    // snapshot can replace the initial page estimate only if it also
    // brings the projected cutoff forward.
    const sample = Date.parse(lot.as_of);
    const projected = view.clock();
    const earlierCutoff =
      view.lot === initial.lot &&
      sample < Date.parse(initial.lot.as_of) &&
      Date.parse(lot.ends_at) - sample < Date.parse(initial.lot.ends_at) - projected;
    const clock = sample > projected || earlierCutoff ? lotClock(lot.as_of) : view.clock;
    const pending = resultPending(lot);
    const extended =
      lot.extended ||
      view.extended ||
      (lot.bid_count > view.lot.bid_count &&
        Date.parse(lot.ends_at) > Date.parse(view.lot.ends_at));
    view = { clock, lot, terms, extended, pending, reconnecting: false };
    render(view);
    clearTimeout(boundary);
    if (!open(lot)) {
      updates?.stop();
      return;
    }
    boundary = nextBoundary(lot, clock, () => updates?.refresh());
  }

  async function readLot(signal: AbortSignal, full: boolean) {
    // Bid terms carry this account's position, status and minimum from
    // one database snapshot, including when the public values didn't move.
    const [publicLot, terms] = await Promise.all([
      full ? getLiveLot(id, { signal }) : null,
      bidder ? getBidTerms(id, { signal }) : null,
    ]);
    if (signal.aborted) return false;
    if (terms && view.terms && terms.csrf_token !== view.terms.csrf_token) {
      sessionChanged?.();
      return false;
    }
    const current = mergeBidTerms(publicLot ?? view.lot, terms);
    if (!current || current.lot.bid_count < view.lot.bid_count) return false;
    update(current.lot, terms);
    // Show the extension immediately and request matching public status.
    return !current.extendedPastCutoff;
  }

  function interrupted(error?: unknown) {
    if (sessionDenied(error)) {
      sessionChanged?.();
      bidder = false;
      view = { ...view, terms: null };
    }
    view = { ...view, reconnecting: true };
    render(view);
  }

  if (open(view.lot)) {
    updates = followUpdates(apiHost, id, readLot, interrupted, {
      isBidder: () => bidder,
      lot: () => view.lot,
      update: (lot) => update(lot, null),
    });
    // Keep the cutoff active even while the first handshake is pending.
    window.queueMicrotask(() => {
      if (view === initial && !disposed) update(view.lot, view.terms);
    });
  }
  return () => {
    disposed = true;
    updates?.stop();
    clearTimeout(boundary);
  };
}

// A subscription owns its pending read, backoff and cancellation. Both
// detail and My bids must re-read private state even on identical frames.
export function followUpdates(
  apiHost: string,
  id: string,
  readCurrent: (signal: AbortSignal, full: boolean) => Promise<boolean>,
  interrupted: (error?: unknown) => void,
  detail?: {
    isBidder: () => boolean;
    lot: () => LotDetail | undefined;
    update: (lot: LotDetail) => void;
  },
) {
  let backoff = 250;
  let retry: number | undefined;
  let stop: (leaving?: boolean) => void = () => {};
  let refresh = () => {};

  function connect() {
    const socket = new WebSocket(
      apiHost.replace(/^http/, "ws") + "/ws/auctions/" + id,
    );
    const controller = new AbortController();
    const { signal } = controller;
    let first = true;
    let reading = false;
    let pending = false;
    let needLot = true;
    let nextRead = 0;
    let timer: number | undefined;
    let last: Snapshot | undefined;
    const timeout = window.setTimeout(() => {
      if (signal.aborted) socket.close();
      else interrupt();
    }, 10000);
    window.addEventListener("offline", interrupt, { signal });
    stop = (leaving = false) => {
      controller.abort();
      clearTimeout(timer);
      // A quick navigation can unmount a card during the upgrade. Closing
      // mid-handshake causes a transport error. Discard its initial snapshot
      // and close cleanly, still bounded by the original handshake timeout.
      if (leaving && !last && socket.readyState <= WebSocket.OPEN) {
        socket.onmessage = () => socket.close();
        socket.onclose = () => clearTimeout(timeout);
        return;
      }
      clearTimeout(timeout);
      socket.close();
    };
    function interrupt(error?: unknown) {
      if (signal.aborted) return;
      stop();
      interrupted(error);
      retry = window.setTimeout(connect, Math.random() * backoff);
      backoff = Math.min(5000, backoff * 2);
    }

    function request(full: boolean) {
      pending = true;
      needLot ||= full;
      if (!reading && !timer && last) {
        timer = window.setTimeout(
          read,
          Math.max(0, nextRead - performance.now()),
        );
      }
    }

    async function read() {
      timer = undefined;
      reading = true;
      pending = false;
      nextRead = performance.now() + 200;
      const full = needLot;
      needLot = false;
      try {
        const current = await readCurrent(signal, full);
        if (signal.aborted) return;
        if (!current) {
          request(true);
          return;
        }
        clearTimeout(timeout);
        first = false;
        backoff = 250;
      } catch (error) {
        interrupt(error);
      } finally {
        reading = false;
        if (pending && !signal.aborted) request(false);
      }
    }

    refresh = () => {
      if (!signal.aborted) request(true);
    };
    socket.onerror = socket.onclose = interrupt;
    socket.onmessage = (event) => {
      if (signal.aborted) return;
      const frame: Snapshot = JSON.parse(event.data);
      // A close, cancellation, activation or listing edit may leave the
      // count untouched. Read status even for an identical message.
      const bidder = detail?.isBidder() ?? true;
      const lot = detail?.lot();
      const full =
        !last ||
        last.bid_count === frame.bid_count ||
        // The first bid can replace a queued seller edit. Read the final
        // listing before applying price-only updates to a lot with bids.
        (lot?.bid_count === 0 && frame.bid_count > 0) ||
        lot?.status === "scheduled" ||
        (lot?.deadline_passed === true && lot.ends_at !== frame.ends_at);
      last = frame;
      if (bidder || full || first || reading || pending) {
        request(full || !bidder);
      } else if (lot && frame.bid_count >= lot.bid_count) {
        detail?.update({ ...lot, ...frame });
      }
    };
  }

  connect();
  return {
    refresh: () => refresh(),
    stop: () => {
      stop(true);
      clearTimeout(retry);
    },
  };
}
