import http from "k6/http";
import { check } from "k6";

export const options = {
  iterations: 100,
  thresholds: { http_req_duration: ["p(95)<=1000"], checks: ["rate==1"] },
};

export default function () {
  const query = ["Leica", "manuals", "Portland", "1308", "Cameras", "Sampler", "absentword"][__ITER % 7];
  const response = http.get(`${__ENV.API_HOST}/api/catalog?q=${query}`);
  check(response, { results: r => r.status === 200 && (r.json("lots").length > 0) === (query !== "absentword") });
}
