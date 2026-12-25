"""Host-free checks for the public documentation contract."""

import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
README = REPO_ROOT / "README.md"
INSTALL = REPO_ROOT / "install.md"
PYPROJECT = REPO_ROOT / "pyproject.toml"
AGENTS = REPO_ROOT / "AGENTS.md"
PY37_MARKERS = (
    'requires-python = ">=3.7"',
    '"Programming Language :: Python :: 3.7"',
    "python_version<'3.8'",
    "python_version>='3.7'",
    'target-version = "py37"',
)
CORE_RANGE_PATTERN = r"dcc-mcp-core>=(\d+\.\d+\.\d+),<(\d+\.\d+\.\d+)"


def _version_tuple(value):
    return tuple(map(int, value.split(".")))


def _core_range(text):
    match = re.search(CORE_RANGE_PATTERN, text)
    assert match is not None
    return match.groups()


def test_core_floor_meets_org_baseline():
    floor, upper = _core_range(PYPROJECT.read_text(encoding="utf-8"))
    assert _version_tuple(floor) >= (0, 22, 2)
    assert _version_tuple(upper) == (1, 0, 0)


def test_readme_core_range_matches_manifest():
    assert _core_range(README.read_text(encoding="utf-8")) == _core_range(PYPROJECT.read_text(encoding="utf-8"))


def test_agents_guide_core_range_matches_manifest():
    assert _core_range(AGENTS.read_text(encoding="utf-8")) == _core_range(PYPROJECT.read_text(encoding="utf-8"))


def test_explicit_core_floor_install_is_documented():
    floor, upper = _core_range(PYPROJECT.read_text(encoding="utf-8"))
    command = 'python -m pip install "dcc-mcp-core>=%s,<%s"' % (floor, upper)
    for path in (README, INSTALL):
        assert command in path.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", [README, INSTALL])
def test_release_wheel_install_is_the_primary_path(path):
    text = path.read_text(encoding="utf-8")
    assert re.search(r"python -m pip install \./dcc_mcp_reaper-\d+\.\d+\.\d+-py3-none-any\.whl", text)
    assert "SHA-256" in text
    assert "not published on PyPI" in text
    assert "dcc-mcp-cli update apply" in text
    assert "python -m pip install dcc-mcp-reaper" not in text
    assert 'python -m pip install "dcc-mcp-reaper[external]"' not in text


def test_readme_declares_agent_gateway():
    text = README.read_text(encoding="utf-8")
    assert "## Agent control path" in text
    assert "dccmcp search --query" in text
    assert "dccmcp call <tool-slug>" in text
    assert not re.search(r"PIP-\d+", text)


def test_python_37_compatibility_is_retained():
    pyproject = PYPROJECT.read_text(encoding="utf-8")
    workflow = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for marker in PY37_MARKERS:
        assert marker in pyproject
    json_branches = re.findall(r"'(\[\{.*?\}\])'", workflow)
    if json_branches:
        for branch in json_branches:
            entries = json.loads(branch)
            assert any(entry.get("python") == "3.7" for entry in entries)
    else:
        assert 'python: "3.7"' in workflow
    assert "(supported until 2026-12-31)" in README.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", [README, INSTALL])
def test_markdown_structure_is_valid(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# dcc-mcp-reaper" or lines[0] == "# Installing dcc-mcp-reaper"
    assert sum(line.startswith("# ") for line in lines) == 1
    assert not any(line.startswith("#### ") for line in lines)
    assert all(not line.startswith("    ") for line in lines)
    assert not any(ord(character) > 0xFFFF for character in "\n".join(lines))
    assert path.read_bytes().endswith(b"\n")


@pytest.mark.parametrize("path", [README, INSTALL])
def test_code_fences_are_balanced(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    fences = [index for index, line in enumerate(lines) if line.startswith("```")]
    assert len(fences) % 2 == 0
    for start, end in zip(fences[::2], fences[1::2]):
        assert lines[end] == "```"
        assert not any(line.startswith("# ") for line in lines[start + 1 : end])


@pytest.mark.parametrize("path", [README, INSTALL])
def test_no_emoji_or_tab_indentation(path):
    text = path.read_text(encoding="utf-8")
    assert "\t" not in text
    for line in text.splitlines():
        if line.startswith("# "):
            assert not any(ord(character) > 0x7F for character in line)


def test_relative_links_resolve():
    for path in (README, INSTALL):
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if "://" in target or target.startswith("#"):
                continue
            relative = target.split("#", 1)[0]
            assert (path.parent / relative).exists(), "%s links to missing %s" % (path.name, relative)


def test_readme_toc_anchors_resolve():
    text = README.read_text(encoding="utf-8")
    headings = {
        re.sub(r"[^a-z0-9\- ]", "", line[3:].lower()).replace(" ", "-")
        for line in text.splitlines()
        if line.startswith("## ")
    }
    for anchor in re.findall(r"\]\(#([^)]+)\)", text):
        assert anchor in headings
