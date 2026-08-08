from __future__ import annotations

import re
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_skill.py <skill-directory>", file=sys.stderr)
        return 2
    skill_dir = Path(sys.argv[1])
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        print(f"missing {skill_file}", file=sys.stderr)
        return 1
    text = skill_file.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        print("SKILL.md is missing YAML frontmatter", file=sys.stderr)
        return 1
    frontmatter = match.group(1)
    if not re.search(r"^name:\s*feiyangcut\s*$", frontmatter, flags=re.MULTILINE):
        print("skill name must be feiyangcut", file=sys.stderr)
        return 1
    description = re.search(r"^description:\s*(.+)$", frontmatter, flags=re.MULTILINE)
    if not description or "TODO" in description.group(1):
        print("skill description is missing", file=sys.stderr)
        return 1
    print("skill validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

