# Draft PR #68 hosted regression failures · 25 December 2026

Both test jobs stopped in the 50-account CSRF setup of `test_final_second`, before bid submission. The changes between the two revisions are PRD attribution only. Keep both attempts under the existing [BUG-272](../../stories/BUG-272.md). The sanitized logs do not establish a root cause.

## 8a3f9bd

[GitHub test job](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51845248613/job/160285086936) on `8a3f9bdacf2166adc32d9ff06853d928603a7cea` returned 2 logged HTTP 503s during setup, with durations 3148, 3252 ms.

```text
await asyncio.gather(*(csrf(client) for client in clients))
response = await client.get("/api/session/csrf")
assert response.status_code == 200
503 == 200
FAILED tests/test_bid_races.py::test_final_second
1 failed, 278 passed in 196.60s (0:03:16)
```

## fccc50e

[GitHub test job](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51845794593/job/160286854385) on `fccc50eeb6be17c5b4b311881875cfc291f120dc` returned 5 logged HTTP 503s during setup, with durations 3267, 3267, 3267, 3361, 3379 ms.

```text
await asyncio.gather(*(csrf(client) for client in clients))
response = await client.get("/api/session/csrf")
assert response.status_code == 200
503 == 200
FAILED tests/test_bid_races.py::test_final_second
1 failed, 278 passed in 206.59s (0:03:26)
```

## Exact-head retry

[Attempt 2](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51845794593/attempts/2) passed at `fccc50e`. The test job completed in seven minutes, and all five GitHub checks are green. Both original setup failures remain recorded under BUG-272.
