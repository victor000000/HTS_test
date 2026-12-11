# Verify and deliver the documentation

## Review the candidate

Use a full checkout and the tool versions listed in the [project guide](../README.md). Run these commands from the root. The verifier reads Git’s index or object database, so unstaged edits and private working files cannot substitute for the staged or committed content.

1. Compare the proposed paths with the individual exceptions in `.gitignore` and the file list in `tools/verify.py`. For a new owned file, review its provenance and add its exact path and required ancestors to both controls as appropriate. To rename or remove an owned file, move its old path from `FILES` to `RETIRED` in `tools/verify.py` so earlier commits still pass the history check, and drop its exception from `.gitignore`.
2. Stage only the named reviewed files. Run the staged verifier before inspecting or sharing any candidate diff. Review the staged content locally after the scan passes.
3. After committing, run the verifier on the exact outgoing commit. A change to a file, the index, or a commit message requires another check.

```bash
python3 tools/verify.py --staged
git diff --cached --stat
git diff --cached --check
```

```bash
candidate=$(git rev-parse --verify HEAD)
python3 tools/verify.py --commit "$candidate"
git show --no-patch --format=%H "$candidate"
```

The commit check walks every reachable commit, including merged history. Each historical path and mode must fit the allowlist. The scan covers the exact candidate tree, the distinct reachable blobs, tree path listings, and raw commit records including log messages. The Gitleaks policy extends the default rules with HTS login fields, client identifiers and concrete front addresses. Markdown checks resolve relative file links against the selected tree and syntax-check Bash and shell blocks offline. Actionlint validates both workflows. Investigate a failed scan locally using redacted diagnostics.

## Continuous integration

Pull requests and pushes to `main` run the **Verify publication** job on a GitHub-hosted Linux runner with read-only contents access. The checkout action is pinned to a commit and discards checkout credentials after fetching history. CI retrieves fixed versions of actionlint and Gitleaks and verifies the extracted executable digests before use. Local checks use preinstalled tools and run offline.

The hosted job verifies the publishable documentation and its instructions. Native compilation uses the licensed SDK on the operator’s machine. [Offline native check](local-sdk.md)

## Enable delivery in the destination repository

Once the owner selects a repository, protect `main` with reviewed changes and require **Verify publication**. Protect `docs-v*` tags against updates and deletion, and restrict creation to release maintainers. Configure the `docs-release` environment with required reviewers, prevention of self-review where supported, and deployments restricted to `main`. In that environment set `HTS_DOCS_RELEASE_ENABLED` to `true` after the protections are in place. An unset value keeps delivery disabled.

## Deliver an approved revision

1. Record the full SHA that passed CI on `main`. Create a protected **lightweight** `docs-vX.Y.Z` tag at that exact commit in the chosen repository.
2. Manually dispatch **Deliver HTS documentation** on `main`, entering that tag name. The workflow runs the same verification on the dispatch commit.
3. The environment reviewer checks the run SHA and tag before approval. The delivery job then resolves the remote tag again and requires a direct match to that SHA. Only this job receives contents write permission.
4. The workflow creates a GitHub Release pointing to the existing tag. The release records the commit and provides GitHub’s source snapshot. Its contents come from the reviewed tree.

## Recovery

| Failure | Recovery |
| --- | --- |
| A path or credential fails verification | Remove the private item from the publication candidate and inspect every affected commit and message. Re-run both staged and commit checks. If a credential reached a remote, use the owner’s incident and rotation process. |
| Verification reports shallow history | Use a full local checkout. Hosted CI requests complete history. |
| A tool checksum fails | Verify the release provenance and executable digest before changing a pin. Reuse the previously verified tools for local diagnosis. |
| The tag is missing, annotated or points elsewhere | Check the dispatch SHA and tag type. If `main` advanced, review its new SHA and select a fresh version. Keep existing release tags immutable. |
| A delivery run was interrupted | Inspect the existing tag and release. If the intended version already points to the verified SHA, delivery is complete. Otherwise resolve the discrepancy before a new dispatch. |
| Documentation needs correction | Review the correction or revert on `main`, run verification and deliver a new version. Earlier release SHAs remain available. |
