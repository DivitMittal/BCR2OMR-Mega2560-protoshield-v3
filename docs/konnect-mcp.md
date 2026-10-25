# Konnect MCP

This repository declares [Konnect](https://github.com/mixelpixx/Konnect), the
beta KiCad 10 MCP server, in `apm.yml`. It gives compatible coding agents
schematic, PCB, ERC/DRC, and manufacturing-export tools for this project.

## Prerequisites

1. Install KiCad 10.
2. Install Konnect using KiCad's **Plugin and Content Manager**: download the
   Windows `konnect-pcm-*-windows.zip` release, choose **Install from File**,
   and restart KiCad.
3. Make the installed Konnect binary available on `PATH`. With the default
   Windows Plugin Manager location, add this directory:

   ```text
   %USERPROFILE%\Documents\KiCad\10.0\3rdparty\plugins\com_github_mixelpixx_konnect\bin
   ```

## Install the APM dependency

From the repository root, run:

```powershell
apm install
apm compile
```

APM writes the `konnect` stdio MCP entry to Codex's `.codex/config.toml` and
Claude Code's `.mcp.json`, and compiles shared project rules for both clients.
These are ignored runtime outputs; maintain `apm.yml` and `.apm/instructions/`
instead. See [agent configuration](agent-configuration.md) for details. APM
configures the server entry; it does not install the Konnect executable. To
use PCB tools, open the target board in KiCad first and enable its KiCad API if
prompted. Schematic tools and `kicad-cli` checks can work without an active PCB
Editor session.
