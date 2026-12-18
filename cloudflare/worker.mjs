import security, { SECURITY_HEADERS, policy } from "../netlify/edge-functions/security.js";

function protect(response, request) {
  const headers = new Headers(response.headers);
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) headers.set(name, value);
  const path = new URL(request.url).pathname;
  if (path === "/sw.js" && response.ok) {
    headers.set("Content-Security-Policy", "default-src 'none'; connect-src 'self'");
    headers.set("Cache-Control", "no-cache, must-revalidate");
  } else {
    if (!headers.get("Content-Security-Policy")?.includes("'nonce-")) {
      headers.set("Content-Security-Policy", policy("'none'"));
    }
    if (response.status >= 400 || path === "/404.html" || headers.get("Cache-Control") === "no-store") {
      headers.set("Cache-Control", "no-store");
    } else if (path === "/offline.html") {
      headers.set("Cache-Control", "no-cache, must-revalidate");
    } else if (/^\/assets\/versioned\/.+\.[a-f0-9]{16}\.[a-z]+$/.test(path) && (response.ok || response.status === 304)) {
      headers.set("Cache-Control", "public, max-age=31536000, immutable");
    } else {
      headers.set("Cache-Control", "public, max-age=0, must-revalidate");
    }
  }
  if (response.status === 404 || path === "/offline.html" || path === "/404.html") {
    headers.set("X-Robots-Tag", "noindex, follow");
  }
  if (headers.get("Cache-Control") === "no-store") headers.set("Cloudflare-CDN-Cache-Control", "no-store");
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

async function assetResponse(request, assets) {
  const url = new URL(request.url);
  const path = url.pathname;
  if (path.startsWith("/assets/") || ["/sw.js", "/offline.html", "/robots.txt", "/sitemap.xml",
    "/sitemap.xml.gz", "/llms.txt", "/llms-full.txt"].includes(path)) {
    return assets.fetch(request);
  }
  const headers = new Headers(request.headers);
  for (const name of ["If-None-Match", "If-Modified-Since", "If-Match", "If-Unmodified-Since", "If-Range", "Range"]) {
    headers.delete(name);
  }
  if (path.endsWith("/")) {
    url.pathname += "index.html";
  } else if (!path.split("/").at(-1).includes(".")) {
    url.pathname += "/index.html";
  }
  const response = await assets.fetch(new Request(url, { method: request.method, headers }));
  if (response.ok && path.endsWith("/index.html")) {
    url.pathname = path.slice(0, -10);
    return Response.redirect(url, 301);
  }
  if (response.ok && !path.endsWith("/") && url.pathname !== path) {
    url.pathname = path + "/";
    return Response.redirect(url, 301);
  }
  return response;
}

export default {
  async fetch(request, env) {
    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    const { success } = await env.HOLICAST_LIMIT.limit({ key: "holicast:" + ip });
    if (!success) {
      return protect(new Response("Too many requests", {
        status: 429, headers: { "Retry-After": "60", "Cache-Control": "no-store" },
      }), request);
    }
    const next = () => assetResponse(request, env.ASSETS);
    const response = await security(request, { next }) || await next();
    return protect(response, request);
  },
};
