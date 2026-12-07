"""Recursive, read-only project inventory for Design Kit."""
from __future__ import annotations

import mimetypes
import os
from collections import Counter
from pathlib import Path
from typing import Iterable


DEFAULT_EXCLUDED_DIRS = frozenset({
    ".git",
    "node_modules",
    "bower_components",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    ".cache",
})

EXTENSION_CATEGORIES = {
    "web_document": {".html", ".htm", ".xhtml"},
    "stylesheet": {".css", ".scss", ".sass", ".less", ".styl"},
    "script": {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte"},
    "template": {".hbs", ".handlebars", ".ejs", ".njk", ".liquid", ".twig", ".mustache", ".php"},
    "content": {".md", ".mdx", ".rst", ".txt", ".adoc"},
    "image": {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico", ".bmp", ".tif", ".tiff"},
    "font": {".woff", ".woff2", ".ttf", ".otf", ".eot"},
    "audio": {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac"},
    "video": {".mp4", ".webm", ".mov", ".m4v", ".ogv"},
    "data": {".json", ".jsonc", ".json5", ".yaml", ".yml", ".toml", ".xml", ".csv"},
    "archive": {".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar"},
    "document": {".pdf", ".doc", ".docx", ".odt", ".rtf"},
}

CONFIG_FILENAMES = {
    ".gitignore", ".gitattributes", ".editorconfig", ".npmrc", ".nvmrc",
    "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
    "pyproject.toml", "requirements.txt", "cargo.toml", "go.mod",
    "vite.config.js", "vite.config.ts", "webpack.config.js",
    "tsconfig.json", "jsconfig.json", "composer.json",
}


def classify_file(path: Path) -> str:
    name = path.name.lower()
    if name in CONFIG_FILENAMES or name.startswith(".env"):
        return "configuration"
    suffix = path.suffix.lower()
    for category, extensions in EXTENSION_CATEGORIES.items():
        if suffix in extensions:
            return category
    return "other"


def _is_inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def scan_project(
    root: str | os.PathLike[str],
    *,
    excluded_dirs: Iterable[str] | None = None,
) -> dict:
    """Inventory a project recursively without executing or modifying its files.

    Symlinks are recorded but never traversed. Build outputs such as _site,
    dist, build, public and out are deliberately included.
    """
    project_root = Path(root).expanduser().resolve(strict=True)
    if not project_root.is_dir():
        raise ValueError(f"Project root is not a directory: {project_root}")

    excluded = set(DEFAULT_EXCLUDED_DIRS if excluded_dirs is None else excluded_dirs)
    directories: list[dict] = [{"path": ".", "depth": 0}]
    files: list[dict] = []
    ignored: list[dict] = []
    errors: list[dict] = []

    def walk(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda item: (item.name.casefold(), item.name))
        except OSError as exc:
            relative = directory.relative_to(project_root).as_posix() or "."
            errors.append({"path": relative, "operation": "list_directory", "error": str(exc)})
            return

        for entry in entries:
            path = Path(entry.path)
            relative = path.relative_to(project_root).as_posix()
            try:
                if entry.is_symlink():
                    try:
                        target = path.resolve(strict=False)
                        target_inside = _is_inside(project_root, target)
                        target_text = target.relative_to(project_root).as_posix() if target_inside else str(target)
                    except OSError as exc:
                        target_inside = False
                        target_text = None
                        errors.append({"path": relative, "operation": "resolve_symlink", "error": str(exc)})
                    try:
                        link_target = os.readlink(path)
                    except OSError:
                        link_target = None
                    files.append({
                        "path": relative,
                        "name": entry.name,
                        "kind": "symlink",
                        "target": link_target,
                        "resolved_target": target_text,
                        "target_inside_root": target_inside,
                    })
                    continue

                if entry.is_dir(follow_symlinks=False):
                    if entry.name in excluded:
                        ignored.append({"path": relative, "kind": "directory", "reason": "excluded_directory"})
                        continue
                    depth = len(Path(relative).parts)
                    directories.append({"path": relative, "depth": depth})
                    walk(path)
                    continue

                if entry.is_file(follow_symlinks=False):
                    stat = entry.stat(follow_symlinks=False)
                    suffix = path.suffix.lower()
                    mime_type, _ = mimetypes.guess_type(entry.name)
                    files.append({
                        "path": relative,
                        "name": entry.name,
                        "kind": "file",
                        "extension": suffix,
                        "category": classify_file(path),
                        "mime_type": mime_type,
                        "size_bytes": stat.st_size,
                    })
                    continue

                ignored.append({"path": relative, "kind": "special", "reason": "unsupported_filesystem_entry"})
            except OSError as exc:
                errors.append({"path": relative, "operation": "inspect_entry", "error": str(exc)})

    walk(project_root)

    counts = Counter(item.get("category", item["kind"]) for item in files)
    total_bytes = sum(item.get("size_bytes", 0) for item in files)
    return {
        "schema_version": 1,
        "root": str(project_root),
        "summary": {
            "directory_count": len(directories),
            "file_count": sum(item["kind"] == "file" for item in files),
            "symlink_count": sum(item["kind"] == "symlink" for item in files),
            "ignored_count": len(ignored),
            "error_count": len(errors),
            "total_size_bytes": total_bytes,
            "files_by_category": dict(sorted(counts.items())),
        },
        "directories": directories,
        "files": files,
        "ignored": ignored,
        "errors": errors,
        "rules": {
            "recursive": True,
            "follows_symlinks": False,
            "executes_project_code": False,
            "modifies_project": False,
            "excluded_directory_names": sorted(excluded),
            "build_output_directories_included": ["_site", "dist", "build", "public", "out"],
        },
    }
