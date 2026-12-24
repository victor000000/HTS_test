# HTS equity options integration

This project documents how to prepare the private HTS C++ SDK for local use. The broker supplies the trading and market-data libraries, headers, sample application and operating manuals. Git tracks the project’s integration notes, publication verifier and GitHub workflows.

Project version: **0.1.0**. [Version rule](docs/delivery.md)

## Use the project

- **Configure a local SDK.** Identify the SDK release and platform, match the broker’s test configuration to the correct API fields, and compile the supplied Linux sample offline. [Local SDK guide](docs/local-sdk.md)
- **See what market data the API delivers.** Quotes, depth, fields, exchanges, access needs and the open questions about storing the data. [Market data](docs/market-data.md)
- **Review a documentation change.** Check the exact files and Git history that would reach a reader. [Verification and delivery](docs/delivery.md)

## Verify a checkout

Start with a full clone of this repository on Linux. Switch to the branch under review and run the commands from its root. No SDK, credentials, service or environment file is required. For Linux x86-64, the [CI workflow](.github/workflows/ci.yml) lists the release archives and SHA-256 hashes. Compare the extracted binaries against trusted pins before use.

Use a full Git checkout, Python 3.9 or newer, Bash, actionlint 1.7.9 and Gitleaks 8.30.0. Place trusted copies of the two review tools on `PATH`. The Python verifier uses the standard library. A documentation checkout has all the inputs for this check.

```bash
git --version
python3 --version
actionlint -version
gitleaks version
python3 tools/test_verify.py -v
python3 tools/verify.py --commit HEAD
```

The verifier checks the publication allowlist, scans Git blobs and commit messages with redacted diagnostics, checks relative Markdown file links, parses shell examples and lints the workflows. Use `python3 tools/verify.py --staged` before committing. The native compile-and-link check is available separately to a licensed SDK holder. [Local SDK guide](docs/local-sdk.md)

The offline tests use temporary Git repositories and synthetic data. A passing verification prints path, blob and commit counts. Only the commit check covers reachable history. The verifier checks inline file links and shell syntax. Remote URLs, heading anchors and example execution are outside its scope. Always review the diff and commit messages manually for sensitive content.

## What goes into Git

The root ignore file admits individual project-owned files. Private archives and manuals, vendor source and binaries, account settings, endpoint lists, certificates, logs and screenshots belong in private storage. The verifier checks tracked paths as well, including files someone might have force-added. A release exposes the reviewed Git tree and its documentation. [Delivery procedure](docs/delivery.md)
