import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { expect, test } from "@playwright/test";
import ts from "typescript";
import { ApiError, type Draft } from "../lib/api";

test("a new member prop after validation cannot rebind the retained form", async () => {
  // Synthetic renders only. Preserve the hook state of one mounted form.
  const slots: unknown[] = [];
  let cursor = 0;
  function useState(initial: unknown) {
    const index = cursor++;
    if (index === slots.length) slots.push(initial);
    return [slots[index], (value: unknown) => { slots[index] = value; }];
  }
  let submit: (event: { preventDefault(): void }) => Promise<void>;
  const messages: string[] = [];
  function element(tag: string, props: { onSubmit: typeof submit; children?: unknown }) {
    if (tag === "form") submit = props.onSubmit;
    if (typeof props.children === "string") messages.push(props.children);
  }
  const attempts: [string | undefined, string | null][] = [];
  const modules: Record<string, unknown> = {
    react: { useState, useEffect() {}, useRef: (current: unknown) => useState({ current })[0] },
    "react/jsx-runtime": { jsx: element, jsxs: element },
    "../../lib/api": {
      ApiError,
      getSessionCsrf: async () => ({ csrf_token: "synthetic" }),
      createDraft: async (draft: Draft, options: RequestInit) => {
        attempts.push([draft.title, new Headers(options.headers).get("X-Expected-Member")]);
        throw new ApiError(422, { fields: { title: "Check title" } });
      },
    },
    "./preview": {},
    "./form.module.css": { default: {} },
  };
  const source = readFileSync(new URL("../components/sell/draft-form.tsx", import.meta.url), "utf8");
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022 },
  });
  const form = {} as { DraftForm(props: { member: string }): void };
  let title = "";
  runInNewContext(outputText, {
    exports: form, require: (name: string) => modules[name],
    FormData: class { get(name: string) { return name === "title" ? title : ""; } },
  });

  form.DraftForm({ member: "opening" });
  await submit!({ preventDefault() {} });
  cursor = 0;
  form.DraftForm({ member: "later-prop" });
  expect(messages).toContain("Check title");
  title = "Corrected title";
  await submit!({ preventDefault() {} });
  expect(attempts).toEqual([["", "opening"], ["Corrected title", "opening"]]);
});
