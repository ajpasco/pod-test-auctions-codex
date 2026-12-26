import { expect, test } from "@playwright/test";
import { webSettings } from "../lib/env";

test.use({viewport:{width:390,height:844},timezoneId:"UTC"});

for (const scheduled of [false,true]) {
  test("correct, preview and publish "+(scheduled?"Scheduled":"Live"),async({page})=>{
    await page.goto("/sign-in");
    await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
    await page.getByLabel("Password").fill("local-lotline-passphrase");
    await page.getByRole("button",{name:"Sign in",exact:true}).click();
    await page.waitForURL("**/browse");
    const response=await page.goto("/sell");
    const policy=response!.headers()["content-security-policy"];
    const preview=page.getByRole("button",{name:"Preview listing"});
    await expect(preview).toBeInViewport();
    const field=(name:string)=>page.locator('[name="'+name+'"]');
    const files=await page.evaluate(()=>["red","blue"].map(color=>{
      const canvas=document.createElement("canvas");
      const ctx=canvas.getContext("2d")!;
      ctx.fillStyle=color;
      ctx.fillRect(0,0,300,150);
      return canvas.toDataURL().split(",")[1];
    }));
    await field("photos").setInputFiles(files.map((data,i)=>({name:i+".png",mimeType:"image/png",buffer:Buffer.from(data,"base64")})));
    await field("description").fill("Linen upholstery");
    await field("category").selectOption("Design");
    await field("price").fill("123.45");
    await field("duration").selectOption("5");
    const start=new Date(Date.now()+86400000).toISOString().slice(0,16);
    const revised=new Date(Date.now()+172800000).toISOString().slice(0,16);
    if(scheduled){
      await field("location").fill("Seattle");
      await field("start").selectOption("scheduled");
      await field("startTime").fill(start);
    }
    await preview.click();
    await expect(page.getByText("Enter a title up to 80 characters",{exact:true})).toBeVisible();
    await expect(preview).toBeInViewport();
    await expect(page.locator("main")).toContainText(/0.png.*1.png.*no need to reselect/i);
    await field("title").fill("Oak armchair");
    const upload=page.waitForResponse(r=>r.request().method()==="PUT");
    await preview.click();
    expect((await upload).ok()).toBeTruthy();
    expect(policy.split("; ").find(x=>x.startsWith("connect-src"))).toEqual("connect-src 'self' "+webSettings().apiHost);
    const edit=page.getByRole("button",{name:"Edit listing"});
    await expect(edit).toBeVisible({timeout:10000});
    await edit.click();
    await expect(field("title")).toHaveValue("Oak armchair");
    if(scheduled){
      await expect(field("startTime")).toHaveValue(start);
      await field("startTime").fill(revised);
    }
    await preview.click();
    const check=async()=>{
      const main=page.locator("main");
      for(const value of ["Oak armchair","Linen upholstery","Design","$123.45","5 days"]) await expect(main).toContainText(value);
      if(scheduled){
        await expect(main).toContainText("Seattle");
        await expect(main.locator('time[datetime^="'+revised+'"]').first()).toBeVisible();
      }else await expect(main).not.toContainText("Location");
      await expect(main.locator("img")).toHaveCount(2);
      await expect.poll(()=>main.locator("img").evaluateAll(images=>images.map(i=>{
        const img=i as HTMLImageElement;
        if(!img.naturalWidth)return 0;
        const ctx=document.createElement("canvas").getContext("2d")!;
        ctx.drawImage(img,0,0);
        const [r,,b]=ctx.getImageData(0,0,1,1).data;
        return Math.sign(r-b);
      }))).toEqual([1,-1]);
    };
    await expect(edit).toBeVisible({timeout:10000});
    await check();
    await page.getByRole("button",{name:/Publish/}).click();
    await expect(page.locator("main")).toContainText(scheduled?"Scheduled":"Live",{timeout:10000});
    await page.getByText("View public listing").click();
    await expect(page).toHaveURL(/\/lots\//);
    await expect(page.locator("main")).toContainText(scheduled?/scheduled/i:/live/i);
    await check();
    await expect(page.locator("main a[href*='seller-listings/']")).toHaveAttribute("href","/seller-listings/"+page.url().split("/").pop());
  });
}

test("unconfirmed member cannot create drafts",async({page})=>{
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-unconfirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await page.waitForURL("**/browse");
  const csrf=await page.request.get("/api/session/csrf");
  const response=await page.request.post("/api/listings",{
    data:{}, headers:{Origin:webSettings().appHost,"X-CSRF-Token":(await csrf.json()).csrf_token}
  });
  expect(response.status()).toBe(403);
});

async function openListing(page: import("@playwright/test").Page) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL("**/browse");
  await page.goto("/sell");
  return {
    field: (name: string) => page.locator('[name="' + name + '"]'),
    preview: page.getByRole("button", { name: "Preview listing" }),
  };
}

test("phone Preview leaves price guidance and invalid photo controls clear", async ({ page }) => {
  const { field, preview } = await openListing(page);
  async function clearOfPreview(name: string) {
    const label = field(name).locator("..");
    await expect(preview).toBeInViewport({ ratio: 1 });
    await expect(label).toBeInViewport({ ratio: 1 });
    const box = (await label.boundingBox())!;
    expect(box.y + box.height).toBeLessThanOrEqual((await preview.boundingBox())!.y);
    await field(name).click({ trial: true });
  }
  await expect(field("price").locator("..")).toContainText("Required · $1.00–$10,000.00 in USD");
  await clearOfPreview("price");
  await field("title").fill("Print");
  await field("description").fill("Framed");
  await field("category").selectOption("Art");
  await field("price").fill("50");
  await field("photos").setInputFiles({
    name: "print.txt", mimeType: "text/plain", buffer: Buffer.from("invalid"),
  });
  await preview.press("Enter");
  await expect(field("photos")).toHaveAccessibleDescription(/Add 1–8 JPEG/);
  await expect(field("photos")).toBeFocused();
  await clearOfPreview("photos");
  await page.keyboard.press("Tab");
  await expect(field("price")).toBeFocused();
  await clearOfPreview("price");
  await field("start").selectOption("scheduled");
  await field("startTime").focus();
  await clearOfPreview("startTime");
});

for (const width of [390, 1280]) {
  test("scheduled correction and aligned publication details at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const { field, preview } = await openListing(page);
    const main = page.locator("main");
    const heading = main.getByRole("heading", { level: 1 });
    const inset = width === 390 ? 16 : 69;
    expect(Math.round((await heading.boundingBox())!.x)).toBe(inset);
    expect(Math.round((await main.locator("form").boundingBox())!.width)).toBe(width === 390 ? 358 : 970);
    await field("description").fill("Teak frame");
    await field("category").selectOption("Design");
    await field("price").fill("1150.00");
    await field("start").selectOption("scheduled");
    const time = new Date(Date.now() + 86400000).toISOString().slice(0, 16);
    await field("startTime").fill(time);
    const data = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
    await field("photos").setInputFiles({
      name: "chair.png", mimeType: "image/png", buffer: Buffer.from(data, "base64"),
    });
    await preview.press("Enter");
    await expect(heading).toHaveText("Listing validation");
    await expect(field("title")).toBeFocused();
    await expect(field("title")).toHaveAttribute("aria-invalid", "true");
    await expect(field("title")).toHaveAccessibleDescription(/Enter a title up to 80 characters/);
    await expect(field("photos")).toHaveAccessibleDescription(/chair.png.*no need to reselect/i);
    await expect(field("startTime")).toHaveValue(time);
    const title = "Danish Teak Lounge Chair";
    await field("title").fill(title);
    await expect(field("title")).not.toHaveAttribute("aria-invalid", "true");
    await preview.press("Enter");
    await expect(heading).toHaveText("Preview scheduled listing", { timeout: 12000 });
    await expect(main.locator("img")).toHaveCount(1);
    await main.getByRole("button", { name: "Publish scheduled listing" }).press("Enter");
    await expect(heading).toHaveText("Scheduled listing published", { timeout: 12000 });
    expect(Math.round((await heading.boundingBox())!.x)).toBe(inset);
    const notice = main.getByRole("status");
    await expect(notice).toContainText(title);
    await expect(notice).toHaveCSS("padding", "12px 16px");
    await expect(main.locator("dt")).toHaveText(["Status", "Bidding opens"]);
    const values = main.locator("dd");
    await expect(values.first()).toHaveText("Scheduled");
    await expect(values.last().locator("time")).toHaveAttribute("datetime", new RegExp("^" + time));
    const x = (await values.first().boundingBox())!.x;
    expect(x).toBe((await values.last().boundingBox())!.x);
    expect(x).toBeCloseTo(width / 2 + 4, 0);
    await expect(values.last()).toHaveCSS("text-align", "left");
    const listings = main.getByRole("link", { name: "View your listings" });
    await expect(listings).toHaveCSS("background-color", "rgb(244, 66, 35)");
    const link = main.getByRole("link", { name: "View public listing" });
    const href = await link.getAttribute("href");
    await expect(main.getByRole("link", { name: "Manage listing" })).toHaveAttribute(
      "href", href!.replace("/lots/", "/seller-listings/"),
    );
    await link.press("Enter");
    await expect(page).toHaveURL(href!);
    await expect(main).toContainText(title);
    await expect(main.locator("img")).toHaveJSProperty("complete", true);
    await expect(main.locator("img")).not.toHaveJSProperty("naturalWidth", 0);
  });
}

test("phone photo picker keeps its position in the draft and title correction", async ({ page }) => {
  const { field, preview } = await openListing(page);
  const picker = field("photos");
  async function checkPicker(top: number) {
    await page.evaluate(() => document.fonts.ready);
    const box = (await picker.boundingBox())!;
    expect.soft(Math.abs(box.y - top)).toBeLessThan(4);
    await expect(picker).toBeInViewport({ ratio: 1 });
    expect(box.y + box.height).toBeLessThanOrEqual((await preview.boundingBox())!.y - 8);
    const price = field("price");
    const amount = (await price.boundingBox())!;
    expect.soft(amount.x).toBe(box.x);
    expect.soft(amount.width).toBe(box.width);
    await price.locator("..").scrollIntoViewIfNeeded();
    await expect(price.locator("..")).toBeInViewport({ ratio: 1 });
    await expect(preview).toBeInViewport({ ratio: 1 });
    const label = (await price.locator("..").boundingBox())!;
    expect(label.y + label.height).toBeLessThanOrEqual((await preview.boundingBox())!.y - 8);
  }
  // Measured from the top of each approved 390px screen.
  await checkPicker(670);
  await field("description").fill("With lens");
  await field("category").selectOption("Cameras");
  await field("price").fill("2625.00");
  const data = await page.evaluate(() => document.createElement("canvas").toDataURL().split(",")[1]);
  await picker.setInputFiles({
    name: "nikon-front.png", mimeType: "image/png", buffer: Buffer.from(data, "base64"),
  });
  await preview.press("Enter");
  await expect(field("title")).toBeFocused();
  await expect(page.locator("form").getByRole("alert")).toBeInViewport({ ratio: 1 });
  await checkPicker(697);
  await field("title").fill("Nikon F3");
  await field("price").fill("0");
  await preview.press("Enter");
  await expect(field("price")).toBeFocused();
  await expect(field("price")).toHaveAccessibleDescription("Enter $1.00 to $10,000.00");
  await expect(field("price").locator("..")).toBeInViewport({ ratio: 1 });
  await expect(preview).toBeInViewport({ ratio: 1 });
  expect((await field("price").boundingBox())!.x).toBe((await picker.boundingBox())!.x);
});
