# Agent configuration

[Microsoft APM](https://github.com/microsoft/apm) is the source-management layer
for this project's Codex and Claude Code setup. The setup was checked with
**APM CLI 0.35.0**.

## Maintained sources

| Path | Responsibility |
| --- | --- |
| `apm.yml` | Explicit `codex` and `claude` targets, compilation settings, Konnect MCP |
| `apm.lock.yaml` | Resolved dependencies and APM deployment ownership |
| `.apm/instructions/project.instructions.md` | Shared project rules |

Install Microsoft APM using its [installation instructions](https://microsoft.github.io/apm/getting-started/installation/).
The optional `nix develop` shell also provides `apm`.

## Bootstrap and regenerate

Run these commands from the repository root before starting either agent:

```sh
apm install
apm compile
```

`install` deploys MCP configuration and supported local primitives. `compile`
turns instruction sources into the context files/rules each target reads. Run
both after editing the sources; inspect and commit any resulting lockfile change.

Preview or validate instruction compilation without writing outputs:

```sh
apm compile --validate
apm compile --dry-run
```

Runtime outputs include Codex's `AGENTS.md` and `.codex/config.toml`, and Claude
Code's `.mcp.json` and `.claude/rules/` (or a generated `CLAUDE.md`, as required by
APM's compilation strategy). They are ignored by Git. The manifest, lockfile,
and `.apm/` instruction sources are tracked.

## Why `.codex/` still exists locally

Codex discovers project MCP configuration in `.codex/config.toml` in a trusted
project. APM generates that file at the client-required path; moving it under
`.apm/` would prevent normal discovery. The directory is a local runtime output,
not a second source of configuration. Personal model choices, credentials, and
machine-specific paths belong in user configuration or the local environment.

Claude Code discovers project MCP entries in `.mcp.json`. Both clients launch
the same `konnect` stdio command from `PATH`, without client-specific arguments.
Project guidance is supplied by APM's shared instructions. APM does not install
the Konnect binary; follow [the Konnect setup guide](konnect-mcp.md).

Use a fresh session after regenerating. Follow the client's normal project trust
and MCP activation prompts. Do not treat an MCP server listing as proof of live
KiCad IPC: verify the target board and response source before reporting success.

## References

- [APM install](https://microsoft.github.io/apm/reference/cli/install/)
- [APM compile](https://microsoft.github.io/apm/reference/cli/compile/)
- [APM manifest schema](https://microsoft.github.io/apm/reference/manifest-schema/)
- [Official OpenAI documentation: Codex project configuration](https://developers.openai.com/codex/config-basic)
