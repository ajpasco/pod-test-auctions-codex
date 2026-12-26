// Observe the locked workload without changing its traffic or thresholds.
import http from "k6/http";
export { options, watch, submit, teardown } from "./close-live.js";

const origins = __ENV.API_HOST.split(",");
const post = http.post;
http.post = function (url, body, params) {
  const response = post(url, body, params);
  if (params.tags.kind === "bid") {
    console.log(JSON.stringify([
      response.status,
      JSON.parse(body).maximum_cents,
      response.status === 200 ? response.json("receipt_code") : null,
      origins.findIndex(origin => url.startsWith(origin + "/")),
      response.status === 422 && response.body.includes("Enter at least $"),
    ]));
  }
  return response;
};
