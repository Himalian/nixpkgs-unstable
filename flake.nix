{
  description = "Nixpkgs unstable with allowUnfree enabled";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { nixpkgs, ... }:
    let
      lib = nixpkgs.lib;
      eachSystem = lib.genAttrs lib.systems.flakeExposed;
    in
    {
      # Re-export common upstream attributes
      inherit (nixpkgs) lib nixosModules htmlDocs;

      # Expose legacyPackages with allowUnfree enabled
      legacyPackages = eachSystem (
        system:
        import nixpkgs {
          inherit system;
          config = {
            allowUnfree = true;
          };
        }
      );
    };
}
