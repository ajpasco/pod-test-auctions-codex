const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const count = new Intl.NumberFormat("en-US");

export function formatUsd(cents: number): string {
  return usd.format(cents / 100);
}

export function formatCount(value: number): string {
  return count.format(value);
}

export function formatLocalTime(instant: string | Date, timeZone?: string): string {
  const parts = new Intl.DateTimeFormat("en-US", {
    month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
    hour12: true, timeZone, timeZoneName: "short",
  }).formatToParts(new Date(instant));
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find((item) => item.type === type)?.value;
  return `${part("month")} ${part("day")}, ${part("hour")}:${part("minute")} ${part("dayPeriod")} ${part("timeZoneName")}`;
}

export function formatCountdown(secondsRemaining: number): string {
  const seconds = Math.max(0, Math.floor(secondsRemaining));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor(seconds / 60);
  if (hours >= 24) return `${Math.floor(hours / 24)}d ${hours % 24}h`;
  if (hours >= 1) return `${hours}h ${minutes % 60}m`;
  return `${minutes}m ${seconds % 60}s`;
}

export function localDateInput(instant: string): string {
  const date = new Date(instant);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function usdInput(cents: number) {
  return (cents / 100).toFixed(2);
}

export function parseUsd(value: string) {
  if (!/^(?:[0-9]+(?:\.[0-9]{0,2})?|\.[0-9]{1,2})$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  return Number(whole + fraction.padEnd(2, "0"));
}

export function formatDeadline(instant: string, timeZone?: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
    second: "2-digit", timeZone, timeZoneName: "short",
  }).format(new Date(instant));
}

export function formatScheduledDuration(seconds: number | null, start: string, end: string) {
  // Older scheduled lots only carry the interval, before any live extensions.
  const duration = seconds ?? (Date.parse(end) - Date.parse(start)) / 1000;
  const days = duration / 86400;
  return days + (days === 1 ? " day" : " days");
}
