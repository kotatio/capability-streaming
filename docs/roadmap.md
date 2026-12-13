# Public roadmap

This is a proposed direction, not a commitment or evidence of adoption.

## 0.1 — Reference distribution (current source)

Local registry and SDK, immutable versions, digest checks, read-only loopback transport, sample skill, tests and documented security boundaries. A tagged public release is pending CI verification.

## 0.2 — Interoperability

- Implement a standards-aligned Skills over MCP adapter using the official extension; verify capabilities and origin binding with supported hosts.
- Add canonicalization conformance fixtures and cross-language consumer tests.
- Validate against the upstream Agent Skills reference validator, documenting the supported profile.
- Improve packaging, diagnostics, discovery pagination and test coverage.

## 0.3 — Supply chain

- Investigate signed publisher attestations, reproducible release provenance, registry trust and revocation without implying that signatures make instructions safe.
- Add explicit review records, dependency and license metadata, and reusable CI checks.
- Seek feedback from independent skill authors and host developers; prioritize real integration issues.

## Evidence of success

Reproducible install and tests; independent integrations; reported and resolved issues; repeat usage; contribution quality. Track public signals only where they actually exist. No fabricated stars, downloads or adoption claims.
