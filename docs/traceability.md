# Requirements traceability

| Requirement | Verification evidence |
|---|---|
| FR-01 | test_invalid_version_and_name, test_duplicate_yaml_and_alias, test_roundtrip |
| FR-02 | test_deterministic_idempotent, test_roundtrip |
| FR-03 | test_immutable_version, test_deterministic_idempotent |
| FR-04 | test_on_demand |
| FR-05 | test_bad_digest, test_unlisted_and_traversal, test_remote_wrong_pin, test_remote_traversal |
| FR-06 | test_tampered_blob, test_tampered_manifest, test_wrong_frontmatter_even_with_matching_hash |
| FR-07 | test_remote_discovery_and_read, test_server_read_only, test_host_header, test_remote_rejects_cleartext_outside_loopback, test_remote_rejects_credentials_and_paths, test_remote_redirect_rejected |
| FR-08 | test_published_code_is_never_executed |
| NFR-01 | test_symlink, test_case_collision, test_file_directory_collision, test_invalid_manifest_shape_and_size, test_total_size_limit, test_duplicate_json |
| NFR-02 | Local round-trip and test suite; dependency declaration review |
| NFR-03 | Integrity rejection tests above; CLI manual smoke test |
| NFR-04 | Clean source-only snapshot; final rights and disclosure review before publication (manual) |
| NFR-05 | All unit tests, CI workflow and engineering documentation; remote CI pending |

The matrix identifies checks, not a guarantee of exhaustive coverage. Tests were executed on Python 3.13.5. Remote GitHub CI and external MCP interoperability have not been verified. See release gates in requirements.md.
