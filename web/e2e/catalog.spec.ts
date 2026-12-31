import { expect, test } from "@playwright/test";

for (const role of ["visitor", "unconfirmed", "confirmed"]) {
  test(role + " can search and return through Scheduled", async ({ page }) => {
    if (role !== "visitor") {
      await page.goto("/sign-in");
      await page.getByLabel("Email").fill("catalog-" + role + "@lotline.test");
      await page.getByLabel("Password").fill("local-lotline-passphrase");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await expect(page).toHaveURL(/\/browse$/);
    }
    for (const width of [390, 1280]) {
      await page.setViewportSize({width,height:844});
      await page.goto("/browse");
      await expect(page.locator("main form")).toBeVisible();
      await expect(page.locator("article").first()).toBeVisible();
      if (role === "unconfirmed") await expect(page.getByText("Email confirmation")).toBeVisible();
      const disclosure = page.getByText("Search, filter and sort", { exact: true });
      await expect(disclosure).toBeVisible();
      await disclosure.click();
      await page.locator('[name=q]').fill("Leica");
      await page.getByRole("button",{name:"Search",exact:true}).click();
      await expect(page.locator("article")).toContainText("$2,875.00");
      await expect(page.locator("[aria-label=Featured]")).toHaveCount(0);
      await page.getByText("Leica M6 Classic").click();
      await expect(page.getByText("About this lot")).toBeVisible();
      const bid = page.getByRole("link",{name:role==="visitor"?"Sign in to bid":"Bid",exact:true});
      await expect(bid).toHaveAttribute("href",role==="visitor"?"/sign-in":role==="unconfirmed"?"/confirm?reason=action":"#bid");
      await page.goto("/browse?status=scheduled");
      await expect(page.locator("article")).toContainText("$1,150.00");
      await expect(page.locator("article time")).toContainText(/AM|PM/);
      await page.getByText("Danish Teak Lounge Chair").click();
      await expect(page.getByText(/Solid teak frame/)).toBeVisible();
      await page.getByText("Back to results").click();
      await expect(page).toHaveURL(/status=scheduled/);
      await page.getByText("Clear filters").click();
      await expect(page.locator("[aria-label=Featured]")).toBeVisible();
      await expect(page.getByRole("link",{name:role==="visitor"?"Sign in":"Account",exact:true})).toBeVisible();
    }
    await page.getByRole("link",{name:"Sell",exact:true}).click();
    await expect(page).toHaveURL(role==="visitor"?/sign-in/:role==="confirmed"?/sell$/:/confirm/);
  });
}

test("responsive gallery, countdown and featured controls", async ({page,request})=>{
  const {lots}=await (await request.get("/api/catalog")).json();
  const end=Date.parse(lots[0].ends_at);
  for(const [width,columns] of [[1440,4],[768,3],[390,2],[1280,4]]){
    await page.clock.setFixedTime(new Date(end-900000));
    await page.setViewportSize({width,height:844});
    await page.goto("/browse");
    const cards=page.locator("article");
    await expect(cards.nth(1)).toBeInViewport();
    expect(await cards.first().evaluate(el=>getComputedStyle(el.parentElement!).gridTemplateColumns.split(" ").length)).toBe(columns);
    const timer=cards.first().locator("time");
    await expect(timer).toHaveText("15m 0s");
    const color=await timer.evaluate(el=>getComputedStyle(el).color);
    await page.clock.setFixedTime(new Date(end-899000));
    await expect(timer).toContainText("Ending soon");
    expect(await timer.evaluate(el=>getComputedStyle(el).color)).not.toBe(color);
    const feature=page.locator("[aria-label=Featured]");
    await feature.getByLabel("Next featured").click();
    await expect(feature).toContainText("Rolex");
    await feature.getByLabel("Previous featured").click();
    await expect(feature).toContainText("Porsche");
    await cards.first().locator("a").click();
    await expect(page.getByText(/Guards Red paint/)).toBeVisible();
  }
});

test("guidance, retained errors, empty results, closed and unavailable",async({page})=>{
  await page.goto("/browse");
  const form=page.locator("main form");
  await expect(form).toContainText("100 characters");
  await expect(form).toContainText(/nonnegative.*two decimal places.*minimum.*maximum/i);
  for(const minimum of ["-1","1.001","3"]){
    await page.goto("/browse?q="+"x".repeat(101)+"&minimum="+minimum+"&maximum=2&status=closed&category=Cameras");
    await expect(page.locator("[name=minimum]")).toHaveValue(minimum);
    await expect(page.locator("[name=q]")).toHaveValue("x".repeat(101));
    await expect(form).toContainText("Enter up to 100 characters.");
    await expect(form).toContainText("Enter a valid price range");
  }
  await page.getByText("Clear filters").click();
  await expect(page).toHaveURL(/\/browse$/);
  await page.goto("/browse?q=nothinghere");
  await expect(page.getByText("No auctions match. Try fewer words or another category.")).toBeVisible();
  await page.goto("/browse?status=closed");
  await expect(page.locator("[aria-label=Featured]")).toHaveCount(0);
  await page.getByText("Technics SL-1200 MK2").click();
  await page.getByText("Verify result").click();
  await expect(page.getByText(/Technics/).first()).toBeVisible();
  await page.getByRole("link",{name:"Live",exact:true}).click();
  await expect(page.locator("[aria-label=Featured]")).toBeVisible();
  await page.goto("/lots/missing");
  await expect(page.getByText(/unavailable/i)).toBeVisible();
});

for (const width of [1280, 390]) {
  test("featured layout, timed cards and keyboard filters at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/browse");
    const hero = page.getByRole("region", { name: "Featured" });
    const photo = (await hero.getByRole("img").boundingBox())!;
    const title = (await hero.getByRole("heading").boundingBox())!;
    const frame = (await hero.boundingBox())!;
    if (width === 390) {
      expect(photo.y + photo.height).toBeLessThanOrEqual(title.y);
      expect(photo.width).toBeCloseTo(frame.width, 0);
      expect(photo.width / photo.height).toBeCloseTo(2.5, 1);
    } else {
      expect(photo.x).toBeGreaterThanOrEqual(title.x + title.width);
      expect(photo.width / frame.width).toBeCloseTo(0.52, 2);
    }
    const cards = page.getByRole("article");
    const ordinary = cards.nth(1);
    await expect(ordinary.getByRole("img")).toBeInViewport();
    await expect(cards.first().locator("time")).toContainText("Ending soon");
    for (const card of [cards.first(), ordinary]) {
      const art = (await card.getByRole("img").boundingBox())!;
      const time = (await card.locator("time").boundingBox())!;
      if (width === 390 && card !== ordinary) {
        expect(time.y).toBeGreaterThanOrEqual(art.y + art.height);
      } else {
        expect(time.x - art.x).toBeCloseTo(8, 0);
        expect(art.y + art.height - time.y - time.height).toBeCloseTo(8, 0);
      }
    }
    const summary = page.getByText("Search, filter and sort", { exact: true });
    const minimum = page.getByLabel("Minimum price");
    const maximum = page.getByLabel("Maximum price");
    await expect(maximum).toBeHidden();
    await summary.press("Enter");
    for (const input of [minimum, maximum]) {
      await expect(input).toBeInViewport({ ratio: 1 });
      await expect(input).toHaveAccessibleDescription(/nonnegative.*two decimal places/i);
    }
    await page.getByLabel("Category").selectOption("Cameras");
    await minimum.fill("2500.01");
    await maximum.fill("2500");
    await maximum.press("Enter");
    await expect(page.getByText(/Enter a valid price range/)).toBeVisible();
    await expect(minimum).toHaveValue("2500.01");
    await minimum.fill("2500");
    await maximum.fill("2600");
    await maximum.press("Enter");
    await expect(cards).toHaveCount(1);
    await expect(cards).toContainText("Hasselblad 500C/M");
    await expect(hero).toHaveCount(0);
    await page.getByText("Clear filters").click();
    await expect(hero).toBeVisible();
    await summary.press("Space");
    await expect(maximum).toHaveValue("");
    await page.keyboard.press("Escape");
    await expect(maximum).toBeHidden();
    await expect(summary).toBeFocused();
  });

  test("featured watch follows the selected lot and its regular card at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page).toHaveURL(/\/browse$/);
    const hero = page.getByRole("region", { name: "Featured" });
    const heart = hero.getByRole("button", { name: /watch .*Porsche/i });
    const card = page.locator("article").getByRole("button", { name: /watch .*Porsche/i });
    await expect(heart).toHaveAttribute("aria-pressed", "false");
    const view = (await hero.getByRole("link", { name: "View auction" }).boundingBox())!;
    const box = (await heart.boundingBox())!;
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.height).toBeGreaterThanOrEqual(44);
    expect(box.x - view.x - view.width).toBeGreaterThanOrEqual(8);
    expect(box.y).toBeCloseTo(view.y, 0);
    await expect(page.locator("article").nth(1).getByRole("img")).toBeInViewport();
    await heart.press("Space");
    await expect(heart).toHaveAttribute("aria-pressed", "true");
    await expect(card).toHaveAttribute("aria-pressed", "true");
    await hero.getByLabel("Next featured").press("Enter");
    await expect(hero.getByRole("button", { name: /Watch Rolex/ })).toHaveAttribute("aria-pressed", "false");
    await page.goto("/watchlist");
    await expect(page.locator("article")).toContainText("Porsche");
    await page.goto("/browse");
    await expect(heart).toHaveAttribute("aria-pressed", "true");
    await heart.press("Enter");
    await expect(card).toHaveAttribute("aria-pressed", "false");
    await card.press("Enter");
    await expect(heart).toHaveAttribute("aria-pressed", "true");
    await heart.click();
    await expect(card).toHaveAttribute("aria-pressed", "false");
    await page.goto("/watchlist");
    await expect(page.getByText(/No saved lots yet/)).toBeVisible();
  });
}

test("featured visitor sign-in and live bidder controls fit on phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/browse");
  const hero = page.getByRole("region", { name: "Featured" });
  const heart = hero.getByRole("button", { name: /Watch .*Porsche/ });
  await expect(heart).toBeVisible();
  await heart.click();
  await expect(page).toHaveURL(/\/sign-in/);
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/browse$/);
  await hero.getByRole("link", { name: "View auction" }).click();
  await expect(page.getByRole("heading", { name: "About this lot" })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Porsche/ })).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  await expect(page.getByRole("img", { name: /Porsche/ })).toBeInViewport({ ratio: 1 });
  await expect(page.getByLabel("Your maximum (USD)")).toBeInViewport({ ratio: 1 });
  await expect(page.getByRole("button", { name: "Review bid" })).toBeInViewport({ ratio: 1 });
});

test("Sort aligns with the desktop catalog and phone price help stays by the bounds", async ({ page }) => {
  await page.goto("/browse");
  await page.locator("main summary").press("Enter");
  await page.setViewportSize({ width: 1280, height: 844 });
  const sort = (await page.getByRole("combobox", { name: "Sort" }).boundingBox())!;
  const catalog = (await page.getByRole("region", { name: "Featured" }).boundingBox())!;
  expect.soft(sort.x + sort.width).toBeCloseTo(catalog.x + catalog.width, 0);
  expect.soft(sort.y).toBeCloseTo((await page.getByLabel("Minimum price").boundingBox())!.y, 0);

  await page.setViewportSize({ width: 390, height: 844 });
  const guidance = (await page.getByText(/minimum must not exceed maximum/i).boundingBox())!;
  const status = (await page.getByLabel("Status").boundingBox())!;
  expect(guidance.y + guidance.height).toBeLessThan(status.y);
  for (const field of ["Minimum price", "Maximum price"]) {
    const input = (await page.getByLabel(field).boundingBox())!;
    expect(guidance.y).toBeGreaterThanOrEqual(input.y + input.height);
    expect(guidance.y - input.y - input.height).toBeLessThanOrEqual(16);
  }
});

test("a full length featured title leaves a different phone lot reachable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/browse$/);

  // Exercise the largest allowed heading without changing the shared catalog fixture.
  const title = "W".repeat(80);
  // Chromium can block the local socket on a fulfilled document. Keep the
  // live read enabled and give it the same title as the initial HTML.
  await page.context().grantPermissions(["local-network-access"], { origin: new URL(page.url()).origin });
  const href = await page.getByRole("link", { name: "1989 Porsche 911 Turbo" }).getAttribute("href");
  const id = new URL(href!, page.url()).pathname.split("/").pop();
  const live = "/api/auctions/" + id + "/live";
  const lot = await (await page.request.get(live)).json();
  await page.route("**" + live, route => route.fulfill({ json: { ...lot, title } }));
  await page.route("**/browse", async route => {
    const response = await route.fetch();
    await route.fulfill({ response, body: (await response.text()).replaceAll("1989 Porsche 911 Turbo", title) });
  });
  await Promise.all([page.waitForResponse("**" + live), page.reload()]);
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  const other = page.getByRole("article").getByRole("link", { name: /Rolex/ });
  const box = (await other.boundingBox())!;
  expect(box.y + 44).toBeLessThanOrEqual(844);
  await page.mouse.click(box.x + 24, box.y + 24);
  await expect(page.getByRole("heading", { name: /Rolex/ })).toBeVisible();
});

for (const width of [1280, 390]) {
  test("failed featured save survives cycling and retries only its lot at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page).toHaveURL(/\/browse$/);
    const hero = page.getByRole("region", { name: "Featured" });
    const porsche = hero.getByRole("button", { name: /watch .*Porsche/i });
    const card = page.getByRole("article").getByRole("button", { name: /watch .*Porsche/i });
    await page.route("**/api/watchlist/*", async route => {
      await hero.getByRole("heading", { name: /Rolex/ }).waitFor();
      await route.fulfill({ status: 503 });
    }, { times: 1 });
    const started = page.waitForRequest("**/api/watchlist/*");
    const failed = page.waitForResponse("**/api/watchlist/*");
    await porsche.press("Space");
    await started;
    await expect(porsche).toBeDisabled();
    await hero.getByLabel("Next featured").press("Enter");
    await failed;
    await expect(hero.getByRole("button", { name: /Watch Rolex/ })).toBeEnabled();
    await expect(hero.getByRole("alert")).toHaveCount(0);
    await hero.getByLabel("Previous featured").press("Enter");
    await expect(hero.getByRole("alert")).toHaveText("That didn’t go through. Try again.");
    await expect(card).toHaveAttribute("aria-pressed", "false");
    await porsche.press("Enter");
    await expect(card).toHaveAttribute("aria-pressed", "true");
    await expect(hero.getByRole("alert")).toHaveCount(0);
    await expect(page.getByRole("article").getByRole("button", { name: /Watch Rolex/ }))
      .toHaveAttribute("aria-pressed", "false");
    await porsche.press("Enter");
    await expect(card).toHaveAttribute("aria-pressed", "false");
  });
}

for (const width of [1280, 390]) {
  test("one-hour checkbox shares the Ending soon filter at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/browse");
    await page.locator("main summary").press("Enter");
    const hour = page.getByRole("checkbox", { name: "Ends within one hour" });
    const status = page.getByLabel("Status");
    const search = page.getByRole("button", { name: "Search", exact: true });
    await expect(hour).toBeVisible();
    await expect(hour).not.toBeChecked();
    await page.getByLabel("Category").selectOption("Cameras");
    await page.getByLabel("Sort").selectOption("highest");
    await hour.press("Space");
    await expect(hour).toBeChecked();
    await expect(status).toHaveValue("ending");
    await search.click();
    await expect(page).toHaveURL(/status=ending/);
    await expect(hour).toBeChecked();
    await expect(page.getByLabel("Sort")).toHaveValue("highest");
    await expect(page.getByRole("article")).toHaveCount(1);
    await expect(page.getByRole("article")).toContainText("Hasselblad");
    await hour.uncheck();
    await expect(status).toHaveValue("live");
    await page.locator("[name=q]").fill("Nikon");
    await search.click();
    await expect(page.getByRole("article")).toContainText("Nikon");
    await status.selectOption("ending");
    await expect(hour).toBeChecked();
    await search.click();
    await expect(page.getByText(/No auctions match/)).toBeVisible();
    await expect(page.locator("[name=q]")).toHaveValue("Nikon");
    await status.selectOption("scheduled");
    await expect(hour).not.toBeChecked();
    await page.getByText("Clear filters").click();
    await expect(page.getByRole("region", { name: "Featured" })).toBeVisible();
    await page.locator("main summary").press("Enter");
    await expect(hour).not.toBeChecked();
    await expect(status).toHaveValue("live");
  });

  test("ordinary save clears only the matching featured retry at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page).toHaveURL(/\/browse$/);
    const hero = page.getByRole("region", { name: "Featured" });
    const heart = hero.getByRole("button", { name: /watch .*Porsche/i });
    const card = page.getByRole("article").getByRole("button", { name: /watch .*Porsche/i });
    const failure = hero.getByRole("alert");
    await expect(heart).toHaveAttribute("aria-pressed", "false");
    await page.route("**/api/watchlist/*", route => route.fulfill({ status: 503 }), { times: 2 });
    await heart.press("Enter");
    await expect(failure).toContainText("Try again");
    await hero.getByLabel("Next featured").click();
    await hero.getByRole("button", { name: /Watch Rolex/ }).click();
    await expect(failure).toContainText("Try again");
    await hero.getByLabel("Previous featured").click();
    await expect(failure).toContainText("Try again");
    await card.click();
    await expect(card).toHaveAttribute("aria-pressed", "true");
    await expect(heart).toHaveAccessibleName(/^Unwatch .*Porsche/);
    await expect.soft(failure).toHaveCount(0);
    await hero.getByLabel("Next featured").click();
    await expect(failure).toContainText("Try again");
    await page.goto("/watchlist");
    await expect(page.getByRole("article")).toContainText("Porsche");
    await page.getByRole("button", { name: /Unwatch .*Porsche/ }).click();
    await expect(page.getByText(/No saved lots yet/)).toBeVisible();
  });

  test("watch controls follow a read-only account transition at " + width, async ({ page, context }) => {
    await page.setViewportSize({ width, height: 844 });
    const writes: string[] = [];
    await context.route("**/api/watchlist/*", route => {
      writes.push(route.request().method());
      return route.abort();
    });
    const signIn = async (tab: typeof page, account: string) => {
      await tab.goto("/sign-in");
      await tab.getByLabel("Email").fill(account + "@lotline.test");
      await tab.getByLabel("Password").fill("local-lotline-passphrase");
      await tab.getByRole("button", { name: "Sign in", exact: true }).click();
      await expect(tab).toHaveURL(/\/browse$/);
    };
    await signIn(page, "watcher");
    const saved = page.getByRole("button", { name: /watch Hasselblad/i });
    await expect(saved).toHaveAttribute("aria-pressed", "true");
    const other = await context.newPage();
    await other.goto("/browse");
    await other.getByRole("button", { name: "Sign out" }).click();
    await expect(other.getByRole("link", { name: "Sign in", exact: true })).toBeVisible();
    await signIn(other, "catalog-unconfirmed");
    await expect(other.getByRole("button", { name: /Watch Hasselblad/ })).toBeVisible();
    await page.bringToFront();
    await expect(saved).toHaveAttribute("aria-pressed", "false");
    await expect(page.getByText("Email confirmation")).toBeVisible();
    await expect(saved).toHaveAccessibleName(/^Watch Hasselblad/);
    const hero = page.getByRole("region", { name: "Featured" });
    await expect(hero.getByRole("button", { name: /Watch .*Porsche/ })).toHaveAttribute("aria-pressed", "false");
    expect(writes).toEqual([]);
  });
}
