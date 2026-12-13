# Architecture and decisions

## Components

`capstream.core`: parses a constrained Agent Skills profile, snapshots source bytes, validates manifests, hashes content, writes local immutable objects, and serves metadata and verified file bytes. `capstream.transport`: loopback read-only HTTP demonstration server and explicit-origin client. `capstream.cli`: explicit commands for publication and retrieval. The host remains outside this architecture and controls activation, tool permissions and user consent.

Storage is content-addressed: `blobs/<hex>` contains raw bytes, `manifests/<hex>.json` contains canonical manifest JSON and `refs/<name>/<version>.json` contains the selected manifest digest. Publication commits the reference last using a no-overwrite atomic hard link on a trusted local filesystem. Failed publication can leave unreferenced objects. A digest may still be read directly if known; the registry is not an access-control boundary. No delete or GC operation is provided. Reads verify integrity, not durability against power loss.

## Decision log

| ADR | Decision | Rationale / tradeoff |
|---|---|---|
| 001 | Agent Skills rather than a new capability content format. | Use existing skill authoring conventions; conservative subset initially. |
| 002 | Manifest pins and immutable numeric versions. | Prevent silent drift within a registry. Does not authenticate publishers. |
| 003 | Separate manifest discovery from blob retrieval. | Progressive disclosure and reduced unnecessary I/O. |
| 004 | Local Python SDK with limited HTTP demo. | Reproducible and low dependency; no production server commitment. |
| 005 | No automatic execution or activation. | Skill content is untrusted even after integrity verification. |
| 006 | MCP integration as a follow-on using official extension. | Avoid inventing duplicate protocol; v0.1 is not an MCP server. |
| 007 | MIT for this public reference implementation. | Permissive reuse with minimal obligations; no explicit patent grant and no license to unpublished technology. Maintainer must confirm publication rights. |

## Threat boundaries

Publisher -> registry: only authorized publishable directories; no credential detection or automatic declassification. Registry -> consumer: verify digest, size and metadata; independent pin trust needed. Consumer -> model: content remains untrusted and may contain prompt injection. Model -> tools: entirely host-governed, never authorized by this library. See SECURITY.md.
