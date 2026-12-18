import assert from "node:assert/strict";
import test from "node:test";
import worker from "../cloudflare/worker.mjs";

const root = "https://holicast.ahmershah.dev";
const HTML = '<html><script type="application/ld+json">{"name":"HoliCast"}</script></html>';
function env(allowed = true) {
  return {
    HOLICAST_LIMIT: { limit: async ({ key }) => {
      assert.equal(key, "holicast:192.0.2.1");
      return { success: allowed };
    } },
    ASSETS: { fetch: async (request) => {
      const path = new URL(request.url).pathname;
      if (path === "/sw.js" || path.startsWith("/assets/")) {
        return new Response("asset", { headers: { "Content-Type": "text/javascript" } });
      }
      assert.equal(request.headers.get("If-None-Match"), null);
      assert.equal(request.headers.get("Range"), null);
      return new Response(request.method === "HEAD" ? null : HTML, {
        status: ["/index.html", "/guide/index.html", "/offline.html"].includes(path) ? 200 : 404,
        headers: { "Content-Type": "text/html; charset=utf-8", ETag: '"static"' },
      });
    } },
  };
}
function req(path, options = {}) {
  return new Request(root + path, { ...options, headers: {
    "CF-Connecting-IP": "192.0.2.1", ...options.headers,
  } });
}

test("Cloudflare serves clean documentation routes with fresh nonces", async () => {
  const response = await worker.fetch(req("/guide/", { headers: { "If-None-Match": '"old"', Range: "bytes=0-2" } }), env());
  assert.equal(response.status, 200);
  const nonce = response.headers.get("Content-Security-Policy").match(/'nonce-([^']+)'/)[1];
  assert.ok((await response.text()).includes(`nonce="${nonce}"`));
  assert.equal(response.headers.get("Cache-Control"), "no-store");
  assert.equal(response.headers.get("Cloudflare-CDN-Cache-Control"), "no-store");
  assert.equal(response.headers.get("ETag"), null);
  assert.equal((await worker.fetch(req("/guide"), env())).headers.get("Location"), root + "/guide/");
  const head = await worker.fetch(req("/", { method: "HEAD" }), env());
  assert.equal(await head.text(), "");
  assert.equal(head.headers.get("Cache-Control"), "no-store");
});

test("Cloudflare limits requests, blocks writes and retains offline and asset cache policy", async () => {
  assert.equal((await worker.fetch(req("/", { method: "POST" }), env())).status, 405);
  const limited = await worker.fetch(req("/"), env(false));
  assert.equal(limited.status, 429);
  assert.equal(limited.headers.get("Retry-After"), "60");
  const sw = await worker.fetch(req("/sw.js"), env());
  assert.equal(sw.headers.get("Content-Security-Policy"), "default-src 'none'; connect-src 'self'");
  const fallback = await worker.fetch(req("/offline.html"), env());
  assert.equal(fallback.headers.get("X-Robots-Tag"), "noindex, follow");
  const missing = await worker.fetch(req("/missing/"), env());
  assert.equal(missing.status, 404);
  assert.equal(missing.headers.get("Cache-Control"), "no-store");
  assert.match((await worker.fetch(req("/assets/versioned/site.0123456789abcdef.css"), env())).headers.get("Cache-Control"), /immutable/);
});
