// Observe the locked workload without changing its traffic or thresholds.
import http from "k6/http";
export { options, watch, submit, teardown } from "./close-live.js";

const post = http.post;
http.post = function (url, body, params) {
  const response = post(url, body, params);
  if (params.tags.kind === "bid") {
    console.log(JSON.stringify([
      response.status,
      JSON.parse(body).maximum_cents,
      response.status === 200 ? response.json("receipt_code") : null,
    ]));
  }
  return response;
};
