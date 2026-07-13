#!/usr/bin/env sh
# Regenerate the sample reports in examples/sample-reports/ from the fixture project.
# Absolute paths are rewritten to /path/to/sample_project for portability.
# Usage: sh scripts/regen-examples.sh
set -eu

FIXTURE="tests/fixtures/sample_project"
OUT="examples/sample-reports"
mkdir -p "$OUT"

deadcode scan "$FIXTURE" --json     --no-cache > "$OUT/report.json"
deadcode scan "$FIXTURE" --markdown --no-cache > "$OUT/report.md"
deadcode scan "$FIXTURE" --html     --no-cache > "$OUT/report.html"
deadcode scan "$FIXTURE" --github   --no-cache > "$OUT/github-report.md"

# Portability: strip the local absolute path.
ABS="$(cd "$FIXTURE" && pwd)"
for f in "$OUT/report.json" "$OUT/report.md" "$OUT/report.html" "$OUT/github-report.md"; do
  # Works on both GNU and BSD sed.
  sed "s#$ABS#/path/to/sample_project#g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done

echo "Regenerated reports in $OUT"
