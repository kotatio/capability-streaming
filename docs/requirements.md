# Requirements baseline — v0.1.0

Date: 2026-12-13. Status: initial engineering baseline for maintainer review. Scope: distribution reference implementation, not a marketplace or an agent runtime.

## Problem and stakeholders

Reusable skills need to be identified, versioned, reviewed and consumed across environments without fetching every file upfront. A skill author needs predictable publication; a host developer needs verifiable content; an operator needs explicit control over selection and execution; maintainers need reproducible tests and clearly documented scope.

## Use cases

1. A publisher releases a synthetic review skill as `1.0.0`; later changes are released under a different version.
2. A consumer lists capabilities, reviews one manifest, pins its digest, and retrieves only SKILL.md. The consumer reads the reference later if necessary.
3. A consumer detects altered instructions, mismatched metadata, an unlisted file, or an unexpected manifest and refuses to use it.
4. A developer runs a local demo server, lists and retrieves content with the reference client, and can reproduce the tests offline.

## Functional requirements (shall)

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-01 | Publish a skill conforming to the supported Agent Skills profile. | Valid named directory and frontmatter accepted; invalid names, versions, duplicate keys and aliases rejected. |
| FR-02 | Produce a stable, complete manifest and content digest. | Identical version and bytes yield identical digest. Each listed file has a path, size and SHA-256 digest. |
| FR-03 | Make a name/version reference immutable. | Identical publication is idempotent. Changing a file without changing version fails; a new version succeeds. |
| FR-04 | Discover metadata separately from content. | Listing succeeds even if an unread supporting blob is absent. |
| FR-05 | Require explicit pin and file selection for content retrieval. | Wrong pin, unlisted file and invalid relative paths fail. |
| FR-06 | Verify files against the pinned manifest before returning bytes. | Modified manifest, modified bytes and inconsistent SKILL.md metadata fail. |
| FR-07 | Support local and experimental read-only HTTP delivery. | Round-trip through loopback returns identical bytes; POST unavailable; redirects not followed; non-loopback cleartext refused. |
| FR-08 | Do not execute, activate or install retrieved content. | An executable payload can be retrieved as bytes without being executed. |

## Non-functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| NFR-01 | Bounded, portable input profile. | Reject traversal, symlinks, duplicate/colliding paths, malformed metadata, oversized data. Limit 512 files, 16 MiB total, 256 KiB SKILL.md, 1 MiB manifest. |
| NFR-02 | No external services needed for core operation. | Local publish/read and tests need only Python and PyYAML after installation. No model calls or telemetry. |
| NFR-03 | Fail closed on integrity errors. | No unverified file bytes are returned through SDK or CLI; nonzero exit on failure. |
| NFR-04 | Public release must contain only authorized original/generic material. | Clean source archive, synthetic examples, no inherited private history. Maintainer verifies license and secret scan before upload. |
| NFR-05 | Reproducible verification and maintainability. | Automated test suite, CI configuration, documented architecture, contribution/security policies. |

## Constraints and non-goals

- The Agent Skills specification is the content format. This project intentionally supports a narrower portable frontmatter/path profile and does not claim complete validation of all Agent Skills.
- MCP Skills extension is authoritative for skills over MCP. The demo HTTP API is not MCP; do not present it as a new standard.
- No commercial skill catalog, human expertise capture, qualification, billing, rights management, semantic ranking, remote execution, or agent authorization engine.
- No trust service or signed publisher identity. A reviewed pin must be conveyed by an independent trusted channel. No production authentication, tenancy, persistence service or public hosting in v0.1.
- Local storage and publication input directories are trusted and must not be modified concurrently by untrusted processes. No crash-recovery or garbage collection guarantee.

## Release gates

G1: all current automated tests pass locally. G2: sample publish/list/read works end to end. G3: schema validates a generated manifest. G4: source-only disclosure review and license confirmation. G5: create the public repository, run CI, resolve failures and tag a release. G6: maintainers disclose actual project maturity and adoption when applying for external support.

G4 final rights confirmation and G5 remote verification are maintainer actions, not claims made by the initial source snapshot. Future requirements must receive an ID and corresponding verification evidence.
