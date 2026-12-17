const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  "Strict-Transport-Security": "max-age=31536000",
  "X-Frame-Options": "DENY",
};

function policy(scriptSource) {
  return [
    "default-src 'none'",
    `script-src ${scriptSource}`,
    "script-src-attr 'none'",
    "worker-src 'self'",
    "style-src 'self'",
    "style-src-attr 'none'",
    "img-src 'self'",
    "media-src 'self'",
    "font-src 'self'",
    "connect-src 'none'",
    "object-src 'none'",
    "base-uri 'none'",
    "frame-ancestors 'none'",
    "form-action 'none'",
  ].join("; ");
}

function secureHeaders(original, scriptSource) {
  const headers = new Headers(original);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
    headers.set(name, value);
  }
  headers.set("Content-Security-Policy", policy(scriptSource));
  headers.set("Cache-Control", "no-store");
  headers.set("Netlify-CDN-Cache-Control", "no-store");
  headers.set("CDN-Cache-Control", "no-store");
  return headers;
}

export default async function security(request, context) {
  if (request.method !== "GET" && request.method !== "HEAD") {
    const headers = secureHeaders({ "Content-Type": "text/plain; charset=utf-8" }, "'none'");
    headers.set("Allow", "GET, HEAD");
    return new Response("Method not allowed", { status: 405, headers });
  }

  const pathname = new URL(request.url).pathname;
  if (pathname.startsWith("/assets/") || pathname === "/offline.html" || request.method === "HEAD") {
    return;
  }

  const response = await context.next();
  const type = response.headers.get("Content-Type") || "";
  if (!/^text\/html(?:;|$)/i.test(type) || (response.status !== 200 && response.status !== 404)) {
    return response;
  }

  const bytes = crypto.getRandomValues(new Uint8Array(16));
  const nonce = btoa(String.fromCharCode(...bytes));
  const html = (await response.text()).replaceAll(
    '<script type="application/ld+json">',
    `<script type="application/ld+json" nonce="${nonce}">`,
  ).replaceAll(
    '<script>if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});</script>',
    `<script nonce="${nonce}">if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});</script>`,
  );
  const headers = secureHeaders(response.headers, `'nonce-${nonce}'`);
  for (const name of ["Content-Length", "Content-Encoding", "ETag", "Last-Modified", "Content-MD5"]) {
    headers.delete(name);
  }

  return new Response(html, { status: response.status, statusText: response.statusText, headers });
}

export const config = {
  path: "/*",
  rateLimit: {
    windowLimit: 300,
    windowSize: 60,
    aggregateBy: ["ip", "domain"],
  },
};
