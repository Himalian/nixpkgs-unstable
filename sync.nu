#!/usr/bin/env nu

def main [
  --dry-run
] {
  let repo = (pwd)
  let workdir = (mktemp -d -t nixpkgs-unstable.XXXXXX | str trim)

  let cleanup = {||
    cd $repo
    try { git -C $repo worktree remove --force $workdir }
    if ($workdir | path exists) {
      rm -rf $workdir
    }
  }

  try {
    # 1. Create a temporary detached worktree
    git worktree add --detach $workdir HEAD

    # 2. Enter the temporary worktree
    cd $workdir

    # 3. Update flake.lock against upstream nixpkgs-unstable
    nix flake update --accept-flake-config

    # 4. Stage, commit, and push flake.lock only if changed
    git add flake.lock
    let changed = (git status --porcelain flake.lock | str trim)
    if ($changed | is-empty) {
      print "flake.lock is already up to date."
    } else if $dry_run {
      print "[dry-run] flake.lock changed; skipping commit and push."
      git diff --cached flake.lock
    } else {
      git commit -m "deps: sync nixpkgs-unstable with upstream"
      # 5. Push the new commit to remote main branch
      git push origin HEAD:refs/heads/main
    }
  } catch { |err|
    do $cleanup
    error make $err
  }

  # 6. Return and clean up the temporary worktree
  do $cleanup
}
