"""Detect unused images, SQL files, and orphaned JSON/YAML configs."""

from __future__ import annotations

import re
from pathlib import Path

from deadcode.core.models import Finding, FindingKind
from deadcode.core.plugin import Plugin
from deadcode.core.project import Project

IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".bmp", ".avif"]
SQL_EXTENSIONS = [".sql"]
CONFIG_EXTENSIONS = [".json", ".yaml", ".yml"]

# Text sources that may reference assets / configs
REFERENCE_EXTENSIONS = [
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".html",
    ".htm",
    ".md",
    ".mdx",
    ".vue",
    ".svelte",
    ".toml",
    ".ini",
    ".cfg",
    ".txt",
    ".sh",
    ".env",
    ".rs",
    ".go",
    ".java",
    ".rb",
    ".php",
]

# Config / manifest files that are live by convention
LIVE_CONFIG_NAMES = frozenset(
    {
        "package.json",
        "package-lock.json",
        "composer.json",
        "tsconfig.json",
        "jsconfig.json",
        "manifest.json",
        "vercel.json",
        "netlify.toml",
        "components.json",
        "openapi.json",
        "swagger.json",
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
        ".eslintrc.json",
        ".prettierrc.json",
        ".prettierrc.yml",
        ".prettierrc.yaml",
        "turbo.json",
        "nx.json",
        "angular.json",
        "nest-cli.json",
        "firebase.json",
        "now.json",
        "app.json",
        "expo.json",
    }
)

LIVE_CONFIG_PREFIXES = (
    "tsconfig.",
    "docker-compose.",
    ".eslintrc",
    ".prettierrc",
    "babel.config",
)

LIVE_CONFIG_DIRS = frozenset(
    {
        ".github",
        ".vscode",
        ".idea",
        ".husky",
        "node_modules",
    }
)


class AssetsPlugin(Plugin):
    """Detects unused images, SQL files, and orphaned JSON/YAML configs.

    Builds a single text "reference corpus" from all source-ish files and flags
    assets whose name/path never appears in it. Because matching is substring/regex
    based, it can miss computed or hashed URLs — see
    docs/detection-engine.md#assets-plugin.
    """

    name = "assets"

    def supported_extensions(self) -> list[str]:
        """Return the image, SQL, and config extensions this plugin scans."""
        return [*IMAGE_EXTENSIONS, *SQL_EXTENSIONS, *CONFIG_EXTENSIONS]

    def scan(self, project: Project) -> list[Finding]:
        """Flag assets/configs never referenced in the project's text corpus.

        Args:
            project: Read-only indexed project.

        Returns:
            Unused image, SQL, and config-file findings.
        """
        corpus = _build_reference_corpus(project)
        findings: list[Finding] = []
        findings.extend(self._unused_images(project, corpus))
        findings.extend(self._unused_sql(project, corpus))
        findings.extend(self._unused_configs(project, corpus))
        return findings

    def _unused_images(self, project: Project, corpus: str) -> list[Finding]:
        findings: list[Finding] = []
        corpus_lower = corpus.lower()
        for path in project.files_with_extensions(IMAGE_EXTENSIONS):
            rel = project.relative(path)
            if _is_referenced(path, rel, corpus, corpus_lower):
                continue
            findings.append(
                Finding(
                    kind=FindingKind.UNUSED_IMAGE,
                    name=path.name,
                    path=rel,
                    reason="Never referenced in code, CSS, HTML, or Markdown.",
                    plugin=self.name,
                )
            )
        return findings

    def _unused_sql(self, project: Project, corpus: str) -> list[Finding]:
        findings: list[Finding] = []
        corpus_lower = corpus.lower()
        for path in project.files_with_extensions(SQL_EXTENSIONS):
            rel = project.relative(path)
            # Alembic/raw SQL next to migration runners still need a string ref
            if _is_referenced(path, rel, corpus, corpus_lower):
                continue
            findings.append(
                Finding(
                    kind=FindingKind.UNUSED_SQL_FILE,
                    name=rel,
                    path=rel,
                    reason="Never imported or executed from project sources.",
                    plugin=self.name,
                )
            )
        return findings

    def _unused_configs(self, project: Project, corpus: str) -> list[Finding]:
        findings: list[Finding] = []
        corpus_lower = corpus.lower()
        for path in project.files_with_extensions(CONFIG_EXTENSIONS):
            rel = project.relative(path)
            if _is_live_config(path, rel):
                continue
            if _is_referenced(path, rel, corpus, corpus_lower):
                continue
            findings.append(
                Finding(
                    kind=FindingKind.UNUSED_CONFIG_FILE,
                    name=rel,
                    path=rel,
                    reason="Never loaded or referenced anywhere.",
                    plugin=self.name,
                )
            )
        return findings


def _build_reference_corpus(project: Project) -> str:
    chunks: list[str] = []
    for path in project.files_with_extensions(REFERENCE_EXTENSIONS):
        text = project.read_text(path)
        if text:
            chunks.append(text)
    # Also include .env* filenames content for cross-refs (env plugin owns unused keys)
    for path in project.files:
        if path.name.startswith(".env"):
            text = project.read_text(path)
            if text:
                chunks.append(text)
    return "\n".join(chunks)


def _is_referenced(path: Path, rel: str, corpus: str, corpus_lower: str) -> bool:
    """True if the file name or relative path appears in the reference corpus."""
    name = path.name
    stem = path.stem
    rel_posix = rel.replace("\\", "/")
    # Exclude the file's own contents from matching by checking corpus without it —
    # corpus is built from reference extensions only, so binary images aren't included.
    needles = [
        name,
        rel_posix,
        "./" + rel_posix,
        "/" + rel_posix,
        stem + path.suffix,
    ]
    # URL-ish and import-ish variants
    if path.suffix.lower() in {ext.lower() for ext in IMAGE_EXTENSIONS}:
        needles.append(f"/{name}")
        needles.append(f'"{name}"')
        needles.append(f"'{name}'")

    for needle in needles:
        if needle and needle in corpus:
            return True
        if needle and needle.lower() in corpus_lower:
            return True

    # Basename without relying on exact path (common for public/logo.png → logo.png)
    if name.lower() in corpus_lower:
        # Avoid short/generic stems like "a.png" false positives — require suffix context
        if len(stem) >= 3 or path.suffix.lower() in {".svg", ".png", ".jpg", ".webp"}:
            # Prefer word-ish boundary via regex
            pattern = re.compile(re.escape(name), re.IGNORECASE)
            if pattern.search(corpus):
                return True
    return False


def _is_live_config(path: Path, rel: str) -> bool:
    name = path.name
    if name in LIVE_CONFIG_NAMES:
        return True
    if any(name.startswith(prefix) for prefix in LIVE_CONFIG_PREFIXES):
        return True
    parts = Path(rel.replace("\\", "/")).parts
    if parts and parts[0] in LIVE_CONFIG_DIRS:
        return True
    # tsconfig.*.json
    if name.startswith("tsconfig") and name.endswith(".json"):
        return True
    return False
