---
description: HoliCast documentation security, request-specific Content Security Policy, rate limiting, asset caching and deployment verification.
---

# Security model

The documentation is static HTML, CSS and SVG with a service worker for offline navigation. It has no authentication, write endpoints, database or API credentials. The static build emits a restrictive Content Security Policy with SHA-256 hashes for JSON-LD and the offline registration script. Forms, framing, unauthorized scripts and external connections are blocked. The generated `_headers` file configures supported static hosts.

## Netlify delivery

The `security.js` edge function rejects HTTP write methods, adds a cryptographically random 128-bit nonce to the JSON-LD script on every HTML GET response, and applies the matching CSP response header. Each response receives its own nonce, including concurrent requests. Transformed HTML uses `no-store`, and original validators and body length are removed after transformation. Static assets are served directly with the generated headers.

Netlify's managed rate-limit rule targets all paths, with a 300-request limit per 60 seconds aggregated by IP and domain. Enforcement is distributed by the host. The live deployment log must confirm the rule and its activation. [Netlify rate limiting](https://docs.netlify.com/manage/security/secure-access-to-sites/rate-limiting/).

## Caching

The build links CSS, logo and illustration assets by content hash. Versioned URLs are immutable for one year, and changed content produces a different URL. Stable assets and machine-readable documents explicitly require revalidation. The edge response is never cached, and the underlying static deployment is atomic. No application database, sessions or shared mutable request state are required.

File locks serialize concurrent local builds targeting the same output directory and concurrent downloads targeting the same cached dataset. Builds are staged before replacing their previous output, and failed builds preserve the last complete site. Downloads are verified before atomic replacement.

The service worker precaches only the script-free offline page and its fingerprinted styles and logo. Each new version replaces its previous offline cache after installation. Normal navigations use the network, preserving real HTTP 404 responses and fresh CSP nonces. A failed navigation after a successful online visit displays the offline page. The worker is restricted to same-origin requests.

Run `node --test tests/edge-security.test.mjs` to verify nonce isolation, response headers, method rejection and rate-limit configuration locally. The provider's actual rate-limit enforcement is verified after deployment.

Report security concerns privately to [support@ahmershah.dev](mailto:support@ahmershah.dev).
