# Contributing

We welcome reproducible bug reports, interoperability examples, documentation fixes and tests that improve distribution integrity. Open an issue describing the user need, actual behavior, desired behavior and reproduction steps. Use synthetic material only. Do not commit credentials, private transcripts, customer data or proprietary skill packs.

1. Link the issue or requirement ID; explain the security impact and alternatives for significant changes.
2. Run `python -m pip install -e .` and `python -m unittest discover -s tests -v`.
3. Add a regression test for behavior changes and update relevant documentation and traceability.
4. Submit a focused pull request; distinguish tests actually run from tests expected to run. Review AI-generated code before submission.

Contributions must be authorized for release under MIT. Preserve copyright and third-party notices. No contributor assignment or commercial agreement is implied by contributing. Maintainers review changes; opening a PR does not grant tool permissions or guarantee acceptance.
