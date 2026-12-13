# Experimental manifest v1

The manifest is a JSON object with `schema: "capstream/1"`, `name`, `version`, `frontmatter`, and `files`. The file list is sorted by path. Each file entry consists of `path`, `digest` (`sha256:` followed by 64 lowercase hex characters) and exact byte `size`. `SKILL.md` is mandatory. This release supports simple numeric MAJOR.MINOR.PATCH versions. The reference code adds cross-field and size constraints that are not all expressible in JSON Schema.

The manifest digest is SHA-256 of UTF-8 bytes from Python `json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)`. All accepted fields are strings, mappings, arrays or nonnegative integers. No claim of RFC 8785 compatibility. Other implementations need conformance vectors before interoperating. The file digest covers raw bytes; no normalization is applied.

Consumers obtain the pin independently, verify the manifest digest, select a listed file, verify its digest and byte size, and for SKILL.md compare the parsed metadata with the manifest. An updated manifest requires a new review. An approved pin is not a permission grant or publisher signature.

## Reference HTTP API (not MCP)

| Method | Path | Response |
|---|---|---|
| GET | `/v1/capabilities` | Array of name, version, description, digest discovery hints |
| GET | `/v1/manifests/<64 hex>` | Complete JSON manifest |
| GET | `/v1/files/<64 hex>/<relative path>` | Verified raw bytes |

Unavailable or invalid resources return 404. Demo server binds IPv4 loopback, checks Host, rejects query strings, and provides no write endpoints or authentication. No pagination or SLA. The client rejects redirects, bounds response bytes and requires HTTPS for non-loopback origins. Only select origins trusted to connect to; do not pass arbitrary model-provided URLs.

## Relationship to standards

- [Agent Skills specification](https://agentskills.io/specification): directory, SKILL.md and frontmatter conventions. The reference parser supports a constrained profile, not every possible YAML document.
- [Skills over MCP](https://modelcontextprotocol.io/extensions/skills/overview): official discovery, manifests and resource delivery. A future adapter should implement that extension as specified and keep version pinning, storage and release tooling beneath it; this document does not redefine the extension.
