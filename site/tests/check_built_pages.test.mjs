import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";

const DIST = new URL("../dist/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const BASE = "/pain-to-proof/";
const REQUIRED_SECTIONS = [
  "Pain",
  "My fix",
  "Proof it works",
  "Use it yourself",
  "Limits",
  "Sources",
];

function read(relativePath) {
  return readFileSync(join(DIST, relativePath), "utf8");
}

function everyHtmlFile(directory = DIST, found = []) {
  for (const entry of readdirSync(directory)) {
    const full = join(directory, entry);
    if (statSync(full).isDirectory()) everyHtmlFile(full, found);
    else if (entry.endsWith(".html")) found.push(full);
  }
  return found;
}

function visibleText(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, " ")
    .replace(/<style[\s\S]*?<\/style>/gi, " ")
    .replace(/<[^>]+>/g, " ");
}

function headingTexts(html, level) {
  const matches = [...html.matchAll(new RegExp(`<h${level}[^>]*>([\\s\\S]*?)</h${level}>`, "gi"))];
  return matches.map((m) => m[1].replace(/<[^>]+>/g, "").trim());
}

test("home lists three cases in order", () => {
  const html = read("index.html");
  assert.ok(
    html.indexOf("Case 01") < html.indexOf("Case 02") &&
      html.indexOf("Case 02") < html.indexOf("Case 03"),
  );
});

test("no page shows undefined, null or NaN as text", () => {
  for (const file of everyHtmlFile()) {
    const text = visibleText(readFileSync(file, "utf8"));
    const hit = text.match(/\b(undefined|null|NaN)\b/);
    assert.equal(hit, null, `${file} shows "${hit && hit[0]}"`);
  }
});

test("coming-next case shows 'Results coming soon'", () => {
  const html = read("cases/01-green-checks-prove-nothing/index.html");
  assert.ok(html.includes("Results coming soon"));
});

test("every internal link and asset uses the base path", () => {
  for (const file of everyHtmlFile()) {
    const html = readFileSync(file, "utf8");
    for (const match of html.matchAll(/(?:href|src)="(\/[^"]*)"/g)) {
      assert.ok(
        match[1].startsWith(BASE) || match[1] === BASE.slice(0, -1),
        `${file} has ${match[1]}`,
      );
    }
  }
});

test("each case page has the six sections in order", () => {
  const slugs = readdirSync(join(DIST, "cases"));
  assert.equal(slugs.length, 3);
  for (const slug of slugs) {
    const html = read(join("cases", slug, "index.html"));
    assert.deepEqual(headingTexts(html, 2), REQUIRED_SECTIONS, slug);
  }
});

test("about page has LinkedIn and GitHub links", () => {
  const html = read("about/index.html");
  assert.ok(html.includes("https://www.linkedin.com/in/md-yusuf-ahmed"));
  assert.ok(html.includes("https://github.com/Yusuf-Hridoy"));
});
