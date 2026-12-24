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

The commit check walks every reachable commit, including merged history. Each historical path and mode must fit the allowlist. The scan covers the exact candidate tree, the distinct reachable blobs, tree path listings, and raw commit records including log messages. The Gitleaks policy extends the default rules with HTS login fields, client identifiers and concrete front addresses. A canary file confirms that Gitleaks read the scan directory. A failed scan lists each finding’s rule, location (path, blob, commit message or path listing) and line, never the matched text. Markdown checks resolve relative file links against the selected tree and syntax-check Bash and shell blocks, including indented and tilde fences, offline. Actionlint validates the workflows with its external shellcheck and pyflakes integrations disabled, so local and hosted runs agree. Checks after the secret scan show their tool output.

## Continuous integration

Pull requests and pushes to any branch run the **Verify publication** job on a GitHub-hosted Linux runner with read-only contents access. The checkout action is pinned to a commit and discards checkout credentials after fetching history. CI retrieves fixed versions of actionlint and Gitleaks and verifies the extracted executable digests before use. The job runs the regression suite before checking the event SHA. Local checks use preinstalled tools and run offline.

The **Trusted secret scan** job uses the read-only `pull_request` event for changes targeting `main`. It loads the verifier and Gitleaks policy from the exact base commit and scans the proposed merge commit as data. On a push to `main`, it scans the pushed commit against the previous tip of `main`. Both runs use `--scan-only` with full Git history. The scanner reads every reachable object without running candidate code. Inspect flagged objects privately by their Git object IDs.

The workflow definition itself comes from the revision being checked. Review changes to the workflow, verifier, policy and publication allowlist before merging. Check that **Trusted secret scan** ran on the current candidate alongside **Verify publication**. A green publication check alone does not establish that the base policy ran.

The hosted job verifies the publishable documentation and its instructions. Native compilation uses the licensed SDK on the operator’s machine. [Offline native check](local-sdk.md)

## Enable delivery in the destination repository

Before enabling delivery, protect `main` with reviewed changes and require **Verify publication** and **Trusted secret scan**. Require code-owner or maintainer review for `.github/workflows/`, `.gitleaks.toml`, `.gitignore` and `tools/verify.py`. Protect `docs-v*` tags against updates and deletion, and restrict creation to release maintainers. Configure the `docs-release` environment with required reviewers, prevention of self-review where supported, and deployments restricted to `main`. In that environment set `HTS_DOCS_RELEASE_ENABLED` to `true` after the protections are in place. An unset value keeps delivery disabled.

## Version numbers

The project version covers this documentation and its checks. It is separate from the SDK versions and from the version of the program filed with the broker. The current number is in the [project guide](../README.md).

- **0.1.0** is the first numbered state, with the market-data page and the tested verifier.
- Raise the last number for corrections that leave the meaning unchanged.
- Raise the middle number for a new page, a new check or a changed statement about the API.
- Use **1.0.0** for the first state after the broker has approved production access.

Change the number in the same commit as the content. The delivery tag is `docs-v` followed by that number.

## Deliver an approved revision

1. Record the full SHA that passed CI on `main`. Create a protected **lightweight** `docs-vX.Y.Z` tag at that exact commit in the chosen repository.
2. Manually dispatch **Deliver HTS documentation** on `main`, entering that tag name. The workflow runs the same verification on the dispatch commit.
3. The environment reviewer checks the run SHA and tag before approval. The delivery job then resolves the remote tag again and requires a direct match to that SHA. Only this job receives contents write permission.
4. The workflow creates a GitHub Release pointing to the existing tag. The release records the commit and provides GitHub’s source snapshot. Its contents come from the reviewed tree.

## Recovery

| Failure | Recovery |
| --- | --- |
| A path or credential fails verification | Remove the private item from the publication candidate and inspect every affected commit and message. Re-run both staged and commit checks. If a credential reached a remote, use the owner’s incident and rotation process. |
| A Markdown link fails | Check the reported line and target against the staged or committed tree. Check spelling and case. |
| Verification reports shallow history | Use a full local checkout. Hosted CI requests complete history. |
| A tool checksum fails | Verify the release provenance and executable digest before changing a pin. Reuse the previously verified tools for local diagnosis. |
| The tag is missing, annotated or points elsewhere | Check the dispatch SHA and tag type. If `main` advanced, review its new SHA and select a fresh version. Keep existing release tags immutable. |
| A delivery run was interrupted | Inspect the existing tag and release. If the intended version already points to the verified SHA, delivery is complete. Otherwise resolve the discrepancy before a new dispatch. |
| Documentation needs correction | Review the correction or revert on `main`, run verification and deliver a new version. Earlier release SHAs remain available. |
