// Run from the repository root with the local apps and either proof seed.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { performance } from "node:perf_hooks";
const {chromium, expect} = createRequire(new URL("../../web/package.json", import.meta.url))("@playwright/test");
const [origin, mode, sentinel] = process.argv.slice(2);
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/);
assert.ok(sentinel && ["scale","walkthrough"].includes(mode));
const browser = await chromium.launch();
try {
  const page = await browser.newPage({baseURL:origin});
  const bodies = [];
  page.on("response", r => {
    if (r.status() === 200 && /json|javascript|text/.test(r.headers()["content-type"])) {
      bodies.push(r.text().then(text => text.includes(sentinel), () => true));
    }
  });
  if (mode === "scale") {
    const times=[];
    for (let i=0;i<30;i++) {
      const start=performance.now();
      await page.goto("/browse");
      await expect(page.locator("article")).toHaveCount(24);
      times.push(performance.now()-start);
      await page.waitForLoadState("networkidle");
      assert.ok(!(await Promise.all(bodies)).some(Boolean));
    }
    const p95=times.sort((a,b)=>a-b)[28];
    console.log("Browse p95 ms",p95);
    assert.ok(p95<=2000);
    for (const width of [390,768,1440]) {
      await page.setViewportSize({width,height:844});
      const links=page.locator("article a");
      const href=await links.first().getAttribute("href");
      const next=await (await page.request.get("/api/catalog?page=2")).json();
      await page.getByRole("link",{name:"Next",exact:true}).click();
      await expect(links.first()).toHaveAttribute("href",new RegExp(next.lots[0].id));
      await page.getByRole("link",{name:"Previous",exact:true}).click();
      await expect(links.first()).toHaveAttribute("href",href);
      await page.waitForLoadState("networkidle");
      assert.ok(!(await Promise.all(bodies)).some(Boolean));
    }
  } else {
    for (const [number,title] of [[1268,"Leica M6 Classic"],[1308,"1989 Porsche 911 Turbo"]]) {
      const id="00000010-0000-0000-0000-"+number.toString(16).padStart(12,"0");
      await page.goto("/verify/lots/"+id);
      const main=page.locator("main");
      await expect(main).toContainText(title);
      const checks=main.getByRole("list",{name:"Local checks"}).getByRole("listitem");
      await expect(checks.filter({hasText:"Pass"})).toHaveCount(number===1268?2:6);
      if(number===1268) await expect(checks.filter({hasText:"Not applicable"})).toHaveCount(3);
      else await expect(main).toContainText("$129,025.00");
      await main.getByRole("link",{name:"View published copy"}).click();
      await expect(page.locator("main")).toContainText(title);
      await page.waitForLoadState("networkidle");
      assert.ok(!(await Promise.all(bodies)).some(Boolean));
    }
  }
  assert.ok(bodies.length>0 && !(await Promise.all(bodies)).some(Boolean));
  console.log(mode,"passed",bodies.length,"text responses checked");
} finally {
  await browser.close();
}
