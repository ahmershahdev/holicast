import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";
import security, { config } from "../netlify/edge-functions/security.js";

const REGISTRATION = 'if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});';
const HTML = '<html><script type="application/ld+json">{"name":"HoliCast"}</script><script>' + REGISTRATION + '</script><script>alert(1)</script></html>';
const request = new Request("https://holicast.ahmershah.dev/");

function context(status = 200) {
  return { next: async () => new Response(HTML, {
    status,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Content-Length": String(HTML.length),
      "ETag": '"old"',
      "Last-Modified": "Fri, 18 Dec 2026 00:00:00 GMT",
      "Content-Digest": "sha-256=:original:",
    },
  }) };
}

test("independent concurrent requests get matching fresh nonces", async () => {
  const responses = await Promise.all(Array.from({ length: 20 }, () => security(request, context())));
  const nonces = await Promise.all(responses.map(async (response) => {
    const csp = response.headers.get("Content-Security-Policy");
    const nonce = csp.match(/script-src 'nonce-([^']+)'/)[1];
    const body = await response.text();
    assert.ok(body.includes(`<script type="application/ld+json" nonce="${nonce}">`));
    assert.ok(body.includes(`<script nonce="${nonce}">${REGISTRATION}</script>`));
    assert.ok(csp.includes("worker-src 'self'"));
    assert.ok(body.includes("<script>alert(1)</script>"));
    assert.ok(csp.includes("form-action 'none'"));
    assert.ok(csp.includes("frame-ancestors 'none'"));
    assert.ok(csp.includes("script-src-attr 'none'"));
    assert.ok(csp.includes("style-src-attr 'none'"));
    assert.equal(response.headers.get("X-Content-Type-Options"), "nosniff");
    assert.equal(response.headers.get("Cache-Control"), "no-store");
    assert.equal(response.headers.get("Netlify-CDN-Cache-Control"), "no-store");
    assert.equal(response.headers.get("ETag"), null);
    assert.equal(response.headers.get("Last-Modified"), null);
    assert.equal(response.headers.get("Content-Length"), null);
    assert.equal(response.headers.get("Content-Digest"), null);
    return nonce;
  }));
  assert.equal(new Set(nonces).size, nonces.length);
});

test("stable assets and machine-readable documents retain static delivery", async () => {
  const unused = { next: () => assert.fail("Static assets should continue directly") };
  assert.equal(await security(new Request("https://holicast.ahmershah.dev/assets/mark.svg"), unused), undefined);
  assert.equal(await security(new Request("https://holicast.ahmershah.dev/offline.html"), unused), undefined);
  for (const path of ["sw.js", "robots.txt", "sitemap.xml", "sitemap.xml.gz", "llms.txt", "llms-full.txt"]) {
    assert.equal(await security(new Request(request.url + path), unused), undefined);
  }
});

test("HEAD uses fresh nonce policy, removes stale validators and returns no body", async () => {
  const response = await security(new Request(request.url, { method: "HEAD" }), context());
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("Cache-Control"), "no-store");
  assert.match(response.headers.get("Content-Security-Policy"), /script-src 'nonce-/);
  assert.equal(response.headers.get("Content-Length"), null);
  assert.equal(await response.text(), "");
});

test("write requests are refused and rate limiting is configured across routes", async () => {
  const response = await security(new Request(request.url, { method: "POST" }), {});
  assert.equal(response.status, 405);
  assert.equal(response.headers.get("Allow"), "GET, HEAD");
  assert.equal(config.path, "/*");
  assert.deepEqual(config.rateLimit, {
    windowLimit: 300, windowSize: 60, aggregateBy: ["ip", "domain"],
  });
  assert.equal(config.cache, undefined);
});

test("non-HTML response is passed through and 404 status is preserved", async () => {
  const sitemap = new Response("<urlset/>", { headers: { "Content-Type": "application/xml" } });
  assert.equal(await security(request, { next: async () => sitemap }), sitemap);
  const missing = await security(request, context(404));
  assert.equal(missing.status, 404);
  assert.equal(missing.headers.get("X-Robots-Tag"), "noindex, follow");
  assert.ok((await missing.text()).includes("nonce="));
});

test("offline worker installs only its fallback, serves network 404s and cleans old caches", async () => {
  const origin = "https://holicast.ahmershah.dev";
  const events = new Map();
  const deleted = [];
  const fallback = new Response("Offline");
  const paths = ["/offline.html", "/assets/versioned/site.123.css", "/assets/versioned/mark.123.svg"];
  const cache = {
    addAll: async (entries) => assert.deepEqual(Array.from(entries), paths),
    match: async (key) => key === "/offline.html" ? fallback : undefined,
  };
  let online = true;
  const worker = readFileSync(new URL("../theme/sw.js", import.meta.url), "utf8")
    .replace("__CACHE_NAME__", "holicast-offline-new").replace("__CACHE_ASSETS__", JSON.stringify(paths));
  runInNewContext(worker, {
    URL, Response,
    self: { location: { origin }, addEventListener: (name, handler) => events.set(name, handler),
      clients: { claim: async () => {} } },
    caches: { open: async () => cache, keys: async () => ["holicast-offline-old", "holicast-offline-new", "other"],
      delete: async (name) => deleted.push(name) },
    fetch: async () => {
      if (!online) throw new Error("network unavailable");
      return new Response("Page not found", { status: 404 });
    },
  });
  const fire = (name, request) => new Promise((resolve) => {
    events.get(name)({ request, waitUntil: resolve, respondWith: resolve });
  });
  await fire("install");
  await fire("activate");
  assert.deepEqual(deleted, ["holicast-offline-old"]);
  const navigation = { url: origin + "/missing", method: "GET", mode: "navigate" };
  assert.equal((await fire("fetch", navigation)).status, 404);
  online = false;
  assert.equal(await fire("fetch", navigation), fallback);
  events.get("fetch")({ request: { ...navigation, url: "https://example.com/" },
    respondWith: () => assert.fail("Cross-origin request intercepted") });
});
