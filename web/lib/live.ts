import {
  ApiError,
  getBidTerms,
  getLiveLot,
  type LotDetail,
  type Terms,
} from "./api";

type Snapshot = Pick<
  LotDetail,
  "bid_count" | "current_price_cents" | "ends_at"
>;

export type LiveView = {
  lot: LotDetail;
  terms: Terms | null;
  reconnecting: boolean;
  pending: boolean;
  extended: boolean;
};

function open(lot: LotDetail) {
  return lot.status === "live" || lot.status === "scheduled";
}

export function resultPending(lot: LotDetail) {
  return open(lot) && lot.deadline_passed;
}

// Project a database sample forward using elapsed time only. The estimate
// drives the countdown and schedules reads, never a decision to end bidding.
export function lotClock(asOf: string) {
  const origin = Date.parse(asOf) - performance.now();
  return () => origin + performance.now();
}

// One subscription per detail view. Each connection owns its timers and HTTP
// requests, so a late response from an old socket cannot revive an old view.
export function followLot(
  apiHost: string,
  initial: LiveView,
  bidder: boolean,
  render: (view: LiveView) => void,
) {
  const id = initial.lot.id;
  let view = initial;
  let now = lotClock(initial.lot.as_of);
  let backoff = 250;
  let retry: number | undefined;
  let boundary: number | undefined;
  let disposed = false;
  let stop = () => {};
  let refresh = () => {};

  function update(lot: LotDetail, terms: Terms | null) {
    if (lot.as_of !== view.lot.as_of) now = lotClock(lot.as_of);
    const pending = resultPending(lot);
    const extended =
      view.extended ||
      (lot.bid_count > view.lot.bid_count &&
        Date.parse(lot.ends_at) > Date.parse(view.lot.ends_at));
    view = { lot, terms, extended, pending, reconnecting: false };
    render(view);
    clearTimeout(boundary);
    if (!open(lot)) {
      stop();
      return;
    }
    const scheduled = lot.status === "scheduled";
    const target = Date.parse(scheduled ? lot.starts_at : lot.ends_at);
    if (!pending && (!scheduled || target > Date.parse(lot.as_of))) {
      boundary = window.setTimeout(() => refresh(), Math.max(0, target - now()));
    }
  }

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
    const timeout = window.setTimeout(interrupt, 10000);
    window.addEventListener("offline", interrupt, { signal });
    stop = () => {
      controller.abort();
      clearTimeout(timer);
      clearTimeout(timeout);
      socket.close();
    };
    function interrupt() {
      if (signal.aborted) return;
      stop();
      view = { ...view, reconnecting: true };
      render(view);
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
        // Bid terms carry this account's position, status and minimum from
        // one database snapshot, including when the public values didn't move.
        const [publicLot, terms] = await Promise.all([
          full ? getLiveLot(id, { signal }) : null,
          bidder ? getBidTerms(id, { signal }) : null,
        ]);
        if (signal.aborted) return;
        const lot = publicLot ?? view.lot;
        // Never pair a newer public count with an older private position.
        if (terms && (terms.bid_count < lot.bid_count || terms.status !== lot.status)) {
          request(true);
          return;
        }
        const current = terms
          ? {
              ...lot,
              bid_count: terms.bid_count,
              current_price_cents: terms.current_price_cents,
              ends_at: terms.ends_at,
              starts_at: terms.starts_at,
              title: terms.title,
              status: terms.status,
            }
          : lot;
        if (current.bid_count < view.lot.bid_count) return;
        clearTimeout(timeout);
        first = false;
        backoff = 250;
        update(current, terms);
      } catch (error) {
        if (signal.aborted) return;
        if (error instanceof ApiError && [401, 403].includes(error.status)) {
          bidder = false;
          view = { ...view, terms: null };
        }
        interrupt();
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
      const full =
        !last ||
        last.bid_count === frame.bid_count ||
        view.lot.status === "scheduled";
      last = frame;
      if (bidder || full || first || reading || pending) {
        request(full || !bidder);
      } else if (frame.bid_count >= view.lot.bid_count) {
        update({ ...view.lot, ...frame }, null);
      }
    };
  }

  if (open(view.lot)) {
    connect();
    // Keep the cutoff active even while the first handshake is pending.
    window.queueMicrotask(() => {
      if (view === initial && !disposed) update(view.lot, view.terms);
    });
  }
  return () => {
    disposed = true;
    stop();
    clearTimeout(boundary);
    clearTimeout(retry);
  };
}
