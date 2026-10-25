{inputs, ...}: let
  # Store path names cannot contain spaces, so the directory is copied under a
  # sanitized name and the spaced filenames are referenced inside it.
  circuitDir = builtins.path {
    name = "bcr2omr-circuit";
    path = ../. + "/hardware/BCR2OMR Mega2560 Circuit";
  };
  schematic = "${circuitDir}/BCR2OMR Mega2560 Circuit.kicad_sch";
  board = "${circuitDir}/BCR2OMR Mega2560 Circuit.kicad_pcb";
in {
  imports = [inputs.git-hooks.flakeModule];

  perSystem = {
    pkgs,
    lib,
    ...
  }: {
    # nixpkgs marks KiCad broken on Darwin; Linux (including CI) still runs this check.
    checks = lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
      kicad-integrity =
        pkgs.runCommand "kicad-integrity" {
          nativeBuildInputs = [pkgs.kicad];
        } ''
          export HOME="$TMPDIR/home"
          mkdir -p "$HOME" "$out"

          # Do not pass --exit-code-violations yet: the imported board has no routing.
          # This check establishes that KiCad can parse both artifacts and emit its
          # authoritative ERC/DRC reports without hiding any reported violations.
          kicad-cli sch erc --format json --output "$out/schematic-erc.json" "${schematic}"
          kicad-cli pcb drc --format json --output "$out/board-drc.json" "${board}"

          test -s "$out/schematic-erc.json"
          test -s "$out/board-drc.json"
        '';
    };

    pre-commit = {
      check.enable = true;

      settings = {
        enable = true;
        package = pkgs.prek;
        gitPackage = pkgs.gitFull;
        src = ../.;
        excludes = ["flake.lock"];
        default_stages = ["pre-commit"];
        hooks = {
          ## Formatting
          treefmt.enable = false;
          trim-trailing-whitespace.enable = true;
          mixed-line-endings.enable = false;

          check-added-large-files = {
            enable = true;
            excludes = [
              ## Images
              "\\.png"
              "\\.jpg"
              "\\.jpeg"
              "\\.svg"
              "\\.gif"
            ];
          };
          check-case-conflicts.enable = true;
          check-executables-have-shebangs.enable = true;
          check-shebang-scripts-are-executable.enable = true;

          fix-byte-order-marker.enable = true;
          check-merge-conflicts.enable = true;
          detect-private-keys.enable = true;
        };
      };
    };
  };
}
