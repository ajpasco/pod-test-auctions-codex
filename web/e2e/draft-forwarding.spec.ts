import { expect, test, type Page } from "@playwright/test";
import { webSettings } from "../lib/env";

const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64");
const draft = {
  title: "Original", description: "Oak frame", category: "Design", location: "Boston",
  price: "11.00", duration: "1", start: "now",
  photos: [{content_type: "image/png", size_bytes: png.length}],
};

async function login(page: Page) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill("catalog-confirmed@lotline.test");
  await page.getByLabel("Password").fill("local-lotline-passphrase");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await page.waitForURL("**/browse");
}

test("owned PATCH through both hosts persists the complete JSON update", async ({page}) => {
  await login(page);
  const request = page.request;
  const csrf = await request.get("/api/session/csrf");
  const headers = {Origin: webSettings().appHost, "X-CSRF-Token": (await csrf.json()).csrf_token};
  const start = new Date(Date.now()+86400000).toISOString();
  const data = {
    title: "Amber print 314", description: "Signed, number 17", location: "Salem",
    category: "Art", price: "317.42", duration: "7", start,
    photos: [...draft.photos, ...draft.photos],
  };
  for (const host of [webSettings().apiHost, webSettings().appHost]) {
    const created = await request.post("/api/listings", {headers, data: draft});
    const {id} = await created.json();
    const path = "/api/listings/" + id;
    const response = await request.patch(host + path, {headers, data});
    expect(response.status()).toBe(200);
    expect(await response.json()).toMatchObject({id, price_cents: 31742, uploads: [expect.any(String), expect.any(String)]});
    const read = await request.post(path + "/preview", {headers});
    const saved = (await read.json()).draft;
    expect(saved).toEqual({...data, start: expect.any(String)});
    expect(Date.parse(saved.start)).toBe(Date.parse(start));
  }
});

test.use({viewport: {width:390,height:844}, timezoneId:"UTC"});
test("timeout retains corrected draft, retries only missing PUT and refreshes stale preview", async ({page}) => {
  test.setTimeout(50000);
  const origin = webSettings().appHost;
  await login(page);
  await page.goto("/sell");
  const field = (name:string) => page.locator('[name="'+name+'"]');
  const start = new Date(Date.now()+86400000).toISOString().slice(0,16);
  for(const [name,value] of Object.entries({description:"Oak frame",location:"Boston",price:"11.00"}))
    await field(name).fill(value);
  for(const [name,value] of Object.entries({category:"Design",duration:"5",start:"scheduled"}))
    await field(name).selectOption(value);
  await field("startTime").fill(start);
  await field("photos").setInputFiles(["one.png","two.png"].map(name=>({name,mimeType:"image/png",buffer:png})));
  const preview = page.getByRole("button",{name:"Preview listing"});
  await preview.click();
  await expect(page.locator("main").getByRole("alert")).toContainText("Enter a title");
  await field("title").fill("Corrected chair");
  const puts: string[] = [];
  await page.route("**/local-media/original/**", async route=>{
    puts.push(new URL(route.request().url()).pathname);
    if(puts.length===2) {
      await new Promise(resolve=>setTimeout(resolve,11000));
      await route.abort();
    } else await route.continue();
  });
  const creation = page.waitForResponse(r=>r.url()===origin+"/api/listings");
  await preview.click();
  const {id} = await (await creation).json();
  await expect(page.getByRole("button",{name:/Uploading/})).toBeDisabled();
  await expect(page.locator("main").getByRole("alert")).toContainText("That didn’t go through",{timeout:13000});
  await expect(page.locator("main")).toContainText("one.png, two.png");
  await preview.click();
  const main = page.locator("main");
  const publish = page.getByRole("button",{name:/Publish scheduled/});
  await expect(publish).toBeVisible({timeout:10000});
  expect(puts).toEqual([puts[0],puts[1],puts[1]]);
  for(const text of ["Corrected chair","Oak frame","Boston","Design","$11.00","5 days"]) await expect(main).toContainText(text);
  await expect(main.locator("time")).toHaveAttribute("datetime",new RegExp("^"+start));
  await expect(main.locator("img")).toHaveCount(2);
  const headers = {Origin:origin,"X-CSRF-Token":(await (await page.request.get("/api/session/csrf")).json()).csrf_token};
  const path = "/api/listings/"+id;
  const saved = await page.request.patch(path,{headers,data:{...draft,title:"Newer chair",price:"71.20"}});
  const {uploads} = await saved.json();
  expect((await page.request.put(uploads[0],{headers:{Origin:origin,"Content-Type":"image/png"},data:png})).ok()).toBeTruthy();
  const result = page.waitForResponse(r=>r.url().endsWith("/publish"));
  await publish.click();
  expect((await result).status()).toBe(409);
  await expect(main).toContainText("Newer chair",{timeout:10000});
  await expect(main).toContainText("$71.20");
  await expect(main.locator("img")).toHaveCount(1);
  await expect(page.getByRole("button",{name:"Publish listing",exact:true})).toBeEnabled();
});

test("a progressing upload can exceed ten seconds", async ({page,context})=>{
  test.setTimeout(40000);
  await login(page);
  await page.goto("/sell");
  for(const [name,value] of Object.entries({title:"Print",description:"On linen",price:"12"}))
    await page.locator('[name="'+name+'"]').fill(value);
  await page.locator('[name=category]').selectOption("Art");
  await page.locator('[name=photos]').setInputFiles({name:"print.png",mimeType:"image/png",buffer:Buffer.concat([png,Buffer.alloc(4_000_000)])});
  const cdp = await context.newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:300000});
  await page.getByRole("button",{name:"Preview listing"}).click();
  await expect(page.getByRole("button",{name:"Edit listing"})).toBeVisible({timeout:30000});
});
