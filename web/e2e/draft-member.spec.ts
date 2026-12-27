import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { expect, test } from "@playwright/test";
import ts from "typescript";
import { ApiError, type Draft } from "../lib/api";

// Exercise the submit handler in isolation, without a browser, cookies or network.
// Keep hook slots across renders so the correction uses the retained form.
function draftFixture(refusal = new ApiError(422, { fields: { title: "Check title" } })) {
  const source = readFileSync(new URL("../components/sell/draft-form.tsx", import.meta.url), "utf8");
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022 },
  });
  const slots: unknown[] = [];
  let cursor = 0;
  function useState(initial: unknown) {
    const index = cursor++;
    if (index === slots.length) slots.push(initial);
    return [slots[index], (value: unknown) => { slots[index] = value; }];
  }
  const calls: { title?: string; headers: Headers }[] = [];
  let token = 0;
  const api = {
    ApiError,
    getSessionCsrf: async () => ({ csrf_token: String(++token) }),
    createDraft: async (draft: Draft, options: RequestInit) => {
      calls.push({ title: draft.title, headers: new Headers(options.headers) });
      throw refusal;
    },
  };
  const text: string[] = [];
  let submit: (event: { preventDefault(): void }) => Promise<void>;
  function element(tag: string, props: { onSubmit: typeof submit; children?: unknown }) {
    if (typeof props.children === "string") text.push(props.children);
    if (tag === "form") submit = props.onSubmit;
    return props;
  }
  const modules: Record<string, unknown> = {
    react: { useState, useEffect() {}, useRef: (current: unknown) => useState({ current })[0] },
    "react/jsx-runtime": { jsx: element, jsxs: element },
    "../../lib/api": api,
    "./preview": {},
    "./form.module.css": { default: {} },
  };
  const fields = new FormData();
  const exports = {} as { DraftForm(props: { member: string }): void };
  runInNewContext(outputText, {
    exports, require: (name: string) => modules[name],
    FormData: class { get(name: string) { return fields.get(name); } },
  });
  return {
    calls,
    text,
    async preview(title: string) {
      cursor = 0;
      exports.DraftForm({ member: "synthetic-seller" });
      fields.set("title", title);
      await submit({ preventDefault() {} });
      cursor = 0;
      text.length = 0;
      exports.DraftForm({ member: "synthetic-seller" });
    },
  };
}

test("a refused Preview and its correction carry the opening member with fresh CSRF", async () => {
  const form = draftFixture();
  await form.preview("");
  await form.preview("Corrected title");
  expect(form.calls.map(({ title, headers }) => [
    title, headers.get("X-Expected-Member"), headers.get("X-CSRF-Token"),
  ])).toEqual([
    ["", "synthetic-seller", "1"],
    ["Corrected title", "synthetic-seller", "2"],
  ]);
});

test("a synthetic session refusal explains how to reopen the listing form", async () => {
  const form = draftFixture(new ApiError(403, { detail: "Session changed" }));
  await form.preview("Print");
  expect(form.text.join(" ")).toMatch(/account changed.*reopen/i);
  expect(form.text).not.toContain("Preview listing");
});
