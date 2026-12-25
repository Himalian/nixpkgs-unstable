#!/usr/bin/env bash
# Sync a target branch's flake.lock with an upstream NixOS/nixpkgs channel.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
branch=${1:-main}
upstream_branch=${2:-nixpkgs-unstable}

workdir=$(mktemp -d)
cleanup() {
  cd "$here"
  git worktree remove --force "$workdir" 2>/dev/null || true
  rm -rf "$workdir"
}
trap cleanup EXIT

git fetch origin main

if git ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
  git fetch origin "$branch"
  git worktree add --detach "$workdir" "origin/$branch"
  branch_exists=true
else
  git worktree add --detach "$workdir" "origin/main"
  branch_exists=false
fi

cd "$workdir"

# Ensure flake.nix points to the target upstream channel
sed -i -E "s|github:NixOS/nixpkgs/[^\"]+|github:NixOS/nixpkgs/${upstream_branch}|" flake.nix

# Update flake.lock against upstream
nix flake update --accept-flake-config

if [[ -n $(git status --porcelain) ]]; then
  git add flake.nix flake.lock
  git commit -m "chore: update nixpkgs (${upstream_branch})"
fi

if [[ "$branch_exists" == false ]] || [[ "$(git rev-parse HEAD)" != "$(git rev-parse "origin/${branch}")" ]]; then
  git push origin "HEAD:${branch}"
fi
