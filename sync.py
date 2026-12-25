#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Sync target branches' flake.lock with upstream NixOS/nixpkgs channels."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

UPSTREAM_URL_PATTERN = re.compile(r'github:NixOS/nixpkgs/[^"]+')


@dataclass(frozen=True)
class SyncTarget:
    branch: str
    upstream: str
    mirrors: tuple[str, ...] = ()


DEFAULT_TARGETS: tuple[SyncTarget, ...] = (
    SyncTarget(branch="main", upstream="nixpkgs-unstable", mirrors=("nixpkgs-unstable",)),
    SyncTarget(branch="nixos-unstable", upstream="nixos-unstable"),
)


def run(
    cmd: list[str],
    *,
    cwd: Path,
    check: bool = True,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(cmd)}", flush=True)
    return subprocess.run(
        cmd,
        cwd=cwd,
        check=check,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def remote_branch_rev(repo_dir: Path, remote: str, branch: str) -> str | None:
    res = run(
        ["git", "ls-remote", "--heads", remote, f"refs/heads/{branch}"],
        cwd=repo_dir,
        check=False,
        capture=True,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return None
    return res.stdout.strip().split()[0]


def update_flake_input(flake_path: Path, upstream: str) -> None:
    content = flake_path.read_text(encoding="utf-8")
    updated, count = UPSTREAM_URL_PATTERN.subn(f"github:NixOS/nixpkgs/{upstream}", content)
    if count == 0:
        raise RuntimeError(f"Could not find github:NixOS/nixpkgs/<branch> in {flake_path}")
    if updated != content:
        flake_path.write_text(updated, encoding="utf-8")


def read_locked_rev(lock_path: Path) -> str:
    data = json.loads(lock_path.read_text(encoding="utf-8"))
    node_name = data["nodes"]["root"]["inputs"]["nixpkgs"]
    return data["nodes"][node_name]["locked"]["rev"]


def sync_target(
    repo_dir: Path,
    target: SyncTarget,
    *,
    remote: str,
    dry_run: bool,
) -> None:
    print(f"\n=== Syncing {target.branch} <- NixOS/nixpkgs/{target.upstream} ===", flush=True)

    remote_rev = remote_branch_rev(repo_dir, remote, target.branch)
    main_remote_rev = (
        remote_rev
        if target.branch == "main"
        else remote_branch_rev(repo_dir, remote, "main")
    )

    if remote_rev is not None:
        run(["git", "fetch", remote, target.branch], cwd=repo_dir)
        base_ref = f"{remote}/{target.branch}"
    elif main_remote_rev is not None:
        run(["git", "fetch", remote, "main"], cwd=repo_dir)
        base_ref = f"{remote}/main"
    else:
        # Fallback for local dry-run before the remote repository has any commits
        base_ref = "HEAD"

    workdir = Path(tempfile.mkdtemp(prefix=f"nixpkgs-sync-{target.branch}-"))
    try:
        run(["git", "worktree", "add", "--detach", str(workdir), base_ref], cwd=repo_dir)

        flake_path = workdir / "flake.nix"
        lock_path = workdir / "flake.lock"
        update_flake_input(flake_path, target.upstream)

        run(["nix", "flake", "update", "--accept-flake-config"], cwd=workdir)

        status = run(["git", "status", "--porcelain"], cwd=workdir, capture=True).stdout.strip()
        if status:
            run(["git", "add", "flake.nix", "flake.lock"], cwd=workdir)
            run(
                ["git", "commit", "-m", f"chore: update nixpkgs ({target.upstream})"],
                cwd=workdir,
            )

        head_rev = run(["git", "rev-parse", "HEAD"], cwd=workdir, capture=True).stdout.strip()
        locked_rev = read_locked_rev(lock_path)
        print(f"Resolved {target.branch}: commit={head_rev[:10]}, nixpkgs={locked_rev[:10]}", flush=True)

        destinations = (target.branch, *target.mirrors)
        for dest in destinations:
            dest_rev = remote_rev if dest == target.branch else remote_branch_rev(repo_dir, remote, dest)
            if dest_rev == head_rev:
                print(f"Branch {dest} is already up to date ({head_rev[:10]}).", flush=True)
                continue
            if dry_run:
                print(
                    f"[dry-run] Would push {head_rev[:10]} -> {remote}/{dest} "
                    f"(previous: {dest_rev[:10] if dest_rev else 'none'})",
                    flush=True,
                )
            else:
                run(["git", "push", remote, f"HEAD:refs/heads/{dest}"], cwd=workdir)
    finally:
        run(["git", "worktree", "remove", "--force", str(workdir)], cwd=repo_dir, check=False)
        shutil.rmtree(workdir, ignore_errors=True)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--branch",
        help="Single branch to sync (defaults to syncing all configured channels).",
    )
    parser.add_argument(
        "--upstream",
        help="Upstream NixOS/nixpkgs branch when --branch is specified (defaults to --branch).",
    )
    parser.add_argument(
        "--mirror",
        action="append",
        default=[],
        help="Additional branch name to mirror the synced commit to (repeatable).",
    )
    parser.add_argument(
        "--remote",
        default="origin",
        help="Git remote name (default: origin).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run flake update and commit in a temporary worktree without pushing.",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    repo_dir = Path(__file__).resolve().parent

    if args.branch:
        targets = (
            SyncTarget(
                branch=args.branch,
                upstream=args.upstream or args.branch,
                mirrors=tuple(args.mirror),
            ),
        )
    else:
        targets = DEFAULT_TARGETS

    for target in targets:
        sync_target(repo_dir, target, remote=args.remote, dry_run=args.dry_run)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
