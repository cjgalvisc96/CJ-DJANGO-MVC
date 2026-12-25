"""Lint and format the Python file an agent just edited.

Reads the tool call as JSON on stdin and exits 2 when problems remain, which hands them to the
agent. Unused imports are left alone: an import is often added one edit before the code that uses
it, and ``task check:linter`` still catches it.
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def ruff(root: Path, *args: str) -> str:
    command = ["uv", "run", "--no-sync", "ruff", *args]
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    return result.stdout if result.returncode else ""


def main() -> int:
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
    try:
        file = Path(json.load(sys.stdin)["tool_input"]["file_path"]).resolve().relative_to(root)
    except ValueError, KeyError, TypeError:
        return 0  # not a file of this project
    if file.suffix != ".py" or not (root / file).is_file():
        return 0

    ruff(root, "format", "--force-exclude", str(file))
    problems = ruff(
        root,
        "check",
        "--quiet",
        "--force-exclude",
        "--output-format=concise",
        "--extend-ignore=F401",
        str(file),
    )
    if problems:
        print(problems, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
