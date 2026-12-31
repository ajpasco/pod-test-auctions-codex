import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { expect, test } from "@playwright/test";
import { getExample, getExampleById, getSessionCsrf, signOut } from "../lib/api";
import { webSettings } from "../lib/env";

for (const role of ["visitor", "unconfirmed", "confirmed"]) {
  for (const width of [390, 1280]) {
    test(`${role} opens live Browse from home at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      if (role !== "visitor") {
        await page.goto("/sign-in");
        await page.getByLabel("Email").fill(`catalog-${role}@lotline.test`);
        await page.getByLabel("Password").fill("local-lotline-passphrase");
        await page.getByRole("button", { name: "Sign in", exact: true }).click();
        await expect(page).toHaveURL("/browse");
      }

      const nav = page.getByRole("navigation", { name: "Main navigation" });
      const lot = page.getByRole("article").getByRole("link", { name: "Leica M6 Classic" });
      const confirmation = page.getByRole("link", { name: "Email confirmation" });
      await page.goto("/browse");
      await expect(lot).toBeVisible();
      const href = await lot.getAttribute("href");
      await page.goto("/");
      await expect(page).toHaveURL("/browse");
      await expect(page.getByRole("heading", { name: "Browse", exact: true })).toBeVisible();
      await expect(page.getByRole("link", { name: "Live", exact: true })).toHaveAttribute("aria-current", "page");
      await expect(page.getByRole("region", { name: "Featured" }).getByRole("link", { name: "View auction" })).toBeVisible();
      await expect(lot).toHaveAttribute("href", href!);
      await expect(nav.getByRole("link", { name: role === "visitor" ? "Sign in" : "Account", exact: true })).toBeVisible();
      if (role === "unconfirmed") {
        await expect(page.getByRole("complementary")).toContainText("Confirm your email to bid or sell");
        await expect(confirmation).toBeVisible();
      } else {
        await expect(confirmation).toHaveCount(0);
      }
      await expect(page.getByRole("heading", { name: "Lotline", exact: true })).toHaveCount(0);
      await expect(page.getByText(/sample record/i)).toHaveCount(0);
      await expect(page.getByLabel("Record label")).toHaveCount(0);
      await expect(page.getByRole("button", { name: "About this example" })).toHaveCount(0);

      await page.getByText("Search, filter and sort", { exact: true }).click();
      await expect(page.getByLabel("Status")).toHaveValue("live");
      await expect(page.getByLabel("Sort")).toHaveValue("ending");
      await lot.click();
      await expect(page.getByRole("heading", { name: "Leica M6 Classic" })).toBeVisible();
      await expect(page.getByRole("heading", { name: "About this lot" })).toBeVisible();
      if (role !== "visitor") {
        await nav.getByRole("button", { name: "Sign out" }).click();
        await expect(nav.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
      }
    });
  }
}

test("web and API isolate the two seeded owners by record ID", async () => {
  const { appHost, apiHost } = webSettings();
  const sessions: string[] = [];
  try {
    for (const args of [[], ["reader@lotline.test"]]) {
      const { stdout } = await promisify(execFile)(".venv/bin/python", [
        "-m", "app.seed", "--session", ...args,
      ], { cwd: "../api" });
      sessions.push(`lotline_session=${stdout.trim()}`);
    }
    for (const origin of [appHost, apiHost]) {
      const [admin, reader] = sessions.map(Cookie => ({ origin, headers: { Cookie } }));
      await expect(getExample({ origin })).rejects.toMatchObject({ status: 401 });
      const first = await getExample(admin);
      const second = await getExample(reader);
      expect(first.title).toBe("Sample admin record");
      expect(second.title).toBe("Sample reader record");
      expect(first.id).not.toBe(second.id);
      await expect(getExampleById(first.id, admin)).resolves.toEqual(first);
      await expect(getExampleById(second.id, reader)).resolves.toEqual(second);
      await expect(getExampleById(first.id, reader)).rejects.toMatchObject({ status: 404 });
      await expect(getExampleById(second.id, admin)).rejects.toMatchObject({ status: 404 });
    }
  } finally {
    for (const Cookie of sessions) {
      const { csrf_token } = await getSessionCsrf({ origin: appHost, headers: { Cookie } });
      await signOut({ origin: appHost, headers: { Cookie, Origin: appHost, "X-CSRF-Token": csrf_token } });
    }
  }
});

test("the admin’s private record title stays off Browse from home at both widths", async ({ page, context }) => {
  const origin = webSettings().appHost;
  const { stdout } = await promisify(execFile)(".venv/bin/python", [
    "-m", "app.seed", "--session",
  ], { cwd: "../api" });
  const value = stdout.trim();
  const Cookie = `lotline_session=${value}`;
  try {
    await context.addCookies([{ name: "lotline_session", value, url: origin, httpOnly: true, sameSite: "Lax" }]);
    expect(await page.request.get("/api/example").then(response => response.json()))
      .toMatchObject({ title: "Sample admin record" });

    for (const width of [390, 1280]) {
      await page.setViewportSize({ width, height: 844 });
      await page.goto("/");
      await expect(page).toHaveURL("/browse");
      await expect(page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Admin" })).toBeVisible();
      await expect(page.getByRole("region", { name: "Featured" })).toBeVisible();
      await expect(page.getByText("Sample admin record")).toHaveCount(0);
    }
  } finally {
    const { csrf_token } = await getSessionCsrf({ origin, headers: { Cookie } });
    await signOut({ origin, headers: { Cookie, Origin: origin, "X-CSRF-Token": csrf_token } });
  }
});
