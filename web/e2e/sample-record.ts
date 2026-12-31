import type { Page } from "@playwright/test";
import { build } from "esbuild";

// Mount the actual shared controls in Chromium without exposing a sample page in Lotline.
export async function mountSampleRecord(page: Page) {
  const { outputFiles } = await build({
    stdin: {
      resolveDir: process.cwd(),
      loader: "tsx",
      contents: `
        import { createRoot } from "react-dom/client";
        import { SampleRecordForm } from "./components/shared/sample-record-form";
        createRoot(document.querySelector("main")).render(<SampleRecordForm />);
      `,
    },
    jsx: "automatic",
    bundle: true,
    write: false,
    minify: true,
  });
  await page.route("/sample-fixture", route => route.fulfill({
    contentType: "text/html",
    body: '<!doctype html><main class="stack"></main>',
  }));
  await page.goto("/sample-fixture");
  await page.addStyleTag({ path: "app/globals.css" });
  await page.addScriptTag({ content: outputFiles[0].text });
  await page.getByRole("region", { name: "Sample record preview" }).waitFor();
}
