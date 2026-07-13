const vscode = require("vscode");
const { execFile } = require("child_process");
const path = require("path");

/** @type {vscode.DiagnosticCollection} */
let diagnostics;

/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  diagnostics = vscode.languages.createDiagnosticCollection("deadcode");
  context.subscriptions.push(diagnostics);

  context.subscriptions.push(
    vscode.commands.registerCommand("deadcode.scan", () => runScan())
  );
  context.subscriptions.push(
    vscode.commands.registerCommand("deadcode.clear", () => diagnostics.clear())
  );

  const config = () => vscode.workspace.getConfiguration("deadcode");
  context.subscriptions.push(
    vscode.workspace.onDidSaveTextDocument(() => {
      if (config().get("scanOnSave")) {
        runScan(true);
      }
    })
  );
}

function deactivate() {
  if (diagnostics) {
    diagnostics.dispose();
  }
}

/**
 * @param {boolean} [silent]
 */
function runScan(silent = false) {
  const folder = vscode.workspace.workspaceFolders?.[0];
  if (!folder) {
    if (!silent) {
      vscode.window.showWarningMessage("DeadCode Detective: open a workspace folder first.");
    }
    return;
  }

  const config = vscode.workspace.getConfiguration("deadcode");
  const cmd = config.get("command") || "deadcode";
  const extra = config.get("extraArgs") || [];
  const cwd = folder.uri.fsPath;
  const args = ["scan", cwd, "--json", ...extra];

  if (!silent) {
    vscode.window.setStatusBarMessage("DeadCode Detective: scanning…", 5000);
  }

  execFile(cmd, args, { cwd, maxBuffer: 10 * 1024 * 1024 }, (err, stdout) => {
    // CLI exits 1 when findings exist unless --no-fail; still parse stdout
    let payload;
    try {
      payload = JSON.parse(stdout || "{}");
    } catch {
      if (!silent) {
        const msg = err ? String(err.message) : "failed to parse JSON output";
        vscode.window.showErrorMessage(`DeadCode Detective: ${msg}`);
      }
      return;
    }

    /** @type {Map<string, vscode.Diagnostic[]>} */
    const byFile = new Map();
    for (const finding of payload.findings || []) {
      const filePath = path.isAbsolute(finding.path)
        ? finding.path
        : path.join(payload.repository || cwd, finding.path);
      const line = Math.max(0, (finding.line || 1) - 1);
      const range = new vscode.Range(line, 0, line, 200);
      const severity = vscode.DiagnosticSeverity.Warning;
      const diag = new vscode.Diagnostic(
        range,
        `${finding.name}: ${finding.reason}`,
        severity
      );
      diag.source = "DeadCode Detective";
      diag.code = finding.kind;
      const list = byFile.get(filePath) || [];
      list.push(diag);
      byFile.set(filePath, list);
    }

    diagnostics.clear();
    for (const [filePath, diags] of byFile) {
      diagnostics.set(vscode.Uri.file(filePath), diags);
    }

    const count = (payload.findings || []).length;
    if (!silent) {
      vscode.window.showInformationMessage(
        count
          ? `DeadCode Detective: ${count} finding(s)`
          : "DeadCode Detective: no dead code detected"
      );
    }
  });
}

module.exports = { activate, deactivate };
