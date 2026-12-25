# nixpkgs-unstable

A minimal Nixpkgs flake wrapper with `allowUnfree = true` enabled and automated upstream channel syncing via GitHub Actions.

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

## License

MIT (adapted from [numtide/nixpkgs-unfree](https://github.com/numtide/nixpkgs-unfree)).
