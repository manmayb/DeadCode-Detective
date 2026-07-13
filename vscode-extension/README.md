# DeadCode Detective — VS Code Extension

Highlights unused code findings from the `deadcode` CLI as editor diagnostics.

## Prerequisites

Install the CLI and ensure it is on your `PATH`:

```bash
pip install -e /path/to/DeadCode-Detective
```

## Install (development)

```bash
code --install-extension /path/to/DeadCode-Detective/vscode-extension
```

Or open this folder in VS Code and press **F5** to launch an Extension Development Host.

## Commands

- **DeadCode Detective: Scan Workspace**
- **DeadCode Detective: Clear Diagnostics**

## Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `deadcode.command` | `deadcode` | CLI binary |
| `deadcode.extraArgs` | `["--no-fail", "--no-cache"]` | Extra scan args |
| `deadcode.scanOnSave` | `false` | Rescan on save |
