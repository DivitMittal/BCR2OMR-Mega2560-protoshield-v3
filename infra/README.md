# GitHub repository settings

[`repository.nix`](repository.nix) declares this repository's GitHub description,
topics, private visibility, default branch, feature switches, and merge settings using
[Terranix](https://terranix.org/). It generates Terraform JSON for the
[`integrations/github` provider](https://registry.terraform.io/providers/integrations/github/latest/docs/resources/repository).
The target is the existing `DivitMittal/BCR2OMR-Mega2560-protoshield-v3`
repository. Its name and merge settings are preserved. Documentation stays in
Git rather than a separate wiki, which the provider reports disabled.

The Nix development shell provides `terranix` and **OpenTofu**, the Terraform
compatible CLI. Terraform 1.6+ can also consume the generated JSON: substitute
`terraform` for `tofu` in the commands below.

## First use

Start in the repository root on Linux/macOS or WSL with Nix installed:

```sh
nix develop
cd infra
export GITHUB_TOKEN="$(gh auth token)"
terranix repository.nix > repository.tf.json
tofu init
tofu import github_repository.this BCR2OMR-Mega2560-protoshield-v3
tofu import github_branch_default.this BCR2OMR-Mega2560-protoshield-v3
tofu plan -out=repository.tfplan
```

Alternatively, set `GITHUB_TOKEN` through your credential manager. The identity
must have repository administration access; a fine-grained token needs
Administration read/write and access to this private repository. The provider
also reads contents-related merge settings, so grant Contents read/write when
using a GitHub App token. No token is embedded in Nix or committed files.

Import binds the existing repository to local state; it does not create or edit
the GitHub repository. Run import once per new state, then inspect the plan. The
declared default branch is `main`; `rename = true` renames the existing default
branch rather than creating a separate branch. Stop if the plan
proposes creation, replacement, a visibility change, or unrelated settings.

Apply the reviewed saved plan explicitly:

```sh
tofu apply repository.tfplan
```

`prevent_destroy` blocks planned destruction while the resource remains in the
configuration. `archive_on_destroy` provides another safeguard if that lifecycle
guard is deliberately removed. Neither protects a resource removed from all
configuration or a repository deleted outside Terraform/OpenTofu.

## Subsequent changes

Edit `repository.nix`, regenerate JSON, and review a new plan:

```sh
terranix repository.nix > repository.tf.json
tofu validate
tofu plan -out=repository.tfplan
tofu apply repository.tfplan
```

Commit the provider lockfile `.terraform.lock.hcl` created by `init`, along with
the Nix source. Generated JSON, plans, providers, state, and credentials are
ignored by Git. State currently uses the local backend: preserve it securely
between runs, and coordinate a shared backend before multiple people apply
changes. Do not run competing states against the same repository.

The configuration manages repository settings. Design and documentation files
remain normal Git sources. The default branch is managed as `main` through
`github_branch_default.this`. Other branches, permissions, secrets, and paid
security features are not declared here.
