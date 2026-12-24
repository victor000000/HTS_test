"""Verify the Git index or the complete reachable HTS documentation publication."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit


FILES = {
    ".gitignore",
    ".gitleaks.toml",
    ".github/workflows/ci.yml",
    ".github/workflows/release.yml",
    ".github/workflows/trusted-scan.yml",
    "README.md",
    "docs/delivery.md",
    "docs/local-sdk.md",
    "docs/market-data.md",
    "tools/verify.py",
    "tools/test_verify.py",
}
# Paths that older commits may contain after a reviewed rename or deletion. A retired
# path must not reappear in the candidate; its historical blobs are still scanned.
RETIRED = set()
HISTORICAL = FILES | RETIRED
DIRECTORIES = {str(p) for name in HISTORICAL for p in Path(name).parents if p != Path(".")}
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\n]*)\)")
CODE_SPAN = re.compile(r"(`+).+?\1")
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
SHELLS = {"bash": "bash", "sh": "sh", "shell": "sh"}
# Proves that Gitleaks reads the scan directory. Built in pieces so this source is not a finding.
CANARY_NAME = "hts-scan-canary.txt"
CANARY = "".join(["pass", "word", "=", "hts-canary-", "0000"]) + "\n"
MAX_REPORTED = 20


class ReviewError(Exception):
    """Diagnostics identify a check, never the contents of a finding."""


def git(*args):
    proc = subprocess.run(
        ["git", "--no-replace-objects", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if proc.returncode:
        raise ReviewError(f"Git could not complete {args[0]} (exit {proc.returncode}).")
    return proc.stdout


def files_in(revision, allowed):
    """List blobs; allowed=None accepts every path for a scan-only review."""
    if revision is None:
        listing = git("ls-files", "--stage", "-z")
    else:
        listing = git("ls-tree", "--full-tree", "-r", "-t", "-z", revision)
    files = {}
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        name = raw_name.decode("utf-8")
        if revision is None:
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise ReviewError("Resolve the index conflict before verification.")
            kind = b"commit" if mode == b"160000" else b"blob"
        else:
            mode, kind, oid = metadata.split()
            if kind == b"tree" and mode == b"040000" and (allowed is None or name in DIRECTORIES):
                continue
        if allowed is None:
            if kind != b"blob":
                continue
        elif name not in allowed or mode != b"100644":
            raise ReviewError("A path or file mode is outside the publication allowlist.")
        files[name] = oid.decode("ascii")
    return files, listing.replace(b"\0", b"\n")


def run_check(command, description, *, cwd, data=None, show_output=False):
    """Run a tool. Only checks that follow a passing secret scan may show tool output."""
    try:
        proc = subprocess.run(
            command, cwd=cwd, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
    except FileNotFoundError:
        raise ReviewError(f"{command[0]} is not installed or not on PATH.") from None
    if proc.returncode:
        if show_output:
            sys.stderr.write(proc.stdout.decode("utf-8", "replace"))
        raise ReviewError(f"{description} failed (exit {proc.returncode}).")


def scan_secrets(temp, config, labels):
    """Run Gitleaks and report rule, location and line of each finding, never its text."""
    canary = temp / "scan" / "tree" / CANARY_NAME
    canary.write_text(CANARY, encoding="utf-8")
    report = temp / "gitleaks.json"
    empty_ignore = temp / "empty-ignore"
    empty_ignore.touch()
    run_check(
        ["gitleaks", "dir", "--redact=100", "--no-banner", "--no-color", "--exit-code", "0",
         "--ignore-gitleaks-allow", "--gitleaks-ignore-path", str(empty_ignore),
         "--report-format", "json", "--report-path", str(report),
         "--config", str(config), str(temp / "scan")],
        "Secret scan", cwd=temp,
    )
    try:
        findings = json.loads(report.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ReviewError("Gitleaks did not produce a readable report.") from None
    finally:
        canary.unlink()
    real = [f for f in findings if Path(f["File"]).resolve() != canary]
    if len(real) == len(findings):
        raise ReviewError("Gitleaks did not detect the scan canary; the scan cannot be trusted.")
    if real:
        for finding in real[:MAX_REPORTED]:
            where = labels.get(str(Path(finding["File"]).resolve()), "an unlabelled scan file")
            print(f"  {finding['RuleID']}: {where}, line {finding['StartLine']}", file=sys.stderr)
        if len(real) > MAX_REPORTED:
            print(f"  ... and {len(real) - MAX_REPORTED} more", file=sys.stderr)
        raise ReviewError(f"Secret scan reported {len(real)} redacted finding(s).")


def link_path(target):
    target = target.strip()
    if target.startswith("<"):
        end = target.find(">")
        return target[1:end] if end > 0 else None
    return target.split()[0] if target else None


def check_markdown(snapshot, doc):
    name = doc.relative_to(snapshot)
    fence = None  # (indent, marker character, marker length, language, first line)
    block = []
    for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
        match = FENCE.match(line)
        if fence is None and match and not (match[2][0] == "`" and "`" in match[3]):
            info = match[3].split()
            fence = (len(match[1]), match[2][0], len(match[2]), info[0] if info else "", number)
            block = []
        elif fence is not None:
            indent, char, length, language, start = fence
            if (match and match[2][0] == char and len(match[2]) >= length
                    and not match[3].strip()):
                if language in SHELLS:
                    run_check([SHELLS[language], "-n"], f"Shell block at {name}:{start}",
                              cwd=snapshot, data=("\n".join(block) + "\n").encode(),
                              show_output=True)
                fence = None
            else:
                stripped = len(line) - len(line.lstrip(" "))
                block.append(line[min(indent, stripped):])
        else:
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                try:
                    destination = link_path(target)
                    if not destination:
                        raise ValueError
                    url = urlsplit(destination)
                    if url.scheme or url.netloc or not url.path:
                        continue
                    path = (doc.parent / unquote(url.path)).resolve()
                except ValueError:
                    raise ReviewError(f"Invalid link at {name}:{number}.") from None
                if not path.is_relative_to(snapshot) or not path.is_file():
                    raise ReviewError(f"Invalid local file link at {name}:{number}.")
    if fence is not None:
        raise ReviewError(f"Unclosed fenced block at {name}:{fence[4]}.")


def verify(staged, revision, temp, scan_only=False, gitleaks_config=None):
    if git("rev-parse", "--show-prefix").strip():
        raise ReviewError("Run the verifier from the project root.")
    revisions = [None]
    if not staged:
        if git("rev-parse", "--is-shallow-repository").strip() == b"true":
            raise ReviewError("Complete history is required for a commit scan.")
        commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").strip()
        revisions = git("rev-list", commit.decode("ascii")).decode("ascii").splitlines()

    snapshot = temp / "scan" / "tree"
    objects = temp / "scan" / "objects"
    snapshot.mkdir(parents=True)
    objects.mkdir()
    seen = set()
    blob_names = {}
    labels = {}
    for index, rev in enumerate(revisions):
        where = "the index" if rev is None else f"commit {rev[:12]}"
        allowed = None if scan_only else FILES if index == 0 else HISTORICAL
        files, listing = files_in(rev, allowed)
        if not scan_only and index == 0 and files.keys() != FILES:
            raise ReviewError("The candidate is missing a required publication file.")
        listing_file = objects / f"tree-{index}.txt"
        listing_file.write_bytes(listing)
        labels[str(listing_file)] = f"path listing of {where}"
        if rev is not None:
            record = objects / f"commit-{rev}.txt"
            record.write_bytes(git("cat-file", "commit", rev))
            labels[str(record)] = f"message or header of {where}"
        for name, oid in files.items():
            if not scan_only:
                blob_names.setdefault(oid, set()).add(name)
            if index > 0 and oid in seen:
                continue
            data = git("cat-file", "blob", oid)
            if not scan_only:
                if b"\0" in data:
                    raise ReviewError(f"Binary content found at {name} in {where}.")
                data.decode("utf-8")
            (objects / f"blob-{oid}.txt").write_bytes(data)
            seen.add(oid)
            # Scan untrusted trees by object ID. Never echo their paths or
            # materialize them alongside the canary in a trusted review.
            if scan_only:
                labels[str(objects / f"blob-{oid}.txt")] = f"blob {oid[:12]}"
                if index == 0 and not gitleaks_config and name == ".gitleaks.toml":
                    (snapshot / ".gitleaks.toml").write_bytes(data)
            elif index == 0:
                path = snapshot / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                labels[str(path)] = f"{name} in {where}"
    for oid, names in blob_names.items():
        labels[str(objects / f"blob-{oid}.txt")] = (
            f"blob {oid[:12]} ({', '.join(sorted(names))})")

    scan_secrets(temp, gitleaks_config or snapshot / ".gitleaks.toml", labels)
    objects_checked = 0 if staged else len(revisions)
    if scan_only:
        print(f"Scanned {len(seen)} blobs and {objects_checked} commit objects. No findings.")
        return
    for doc in sorted(snapshot.rglob("*.md")):
        check_markdown(snapshot, doc)
    workflows = sorted((snapshot / ".github/workflows").glob("*.yml"))
    # External linters are disabled so local and hosted runs give the same result.
    run_check(["actionlint", "-shellcheck=", "-pyflakes=", *map(str, workflows)],
              "Workflow lint", cwd=snapshot, show_output=True)
    print(f"Verified {len(FILES)} paths, {len(seen)} blobs and "
          f"{objects_checked} commit objects. Documentation and workflows passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--commit", default="HEAD", help="commit to review (default HEAD)")
    mode.add_argument("--staged", action="store_true", help="review the exact index")
    parser.add_argument("--scan-only", action="store_true",
                        help="only run the secret scan, over every reachable path")
    parser.add_argument("--gitleaks-config", type=Path, metavar="PATH",
                        help="trusted Gitleaks policy (default: the candidate's .gitleaks.toml)")
    args = parser.parse_args()
    config = args.gitleaks_config.resolve() if args.gitleaks_config else None
    try:
        with tempfile.TemporaryDirectory(prefix="hts-doc-check-") as directory:
            verify(args.staged, args.commit, Path(directory).resolve(), args.scan_only, config)
    except ReviewError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError):
        print("A required tool, path or UTF-8 input could not be read.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
