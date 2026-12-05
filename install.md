# Installing dcc-mcp-reaper

The adapter package is not published on PyPI yet. Download the release wheel
from [GitHub releases](https://github.com/dcc-mcp/dcc-mcp-reaper/releases),
verify its SHA-256 against the published digest, then install it. The v0.1.2
wheel still declares the older Core range, so install the current baseline
explicitly first:

```bash
python -m pip install "dcc-mcp-core>=0.22.2,<1.0.0"
python -m pip install ./dcc_mcp_reaper-0.1.2-py3-none-any.whl
```

For a local source checkout, use:

```bash
python -m pip install .
```

Install and enable the shared CLI before connecting an agent:

```bash
npx --yes clawhub@0.23.1 install @loonghao/dcc-mcp
```

From the installed Skill directory, run `python scripts/check_cli.py
--ensure-cli`, then keep the CLI current with `dcc-mcp-cli update apply`.

Check what the adapter can see at any time:

```bash
dcc-mcp-reaper doctor
```

The report's `host_available` field tells you whether REAPER is reachable. It is
`false` until the host-side setup below is complete — that is expected, not an
error.

## Transport 1: in-process ReaScript (default)

This is the default transport in code, intended to run inside REAPER as a
ReaScript. The repository and release wheel do not currently provide the
bootstrap script required to start it there. A usable in-process launch has not
been verified; the steps below describe prerequisites rather than a complete
installation procedure. The documented real-host validation used the external
route.

### 1. Install a matching Python

ReaScript Python requires Python to be installed separately, and **the
interpreter bitness must match REAPER's**: a 64-bit REAPER needs a 64-bit
Python. Any version from 2.7 through the current 3.x release works; this
adapter targets 3.7 and above.

### 2. Enable Python in REAPER

1. Open `Options > Preferences > Plug-Ins > ReaScript`.
2. Confirm REAPER detected your Python. If it did not, enter the Python install
   directory manually in the same panel.

An in-process service requires a host-loaded bootstrap and a REAPER PID. Running
`dcc-mcp-reaper serve --pid <reaper-pid>` in an ordinary shell does not inject
the REAPER API into that shell process.

## Transport 2: external (Web Browser Interface)

Use this when you want the adapter to run in a separate process. The
`reapy_boost` bridge still needs Python enabled inside REAPER, with a shared
library whose bitness matches the host, to run its server ReaScript.

### 1. Enable REAPER's Web Browser Interface

1. Open `Options > Preferences > Control/OSC/web`.
2. Add a new `Web browser interface` entry and note its port.

### 2. Install the client and configure REAPER once

Install the verified release wheel with the external extra:

```bash
python -m pip install "./dcc_mcp_reaper-0.1.2-py3-none-any.whl[external]"
```

Then configure the bridge:

```bash
python -c "import reapy_boost; reapy_boost.configure_reaper()"
```

The `external` extra installs `reapy-boost`, whose importable top-level package
is **`reapy_boost`**. The adapter tries that module first; if it is unavailable,
it accepts a legacy `reapy` module only when it exposes `get_reaper_version`.
That attribute check does not establish compatibility with every adapter tool.
The separate `reapy` distribution is not installed by the `external` extra.

`configure_reaper()` enables ReaScript Python, configures its shared-library
path, adds the Web Browser Interface, and registers the package's
`activate_reapy_server.py` in REAPER's Actions list. It edits REAPER's
configuration files; it does not remove the embedded-Python requirement.
**Restart REAPER** afterwards so those changes take effect.

### 3. Serve

```bash
export DCC_MCP_REAPER_TRANSPORT=external
dcc-mcp-reaper serve
```

Do not pass `--pid` on this transport: the adapter process owns its own
lifetime, and REAPER may restart independently.

## Verifying

`dcc-mcp-reaper doctor` reports, for the active transport:

- `transport` — which channel is in use.
- `host_version` / `host_available` — whether REAPER answered.
- `host_version_supported` — whether that version sits on a supported line.
- `python_bitness_ok` — a limited interpreter check, not a host comparison.
  For `in_process` it checks whether the current Python is 64-bit; for
  `external` it returns `true` without checking the host or its embedded
  Python. Verify matching bitness separately for the selected transport.

## Uninstall

```bash
pip uninstall dcc-mcp-reaper
```

On the external transport, remove the registered `activate_reapy_server.py`
action and the Web Browser Interface added for reapy, then restart REAPER.
Keep any Python configuration that other ReaScripts still use.
