# nixpkgs-unstable

A minimal Nixpkgs flake wrapper with `allowUnfree = true` enabled and automated upstream channel syncing via GitHub Actions and `uv`.

## Synced Branches

Updated every 6 hours from `NixOS/nixpkgs`:

- `main` / `nixpkgs-unstable` -> `github:NixOS/nixpkgs/nixpkgs-unstable`
- `nixos-unstable` -> `github:NixOS/nixpkgs/nixos-unstable`

## Usage

### Run unfree packages directly (pure evaluation)

```sh
nix run github:Himalian/nixpkgs-unstable#antigravity-cli -- --version
```

### NixOS Registry Configuration

```nix
nix.registry.unstable.to = {
  type = "github";
  owner = "Himalian";
  repo = "nixpkgs-unstable";
  ref = "nixpkgs-unstable";
};
```

Then run packages without `--impure` or `NIXPKGS_ALLOW_UNFREE=1`:

```sh
nix run unstable#antigravity-cli -- --version
```

## Local Verification

Run a dry-run sync locally with `uv`:

```sh
uv run --script sync.py --dry-run
```

Or test the workflow locally with `act`:

```sh
act workflow_dispatch --input dry_run=true
```

## License

MIT (adapted from [numtide/nixpkgs-unfree](https://github.com/numtide/nixpkgs-unfree)).
