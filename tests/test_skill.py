"""The skill is documentation an agent executes: a stale flag or warning code breaks it silently."""
import re
from pathlib import Path

from intent_labeler.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "skills/intent-labeler/SKILL.md").read_text(encoding="utf-8")


def test_frontmatter_names_the_directory():
    frontmatter = SKILL.split("---\n")[1]
    assert "name: intent-labeler\n" in frontmatter
    description = re.search(r"^description: (.+)$", frontmatter, re.M).group(1)
    assert len(description) <= 1024  # limit of the SKILL.md format


def test_flags_exist_in_the_cli():
    known = set(build_parser()._option_string_actions)
    assert set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", SKILL)) <= known


def test_every_warning_is_explained_and_none_is_invented():
    code = (ROOT / "src/intent_labeler/features/form_decision/decide.py").read_text(encoding="utf-8")
    table = SKILL.split("| Warning |")[1].split("\n\n")[0]
    assert set(re.findall(r"^\| `(\w+)`", table, re.M)) == set(re.findall(r'"code": "(\w+)"', code))


def test_skill_env_example_is_the_repository_one_without_the_maintainer_section():
    main = (ROOT / ".env.example").read_text(encoding="utf-8")
    skill = (ROOT / "skills/intent-labeler/env.example").read_text(encoding="utf-8")
    assert main.startswith(skill.rstrip("\n")) and "N8N_" not in skill


def test_manual_names_only_real_flags_and_every_warning():
    manual = (ROOT / "docs/MANUAL.md").read_text(encoding="utf-8")
    known = set(build_parser()._option_string_actions)
    assert set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", manual)) <= known
    assert {flag for flag in known if flag.startswith("--") and flag != "--help"} <= set(re.findall(r"--[a-z-]+", manual))
    code = (ROOT / "src/intent_labeler/features/form_decision/decide.py").read_text(encoding="utf-8")
    assert set(re.findall(r'"code": "(\w+)"', code)) <= set(re.findall(r"`(\w+)`", manual))


def test_env_variables_exist_in_the_example():
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for name in re.findall(r"\b(?:INTENT|DATAFORSEO)_[A-Z_]+\b", SKILL):
        assert f"{name}=" in example, name
