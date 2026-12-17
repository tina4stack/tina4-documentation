#!/usr/bin/env python3
# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
audit-truth.py — Catch documentation that references code that doesn't exist.

Usage:
    python3 scripts/audit-truth.py                  # report-only (exit 0)
    python3 scripts/audit-truth.py --strict         # fail on drift (CI gate)
    python3 scripts/audit-truth.py --check cli      # only the CLI check
    python3 scripts/audit-truth.py --check env      # only the env-vars check
    python3 scripts/audit-truth.py --check all      # default

What it checks
==============

1. **CLI commands** — every ``tina4 <subcommand>`` mentioned in any
   markdown doc must be a real subcommand of the ``tina4`` Rust CLI.
   Source of truth: parse ``--help`` from a binary BUILT FROM THE CLI
   SOURCE REPO (sibling ``../tina4``), not whatever ``tina4`` happens to
   be on PATH. An old global install predates recently added commands
   and would false-flag real docs — see ``_resolve_cli_binary`` for the
   resolution order (``$TINA4_CLI_BIN`` -> ../tina4 build -> PATH).

2. **Environment variables** — every ``TINA4_*`` mentioned in docs must
   appear in at least one framework source tree (read from a getenv()-
   style call). Source of truth: ripgrep across the four framework repos.

3. **Onboarding facts** — package identifiers, public documentation links,
   primary lifecycle commands, scaffold syntax, and the tina4-js development
   port must match the package manifests and unified Tina4 client source.

The script discovers source trees by walking ``..`` from the docs repo,
looking for the CLI repo ``tina4`` and the framework repos
``tina4-{python,php,ruby,nodejs,js}``. If a sibling is missing, the
corresponding check falls back (CLI: to a PATH binary) or is skipped
with a warning rather than failing — keeps local dev usable when you
only have one repo cloned.

Why this exists
===============

Tina4 docs drifted: ``tina4 env-migrate`` was promised in v3.12.0
release notes for months but never built. Same class of bug for 28+
other ``tina4 <command>`` references and an unknown number of
env-vars. This script is the gate that prevents recurrence.

Designed for CI
===============
- Report-only mode by default so it doesn't fight existing branches
- ``--strict`` flips it to a merge gate
- Per-check selection so you can ratchet (CLI first, env vars later)

Exit codes
==========
- 0 — no drift detected (or report-only mode)
- 1 — drift detected and ``--strict`` was passed
- 2 — couldn't locate the ``tina4`` CLI / framework sources
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Iterable

# The status glyphs (✓ ✗ —) are UTF-8. A default Windows console is cp1252 and
# raises UnicodeEncodeError when we print them, crashing the audit mid-report.
# Force UTF-8 on stdout/stderr so local Windows runs match CI (which is UTF-8).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ── Paths ─────────────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = REPO_ROOT.parent  # ../
# The test lab (lab/lab-env.sh, lab-env.ps1, up, check) sets and reads its own
# TINA4_LAB_* names and the TINA4_TEST_* coordinates. They are real, and the
# contributor docs name them, so the env check counts lab/ as a source too.
LAB_DIR = REPO_ROOT / "lab"

# The Rust CLI repo — sibling to the docs repo. This is the SOURCE OF TRUTH
# for the `tina4 <cmd>` grammar. We introspect a binary BUILT FROM THIS
# SOURCE rather than whatever `tina4` happens to be on PATH: an old global
# install (e.g. a 3.8.25 left over from months ago) predates recently added
# commands and would false-flag real docs (this is exactly how `tina4 setup`
# and `tina4 metrics` used to be reported as fake). See `_resolve_cli_binary`.
CLI_REPO = WORKSPACE_ROOT / "tina4"

# Doc directories to scan. We deliberately skip vendored/built outputs.
DOC_GLOBS: tuple[str, ...] = (
    "docs/**/*.md",
)
SKIP_PATH_FRAGMENTS: tuple[str, ...] = (
    "/.vitepress/dist/",
    "/.vitepress/cache/",
    "/node_modules/",
    # Legacy v2 docs: kept for users on v2.x. The commands documented
    # there (`tina4 start`, `tina4 initialize:run`, `tina4 migrate:create`,
    # etc.) are accurate for that version and shouldn't be flagged
    # against the v3 CLI.
    "/docs/v2/",
    # Published skills bundle (docs/public/skills/<ref>/...): a build artifact
    # staged by tina4/scripts/gen-skills-bundle.sh, byte-identical to the
    # framework repos' own .claude/skills files. It is skill-instruction markdown,
    # not authored docs prose, so it is exempt from the CLI-drift + em-dash gate;
    # its integrity is the sha256 manifest, not this audit.
    "/docs/public/skills/",
)

# Framework source roots, relative to WORKSPACE_ROOT. Each is optional —
# missing sibling repos turn into a warning, not a failure.
FRAMEWORK_SOURCES: dict[str, tuple[str, ...]] = {
    "python":  ("tina4-python/tina4_python",),
    "php":     ("tina4-php/Tina4",),
    "ruby":    ("tina4-ruby/lib/tina4",),
    "nodejs":  ("tina4-nodejs/packages",),
    "js":      ("tina4-js/src",),
}


# ── Helpers ───────────────────────────────────────────────────────────

def colour(s: str, code: str) -> str:
    if not sys.stdout.isatty():
        return s
    return f"\033[{code}m{s}\033[0m"


def red(s: str) -> str:    return colour(s, "31")
def green(s: str) -> str:  return colour(s, "32")
def yellow(s: str) -> str: return colour(s, "33")
def cyan(s: str) -> str:   return colour(s, "36")
def dim(s: str) -> str:    return colour(s, "2")


def find_doc_files() -> list[Path]:
    files: list[Path] = []
    for pattern in DOC_GLOBS:
        for path in REPO_ROOT.glob(pattern):
            # Match against the POSIX form so the forward-slash skip fragments
            # (e.g. "/docs/v2/") also match on Windows, where str(path) uses
            # backslashes — otherwise v2 docs leak into the audit locally.
            if any(frag in path.as_posix() for frag in SKIP_PATH_FRAGMENTS):
                continue
            files.append(path)
    return sorted(files)


def strip_code_fences(text: str) -> str:
    r"""Remove fenced code blocks. Inline code (single-backtick) is kept
    because docs often write things like ``run \`tina4 serve\`\`` — and
    that's exactly what we want to validate."""
    return re.sub(r"^```.*?^```", "", text, flags=re.DOTALL | re.MULTILINE)


# ── Check 1: CLI commands ─────────────────────────────────────────────

def _fmt_ver(v: tuple[int, int, int] | None) -> str:
    return ".".join(map(str, v)) if v else "unknown"


def _semver(text: str) -> tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def _cli_source_version() -> tuple[int, int, int] | None:
    """Version declared in the sibling CLI repo's ``Cargo.toml`` ``[package]``
    table — the real target the docs should match. ``None`` if the CLI repo
    isn't a sibling (keeps the check working when only the docs are cloned)."""
    cargo = CLI_REPO / "Cargo.toml"
    if not cargo.exists():
        return None
    section = ""
    for raw in cargo.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line
        elif section == "[package]" and line.startswith("version") and "=" in line:
            return _semver(line.split("=", 1)[1])
    return None


def _binary_version(binary: str) -> tuple[int, int, int] | None:
    try:
        out = subprocess.run(
            [binary, "--version"], capture_output=True, text=True,
            check=False, timeout=20,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return _semver(out)


def _sibling_cli_binary(src_ver: tuple[int, int, int] | None,
                        notes: list[str]) -> str | None:
    """Return a tina4 binary built from the sibling CLI source, or ``None``.

    Prefers an existing ``target/{release,debug}/tina4``. If none exists and
    ``cargo`` is available, builds it once so the grammar reflects committed
    source. Warns (never fails) when an existing build lags the source."""
    release = CLI_REPO / "target" / "release" / "tina4"
    debug = CLI_REPO / "target" / "debug" / "tina4"

    existing = next((c for c in (release, debug) if c.exists()), None)
    if existing:
        bv = _binary_version(str(existing))
        if src_ver and bv and bv < src_ver:
            notes.append(yellow(
                f"⚠ ../tina4 build is {_fmt_ver(bv)} but source is "
                f"{_fmt_ver(src_ver)} — rebuild for exact grammar: "
                f"(cd ../tina4 && cargo build --release)"))
        return str(existing)

    # No build yet — produce one from source if we can.
    if shutil.which("cargo"):
        notes.append(cyan("→ no ../tina4 build found; running "
                          "`cargo build --release` to establish CLI ground truth…"))
        proc = subprocess.run(
            ["cargo", "build", "--release", "--manifest-path",
             str(CLI_REPO / "Cargo.toml")],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode == 0 and release.exists():
            return str(release)
        notes.append(yellow("⚠ cargo build of ../tina4 failed — falling back to PATH"))
        for ln in (proc.stderr or "").strip().splitlines()[-3:]:
            notes.append(dim(f"    {ln}"))
    else:
        notes.append(yellow("⚠ ../tina4 has no build and cargo is not installed "
                            "— falling back to the PATH binary (may be stale)"))
    return None


def _resolve_cli_binary() -> tuple[str | None, list[str]]:
    """Locate the tina4 binary whose grammar we trust as ground truth.

    Priority, most to least trustworthy:
      1. ``$TINA4_CLI_BIN``         — explicit override (path to a binary).
      2. A build of the sibling     — ../tina4/target/{release,debug}/tina4,
         CLI repo (../tina4)          built from source so it matches the
                                      committed grammar (auto-built if absent).
      3. ``tina4`` on ``PATH``      — last resort. An old global install can
                                      predate recently added commands, which
                                      is precisely what produced the false
                                      ``tina4 metrics`` / ``tina4 setup`` flags.

    Returns ``(binary_or_None, notes)``. Notes surface staleness so a red gate
    is never silently caused by an out-of-date binary."""
    notes: list[str] = []
    src_ver = _cli_source_version()

    override = os.environ.get("TINA4_CLI_BIN")
    if override:
        if Path(override).exists():
            return override, notes
        notes.append(yellow(f"⚠ TINA4_CLI_BIN={override} does not exist — ignoring"))

    if (CLI_REPO / "Cargo.toml").exists():
        built = _sibling_cli_binary(src_ver, notes)
        if built:
            return built, notes

    path_bin = shutil.which("tina4")
    if path_bin:
        bin_ver = _binary_version(path_bin)
        if src_ver and bin_ver and bin_ver < src_ver:
            notes.append(yellow(
                f"⚠ using `tina4` on PATH ({_fmt_ver(bin_ver)}) but the CLI "
                f"source is {_fmt_ver(src_ver)} — it may predate recently added "
                f"commands. Build ../tina4 (cargo build --release) or set "
                f"TINA4_CLI_BIN to validate against current source."))
        return path_bin, notes

    return None, notes


def _parse_help_commands(help_text: str) -> set[str]:
    """Pull subcommand names out of a ``--help`` Commands: block."""
    cmds: set[str] = set()
    in_commands = False
    for line in help_text.splitlines():
        if line.strip() == "Commands:":
            in_commands = True
            continue
        if in_commands:
            stripped = line.lstrip()
            if not stripped:
                continue
            if line.startswith("  ") and stripped[0].islower():
                cmds.add(stripped.split()[0])
            elif line.startswith("Options:"):
                break
    return cmds


def _parse_help_positional_choices(help_text: str) -> set[str]:
    """When a subcommand declares ``<WHAT>`` with the description
    'What to generate: model, route, migration, middleware' (clap's
    style for an enum positional), grab those tokens. Lets us recognise
    ``tina4 generate model`` as legitimate without hard-coding the
    enum here — the CLI itself is the source of truth."""
    choices: set[str] = set()
    # Match descriptions of the form ``...: a, b, c, d``.
    for m in re.finditer(r":\s*((?:[a-z]+(?:[, ]+[a-z]+)+))", help_text):
        for tok in re.split(r"[,\s]+", m.group(1)):
            if tok and tok.isalpha() and tok.islower():
                choices.add(tok)
    return choices


def real_cli_grammar(binary: str | None = None) -> tuple[set[str], dict[str, set[str]]] | None:
    """Two-level discovery:

    Returns ``(top_level, second_token_per_cmd)`` or ``None`` if no ``tina4``
    binary could be resolved. ``binary`` may be passed in (from
    ``_resolve_cli_binary``) so the caller can surface resolution notes;
    when omitted it is resolved here for back-compat.

    - ``top_level`` is the set of valid top-level subcommands (``serve``,
      ``init``, ``migrate``, ``generate``, etc).
    - ``second_token_per_cmd`` maps each top-level subcommand to the set
      of legitimate "second tokens" — that's nested subcommands, valid
      positional enum choices, and long flags. So:

         ``tina4 generate model``     → second token ``model`` is valid
                                         (positional enum)
         ``tina4 migrate --create x`` → second token ``--create`` is valid
                                         (long flag)
         ``tina4 install python``     → second token ``python`` is valid

    The map lets us call out genuinely fake forms like
    ``tina4 generate:model`` (colon-style, never real) while accepting
    the canonical space-separated form.
    """
    if binary is None:
        binary, _ = _resolve_cli_binary()
    if not binary:
        return None
    top_help = subprocess.run(
        [binary, "--help"], capture_output=True, text=True, check=False,
    ).stdout
    top_level = _parse_help_commands(top_help)

    # Anything Clap considers an "Options:" entry shows up with two
    # spaces of indent and starts with a dash — capture them per
    # subcommand.
    second: dict[str, set[str]] = {}
    free_form: set[str] = set()
    for cmd in top_level:
        sub_help = subprocess.run(
            [binary, cmd, "--help"], capture_output=True, text=True, check=False,
        ).stdout
        tokens: set[str] = set()
        # Nested subcommands (rare today but supported by clap).
        tokens |= _parse_help_commands(sub_help)
        # Positional enum choices (e.g. ``generate <model|route|…>``).
        tokens |= _parse_help_positional_choices(sub_help)
        # Long flags.
        for m in re.finditer(r"--([a-z][a-z0-9-]+)", sub_help):
            tokens.add(f"--{m.group(1)}")
        second[cmd] = tokens

        # Subcommands whose Usage line has more than one positional
        # bracket (e.g. ``Usage: tina4 init [LANG] [PATH]``) accept a
        # free-form second positional. Don't validate the second token
        # for those — the user supplies their own project name.
        usage = next((ln for ln in sub_help.splitlines()
                      if ln.lstrip().startswith("Usage:")), "")
        positional_count = len(re.findall(r"<[A-Z_]+>|\[[A-Z_]+\]", usage))
        if positional_count > 1:
            free_form.add(cmd)

    # Pack free-form info into the second-token map under a sentinel
    # key so the existing ABI is preserved.
    second["__free_form__"] = free_form
    return top_level, second


def real_cli_subcommands() -> set[str] | None:
    """Back-compat shim — returns just the top-level set, or None."""
    g = real_cli_grammar()
    return g[0] if g else None


# Captures ``tina4 <subcmd>`` and ``tina4 <subcmd> <second>`` mentions.
# Group 1 is the first token (subcommand or fake colon-form); group 2
# (optional) is the second token — could be a positional argument name,
# a long flag, or a fake colon-style continuation.
_TINA4_CMD_RE = re.compile(
    r"(?<![A-Za-z0-9_-])tina4 ([a-z][a-z0-9:_-]*)(?:\s+(--?[a-z][a-z0-9_-]*|[a-z][a-z0-9:_-]*))?"
)

# Tokens that look like CLI subcommands but are actually nouns appearing
# in adjective-noun prose: "tina4 backend", "every tina4 project", "the
# tina4 binary", "from tina4 import …" (a Python statement). Whitelisted
# here so the audit doesn't false-positive on prose. Genuine fake CLI
# commands either come from these tokens being USED as commands (rare —
# requires the next word to look like a flag or argument) or from
# unfamiliar tokens that wouldn't fit this list.
_CLI_NOISE = {
    # Adjective-noun grammar
    "stack", "framework", "frameworks", "for", "is", "with", "and",
    "v3", "v2", "v1", "version", "binary", "binaries", "team", "team's",
    "project", "projects", "app", "apps", "application", "applications",
    "backend", "backends", "frontend", "frontends",
    "files", "file", "config", "configs", "site", "sites", "user", "users",
    "developer", "developers", "world", "release", "releases",
    "internal", "bug", "bugs", "issue", "issues",  # prose: "a tina4 internal bug"
    "signals", "components", "chapter", "core",  # JS book nouns
    # Python statement: ``from tina4 import Router``
    "import",
    # Language labels
    "python", "php", "ruby", "nodejs", "js", "delphi", "javascript",
}

# Subcommands the tina4 CLI does NOT declare in clap but BLIND-FORWARDS to the
# per-language framework via its external-subcommand catch-all (the
# self-describing-CLI design: `tina4 migrate` runs `tina4python migrate`, etc.).
# They are real, documented commands, but `tina4 --help` never lists them, so the
# grammar parse cannot see them and would false-flag them as fake. List them here
# so the audit recognises them as real. This tracks the framework CLIs' forwarded
# set; adding a new forwarded command is a deliberate edit, which keeps the gate
# meaningful (a genuinely-unknown token is still flagged). Second-token grammar
# for these is owned by the framework, not the CLI, so it is not validated here.
FORWARDED_SUBCOMMANDS = {
    "migrate", "generate", "test", "routes", "metrics", "queue", "seed", "console", "lint",
}


def doc_cli_mentions() -> dict[tuple[str, str | None], list[Path]]:
    """Walk every doc, return
    ``{(subcommand, second_token_or_None): [paths]}``."""
    seen: dict[tuple[str, str | None], list[Path]] = defaultdict(list)
    for path in find_doc_files():
        text = strip_code_fences(path.read_text(encoding="utf-8", errors="replace"))
        for m in _TINA4_CMD_RE.finditer(text):
            cmd = m.group(1)
            second = m.group(2)
            if cmd in _CLI_NOISE:
                continue
            seen[(cmd, second)].append(path)
    return seen


def check_cli() -> tuple[int, list[str]]:
    """Two-level drift detection: invalid first token AND invalid
    second token (when one is present and the first token is real)."""
    binary, resolve_notes = _resolve_cli_binary()
    grammar = real_cli_grammar(binary)
    if grammar is None:
        return 0, resolve_notes + [
            yellow("⚠ no tina4 CLI available (no ../tina4 source, no build, "
                   "none on PATH) — skipping CLI check")]
    real_top, real_second = grammar
    # Blind-forwarded framework commands are real even though `--help` omits them.
    real_top = real_top | FORWARDED_SUBCOMMANDS

    mentions = doc_cli_mentions()
    missing_first: dict[str, list[Path]] = defaultdict(list)
    missing_second: dict[tuple[str, str], list[Path]] = defaultdict(list)

    for (cmd, second), paths in mentions.items():
        # Colon forms owned by a blind-forwarded framework command are real:
        # the client passes ``migrate:status`` / ``migrate:rollback`` through
        # verbatim. A colon form whose base is not forwarded is still fake.
        if ":" in cmd:
            if cmd.split(":", 1)[0] not in FORWARDED_SUBCOMMANDS:
                missing_first[cmd].extend(paths)
            continue
        if cmd not in real_top:
            missing_first[cmd].extend(paths)
            continue
        # First token is real. Validate the second token if present.
        if second is None:
            continue
        # Blind-forwarded commands: first token validated above, but the CLI
        # forwards their flags/args to the framework verbatim - their grammar is
        # not knowable from `tina4 --help`, so don't false-flag the second token.
        if cmd in FORWARDED_SUBCOMMANDS:
            continue
        # Subcommands with multiple positional args (e.g. ``init`` takes
        # ``[LANG] [PATH]``) accept free-form second tokens — nothing
        # to validate.
        if cmd in real_second.get("__free_form__", set()):
            continue
        # Tokens with hyphens or path separators are clearly free-form
        # values (project names, file paths) — never enum candidates.
        if not second.startswith("-") and ("-" in second or "/" in second or "." in second):
            continue
        # Skip words that might be free-text continuations (verbs, paths,
        # quoted strings) — we only flag tokens that look like a CLI
        # second-token candidate AND aren't in the known set.
        if second.startswith("-"):
            # Long flag — must be in the real second-token set.
            if second not in real_second.get(cmd, set()):
                missing_second[(cmd, second)].extend(paths)
        else:
            # Positional. We only flag it as drift if the subcommand
            # has a known set of positional choices (i.e. an enum-style
            # arg) AND the second token is plainly a token-shaped
            # identifier (no spaces, lowercase, looks like it's pretending
            # to be a sub-arg). Otherwise it's likely a free-form value
            # like a file name or description string.
            choices = real_second.get(cmd, set())
            # Only flag if there ARE known choices (so "tina4 init python"
            # passes when "python" is in the choices), and only if the
            # token is short and identifier-ish.
            looks_like_token = re.fullmatch(r"[a-z][a-z0-9_-]+", second) is not None
            if choices and looks_like_token and second not in choices:
                # And we don't flag if the choice set is empty (means the
                # subcommand takes free-form positionals).
                missing_second[(cmd, second)].extend(paths)

    drift = len(missing_first) + len(missing_second)
    lines = [f"\n{cyan('CLI check')} — real top-level: {len(real_top)}, "
             f"unique doc forms: {len(mentions)}"]
    lines.extend(resolve_notes)
    if drift == 0:
        lines.append(green("  ✓ no drift — every `tina4 <cmd> [<arg>]` is real"))
        return 0, lines

    if missing_first:
        lines.append(red(f"  ✗ {len(missing_first)} fake top-level subcommand(s):"))
        for cmd in sorted(missing_first):
            paths = sorted({str(p.relative_to(REPO_ROOT)) for p in missing_first[cmd]})
            lines.append(f"    {red('•')} tina4 {cmd:<24s} {dim('→ ' + ', '.join(paths[:3]))}"
                         + (dim(f", … +{len(paths)-3}") if len(paths) > 3 else ""))
    if missing_second:
        lines.append(red(f"  ✗ {len(missing_second)} fake second-token form(s):"))
        for (cmd, second) in sorted(missing_second):
            paths = sorted({str(p.relative_to(REPO_ROOT)) for p in missing_second[(cmd, second)]})
            lines.append(f"    {red('•')} tina4 {cmd} {second:<24s} {dim('→ ' + ', '.join(paths[:3]))}"
                         + (dim(f", … +{len(paths)-3}") if len(paths) > 3 else ""))
    return drift, lines


# ── Check 2: Environment variables ────────────────────────────────────

# Every TINA4_* token, anywhere in markdown.
_DOC_ENV_RE = re.compile(r"\bTINA4_[A-Z][A-Z0-9_]*\b")


def real_env_vars() -> tuple[set[str], list[str]]:
    """Walk the framework source trees, return the union of every
    ``TINA4_*`` actually referenced. Also returns a list of human-readable
    notes (e.g. which sibling repos were skipped)."""
    notes: list[str] = []
    real: set[str] = set()
    sources = [(label, rel, WORKSPACE_ROOT / rel)
               for label, rels in FRAMEWORK_SOURCES.items() for rel in rels]
    if LAB_DIR.is_dir():
        sources.append(("tina4-documentation", "lab", LAB_DIR))
    for label, rel, root in sources:
        if not root.exists():
            notes.append(yellow(f"⚠ skipping {label}: {rel} not found"))
            continue
        # ripgrep is fast and respects .gitignore — fall back to
        # python walk if rg isn't installed.
        if shutil.which("rg"):
            out = subprocess.run(
                [
                    "rg",
                    "--only-matching",
                    "--no-filename",
                    r"TINA4_[A-Z][A-Z0-9_]+",
                    str(root),
                ],
                capture_output=True, text=True, check=False,
            ).stdout
        else:
            out = ""
            for p in root.rglob("*"):
                if not p.is_file() or p.suffix in {".pyc", ".lock", ".log"}:
                    continue
                if "/node_modules/" in str(p) or "/__pycache__/" in str(p):
                    continue
                try:
                    text = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                out += "\n".join(re.findall(r"TINA4_[A-Z][A-Z0-9_]+", text)) + "\n"
        real |= {ln.strip() for ln in out.splitlines() if ln.strip()}
    return real, notes


def doc_env_mentions() -> dict[str, list[Path]]:
    seen: dict[str, list[Path]] = defaultdict(list)
    for path in find_doc_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in _DOC_ENV_RE.finditer(text):
            # Bracketed names are framework constants resolved by the .env
            # parser, not operating-system environment variables.
            if m.start() > 0 and m.end() < len(text):
                if text[m.start() - 1] == "[" and text[m.end()] == "]":
                    continue
            seen[m.group(0)].append(path)
    return seen


# Env-var tokens that look like vars but are actually prose references
# to a *family* of vars. Release notes commonly write "added the
# TINA4_KAFKA_* family" or "TINA4_QUEUE_BACKEND/_PATH/_URL" — the regex
# captures `TINA4_KAFKA_` and `TINA4_QUEUE_` as bare tokens, but those
# trailing underscores never appear in real getenv() calls. We filter
# them so the audit doesn't false-positive on family-prefix prose.
_ENV_NOISE = {
    "TINA4_",  # the prefix itself, mentioned in prose
    # Read by the install-skills.sh/.ps1 scripts (tina4 CLI repo), not the
    # framework runtime, so it never appears in a scanned framework source tree.
    "TINA4_SKILLS_REF",
    "TINA4_SKILLS_TARGET",
    # Read by server.php, the Swoole entry point that `tina4 deploy docker
    # --runtime swoole` GENERATES. Same situation as TINA4_SKILLS_REF: the file
    # lives in the tina4 CLI repo as templates/deploy/server.php.swoole and is
    # copied into the user's project, so it is never in a framework source tree
    # for this script to find. They are real and documented; they just are not
    # framework variables.
    "TINA4_SWOOLE_HOST",
    "TINA4_SWOOLE_PORT",
    "TINA4_SWOOLE_WORKERS",
    "TINA4_SWOOLE_MAX_REQUEST",
    # The canonical test-env name for a live NATS server (ADR-0038). It is a
    # TEST-only variable: it lives in the shared test-env contract fixture and
    # the WebSocket-backplane specs, read only by the suite, never by framework
    # runtime source - so, like TINA4_SKILLS_REF above, it is real and
    # documented but never appears in a scanned framework source tree.
    "TINA4_TEST_NATS_URL",
}


def _is_prefix_token(name: str) -> bool:
    """``TINA4_KAFKA_`` and ``TINA4_QUEUE_`` are family-prefix references
    in release notes / book chapters; they don't represent real env vars."""
    return name.endswith("_")


def check_landing_page_version() -> tuple[int, list[str]]:
    """The landing page's "What's new" must lead with the current release.

    docs/index.md is hand-written and is NOT book-synced, so nothing updated it
    and nothing noticed. It sat on v3.13.56 (2026-07-08) while the frameworks
    shipped 3.13.95 - THIRTY-NINE releases, the first thing a visitor reads.

    The check is deliberately narrow: the newest version named on the landing
    page must equal the newest version in the Python release notes. It does not
    police the prose, only that the top entry is current.
    """
    lines = [f"\n{cyan('Landing-page check')} - docs/index.md leads with the current release"]
    notes = REPO_ROOT / "docs" / "python" / "36-releases.md"
    index = REPO_ROOT / "docs" / "index.md"
    if not notes.exists() or not index.exists():
        return 0, lines

    note_versions = re.findall(r"^## v(\d+\.\d+\.\d+)", notes.read_text(encoding="utf-8"), re.M)
    if not note_versions:
        return 0, lines
    latest = note_versions[0]

    page_versions = re.findall(r"\*\*v(\d+\.\d+\.\d+)", index.read_text(encoding="utf-8"))
    if not page_versions:
        lines.append(red(f"  ✗ docs/index.md names no version; latest release is v{latest}"))
        return 1, lines

    if page_versions[0] != latest:
        lines.append(red(
            f"  ✗ docs/index.md leads with v{page_versions[0]} but the latest "
            f"release is v{latest} - update the \"What's new\" section"
        ))
        return 1, lines

    # The "Current framework release: X.Y.Z" heading and its "aligned on X.Y.Z"
    # prose drifted silently - stuck at 3.13.142 while the What's-new block
    # advanced to .149 - because this check only policed the **v... entries.
    # Police the current-release block too, so the headline number cannot rot.
    text = index.read_text(encoding="utf-8")
    block = re.findall(r"Current framework release:\s*(\d+\.\d+\.\d+)", text) \
        + re.findall(r"aligned on (\d+\.\d+\.\d+)", text)
    stale = [v for v in block if v != latest]
    if stale:
        lines.append(red(
            f"  ✗ docs/index.md 'Current framework release' block names v{stale[0]} "
            f"but the latest release is v{latest}"
        ))
        return 1, lines

    lines.append(green(f"  ✓ landing page + current-release block at v{latest}"))
    return 0, lines


def check_env() -> tuple[int, list[str]]:
    real, notes = real_env_vars()
    if not real:
        return 0, [yellow("⚠ no framework source trees found — skipping env check")] + notes

    mentions = doc_env_mentions()
    missing = {var: paths for var, paths in mentions.items()
               if var not in real
               and var not in _ENV_NOISE
               and not _is_prefix_token(var)}

    lines = [f"\n{cyan('Env vars check')} — real: {len(real)}, "
             f"doc mentions: {len(mentions)}"]
    lines.extend(notes)
    if not missing:
        lines.append(green("  ✓ no drift — every doc-mentioned TINA4_* exists in source"))
        return 0, lines

    lines.append(red(f"  ✗ {len(missing)} fake env var(s) referenced in docs:"))
    for var in sorted(missing):
        paths = sorted({str(p.relative_to(REPO_ROOT)) for p in missing[var]})
        lines.append(f"    {red('•')} {var:<40s} {dim('→ ' + ', '.join(paths[:3]))}"
                     + (dim(f", … +{len(paths)-3} more") if len(paths) > 3 else ""))
    return len(missing), lines


# ── Punctuation: ASCII-only docs (no em dashes / smart quotes) ──────────
#
# Finished documentation ships plain ASCII. The em dash is the clearest
# "a machine wrote this" tell, and a smart quote / long dash pasted into a
# shell, SQL, or source sample fails to run. This gate keeps every doc clean.
# Replace with a comma / colon / parentheses / hyphen, straight quotes, and
# three dots for an ellipsis. See the content-writer skill's "Hard Rule".

_BANNED_PUNCT = {
    "—": "em dash",          "–": "en dash",
    "“": "smart-double",     "”": "smart-double",
    "„": "smart-double",     "‟": "smart-double",
    "‘": "smart-single",     "’": "smart-single",
    "‚": "smart-single",     "‛": "smart-single",
    "…": "ellipsis-char",    "′": "prime",  "″": "double-prime",
}


def check_punctuation() -> tuple[int, list[str]]:
    files = find_doc_files()
    offenders: dict[Path, dict[str, int]] = {}
    total = 0
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            continue
        hits = {ch: text.count(ch) for ch in _BANNED_PUNCT if ch in text}
        if hits:
            offenders[path] = hits
            total += sum(hits.values())

    lines = [f"\n{cyan('Punctuation check')} — ASCII-only docs "
             f"(no em/en dash, smart quotes, ellipsis char): scanned {len(files)} files"]
    if not offenders:
        lines.append(green("  ✓ clean — no banned punctuation in any doc"))
        return 0, lines

    lines.append(red(f"  ✗ {total} banned char(s) in {len(offenders)} file(s):"))
    for path in sorted(offenders)[:20]:
        rel = str(path.relative_to(REPO_ROOT))
        summary = ", ".join(f"{_BANNED_PUNCT[ch]}×{n}" for ch, n in offenders[path].items())
        lines.append(f"    {red('•')} {rel} {dim('→ ' + summary)}")
    if len(offenders) > 20:
        lines.append(dim(f"    … +{len(offenders) - 20} more files"))
    lines.append(dim("    Use ASCII: comma/colon/parentheses/hyphen, straight quotes, ... for an ellipsis."))
    return total, lines


# ── Frontmatter: YAML must parse (VitePress builds it as YAML) ──────────
#
# VitePress parses each page's `---` frontmatter as YAML. A value with an
# unquoted inner `: ` (colon-space) reads as a nested mapping and fails the
# build with "mapping values are not allowed here". This catches it before
# the build does. (A doc-prose em-dash -> colon swap inside a `details:` value
# is the classic way to introduce it.)

def check_frontmatter() -> tuple[int, list[str]]:
    try:
        import yaml  # type: ignore
    except Exception:
        return 0, [yellow("⚠ PyYAML not installed - skipping frontmatter check")]

    fm_re = re.compile(r"^---\n(.*?)\n---", re.DOTALL)
    bad: list[tuple[str, str]] = []
    for path in find_doc_files():
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            continue
        m = fm_re.match(text)
        if not m:
            continue
        try:
            yaml.safe_load(m.group(1))
        except Exception as e:
            bad.append((str(path.relative_to(REPO_ROOT)), str(e).splitlines()[0][:80]))

    lines = [f"\n{cyan('Frontmatter check')} - YAML frontmatter parses (VitePress build gate)"]
    if not bad:
        lines.append(green("  ✓ all frontmatter parses as YAML"))
        return 0, lines
    lines.append(red(f"  ✗ {len(bad)} file(s) with invalid YAML frontmatter:"))
    for rel, why in bad:
        lines.append(f"    {red('•')} {rel} {dim('-> ' + why)}")
    lines.append(dim("    Quote the value or remove the inner colon-space (often an em-dash -> colon swap)."))
    return len(bad), lines


# ── Vue interpolation: bare ${...} / {{...}} blanks the page ────────────
#
# VitePress compiles each page into a Vue render function. A bare `${...}` or
# `{{...}}` in prose or a heading (outside a code fence / inline-code span) is
# compiled as a live interpolation -> the page renders blank on the client even
# though the SSR build succeeds (so `vitepress build` does NOT catch it). Wrap
# the snippet in backticks (use ``double backticks`` if it already contains a
# backtick, e.g. a JS template literal). This blanked docs/js/03-html-templates
# after a book sync dropped the original escaping.

def check_vue_interp() -> tuple[int, list[str]]:
    bad: list[tuple[str, int, str]] = []
    for path in find_doc_files():
        try:
            lines = path.read_text(encoding="utf-8").split("\n")
        except Exception:
            continue
        in_fence = False
        for i, l in enumerate(lines, 1):
            s = l.lstrip()
            if s.startswith("```") or s.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            stripped = re.sub(r"`[^`]*`", "", l)  # drop inline-code spans
            if "${" in stripped or "{{" in stripped:
                bad.append((str(path.relative_to(REPO_ROOT)), i, l.strip()[:80]))

    lines = [f"\n{cyan('Vue-interpolation check')} - no bare ${{...}} / {{{{...}}}} outside code (VitePress render gate)"]
    if not bad:
        lines.append(green("  ✓ no bare interpolation that would blank a page"))
        return 0, lines
    lines.append(red(f"  ✗ {len(bad)} bare ${{...}}/{{{{...}}}} outside code:"))
    for rel, ln, txt in bad[:25]:
        lines.append(f"    {red('•')} {rel}:{ln} {dim(txt)}")
    lines.append(dim("    Wrap in backticks (``double`` if it contains a backtick) so VitePress does not compile it as a live interpolation."))
    return len(bad), lines


# ── Python API: doc code imports a real module, no phantom @app ─────────
#
# The Python quick-reference was rewritten "to the v3 API" (Apr 2026) by
# GUESSING rather than importing: it invented an ``@app.get`` / ``@app.post``
# decorator object (there is no ``app`` — routes use bare ``@get`` / ``@post``)
# and PascalCase module paths (``tina4_python.Auth``, ``.Database``, ``.ORM``,
# ``.Localization``) that raise ``ModuleNotFoundError``. Nothing ran the
# examples and the CLI/env/punct checks don't look at Python imports, so it
# shipped and the RAG ingested it. This check imports nothing either: it
# resolves every ``tina4_python[.x.y]`` import in a ```python block against the
# sibling framework source tree (filesystem), and flags any ``@app.<attr>``
# decorator. Changelogs (``36-releases.md``) are historical and legitimately
# reference removed / superseded APIs, so they are skipped.

_PY_FENCE_RE = re.compile(r"^```(?:python|py)[^\n]*\n(.*?)^```", re.DOTALL | re.MULTILINE)
_PY_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+(tina4_python[\w.]*)\s+import\b|import\s+(tina4_python[\w.]*))",
    re.MULTILINE,
)
_PY_APP_RE = re.compile(r"@app\.[A-Za-z_]\w*")


def _python_pkg_root() -> Path | None:
    root = WORKSPACE_ROOT / "tina4-python" / "tina4_python"
    return root if root.is_dir() else None


def _module_path_exists(pkg_root: Path, dotted: str) -> bool:
    """True if a dotted ``tina4_python[.a.b]`` path resolves to a real module
    or package on disk, compared CASE-SENSITIVELY.

    We must NOT use ``Path.exists()``: on a case-insensitive filesystem
    (macOS, Windows) ``pkg_root/'Auth'`` matches the real ``auth.py`` and the
    check would pass locally, then ImportError on the Linux CI/production box.
    That is the very trap that produced the bug this guard exists to catch.
    So we match each path component against the actual directory entry names."""
    parts = dotted.split(".")[1:]  # drop the leading "tina4_python"
    if not parts:
        return True  # the package root itself
    cur = pkg_root
    for i, part in enumerate(parts):
        try:
            names = {p.name for p in cur.iterdir()}  # real on-disk casing
        except OSError:
            return False
        last = i == len(parts) - 1
        if part in names and (cur / part).is_dir():
            cur = cur / part            # descend into a subpackage
            continue
        if last and f"{part}.py" in names:
            return True                 # a module file (exact-case)
        return False
    return True                         # ended on a real package dir


def check_python_api() -> tuple[int, list[str]]:
    pkg_root = _python_pkg_root()
    lines = [f"\n{cyan('Python-API check')} — doc ```python imports resolve; "
             f"no phantom @app decorator"]
    if pkg_root is None:
        return 0, lines + [yellow("⚠ tina4-python/tina4_python not found — "
                                  "skipping Python-API check")]

    bad_import: set[tuple[str, str]] = set()
    bad_app: set[tuple[str, str]] = set()
    for path in find_doc_files():
        if "/docs/python/" not in path.as_posix() or path.name == "36-releases.md":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            continue
        relp = str(path.relative_to(REPO_ROOT))
        for block in _PY_FENCE_RE.findall(text):
            for m in _PY_IMPORT_RE.finditer(block):
                mod = m.group(1) or m.group(2)
                if not _module_path_exists(pkg_root, mod):
                    bad_import.add((relp, mod))
            for am in _PY_APP_RE.finditer(block):
                bad_app.add((relp, am.group(0)))

    drift = len(bad_import) + len(bad_app)
    if drift == 0:
        lines.append(green("  ✓ every tina4_python import resolves; no phantom @app.*"))
        return 0, lines
    if bad_import:
        lines.append(red(f"  ✗ {len(bad_import)} import(s) of a nonexistent "
                         f"tina4_python module:"))
        for relp, mod in sorted(bad_import):
            lines.append(f"    {red('•')} {mod:<34s} {dim('→ ' + relp)}")
    if bad_app:
        lines.append(red(f"  ✗ {len(bad_app)} phantom @app.* decorator(s) "
                         f"(no app object — use bare @get/@post/@websocket):"))
        for relp, tok in sorted(bad_app):
            lines.append(f"    {red('•')} {tok:<34s} {dim('→ ' + relp)}")
    return drift, lines


# ── Onboarding facts: manifests + unified client are authoritative ─────

_LEGACY_PRIMARY_CMD_RE = re.compile(
    r"\b(tina4php|tina4ruby|tina4nodejs) "
    r"(serve|generate|migrate(?::[a-z-]+)?|test|routes)\b"
)
_BAD_DOC_LINK_RE = re.compile(
    r"https://github\.com/tina4stack/tina4-documentation/blob/main/"
    r"(?:python|php|ruby|nodejs|js)/index\.md"
)
_BAD_PACKAGE_COMMANDS = (
    ("composer require tina4/tina4-php", re.compile(r"\bcomposer require tina4/tina4-php(?![A-Za-z0-9_-])")),
    ("gem install tina4", re.compile(r"\bgem install tina4(?![A-Za-z0-9_-])")),
    ("npm install tina4", re.compile(r"\bnpm install tina4(?![A-Za-z0-9_-])")),
)


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _tina4js_scaffold_port() -> int | None:
    """The port ``tina4 serve`` gives a tina4-js project.

    The CLI owns it: ``ProjectInfo::default_port`` in ``src/detect.rs`` maps
    ``"tina4js"`` to the port it hands ``tina4js dev`` as ``PORT``. The scaffold
    no longer ships a ``vite.config.ts``, so that is the only source of truth.
    """
    source = CLI_REPO / "src" / "detect.rs"
    if not source.exists():
        return None
    match = re.search(r'"tina4js"\s*=>\s*(\d+)',
                      source.read_text(encoding="utf-8", errors="replace"))
    return int(match.group(1)) if match else None


def check_onboarding() -> tuple[int, list[str]]:
    """Block stale developer setup facts that command-name validation misses.

    The generic CLI check proves that ``tina4 generate`` exists, but cannot
    tell whether a page makes a package CLI the primary entry point, names the
    wrong package, links to a dead path, or combines the current scaffold with
    an old Vite port. Those are the mismatches developers actually experience.
    """
    lines = [f"\n{cyan('Onboarding check')} — package names, links, unified "
             "commands, scaffold syntax, and tina4-js port"]
    bad: set[tuple[str, str]] = set()
    js_port = _tina4js_scaffold_port()

    for path in find_doc_files():
        if path.name == "36-releases.md":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = _display_path(path).replace(os.sep, "/")  # endswith() checks use "/"

        for label, pattern in _BAD_PACKAGE_COMMANDS:
            if pattern.search(text):
                bad.add((rel, f"wrong package command: {label}"))
        for match in _BAD_DOC_LINK_RE.finditer(text):
            bad.add((rel, f"dead documentation link: {match.group(0)}"))
        for match in _LEGACY_PRIMARY_CMD_RE.finditer(text):
            bad.add((rel, f"primary workflow bypasses tina4: {match.group(0)}"))

        if rel.endswith("docs/js/13-backend-integration.md"):
            if re.search(r"\btina4 create\b.*--(?:php|python|ruby|nodejs|js)\b", text):
                bad.add((rel, "old project syntax: use tina4 init <language> <path>"))
            if "port: 3000" in text:
                bad.add((rel, "old Vite scaffold port: 3000"))
        if js_port and rel.endswith("docs/js/01-getting-started.md"):
            ports = {int(p) for p in re.findall(r"localhost:(\d+)", text)}
            if js_port not in ports or ports - {js_port}:
                bad.add((rel, f"tina4-js URL does not match scaffold port {js_port}"))

    if not bad:
        suffix = f" {js_port}" if js_port else " (CLI source unavailable)"
        lines.append(green(f"  ✓ onboarding facts match code; tina4-js port{suffix}"))
        return 0, lines

    lines.append(red(f"  ✗ {len(bad)} stale onboarding fact(s):"))
    for rel, detail in sorted(bad):
        lines.append(f"    {red('•')} {rel}: {dim(detail)}")
    return len(bad), lines


# ── Driver ────────────────────────────────────────────────────────────

CHECKS = {
    "cli": check_cli,
    "env": check_env,
    "punct": check_punctuation,
    "frontmatter": check_frontmatter,
    "vue": check_vue_interp,
    "pyapi": check_python_api,
    "landing": check_landing_page_version,
    "onboarding": check_onboarding,
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero on CLI drift (CI gate). Env drift "
                        "stays warn-only until the existing backlog is "
                        "cleared; pass --strict-env to also gate env vars.")
    p.add_argument("--strict-env", action="store_true",
                   help="exit non-zero on env-var drift too (only flip on "
                        "after the existing 39-entry backlog is resolved).")
    p.add_argument("--check", default="all", choices=["all", *CHECKS.keys()],
                   help="run only one check (default: all)")
    p.add_argument("--json", action="store_true",
                   help="emit JSON instead of human output (for CI annotations)")
    args = p.parse_args()

    selected = CHECKS if args.check == "all" else {args.check: CHECKS[args.check]}
    total_drift = 0
    all_lines: list[str] = []
    json_payload: dict[str, int] = {}

    for name, fn in selected.items():
        drift, lines = fn()
        total_drift += drift
        all_lines.extend(lines)
        json_payload[name] = drift

    if args.json:
        print(json.dumps({"drift": total_drift, "by_check": json_payload}))
    else:
        for line in all_lines:
            print(line)
        print()
        if total_drift == 0:
            print(green(f"✓ docs ↔ code are in sync"))
        else:
            print(red(f"✗ {total_drift} fake reference(s) found"))
            print(dim("  Build the real implementation OR delete the doc reference."))
            print(dim("  This script is the source of truth — see scripts/audit-truth.py."))

    # Two gates: CLI is strict immediately (we just got it to zero),
    # env stays warn-only until the existing 39-entry backlog is
    # cleared. --strict-env opts in to gating env too.
    env_drift = json_payload.get("env", 0)
    # These are all at zero today, so --strict just blocks a regression:
    # a fake CLI command, a stray em dash / smart quote, invalid YAML
    # frontmatter (fails the build), or a bare interpolation (blanks a page).
    strict_drift = (
        json_payload.get("cli", 0)
        + json_payload.get("punct", 0)
        + json_payload.get("frontmatter", 0)
        + json_payload.get("vue", 0)
        + json_payload.get("pyapi", 0)
        + json_payload.get("onboarding", 0)
    )
    if args.strict and strict_drift > 0:
        return 1
    if args.strict_env and env_drift > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
