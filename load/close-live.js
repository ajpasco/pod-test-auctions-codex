// Run after the local live load fixture. See README for isolation and credentials.
import { sleep } from "k6";
import { check } from "k6";
import { SharedArray } from "k6/data";
import exec from "k6/execution";
import http from "k6/http";
import ws from "k6/ws";
import { Counter, Trend } from "k6/metrics";

const data = new SharedArray("local lot", () =>
  JSON.parse(open(__ENV.LIVE_FIXTURE)),
);
const lot = data[0];
const origins = __ENV.API_HOST.split(",");
const viewers = new Counter("caught_up");
const bids = new Counter("accepted");
const publicDelay = new Trend("public_ms", true);
const privateDelay = new Trend("private_ms", true);
const seconds = Number(__ENV.SECONDS_LIVE || 60);
const total = 50 * seconds;

export const options = {
  scenarios: {
    audience: {
      executor: "per-vu-iterations",
      vus: 1000,
      iterations: 1,
      exec: "watch",
      maxDuration: seconds + 30 + "s",
    },
    submit: {
      executor: "constant-arrival-rate",
      rate: 50,
      timeUnit: "1s",
      duration: seconds + "s",
      startTime: "8s",
      preAllocatedVUs: 40,
      exec: "submit",
    },
  },
  thresholds: {
    checks: ["rate==1"],
    dropped_iterations: ["count==0"],
    caught_up: ["count==1000"],
    accepted: ["count==" + total],
    public_ms: ["max<=1000"],
    private_ms: ["max<=1000"],
    "http_req_duration{kind:bid}": ["p(95)<=500"],
  },
};

function headers(account) {
  return {
    Origin: __ENV.APP_HOST,
    Cookie: "lotline_session=" + account.session,
    "X-CSRF-Token": account.csrf,
    "Content-Type": "application/json",
  };
}

export function submit() {
  const n = exec.scenario.iterationInTest;
  if (n >= total) return;
  const account = data[1 + (n % (data.length - 1))];
  const result = http.post(
    origins[n % origins.length] + "/api/auctions/" + lot + "/bids",
    JSON.stringify({
      maximum_cents: 100000 + n * 5000,
      client_token: crypto.randomUUID(),
    }),
    { headers: headers(account), tags: { kind: "bid" } },
  );
  if (
    check(result, {
      accepted: (r) => r.status === 200 && !!r.json("receipt_code"),
    })
  )
    bids.add(1);
}

export function watch() {
  // Establish all 1,000 connections during the eight-second warmup.
  sleep(__VU * 0.004);
  const bidder = Math.ceil(__VU / 100);
  const origin = origins[__VU % origins.length];
  const url = origin.replace(/^http/, "ws") + "/ws/auctions/" + lot;
  let initial = true;
  let last = 0,
    priorTime = 0,
    readAt = 0;
  const result = ws.connect(
    url,
    { headers: { Origin: __ENV.APP_HOST } },
    (socket) => {
      socket.on("message", (message) => {
        const frame = JSON.parse(message);
        const count = frame.bid_count;
        check(frame, {
          public: (f) =>
            Object.keys(f).length === 3 &&
            f.current_price_cents >= 10000 &&
            count >= last,
        });
        if (initial) {
          check(frame, { subscribedBeforeBidding: (f) => f.bid_count === 0 });
          initial = false;
        }
        if (!count) return;
        // Every acceptance extends this fixture. Bound skipped intermediate frames
        // by the acceptance time of the previous frame, before its commit.
        const acceptedAt = Date.parse(frame.ends_at) - 120000;
        const since = count === last + 1 ? acceptedAt : priorTime;
        publicDelay.add(Date.now() - since);
        last = count;
        priorTime = acceptedAt;
        if (
          __VU % 100 === 1 &&
          count >= bidder + 5 &&
          (Date.now() - readAt >= 200 || count === total)
        ) {
          readAt = Date.now();
          const position = http.get(
            origin + "/api/auctions/" + lot + "/position",
            { headers: headers(data[bidder]) },
          );
          check(position, {
            position: (r) =>
              r.status === 200 &&
              r.json("bid_count") >= count &&
              ["Leading", "Outbid"].includes(r.json("position")),
          });
          privateDelay.add(Date.now() - since);
        }
        if (count === total) socket.close();
      });
      socket.setTimeout(() => socket.close(), (seconds + 14) * 1000);
    },
  );
  if (
    check(result, { complete: (r) => r && r.status === 101 && last === total })
  )
    viewers.add(1);
}

export function teardown() {
  const result = http.get(origins[0] + "/api/auctions/" + lot);
  check(result, { persisted: (r) => r.json("bid_count") === total });
}
