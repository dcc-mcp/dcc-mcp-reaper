# dcc-mcp-reaper

REAPER adapter for [DCC-MCP](https://github.com/dcc-mcp): session, project,
transport and track inspection for AI agents driving Cockos REAPER.

REAPER is the first digital audio workstation in the DCC-MCP ecosystem, filling
the general-purpose DAW gap alongside `dcc-mcp-wwise` (game audio middleware),
`dcc-mcp-premiere` and `dcc-mcp-kdenlive` (video timelines).

## Status

**Alpha.** The adapter ships read-only inspection tools. A real REAPER external
transport run is documented separately; the in-process route remains unverified
and the current host-free CI does not launch REAPER — see
[Unverified in CI](#unverified-in-ci).

| | |
|---|---|
| Host | REAPER 7.82 (Cockos), Windows / macOS / Linux |
| Supported lines | REAPER 6.x and 7.x |
| Python | `>=3.7` (supported until 2026-12-31) |
| Core | `dcc-mcp-core>=0.22.2,<1.0.0` |

## Install

The adapter package is not published on PyPI yet, so install the release wheel
from [GitHub releases](https://github.com/dcc-mcp/dcc-mcp-reaper/releases).
Verify the wheel's SHA-256 against the digest published with the release before
installing it. The v0.1.2 wheel still declares the older Core range, so install
the current baseline explicitly first:

```bash
python -m pip install "dcc-mcp-core>=0.22.2,<1.0.0"
python -m pip install ./dcc_mcp_reaper-0.1.2-py3-none-any.whl
```

For the out-of-process transport, install the same wheel with the optional
bridge:

```bash
python -m pip install "./dcc_mcp_reaper-0.1.2-py3-none-any.whl[external]"
```

For a local source checkout, use `python -m pip install .` or
`python -m pip install ".[external]"`.

The shared [DCC MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli) is the standard
way to install and enable agent access to the adapter; see
[Agent control path](#agent-control-path). The CLI does not publish this
adapter package, so use the verified wheel until a PyPI release exists.

See [install.md](install.md) for the host-side setup for each transport.

## Transports

REAPER is reachable two ways, and the one you pick decides what is possible.
The choice is recorded in [ADR 0001](docs/adr/0001-transport.md).

### `in_process` (default)

This transport is intended to run *inside* REAPER as a ReaScript Python script
and call the `RPR_*` API directly. The repository and release wheel do not
currently provide a ReaScript bootstrap; a usable in-process launch has not
been verified. Passing a REAPER PID to a standalone shell process does not put
that process inside REAPER.

- Full ReaScript API surface; no network hop.
- Requires a Python installed on the machine whose bitness matches REAPER
  (64-bit REAPER needs 64-bit Python), enabled under
  `Options > Preferences > Plug-Ins > ReaScript`.
- ReaScript Python has **no UI or graphics support** and **no
  `get_action_context()` support**. This adapter ships neither, so the limit
  does not bind here.

### `external`

The adapter runs in its own process and drives REAPER over REAPER's Web Browser
Interface through `reapy_boost` (installed by the `external` extra).

- Requires a matching Python shared library inside REAPER for reapy's server
  ReaScript, even though the adapter itself runs outside the host.
- Needs the Web Browser Interface enabled, plus a one-time `configure_reaper`
  and a REAPER restart.
- Narrower API surface, and each call is a network round trip — avoid polling in
  a tight loop.

The adapter imports `reapy_boost` first. If it is unavailable, it accepts a
legacy `reapy` module only when that module exposes `get_reaper_version`.
The `external` extra installs `reapy-boost`, not the legacy module; that
single attribute check does not prove the fallback supports every tool.

```bash
export DCC_MCP_REAPER_TRANSPORT=external
dcc-mcp-reaper serve
```

## Usage

```bash
dcc-mcp-reaper doctor          # readiness report as JSON
dcc-mcp-reaper --version
```

The doctor's `python_bitness_ok` is a limited signal, not a comparison with
REAPER's actual bitness. For `in_process`, it checks whether the current
interpreter is 64-bit; for `external`, it returns `true` without checking the
host or its embedded Python. Verify the required matching bitness separately.

## Agent control path

To install and enable the shared CLI, run:

Install the [dcc-mcp Skill](https://clawhub.ai/loonghao/skills/dcc-mcp), run
its bundled `python scripts/check_cli.py --ensure-cli` helper, then keep the
installed CLI current with `dcc-mcp-cli update apply`.

Agents reach the adapter through that shared gateway rather than importing the
package directly. These examples use a current
[DCC MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli) with the `dccmcp` command;
older installations may provide only the `dcc-mcp-cli` compatibility entry point:

```bash
dccmcp list
dccmcp search --query "list reaper tracks" --dcc-type reaper
```

Follow the returned `next_step` before describing or calling a tool:

```bash
dccmcp call <tool-slug> --json '{}'
```

## Bundled skills

| Skill | Tools |
|---|---|
| `reaper-session` | `session_info`, `list_projects` |
| `reaper-project` | `project_info` |
| `reaper-transport` | `transport_state` |
| `reaper-tracks` | `list_tracks` |

## Unverified in CI

CI runs contract checks, lint, packaging and a host-free pytest suite. It does
**not** currently launch REAPER.

The official REAPER Linux tarball documents headless operation in
`readme-linux.txt`: build a custom `libSwell.so` from WDL with `NOGDK=1` and use
it in the REAPER installation. This is a Linux build option, not a universal
command-line headless flag. A real running REAPER host and a configured
transport are still required. The adapter does not detect the host
display mode, so `doctor` reports `headless_host: null` (unknown).

The following are therefore **not verified by CI** and rely on manual host
validation:

- Any call that reaches the ReaScript API (`RPR_*`) or `reapy`.
- Bitness matching against a real 64-bit REAPER.
- Web Browser Interface setup and the `configure_reaper` one-time step.
- Real playback, render, and project-mutation behaviour.

When a host-side check is run manually, record it under `docs/validation/`. Do
not mark an item verified on the strength of a green CI run.

## Development

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m ruff check src tests
python -m ruff format --check src tests
python -m build
```

## License

MIT — see [LICENSE](LICENSE).
