type Reader = (name: string) => string | undefined;
const environment: Reader = (name) => process.env[name];
const placeholder = /example|placeholder|replace.?me|changeme|your[-_]/i;

function required(read: Reader, name: string): string {
  const value = read(name)?.trim();
  if (!value || placeholder.test(value)) throw new Error(`Invalid or missing ${name}`);
  return value;
}

function email(read: Reader, name: string): string {
  const value = required(read, name);
  const [local, domain, extra] = value.split("@");
  const validLocal = /^[a-z\d!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z\d!#$%&'*+/=?^_`{|}~-]+)*$/i;
  const validDomain = /^[a-z\d](?:[a-z\d-]{0,61}[a-z\d])?(?:\.[a-z\d](?:[a-z\d-]{0,61}[a-z\d])?)+$/i;
  if (!domain || extra !== undefined || local.length > 64 || value.length > 254
      || !validLocal.test(local) || !validDomain.test(domain)
      || /\.(test|local|invalid)$/i.test(domain)) {
    throw new Error(`Invalid or missing ${name}`);
  }
  return value;
}

function httpsUrl(read: Reader, name: string, kind: "origin" | "url" | "dsn"): string {
  const value = required(read, name);
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || !url.hostname.includes(".")
        || /\.(test|local|invalid)$/i.test(url.hostname) || url.search || url.hash || url.password
        || (kind === "dsn" ? !url.username || !/^\/\d+$/.test(url.pathname) : !!url.username)
        || (kind === "origin" && url.pathname !== "/")) {
      throw new Error();
    }
  } catch {
    throw new Error(`Invalid or missing ${name}`);
  }
  return value.replace(/\/$/, "");
}

export function webSettings(read: Reader = environment) {
  const mode = read("APP_ENV");
  if (mode === undefined || !["development", "test", "production"].includes(mode)) {
    throw new Error("Invalid APP_ENV");
  }
  if (mode !== "production") {
    return {
      production: false,
      appHost: read("APP_HOST") ?? "http://127.0.0.1:3000",
      apiHost: read("API_HOST") ?? "http://127.0.0.1:8000",
      supportEmail: read("SUPPORT_EMAIL"),
      alertEmail: undefined,
      sentryDsn: undefined,
      uploadOrigin: read("API_HOST") ?? "http://127.0.0.1:8000",
      publicImageUrl: (read("API_HOST") ?? "http://127.0.0.1:8000") + "/api/local-media/public",
    };
  }
  return {
    production: true,
    get uploadOrigin() {
      const account = required(read, "R2_ACCOUNT_ID");
      if (!/^[a-f0-9]{32}$/i.test(account)) throw new Error("Invalid R2_ACCOUNT_ID");
      return `https://${account}.r2.cloudflarestorage.com`;
    },
    alertEmail: email(read, "SENTRY_ALERT_EMAIL"),
    appHost: httpsUrl(read, "APP_HOST", "origin"),
    apiHost: httpsUrl(read, "API_HOST", "origin"),
    supportEmail: email(read, "SUPPORT_EMAIL"),
    sentryDsn: httpsUrl(read, "SENTRY_DSN_WEB", "dsn"),
    publicImageUrl: httpsUrl(read, "R2_PUBLIC_BASE_URL", "url"),
  };
}

export function buildSha(): string {
  const sha = process.env.LOTLINE_BUILT_SHA ?? environment("BUILD_SHA");
  if (sha && /^[a-f\d]{40}$/.test(sha)) return sha;
  if (environment("APP_ENV") === "production") throw new Error("Invalid or missing BUILD_SHA");
  return "development";
}

export function playwrightBrowser(): "chromium" {
  const browser = environment("PLAYWRIGHT_BROWSER") ?? "chromium";
  if (browser !== "chromium") throw new Error("PLAYWRIGHT_BROWSER must be chromium");
  return browser;
}

export function baselineSession(): string {
  const session = environment("BASELINE_SESSION");
  if (!session) throw new Error("A seeded baseline session is required for E2E");
  return session;
}

export function nextDevelopment(): boolean {
  return environment("NODE_ENV") === "development";
}
