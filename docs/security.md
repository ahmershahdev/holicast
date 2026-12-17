---
description: HoliCast documentation security, request-specific Content Security Policy, rate limiting, asset caching and deployment verification.
---

# Security model

The documentation is static HTML, CSS and SVG. It has no authentication, write endpoints, database or API credentials. The static build emits a restrictive Content Security Policy with SHA-256 hashes of the JSON-LD content. Forms, framing, executable inline scripts and external connections are blocked. The generated `_headers` file configures supported static hosts.


The site is served with content-hashed assets and restrictive static security headers.
