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
    expect(policy.split("; ").find(x=>x.startsWith("connect-src"))).toEqual("connect-src 'self' "+webSettings().apiHost+" "+webSettings().apiHost.replace(/^http/, "ws"));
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
