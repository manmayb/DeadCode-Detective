# Scripts

Small helper scripts for local development. All are POSIX `sh` and expected to run from the
repository root.

| Script | Purpose |
|---|---|
| [`dev-setup.sh`](dev-setup.sh) | Create a venv and install the package with dev extras |
| [`selfscan.sh`](selfscan.sh) | Run DeadCode Detective against this repo (dogfooding) |
| [`regen-examples.sh`](regen-examples.sh) | Regenerate the sample reports under `examples/sample-reports/` |

Make them executable once with `chmod +x scripts/*.sh` if needed.
