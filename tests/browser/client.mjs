import assert from "node:assert/strict";
import { createHash, X509Certificate } from "node:crypto";
import { readFileSync } from "node:fs";
import { get } from "node:https";
import { brotliDecompressSync, gunzipSync } from "node:zlib";
import axe from "axe-core";
import { chromium } from "playwright";

const base = new URL(process.env.HOLICAST_URL || "https://localhost:8793");
const profile = Number(process.env.PROFILE || 0);
const widths = [320, 390, 768, 1024, 1440];
const width = widths[profile];
assert.ok(width);
const origin = base.origin;
const url = (path) => new URL(path, origin).href;

function raw(path, encoding) {
  return new Promise((resolve, reject) => {
    get(url(path), { headers: { "Accept-Encoding": encoding } }, (response) => {
      const chunks = [];
      response.on("data", (chunk) => chunks.push(chunk));
      response.on("end", () => resolve({ headers: response.headers, body: Buffer.concat(chunks) }));
      response.on("error", reject);
    }).on("error", reject);
  });
}

const htmlNonce = (response, html) => {
  const csp = response.headers.get("content-security-policy");
  const nonce = csp.match(/script-src 'nonce-([^']+)'/)[1];
  assert.match(csp, /form-action 'none'/);
  assert.match(csp, /frame-ancestors 'none'/);
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.ok(html.includes(`nonce="${nonce}"`));
  return nonce;
};

const sitemapResponse = await fetch(url("/sitemap.xml"));
assert.equal(sitemapResponse.status, 200);
const sitemap = await sitemapResponse.text();
const paths = Array.from(sitemap.matchAll(/<loc>(.*?)<\/loc>/g), ([, loc]) => new URL(loc).pathname);
assert.ok(paths.length >= 8);
const certificate = new X509Certificate(readFileSync(process.env.NODE_EXTRA_CA_CERTS));
const pin = createHash("sha256").update(certificate.publicKey.export({ type: "spki", format: "der" })).digest("base64");
const browser = await chromium.launch({ args: [`--ignore-certificate-errors-spki-list=${pin}`] });
const context = await browser.newContext({ viewport: { width, height: 900 }, isMobile: width < 768, hasTouch: width < 768 });
const page = await context.newPage();
const errors = [];
let accessibilityPages = 0;
async function checkAccessibility() {
  if (profile !== 0 && profile !== 4) return;
  await page.evaluate(axe.source);
  const report = await page.evaluate(async () => window.axe.run(document, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
  }));
  assert.deepEqual(report.violations.map(({ id, nodes }) => ({ id, targets: nodes.map((node) => node.target) })), []);
  accessibilityPages++;
}
page.on("pageerror", (error) => errors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error" && /content security policy|violates the following/i.test(message.text())) errors.push(message.text());
});
try {
  for (const path of paths) {
    const response = await page.goto(url(path), { waitUntil: "load" });
    assert.equal(response.status(), 200, path);
    const headers = await response.allHeaders();
    const nonce = headers["content-security-policy"].match(/script-src 'nonce-([^']+)'/)[1];
    const info = await page.evaluate(() => ({
      h1: document.querySelectorAll("h1").length,
      width: document.documentElement.scrollWidth,
      viewport: innerWidth,
      canonical: document.querySelector('link[rel="canonical"]')?.href,
      description: document.querySelector('meta[name="description"]')?.content,
      nonces: [...document.scripts].map((script) => script.nonce),
      broken: [...document.images].filter((image) => !image.complete || !image.naturalWidth).map((image) => image.src),
      anchors: [...document.querySelectorAll('a[href^="#"]')].filter((link) => link.hash.length > 1 && !document.getElementById(decodeURIComponent(link.hash.slice(1)))).map((link) => link.href),
      forms: document.forms.length,
    }));
    assert.equal(info.h1, 1, path);
    assert.ok(info.width <= info.viewport, `Horizontal overflow at ${width}px ${path}: ${info.width}`);
    assert.equal(new URL(info.canonical).pathname, path);
    assert.ok(info.description);
    assert.ok(info.nonces.length >= 2 && info.nonces.every((value) => value === nonce));
    assert.deepEqual(info.broken, [], path);
    assert.deepEqual(info.anchors, [], path);
    assert.equal(info.forms, 0);
    assert.equal(await page.locator('footer a[href="mailto:support@ahmershah.dev"]').count(), 1);
    await checkAccessibility();
  }
  await page.goto(url("/"));
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute("href")), "#content");
  await page.keyboard.press("Enter");
  assert.equal(new URL(page.url()).hash, "#content");
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null);
  await page.getByRole("link", { name: "Get started" }).click();
  await page.waitForURL("**/guide/");
  if (width < 768) {
    await page.locator(".mobile-toc summary").click();
    assert.equal(await page.locator(".mobile-toc").getAttribute("open"), "");
  }
  await page.locator('nav[aria-label="Main navigation"]').getByRole("link", { name: "Benchmarks" }).click();
  await page.waitForURL("**/benchmarks/");
  const missing = await page.goto(url("/missing-document/"));
  assert.equal(missing.status(), 404);
  assert.equal(await page.locator("h1").innerText(), "Page not found.");
  await checkAccessibility();
  await page.getByRole("link", { name: /return to overview/i }).click();
  await page.waitForURL(origin + "/");
  await context.setOffline(true);
  await page.goto(url("/guide/?offline=1"));
  assert.equal(await page.locator("h1").innerText(), "You're offline.");
  await checkAccessibility();
  await context.setOffline(false);
  await page.getByRole("link", { name: /try again/i }).click();
  await page.waitForURL(origin + "/");
  assert.match(await page.locator("h1").innerText(), /Forecast the dates/);
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}

for (const path of ["/robots.txt", "/llms.txt", "/llms-full.txt", "/sitemap.xml.gz", "/sw.js", "/assets/social-card.png", "/assets/walkthrough.mp4"]) {
  const response = await fetch(url(path), { method: "HEAD" });
  assert.equal(response.status, 200, path);
}
const clean = await fetch(url("/guide"), { redirect: "manual" });
assert.equal(clean.status, 301);
assert.equal(clean.headers.get("location"), "/guide/");
const head = await fetch(url("/guide/"), { method: "HEAD" });
assert.equal(head.headers.get("cache-control"), "no-store");
assert.match(head.headers.get("content-security-policy"), /nonce-/);
for (const method of ["POST", "PUT", "PATCH", "DELETE", "OPTIONS"]) {
  const response = await fetch(url("/"), { method, headers: { Origin: "https://untrusted.invalid" } });
  assert.equal(response.status, 405);
  assert.equal(response.headers.get("allow"), "GET, HEAD");
}
const malicious = "<script>alert(1)</script>";
const reflected = await fetch(url("/?q=" + encodeURIComponent(malicious)));
assert.ok(!(await reflected.text()).includes(malicious));
for (const path of ["/%27%20OR%201%3D1", "/.git/config", "/_headers", "/assets/%2e%2e%2f.git/config"]) {
  assert.equal((await fetch(url(path))).status, 404, path);
}
const html = await fetch(url("/"));
const body = await html.text();
const css = body.match(/href="([^"]*assets\/versioned\/site\.[a-f0-9]+\.css)"/)[1];
const cssPath = new URL(css, origin).pathname;
const asset = await fetch(url(cssPath));
assert.match(asset.headers.get("cache-control"), /immutable/);
const plain = await raw(cssPath, "identity");
for (const encoding of ["br", "gzip"]) {
  const compressed = await raw(cssPath, encoding);
  assert.equal(compressed.headers["content-encoding"], encoding);
  assert.match(compressed.headers.vary, /Accept-Encoding/i);
  assert.deepEqual(encoding === "br" ? brotliDecompressSync(compressed.body) : gunzipSync(compressed.body), plain.body);
}

const nonces = new Set();
const timings = [];
for (let batch = 0; batch < 5; batch++) {
  await Promise.all(Array.from({ length: 8 }, async (_, i) => {
    const start = performance.now();
    const response = await fetch(url(`/?stress=${profile}-${batch}-${i}`), { headers: { "Accept-Encoding": "identity" } });
    assert.equal(response.status, 200);
    nonces.add(htmlNonce(response, await response.text()));
    timings.push(performance.now() - start);
  }));
}
assert.equal(nonces.size, 40);
let limited = 0;
for (let batch = 0; batch < 33; batch++) {
  await Promise.all(Array.from({ length: 10 }, async () => {
    const response = await fetch(url("/robots.txt"), { headers: { "Accept-Encoding": "identity" } });
    assert.ok([200, 429].includes(response.status), response.status);
    if (response.status === 429) {
      limited++;
      assert.ok(response.headers.get("retry-after"));
      assert.equal(response.headers.get("cache-control"), "no-store");
    }
    await response.arrayBuffer();
  }));
}
assert.ok(limited > 0, "Expected locally emulated rate limit");
timings.sort((a, b) => a - b);
console.log(JSON.stringify({ profile, width, pages: paths.length, accessibilityPages, stressRequests: timings.length, uniqueNonces: nonces.size, p95Ms: Math.round(timings[Math.ceil(timings.length * 0.95) - 1]), rateLimited: limited }));
