"""Verify the Git index or the complete reachable HTS documentation publication."""

import argparse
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
    "README.md",
    "docs/delivery.md",
    "docs/local-sdk.md",
    "tools/verify.py",
}
# Paths that older commits may contain after a reviewed rename or deletion. A retired
# path must not reappear in the candidate; its historical blobs are still scanned.
RETIRED = set()
HISTORICAL = FILES | RETIRED
DIRECTORIES = {str(p) for name in HISTORICAL for p in Path(name).parents if p != Path(".")}
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\n]+)\)")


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
        else:
            mode, kind, oid = metadata.split()
            if kind == b"tree" and mode == b"040000" and name in DIRECTORIES:
                continue
        if name not in allowed or mode != b"100644":
            raise ReviewError("A path or file mode is outside the publication allowlist.")
        files[name] = oid.decode("ascii")
    return files, listing.replace(b"\0", b"\n")


def run_check(command, description, *, cwd, data=None):
    proc = subprocess.run(
        command, cwd=cwd, input=data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    if proc.returncode:
        raise ReviewError(f"{description} failed (exit {proc.returncode}).")


def check_markdown(snapshot, doc):
    fence = None
    block = []
    for line in doc.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            if fence is None:
                fence = line[3:].strip()
                block = []
            elif line == "```":
                if fence in ("bash", "sh"):
                    run_check([fence, "-n"], f"Shell block in {doc.name}", cwd=snapshot,
                              data=("\n".join(block) + "\n").encode())
                fence = None
            else:
                raise ReviewError(f"Malformed fenced block in {doc.name}.")
        elif fence is not None:
            block.append(line)
        else:
            for target in LINK.findall(line):
                url = urlsplit(target.strip("<>"))
                if url.scheme or url.netloc or not url.path:
                    continue
                path = (doc.parent / unquote(url.path)).resolve()
                if not path.is_relative_to(snapshot) or not path.is_file():
                    raise ReviewError(f"Invalid local file link in {doc.name}.")
    if fence is not None:
        raise ReviewError(f"Unclosed fenced block in {doc.name}.")


def verify(staged, revision, temp):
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
    for index, rev in enumerate(revisions):
        files, listing = files_in(rev, FILES if index == 0 else HISTORICAL)
        if index == 0 and files.keys() != FILES:
            raise ReviewError("The candidate is missing a required publication file.")
        (objects / f"tree-{index}.txt").write_bytes(listing)
        if rev is not None:
            (objects / f"commit-{rev}.txt").write_bytes(git("cat-file", "commit", rev))
        for name, oid in files.items():
            if index > 0 and oid in seen:
                continue
            data = git("cat-file", "blob", oid)
            if b"\0" in data:
                raise ReviewError("Binary content found at an allowlisted text path.")
            data.decode("utf-8")
            (objects / f"blob-{oid}.txt").write_bytes(data)
            seen.add(oid)
            if index == 0:
                path = snapshot / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)

    empty_ignore = temp / "empty-ignore"
    empty_ignore.touch()
    run_check(
        ["gitleaks", "dir", "--redact=100", "--no-banner", "--no-color",
         "--ignore-gitleaks-allow", "--gitleaks-ignore-path", str(empty_ignore),
         "--config", str(snapshot / ".gitleaks.toml"), str(snapshot.parent)],
        "Redacted content and Git object scan", cwd=temp,
    )
    for doc in sorted(snapshot.rglob("*.md")):
        check_markdown(snapshot, doc)
    workflows = sorted((snapshot / ".github/workflows").glob("*.yml"))
    run_check(["actionlint", *map(str, workflows)], "Workflow lint", cwd=snapshot)
    print(f"Verified {len(FILES)} paths, {len(seen)} blobs and "
          f"{0 if staged else len(revisions)} commit objects. Documentation and workflows passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--commit", default="HEAD", help="commit to review (default HEAD)")
    mode.add_argument("--staged", action="store_true", help="review the exact index")
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="hts-doc-check-") as directory:
            verify(args.staged, args.commit, Path(directory).resolve())
    except ReviewError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError):
        print("A required tool, path or UTF-8 input could not be read.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
