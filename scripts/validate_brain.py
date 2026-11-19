"""CI check: brain/ notes follow the schema and have no broken [[wikilinks]].

Schema (see brain/README.md):
- every note has YAML frontmatter with `type`, `created` (YYYY-MM-DD) and `tags` (list)
- `type` is one of ALLOWED_TYPES
- every [[wikilink]] resolves to a note (by file name, case-insensitive) in brain/
- the PARA folders, index.md and log.md exist (SB-7)
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BRAIN = ROOT / "brain"
PARA = ["inbox", "projects", "areas", "resources", "archive"]
ALLOWED_TYPES = {
    "index",
    "log",
    "project",
    "area",
    "resource",
    "research",
    "concept",
    "decision",
    "meeting",
    "review",
    "ai-session",
    "readme",
}
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)


def notes() -> list[Path]:
    return sorted(p for p in BRAIN.rglob("*.md") if ".obsidian" not in p.parts)


def check_note(path: Path, known: set[str]) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return [f"{rel}: missing YAML frontmatter"]
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        return [f"{rel}: invalid YAML frontmatter ({exc})"]

    errors: list[str] = []
    if meta.get("type") not in ALLOWED_TYPES:
        errors.append(f"{rel}: type must be one of {sorted(ALLOWED_TYPES)}")
    created = meta.get("created")
    if not isinstance(created, dt.date):
        errors.append(f"{rel}: created must be a YYYY-MM-DD date")
    if not isinstance(meta.get("tags"), list):
        errors.append(f"{rel}: tags must be a list")

    body = CODE_RE.sub("", text[match.end() :])
    for target in WIKILINK_RE.findall(body):
        name = Path(target.strip()).name.lower()
        if name not in known:
            errors.append(f"{rel}: broken link [[{target}]]")
    return errors


def main() -> int:
    errors: list[str] = []
    for folder in PARA:
        if not (BRAIN / folder).is_dir():
            errors.append(f"brain/{folder}/ is missing")
    for required in ["index.md", "log.md"]:
        if not (BRAIN / required).is_file():
            errors.append(f"brain/{required} is missing")

    all_notes = notes()
    known = {p.stem.lower() for p in all_notes}
    for note in all_notes:
        errors.extend(check_note(note, known))

    for e in errors:
        print(f"ERROR {e}")
    print(f"Checked {len(all_notes)} notes: {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
