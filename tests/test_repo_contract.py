"""Host-free checks for the public documentation contract."""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
README = REPO_ROOT / "README.md"
INSTALL = REPO_ROOT / "install.md"
PYPROJECT = REPO_ROOT / "pyproject.toml"
PY37_MARKERS = (
    'requires-python = ">=3.7"',
    '"Programming Language :: Python :: 3.7"',
    "python_version<'3.8'",
    "python_version>='3.7'",
    'target-version = "py37"',
)


def test_core_floor_meets_org_baseline():
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(r"dcc-mcp-core>=(\d+\.\d+\.\d+),<1\.0\.0", text)
    assert match is not None
    assert tuple(map(int, match.group(1).split("."))) >= (0, 22, 2)
    assert "0.22.2" in README.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", [README, INSTALL])
def test_pypi_install_is_the_primary_path(path):
    text = path.read_text(encoding="utf-8")
    assert "python -m pip install dcc-mcp-reaper" in text
    assert "dcc-mcp-cli update apply" in text
    assert "python -m pip install dcc-mcp-cli" not in text
    assert "pip install ./dcc_mcp_reaper-" not in text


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
