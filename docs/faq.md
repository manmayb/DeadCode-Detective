# FAQ

## Is this an AI tool?

No. DeadCode Detective is a **static** analyzer — plain AST + regex + text matching. It does no
LLM/AI inference and makes no network calls at scan time. See
[limitations.md](limitations.md#non-goals-by-design).

## Does it run or import my code?

No. Analysis is entirely static; your code is never imported or executed. That is the main
reason it is safe to run in CI on untrusted branches, and also why runtime-resolved usage can
be missed ([ADR-0001](adr/0001-python-ast-over-runtime-inspection.md)).

## Why did it flag something that is actually used?

Detection is heuristic. The most common causes:

- **Python:** dynamic/string imports, `__all__` re-exports, or a name only used via reflection.
- **JS/TS:** a path alias other than `@/`, a barrel file, or framework file-based routing.
- **Assets:** the file is referenced only via a computed/CDN/hashed URL.
- **Env:** the key is read dynamically (`process.env[name]`) or by a secrets manager.

Fixes: add an [ignore rule](configuration.md), an allowlist entry, or improve the heuristic
(PRs welcome). See [detection-engine.md](detection-engine.md).

## Why did it miss something that is unused?

Symbol liveness is a **global name count**, not a call graph — a name collision with a used
symbol can mask an unused one. JS/TS has no reachability analysis from entry points. See
[limitations.md](limitations.md).

## Will `--fix` break my project?

`--fix` only deletes **whole unused files** of safe kinds; it never edits file contents and
refuses paths outside the project root. Always run `--fix --dry-run` first and review the diff —
deletions are trivially revertible with git. See [auto-fix.md](auto-fix.md).

## How do I make it not fail my CI?

By default `deadcode scan` exits `1` when findings exist (that is the point of a gate). Use
`--no-fail` per run, or set `fail_on_findings = false` in `pyproject.toml`. See
[cli-reference.md](cli-reference.md#exit-codes).

## Why is the cache not helping in CI?

The [cache](caching.md) is content-based (not `mtime`-based), so fresh checkouts *can* reuse it
— but only if `.deadcode_cache/` is **persisted** across runs. Add `actions/cache` as shown in
[github-action.md](github-action.md#persisting-the-cache-across-runs).

## Does `--jobs` make it faster?

Sometimes. Parallelism overlaps file I/O, but parsing is CPU-bound under the GIL, so extra
workers give limited speedup on parse-heavy repos. See [performance.md](performance.md).

## Which Python versions and platforms are supported?

Python **≥ 3.10** (CI covers 3.10 and 3.12). The tool is pure Python with tiny dependencies
(`typer`, `rich`, plus `tomli` on 3.10), so it runs on Linux, macOS, and Windows.

## How do I add support for another language?

Implement the [`Plugin`](plugin-system.md) contract and register it. There is no third-party
plugin API yet, so today that means adding a builtin — see
[plugin-system.md](plugin-system.md#adding-a-new-plugin).

## Where do I report bugs or ask questions?

See [SUPPORT.md](../SUPPORT.md). Security issues: [SECURITY.md](../SECURITY.md).
