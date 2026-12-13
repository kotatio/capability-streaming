# Security policy

## Status and reporting

Version 0.1 is an experimental reference implementation, not security-certified or production-ready. Report vulnerabilities privately via GitHub private vulnerability reporting if enabled by the maintainer; otherwise request a private contact channel without posting sensitive details. Do not disclose secrets or exploit data in public issues. No response-time SLA is promised.

## Trust model

- Publish only files you own or may redistribute. The publisher snapshots every supported file under the selected directory; it does not identify confidential business material or guarantee secret removal.
- Treat the local registry and source filesystem as trusted operator-controlled storage. Do not allow untrusted users, processes, symlinks in ancestors, or concurrent mutation of the source tree. No multi-tenant isolation or race-hardening against hostile local processes.
- The pin is an integrity reference, not a signature, identity, authorization or review record. Obtain it from an independently trusted channel and review the full manifest before use. A malicious publisher can create a valid but harmful skill.
- All retrieved instructions and scripts are untrusted. Do not grant tools, load instructions or execute code automatically. Host permissions and user approval remain necessary. Review nested skills separately.
- The HTTP demo is unauthenticated and loopback-only. Do not publish it to the internet, proxy sensitive data through it, or use it in production. It is not designed for denial-of-service resistance.
- Reads use bounded payloads and validate digest, byte count and metadata. Failures must prevent content use. No network activity occurs during local operations.
- This project does not guarantee prompt injection prevention, skill accuracy, malware detection, confidentiality, availability, disaster recovery or complete protection against malicious parsers. Keep dependencies patched and use a sandbox for untrusted workloads.
