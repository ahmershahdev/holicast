---
description: HoliCast documentation security, request-specific Content Security Policy, rate limiting, asset caching and deployment verification.
---

# Security model

The documentation is static HTML, CSS and SVG with a service worker for offline navigation. It has no authentication, write endpoints, database or API credentials. The static build emits a restrictive Content Security Policy with SHA-256 hashes for JSON-LD and the offline registration script. Forms, framing, unauthorized scripts and external connections are blocked. The generated `_headers` file configures supported static hosts.

Cross-site requests cannot mutate application state. The edge rejects methods other than GET and HEAD, and the page CSP blocks form submissions. SQL injection has no database query surface in this project. Benchmark inputs are local CSV files, with scoped output directories and verified downloads.

## Netlify delivery

The `security.js` edge function rejects HTTP write methods, adds a cryptographically random 128-bit nonce to the JSON-LD and service-worker registration scripts on every HTML GET response, and applies the matching CSP response header. Each response receives its own nonce, including concurrent requests. HTML GET and HEAD responses use `no-store`, and original validators, digests and body length are removed after transformation. Static assets and machine-readable resources are served directly with the generated headers. HTTP 404 and offline documents carry no-index directives.

Netlify's managed rate-limit rule targets all paths, with a 300-request limit per 60 seconds aggregated by IP and domain. Enforcement is distributed by the host. The live deployment log must confirm the rule and its activation. [Netlify rate limiting](https://docs.netlify.com/manage/security/secure-access-to-sites/rate-limiting/).

Netlify's CDN negotiates gzip and Brotli compression for supported assets and uses Pretty URLs for directory-based documentation. Verify the actual compression, redirects, rate-limit responses, TLS and CDN cache behavior on the production domain after deployment. [Netlify compression](https://www.netlify.com/blog/2020/05/20/gain-instant-performance-boosts-as-brotli-comes-to-netlify-edge/).

## Caching

The build links CSS, logo and illustration assets by content hash. Versioned URLs are immutable for one year, and changed content produces a different URL. Stable assets and machine-readable documents explicitly require revalidation. The edge response is never cached, and the underlying static deployment is atomic. No application database, sessions or shared mutable request state are required.

File locks serialize concurrent local builds targeting the same output directory and concurrent downloads targeting the same cached dataset. Builds are staged before replacing their previous output, and failed builds preserve the last complete site. Downloads are verified before atomic replacement.

The service worker precaches only the script-free offline page and its fingerprinted styles and logo. Each new version replaces its previous offline cache after installation. Normal navigations use the network, preserving real HTTP 404 responses and fresh CSP nonces. A failed navigation after a successful online visit displays the offline page. The worker is restricted to same-origin requests.

Run `node --test tests/edge-security.test.mjs` to verify nonce isolation, response headers, method rejection and rate-limit configuration locally. The provider's actual rate-limit enforcement is verified after deployment.

## Browser and stress audit

Run `python scripts/browser_audit.py` with Docker Engine and Compose available. The harness builds the static site, deploys it to a private HTTPS test container, and launches five independent Playwright user containers at 320, 390, 768, 1024 and 1440 pixel viewport widths. It uses the actual edge handler and generated static headers, a temporary test certificate, and locally emulated CDN compression and per-IP rate limiting. Each user follows documentation routes, tests recovery from a wrong URL and an interrupted connection, checks security headers and methods, validates compressed assets, and makes a bounded concurrent request workload. The mobile and desktop profiles also run automated WCAG A/AA accessibility checks.

This test network is private. The test traffic never targets an external service. Provider enforcement, production TLS, DNS and CDN compression still require verification on an actual deployment.

The final local 2026-12-18 run passed all five browser users, 45 canonical-page visits and 22 automated accessibility checks, with 200 successful nonce-checked stress requests and 1,650 rate-limit probes. The emulated rule returned 623 rate-limit responses. The highest observed per-user 95th-percentile stress latency was 767 milliseconds. These measurements describe the local test deployment.

Report security concerns privately to [support@ahmershah.dev](mailto:support@ahmershah.dev).

## Cloudflare production delivery

The production domain is configured in `wrangler.toml`. Cloudflare Workers Static Assets serves the built site through `cloudflare/worker.mjs`, which uses the shared nonce security handler, rejects writes, preserves clean directory URLs and applies the cache rules. The Cloudflare rate-limiting binding has a 300-request threshold per IP per 60 seconds in each Cloudflare location. Limits are approximate and distributed. [Cloudflare rate limiting](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/).

To deploy from a clean checkout, build the site with `python scripts/build_site.py` and run `npx --yes wrangler@4.176.0 deploy` using an authenticated Cloudflare account with Worker and custom-domain permissions. The configured route provisions the DNS record and certificate for the custom domain. Check HTTPS, redirects, nonce headers, compression and the sitemap after deployment.
