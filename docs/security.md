---
description: HoliCast documentation security, request-specific Content Security Policy, rate limiting, asset caching and deployment verification.
---

# Security model

The documentation is static HTML, CSS and SVG. It has no authentication, write endpoints, database or API credentials. The static build emits a restrictive Content Security Policy with SHA-256 hashes of the JSON-LD content. Forms, framing, executable inline scripts and external connections are blocked. The generated `_headers` file configures supported static hosts.

## Netlify delivery

The `security.js` edge function rejects HTTP write methods, adds a cryptographically random 128-bit nonce to the JSON-LD script on every HTML GET response, and applies the matching CSP response header. Each response receives its own nonce, including concurrent requests. Transformed HTML uses `no-store`, and original validators and body length are removed after transformation. Static assets are served directly with the generated headers.

Netlify's managed rate-limit rule targets all paths, with a 300-request limit per 60 seconds aggregated by IP and domain. Enforcement is distributed by the host. The live deployment log must confirm the rule and its activation. [Netlify rate limiting](https://docs.netlify.com/manage/security/secure-access-to-sites/rate-limiting/).

## Caching

The build links CSS, logo and illustration assets by content hash. Versioned URLs are immutable for one year, and changed content produces a different URL. Stable assets and machine-readable documents explicitly require revalidation. The edge response is never cached, and the underlying static deployment is atomic. No application database, sessions or shared mutable request state are required.

File locks serialize concurrent local builds targeting the same output directory and concurrent downloads targeting the same cached dataset. Builds are staged before replacing their previous output, and failed builds preserve the last complete site. Downloads are verified before atomic replacement.

Run `node --test tests/edge-security.test.mjs` to verify nonce isolation, response headers, method rejection and rate-limit configuration locally. The provider's actual rate-limit enforcement is verified after deployment.

Report security concerns privately to [support@ahmershah.dreaas](mailto:support@ahmershah.dreaas).
