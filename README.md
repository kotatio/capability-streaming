# HUMEE Capability Streaming

**Make reusable expertise available to AI agents, on demand, with verifiable versions.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/kotatio/capability-streaming/actions/workflows/ci.yml/badge.svg)](https://github.com/kotatio/capability-streaming/actions/workflows/ci.yml)

Capability Streaming is an experimental, open-source reference implementation for publishing, discovering and retrieving versioned [Agent Skills](https://agentskills.io/specification). A skill is a portable set of instructions and supporting files, not a model or a grant of permissions.

Our longer-term vision is an ecosystem where human expertise can be represented as reusable capabilities and made available to software when needed. This release addresses one small but foundational part of that vision: reliable distribution of explicitly selected, immutable skill content.

## Why this project?

A developer can copy a skill into an agent workspace, but maintaining identical, reviewable versions across environments becomes harder as catalogs grow. A consumer needs to know which version it is using, which files were reviewed, and whether the content changed. Downloading every skill and every supporting file is unnecessary.

Capability Streaming provides a small reference registry and Python SDK to explore those problems. It complements Agent Skills and the official [Skills over MCP extension](https://modelcontextprotocol.io/extensions/skills/overview). It is **not a new Agent Skills standard or an MCP implementation**. MCP integration is planned; the HTTP demo is a separate, experimental transport.

## Status: 0.1.0, experimental

- Publish a skill directory as a content-addressed, immutable version.
- Discover metadata without retrieving skill instructions or supporting file contents.
- Review and pin a complete manifest; read individual files on demand.
- Verify exact file bytes, SHA-256 digests and SKILL.md metadata before returning content.
- Try the same workflow through a read-only loopback HTTP server.
- No model API calls, telemetry, runtime execution, automatic activation, or installation.

The repository is newly established. It does not claim production readiness, external adoption, compatibility certification, or that skill distribution proves the quality of expertise. Read [SECURITY.md](SECURITY.md) before using it. Use only material authorized for distribution.

## Quickstart

Requires Python 3.10+ and PyYAML. From the repository root:

```sh
git clone https://github.com/kotatio/capability-streaming.git
cd capability-streaming
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
capstream publish examples/skills/review-checklist --version 1.0.0
capstream list
```

Review the skill's source and its manifest digest. Copy the digest from the publication output for this trusted local example. In a real deployment, obtain the approved digest from an independently trusted source; discovery alone is not trust.

```sh
PIN='sha256:REPLACE_WITH_REVIEWED_DIGEST'
capstream manifest --pin "$PIN"
capstream read --pin "$PIN" SKILL.md
capstream read --pin "$PIN" references/checklist.md
```

Use a new version when any file changes. Republishing identical bytes is idempotent; overwriting an existing version with different content fails. The version and complete manifest are part of the approval identity.

### Try on-demand HTTP distribution

In one terminal:

```sh
capstream serve --port 8765
```

In another:

```sh
capstream remote-list --origin http://127.0.0.1:8765
capstream remote-manifest --origin http://127.0.0.1:8765 --pin "$PIN"
capstream remote-read --origin http://127.0.0.1:8765 --pin "$PIN" SKILL.md
```

The server is loopback-only, unauthenticated, read-only and intended for public/synthetic demo data. Do not expose it directly to the internet or use it for private content. The client also supports explicitly chosen HTTPS origins, with certificate validation and no redirects. It makes no network requests unless the caller selects a remote operation.

### Python SDK

```python
from capstream import Registry

registry = Registry('.capstream')
pin = registry.publish('examples/skills/review-checklist', '1.0.0')
print(registry.discover())
manifest = registry.manifest(pin)
# The publisher already trusts this example; in a real host, review the manifest
# and obtain explicit approval before loading any instructions.
raw = registry.read(pin, 'SKILL.md')
print(raw.decode('utf-8'))
```

### Use with an AI coding agent

This version uses the existing Agent Skills directory format. A developer can read the sample's verified instructions through the CLI and review them in their own agent workflow. The SDK does not configure Codex or any other agent, automatically install skills, or bypass approvals. Native host and MCP integration require further implementation and interoperability testing.

## Architecture

```mermaid
flowchart LR
    A[Approved skill directory] --> B[Publisher]
    B --> C[Immutable version reference]
    B --> D[Manifest + SHA-256 blob store]
    C --> E[Metadata discovery]
    E --> F[Operator reviews and pins manifest]
    F --> G[On-demand file request]
    D --> G
    G --> H[Verify digest, size and metadata]
    H --> I[Host receives untrusted content]
```

The consumer controls what it reads, what it trusts, and what it executes. A digest establishes integrity relative to a chosen manifest; it does not establish identity, authorization, safety, skill quality or provenance on its own.

## Engineering and governance

- [Requirements and acceptance criteria](docs/requirements.md)
- [Architecture and decisions](docs/architecture.md)
- [Manifest format and HTTP demo API](docs/specification.md)
- [JSON Schema](schemas/manifest-v1.schema.json)
- [Requirements-to-test traceability](docs/traceability.md)
- [Roadmap](docs/roadmap.md)
- [Security and limitations](SECURITY.md)
- [Contributing](CONTRIBUTING.md) and [governance](GOVERNANCE.md)

Run the test suite: `python -m unittest discover -s tests -v`. All 26 tests passed locally on Python 3.13.5. CI is configured for Python 3.10–3.13; see the linked workflow for current GitHub results.

## License

MIT for the code and original examples in this repository. A separately published skill may carry its own license; distribution does not grant rights not held by its publisher.
