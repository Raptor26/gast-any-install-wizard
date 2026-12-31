# gast-any-install-wizard

One-command, cross-platform installer for [grep-ast](https://github.com/paul-gauthier/grep-ast)
(the `gast` context-aware code search tool from aider) — with the tree-sitter
grammar trap solved for you.

```bash
pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
```

An interactive wizard walks you through five stages, verifies the result, and
can be safely re-run at any time. macOS, Linux, Windows. No dependencies beyond
the Python standard library.

## Why this repository exists

Installing grep-ast itself is easy. Making it actually work on a restricted
network is not:

- **The grammar download trap.** grep-ast relies on
  [tree-sitter-language-pack](https://pypi.org/project/tree-sitter-language-pack/).
  Since 1.29.x the grammars are no longer bundled: the first `get_parser("cpp")`
  call downloads them from the network. On networks that block or throttle that
  download, the call hangs indefinitely or fails with a `DownloadError` — the
  tool looks broken even though it was installed correctly.
- **The offline fix is fiddly.** Version 0.13.0 ships all grammars inside the
  wheel and works fully offline, but pinning it by hand is tedious: any
  `pipx reinstall/upgrade grep-ast` pulls a fresh 1.29.x back in, and
  `pipx install --force` ignores `--python` for an existing environment, so
  switching interpreters requires a separate `pipx reinstall --python` step.
- **The setup differs per OS.** Homebrew + pipx on macOS, PEP 668
  ("externally managed environment") on modern Linux, shebang wrappers that
  don't exist on Windows.

This repository packages the whole procedure — interpreter choice, isolated
environment, grammar-pack version choice, wrapper, and a real verification —
into a single idempotent wizard, so a working `gast-any` is one command away on
any machine.

## What the wizard does

1. **Prerequisites** — checks/installs what your OS needs (Homebrew python3 +
   pipx on macOS; a usable `venv` on Linux; Python + pip on Windows).
2. **Isolated environment** — installs `grep-ast==0.8.1` into a dedicated
   environment, recreating it if the base interpreter changed.
3. **Grammar pack choice** — you pick:
   - `1.29.0` — latest; **requires internet** on first use (grammars are
     downloaded on demand);
   - `0.13.0` — **fully offline**; grammars are inside the ~31.5 MB wheel.
     Recommended on restricted networks.
4. **Wrapper** — creates `gast-any` with extra C++ extensions mapped to the cpp
   parser (`.hh`, `.ipp`, `.inl`, `.tpp`, `.tcc`, `.C`, `.cp`) on top of the
   stock ones.
5. **Verification** — actually loads the cpp parser (with a 300 s timeout and a
   progress indicator for the online variant) and runs a context search on a
   sample C++ file, checking the output — not just the exit code.

Every stage asks before changing anything; Ctrl-C is safe; re-running continues
from what is already in place.

## Quick start

Requires Python 3.9+ on the target machine, plus `pipx` (or `uv` for the `uvx`
variant) to launch it. If you have neither, use the clone method below — it
only needs Python.

```bash
# macOS / Linux
pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
# or, with uv:
uvx --from git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
```

```powershell
# Windows — install Python first if you don't have it:
winget install Python.Python.3.13
pipx run --spec git+https://github.com/Raptor26/gast-any-install-wizard gast-any-install
```

After the wizard finishes, open a new terminal (so `~/.local/bin` is on PATH)
and use:

```bash
gast-any <identifier> <files...>
```

## Run from a clone

```bash
git clone https://github.com/Raptor26/gast-any-install-wizard
cd gast-any-install-wizard
python3 -m gast_any_wizard        # macOS / Linux
py -m gast_any_wizard             # Windows
```

## Per-OS layout

| OS | Environment | Wrapper |
| --- | --- | --- |
| macOS | Homebrew python3 + pipx: `~/.local/pipx/venvs/grep-ast` | `~/.local/bin/gast-any` |
| Linux | own venv: `~/.local/share/gast-any/venv` (no pipx needed, no PEP 668 issues) | `~/.local/bin/gast-any` |
| Windows | own venv: `%LOCALAPPDATA%\gast-any\venv` | `~/.local/bin/gast-any.cmd` |

On Linux and Windows the wizard manages the venv itself and recreates it
automatically when the system Python is upgraded.

## Caveats & troubleshooting

- **`pipx reinstall/upgrade grep-ast` pulls 1.29.x back in.** After any such
  reinstall, run this wizard again and pick option 2 (0.13.0, offline) if your
  network blocks grammar downloads.
- **Verification hangs or fails with `DownloadError`.** You chose 1.29.0 on a
  network that blocks the grammar download. Re-run the wizard and pick option 2.
- **`gast-any: command not found`.** `~/.local/bin` is not on PATH in the
  current terminal — open a new one (the wizard adds it to your shell rc /
  user PATH where it can).
