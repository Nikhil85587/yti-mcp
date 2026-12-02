"""Check standalone and grouped brain skills against the Agent Skills format (SK-0.1).

- YAML frontmatter with `name` and `description`
- `name` is kebab-case, at most 64 characters, and matches the folder name
- `description` is non-empty and at most 1024 characters
- the skill cites at least one brain note with a [[wikilink]] (SB-3)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


def check_skill(folder: Path) -> list[str]:
    errors: list[str] = []
    skill_md = folder / "SKILL.md"
    if not skill_md.is_file():
        return [f"{folder.name}: missing SKILL.md"]

    text = skill_md.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return [f"{folder.name}: SKILL.md has no YAML frontmatter"]
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        return [f"{folder.name}: invalid YAML frontmatter ({exc})"]

    name = meta.get("name")
    desc = meta.get("description")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{folder.name}: name must be kebab-case and <= 64 chars (got {name!r})")
    elif name != folder.name:
        errors.append(f"{folder.name}: name {name!r} does not match folder name")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{folder.name}: description is required")
    elif len(desc) > 1024:
        errors.append(f"{folder.name}: description is longer than 1024 chars")
    if "[[" not in text[match.end() :]:
        errors.append(f"{folder.name}: must cite at least one brain note with [[...]] (SB-3)")
    return errors


def main() -> int:
    folders = []
    if SKILLS_DIR.is_dir():
        for folder in sorted(SKILLS_DIR.iterdir()):
            if not folder.is_dir():
                continue
            if folder.name == "brain":
                brain_skills = sorted(skill for skill in folder.iterdir() if skill.is_dir())
                if not brain_skills:
                    print("ERROR skills/brain/ contains no skill directories")
                    return 1
                folders.extend(brain_skills)
            else:
                folders.append(folder)
    if not folders:
        print("No skills found under skills/")
        return 1
    errors = [e for f in folders for e in check_skill(f)]
    for e in errors:
        print(f"ERROR {e}")
    print(f"Checked {len(folders)} skills: {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
