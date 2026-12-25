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
      await page.locator('[name=q]').fill("Leica");
      await page.getByRole("button",{name:"Search",exact:true}).click();
      await expect(page.locator("article")).toContainText("$2,875.00");
      await expect(page.locator("[aria-label=Featured]")).toHaveCount(0);
      await page.getByText("Leica M6 Classic").click();
      await expect(page.getByText("About this lot")).toBeVisible();
      const bid = page.getByRole("link",{name:"Bid",exact:true});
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
