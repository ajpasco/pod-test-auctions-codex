import assert from "node:assert/strict";
import test from "node:test";
import { formatUsd, formatCount, formatLocalTime, formatCountdown } from "../../web/lib/format.ts";

test("formats USD cents and counts with grouping", () => {
  assert.equal(formatUsd(123450), "$1,234.50");
  assert.equal(formatCount(1234), "1,234");
});

test("formats the same instant in the device's time zone", () => {
  const instant = "2026-12-21T00:05:00Z";
  assert.equal(formatLocalTime(instant, "America/New_York"), "Dec 20, 7:05 PM EST");
  assert.equal(formatLocalTime(instant, "America/Los_Angeles"), "Dec 20, 4:05 PM PST");
});

test("formats countdowns at the day and hour boundaries", () => {
  assert.equal(formatCountdown(187200), "2d 4h");
  assert.equal(formatCountdown(3600), "1h 0m");
  assert.equal(formatCountdown(3599.9), "59m 59s");
  assert.equal(formatCountdown(750), "12m 30s");
  assert.equal(formatCountdown(-1), "0m 0s");
});
