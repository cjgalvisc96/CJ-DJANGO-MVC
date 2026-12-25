"""The instructions agents follow must match the project: every task, link and skill they name
exists."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS = [
    ROOT / "AGENTS.md",
    ROOT / "README.md",
    *sorted((ROOT / "docs").rglob("*.md")),
    *sorted((ROOT / "infra").glob("*.md")),
    *sorted((ROOT / ".harness").rglob("*.md")),
]
SKILLS = sorted((ROOT / ".harness/skills").glob("*/SKILL.md"))
AGENTS = sorted((ROOT / ".harness/agents").glob("*.md"))

TASK_DEFINITION = re.compile(r"^  ([\w:]+):$", re.MULTILINE)
TASK_ALIASES = re.compile(r"^    aliases: \[(.+)\]$", re.MULTILINE)
# `task name` in inline code, and "task name" starting a line of a code block.
TASK_MENTION = re.compile(r"(?:`|^)task ([a-z]+(?::[a-z]+)*)", re.MULTILINE)
LINK = re.compile(r"\]\(([^)#\s]+)")


def _name(path: Path) -> str:
    return str(path.relative_to(ROOT))


@pytest.mark.parametrize("document", DOCUMENTS, ids=_name)
def test_every_task_named_exists(document: Path) -> None:
    taskfile = (ROOT / "Taskfile.yml").read_text()
    tasks = set(TASK_DEFINITION.findall(taskfile))
    for aliases in TASK_ALIASES.findall(taskfile):
        tasks.update(alias.strip() for alias in aliases.split(","))
    assert set(TASK_MENTION.findall(document.read_text())) <= tasks


@pytest.mark.parametrize("document", DOCUMENTS, ids=_name)
def test_every_relative_link_resolves(document: Path) -> None:
    targets = [link for link in LINK.findall(document.read_text()) if ":" not in link]
    assert [link for link in targets if not (document.parent / link).exists()] == []


def test_the_harness_has_skills_and_agents() -> None:
    assert SKILLS
    assert AGENTS


@pytest.mark.parametrize("file", [*SKILLS, *AGENTS], ids=_name)
def test_every_skill_and_agent_is_named_after_its_file(file: Path) -> None:
    name = file.parent.name if file.name == "SKILL.md" else file.stem
    header = file.read_text().split("---\n")[1]
    assert f"name: {name}\n" in header
    assert "\ndescription:" in header


@pytest.mark.parametrize(
    "link", ["CLAUDE.md", ".claude/agents", ".claude/commands", ".claude/rules", ".claude/skills"]
)
def test_tool_specific_files_link_to_the_harness(link: str) -> None:
    path = ROOT / link
    assert path.is_symlink(), f"{link} must be a link, not a copy"
    assert path.exists(), f"{link} is a dangling link"
