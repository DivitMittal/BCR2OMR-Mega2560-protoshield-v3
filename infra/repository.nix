# Repository identity and desired GitHub settings. Import the existing repo
# before applying; see README.md in this directory.
let
  owner = "DivitMittal";
  repository = "BCR2OMR-Mega2560-protoshield-v3";
in {
  terraform = {
    required_version = ">= 1.6.0";
    required_providers.github = {
      # Explicit host keeps the provider identity/lockfile shared by both CLIs.
      source = "registry.terraform.io/integrations/github";
      version = "~> 6.13.0";
    };
  };

  # Authentication is read from GITHUB_TOKEN, never from the Nix store.
  provider.github.owner = owner;

  resource.github_repository.this = {
    name = repository;
    description = "Arduino Mega 2560 circuit design and Keyestudio KS0005 ProtoShield V3 assembly reference in KiCad.";
    visibility = "private";
    topics = [
      "arduino"
      "arduino-mega-2560"
      "electronics"
      "hardware"
      "kicad"
      "pcb"
      "protoshield"
    ];

    # Retain current features/merge policy; documentation lives in Git.
    has_issues = true;
    has_projects = true;
    has_wiki = false;
    has_discussions = false;
    allow_merge_commit = true;
    allow_squash_merge = true;
    allow_rebase_merge = true;
    delete_branch_on_merge = false;
    archived = false;

    archive_on_destroy = true;
    lifecycle.prevent_destroy = true;
  };

  resource.github_branch_default.this = {
    repository = "\${github_repository.this.name}";
    branch = "main";
    rename = true;
  };
}
