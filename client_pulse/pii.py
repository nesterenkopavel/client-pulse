"""A conservative PII guard for files that are about to become public.

The scanner is intentionally noisy. A false positive costs a manual look; a
missed client name or personal email costs far more. It checks:

* email addresses;
* phone-like sequences with at least ten digits;
* social handles;
* an optional dictionary of names, matched as whole words.

It never modifies files. Run it in CI or before publishing a report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "phone": re.compile(r"(?<![\w.-])\+?\d[\d ()-]{8,}\d(?![\w.-])"),
    "handle": re.compile(r"(?<![\w@])@[A-Za-z0-9_]{3,}"),
}

TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".csv",
    ".json",
    ".yml",
    ".yaml",
    ".py",
    ".html",
    ".js",
    ".toml",
    ".ini",
    ".cfg",
}

SKIP_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".pytest_cache",
}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    value: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.kind}: {self.value}"


def scan_text(
    text: str,
    *,
    path: str = "<text>",
    names: Optional[Iterable[str]] = None,
) -> list[Finding]:
    findings: list[Finding] = []
    name_patterns = [
        re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE)
        for name in (names or [])
        if name.strip()
    ]
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(line):
                findings.append(Finding(path, number, kind, match.group(0)))
        for pattern in name_patterns:
            for match in pattern.finditer(line):
                findings.append(Finding(path, number, "name", match.group(0)))
    return findings


def scan_file(path: str | Path, names: Optional[Iterable[str]] = None) -> list[Finding]:
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    return scan_text(text, path=str(source), names=names)


def iter_text_files(root: str | Path) -> Iterable[Path]:
    base = Path(root)
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRECTORIES for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_EXTENSIONS:
            yield path


def scan_tree(
    root: str | Path, names: Optional[Iterable[str]] = None
) -> list[Finding]:
    findings: list[Finding] = []
    for path in iter_text_files(root):
        findings.extend(scan_file(path, names=names))
    return findings
