# HTS equity options integration

This project documents how to prepare the private HTS C++ SDK for local use. The broker supplies the trading and market-data libraries, headers, sample application and operating manuals. Git tracks the project’s integration notes, publication verifier and GitHub workflows.

## Use the project

- **Configure a local SDK.** Identify the SDK release and platform, match the broker’s test configuration to the correct API fields, and compile the supplied Linux sample offline. [Local SDK guide](docs/local-sdk.md)
- **Review a documentation change.** Check the exact files and Git history that would reach a reader. [Verification and delivery](docs/delivery.md)

## Verify a checkout

Use a full Git checkout, Python 3.9 or newer, Bash, actionlint 1.7.9 and Gitleaks 8.30.0. Place trusted copies of the two review tools on `PATH`. The Python verifier uses the standard library. A documentation checkout has all the inputs for this check.

```bash
git --version
python3 --version
actionlint -version
gitleaks version
python3 tools/verify.py --commit HEAD
```

The verifier checks the publication allowlist, scans Git blobs and commit messages with redacted diagnostics, checks relative Markdown file links, parses shell examples and lints both workflows. Use `python3 tools/verify.py --staged` before committing. The native compile-and-link check is available separately to a licensed SDK holder. [Local SDK guide](docs/local-sdk.md)

## What goes into Git

The root ignore file admits individual project-owned files. Private archives and manuals, vendor source and binaries, account settings, endpoint lists, certificates, logs and screenshots belong in private storage. The verifier checks tracked paths as well, including files someone might have force-added. A release exposes the reviewed Git tree and its documentation. [Delivery procedure](docs/delivery.md)
