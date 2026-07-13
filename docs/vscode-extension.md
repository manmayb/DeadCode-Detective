# VS Code extension

> Inline diagnostics powered by the CLI's JSON output.

**Source:** [`vscode-extension/`](../vscode-extension/) (plain JavaScript, no bundler) ·
**Status:** dev-install only (not published to the Marketplace)

## How it works

The extension is a thin client over the CLI. It does **not** re-implement any analysis.

```mermaid
sequenceDiagram
    participant U as User / onSave
    participant Ext as extension.js
    participant CLI as deadcode (PATH)
    participant VS as VS Code Diagnostics

    U->>Ext: run "DeadCode Detective: Scan" (or save)
    Ext->>CLI: execFile deadcode scan <cwd> --json <extraArgs>
    CLI-->>Ext: JSON on stdout
    Ext->>Ext: JSON.parse(stdout)
    loop findings
        Ext->>VS: add Diagnostic(range, "name: reason")
    end
    Ext->>U: "N finding(s)" (unless silent)
```

Key details:

- Command invoked: `deadcode scan <workspaceFolder> --json` plus `deadcode.extraArgs`.
- The CLI exits `1` when findings exist; the extension still parses stdout, so this is fine.
- Findings map to `DiagnosticSeverity.Warning`; `diag.code` is the finding kind, `diag.source`
  is `"DeadCode Detective"`.
- Line numbers are 1-based in JSON and converted to 0-based ranges.

## Commands

| Command | ID | Action |
|---|---|---|
| DeadCode Detective: Scan Workspace | `deadcode.scan` | Run a scan and populate diagnostics |
| DeadCode Detective: Clear Diagnostics | `deadcode.clear` | Clear the diagnostic collection |

## Settings

| Setting | Default | Description |
|---|---|---|
| `deadcode.command` | `deadcode` | CLI command to run (must be on `PATH`) |
| `deadcode.extraArgs` | `["--no-fail", "--no-cache"]` | Extra args appended to the scan |
| `deadcode.scanOnSave` | `false` | Re-scan on file save |

The default `extraArgs` use `--no-fail` (exit code is irrelevant in-editor) and `--no-cache`
(always reflect the current buffer state on disk).

## Requirements & limitations

- **Requires the CLI on `PATH`.** The extension is not bundled with the Python package; install
  DeadCode Detective separately (`pip install -e .`).
- Not a Language Server — there is no incremental analysis or hover/quick-fix support.
- Diagnostics are whole-workspace, recomputed per scan.

## Local install (dev)

See [`vscode-extension/README.md`](../vscode-extension/README.md) for loading the extension in
an Extension Development Host. Publishing is tracked in [roadmap.md](roadmap.md).
