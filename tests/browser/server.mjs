import { execFileSync } from "node:child_process";
import { createServer } from "node:https";
import { mkdtemp, readFile, stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { brotliCompress, gzip, constants } from "node:zlib";
import security, { config } from "../../netlify/edge-functions/security.js";

const root = fileURLToPath(new URL("../../site/", import.meta.url));
const port = Number(process.env.HOLICAST_TEST_PORT || 8793);
const base = "https://localhost";
const keyDirectory = await mkdtemp(resolve(tmpdir(), "holicast-audit-"));
const keyPath = resolve(keyDirectory, "key.pem");
const certPath = "/audit/tls/cert.pem";
execFileSync("/usr/bin/openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes",
  "-keyout", keyPath, "-out", certPath, "-days", "1", "-subj", "/CN=web",
  "-addext", "subjectAltName=DNS:web,DNS:localhost,IP:127.0.0.1"], { stdio: "ignore" });
const headerSource = await readFile(resolve(root, "_headers"), "utf8");
const mime = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml",
  ".png": "image/png", ".xml": "application/xml", ".txt": "text/plain; charset=utf-8",
  ".mp4": "video/mp4", ".gz": "application/gzip",
};
const clients = new Map();
const br = promisify(brotliCompress);
const gz = promisify(gzip);

function staticHeaders(path) {
  const headers = new Headers();
  let matches = false;
  for (const line of headerSource.split(/\r?\n/)) {
    if (!line.trim()) continue;
    if (!line.startsWith(" ")) {
      matches = line === path || (line.endsWith("/*") && path.startsWith(line.slice(0, -1)));
    } else if (matches) {
      const colon = line.indexOf(":");
      headers.set(line.slice(0, colon).trim(), line.slice(colon + 1).trim());
    }
  }
  return headers;
}

function withinLimit(ip) {
  const now = Date.now();
  const window = config.rateLimit.windowSize * 1000;
  const previous = clients.get(ip);
  const counter = previous && now - previous.start < window ? previous : { start: now, count: 0 };
  counter.count++;
  clients.set(ip, counter);
  return counter.count <= config.rateLimit.windowLimit;
}

function encodingFor(header = "") {
  const accepted = new Map(header.toLowerCase().split(",").map((part) => {
    const [name, ...params] = part.trim().split(";");
    const quality = params.find((param) => param.trim().startsWith("q="));
    return [name, quality ? Number(quality.trim().slice(2)) : 1];
  }));
  return ["br", "gzip"].map((name) => [name, accepted.get(name) ?? accepted.get("*") ?? 0])
    .filter(([, quality]) => quality > 0).sort((a, b) => b[1] - a[1])[0]?.[0];
}

async function origin(request, url) {
  const pathname = decodeURIComponent(url.pathname);
  if (pathname.split("/").some((part) => part.startsWith(".") || part === "_headers" || part === "_redirects")
      || pathname.includes("\\") || pathname.includes("\0")) {
    return new Response("Not found", { status: 404 });
  }
  let path = resolve(root, "." + pathname);
  const fromRoot = relative(root, path);
  if (fromRoot === ".." || fromRoot.startsWith(".." + sep)) return new Response("Not found", { status: 404 });
  let status = 200;
  try {
    if ((await stat(path)).isDirectory()) {
      if (!pathname.endsWith("/")) return new Response(null, { status: 301, headers: { Location: url.pathname + "/" + url.search } });
      path = resolve(path, "index.html");
    } else if (pathname.endsWith("/index.html")) {
      return new Response(null, { status: 301, headers: { Location: url.pathname.slice(0, -10) + url.search } });
    }
    await stat(path);
  } catch {
    path = resolve(root, "404.html");
    status = 404;
  }
  const headers = staticHeaders(status === 404 ? "/404.html" : pathname);
  headers.set("Content-Type", mime[extname(path)] || "application/octet-stream");
  return new Response(request.method === "HEAD" ? null : await readFile(path), { status, headers });
}

const server = createServer({ key: await readFile(keyPath), cert: await readFile(certPath) }, async (incoming, outgoing) => {
  try {
    if (!withinLimit(incoming.socket.remoteAddress)) {
      outgoing.writeHead(429, { "Retry-After": String(config.rateLimit.windowSize), "Cache-Control": "no-store" });
      outgoing.end("Too many requests");
      return;
    }
    if (!incoming.url.startsWith("/") || incoming.url.startsWith("//")) {
      outgoing.writeHead(400).end();
      return;
    }
    const url = new URL(incoming.url, base);
    decodeURIComponent(url.pathname);
    const request = new Request(url, { method: incoming.method, headers: incoming.headers });
    const next = () => origin(request, url);
    const response = await security(request, { next }) || await next();
    const headers = new Headers(response.headers);
    let body = Buffer.from(await response.arrayBuffer());
    if (/^(text\/|application\/xml|image\/svg)/.test(headers.get("Content-Type") || "")) {
      headers.set("Vary", "Accept-Encoding");
      const encoding = encodingFor(incoming.headers["accept-encoding"]);
      if (body.length > 256 && encoding) {
        body = encoding === "br"
          ? await br(body, { params: { [constants.BROTLI_PARAM_QUALITY]: 4 } })
          : await gz(body);
        headers.set("Content-Encoding", encoding);
      }
    }
    outgoing.writeHead(response.status, Object.fromEntries(headers));
    outgoing.end(incoming.method === "HEAD" ? undefined : body);
  } catch (error) {
    outgoing.writeHead(error instanceof URIError ? 400 : 500, { "Cache-Control": "no-store" });
    outgoing.end("Request failed");
  }
});
server.listen(port, "0.0.0.0", () => console.log("HoliCast test server ready"));
