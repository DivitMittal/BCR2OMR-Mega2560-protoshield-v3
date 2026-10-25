{
  inputs,
  lib,
  ...
}: let
  customLib = import (inputs.infra-nixCfg + "/lib/custom.nix") {inherit (inputs.nixpkgs) lib;};
in {
  imports = [inputs.devshell.flakeModule];

  perSystem = {
    pkgs,
    config,
    ...
  }: {
    devshells.default = {
      devshell = rec {
        name = "BCR2OMR-Mega2560";
        motd = "{202}Welcome to {91}${name} {202}devshell!{reset} \n $(menu)";
        startup = {
          git-hooks.text = ''
            ${config.pre-commit.installationScript}
          '';
        };
        packages =
          lib.attrsets.attrValues {
            inherit
              (pkgs)
              ### LSPs & Formatters
              ## Nix
              nixd
              alejandra
              ## Source and structured-file inspection
              jq
              ripgrep
              ## Repository settings as Terraform JSON from Nix
              terranix
              opentofu
              ;
            ## AI context
            apm = customLib.mkUvxBin pkgs "apm" "--from apm-cli apm";
          }
          ## Electronics design: KiCad GUI and kicad-cli (ERC/DRC, plot, export).
          ## nixpkgs marks KiCad broken on Darwin, so macOS uses a native KiCad 10 install.
          ++ lib.optionals pkgs.stdenv.hostPlatform.isLinux [pkgs.kicad];
      };
    };
  };
}
