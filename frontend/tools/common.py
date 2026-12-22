# GENERATED from the-boys/tools/common.py by `uv run compiler build`. Do not edit:
# change the workspace's copy and rebuild, or the next build overwrites the edit.
from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from rich.console import Console
from rich.table import Table
from rich.text import Text

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_HEADER = """\
# /// script
# requires-python = ">=3.11"
# dependencies = ["pydantic>=2", "rich"]
# ///
"""
SECTIONS = ("Boundary", "Conventions", "Stop", "Map")
GENERATED_DIR = "docs/generated"
SHOWN_PER_RULE = 15
FRONTMATTER_FIX = (
    "FIX: start the file with a frontmatter block holding exactly `description` (when "
    "to load it), `glob` (the files it governs) and `updated_on` (YYYY-MM-DD)."
)
FORMAT_FIX = "run `uv run tools/update.py`: it formats every changed file."
console = Console(markup=False, highlight=False, soft_wrap=True)


########################################################################################
# Files and git


def read(path: Path) -> tuple[str, str]:
    """(text with LF endings, the file's newline). autocrlf leaves CRLF on disk."""
    raw = path.read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), "\r\n" if "\r\n" in raw else "\n"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Read-only git against this repository. ROOT may sit below its git root
    (Synthetic-Population/synthetic-society), so every path git takes or prints stays
    ROOT-relative: `--relative` diffs and `HEAD:./` blobs."""
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def glob_regex(pattern: str) -> re.Pattern[str]:
    """A repository-relative glob where `**` spans directories, as in .gitignore.
    `Path.match` treats `**` as `*` before Python 3.13, so it cannot be used."""
    out = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out)


def matching(
    files: Sequence[str], patterns: Sequence[str], exclude: Sequence[str] = ()
) -> list[str]:
    """The `files` matching any of `patterns` and none of `exclude`."""

    def hit(name: str, globs: Sequence[str]) -> bool:
        return any(glob_regex(glob).fullmatch(name) for glob in globs)

    return [name for name in files if hit(name, patterns) and not hit(name, exclude)]


def changed(*patterns: str, exclude: Sequence[str] = ()) -> list[str]:
    """Files changed since HEAD, untracked ones included, that match `patterns` (every
    changed file when none are given) and not `exclude`."""
    tracked = git("diff", "--name-only", "--relative", "HEAD")
    if tracked.returncode != 0:
        raise SystemExit(f"git diff failed in {ROOT.name}: {tracked.stderr.strip()}")
    untracked = git("ls-files", "--others", "--exclude-standard").stdout
    names = set(tracked.stdout.splitlines() + untracked.splitlines())
    files = sorted(name for name in names if (ROOT / name).is_file())
    return matching(files, patterns or ["**"], exclude)


def changed_lines() -> dict[str, set[int]]:
    """Added or modified line numbers per tracked file, from `git diff -U0 HEAD`. An
    untracked file is absent: every line of it is new."""
    lines: dict[str, set[int]] = {}
    current = ""
    diff = git("diff", "-U0", "--no-color", "--relative", "HEAD").stdout
    for row in diff.splitlines():
        if row.startswith("+++ "):
            current = row[6:] if row.startswith("+++ b/") else ""
            lines.setdefault(current, set())
        elif row.startswith("@@") and current:
            hunk = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", row)
            assert hunk, row
            start, count = int(hunk[1]), int(hunk[2] or 1)
            lines[current].update(range(start, start + count))
    return lines


########################################################################################
# Documents


class Doc(BaseModel):
    """ARCHITECTURE.md or a docs/**/*.md: its frontmatter, then its body."""

    model_config = ConfigDict(extra="forbid")

    path: str
    """Repository-relative, POSIX separators."""
    description: str = Field(min_length=1)
    """When an agent should load it."""
    glob: str = Field(min_length=1)
    """The files it governs: one pattern, or a `[a, b]` list of them."""
    updated_on: datetime.date
    body: str
    """Everything after the frontmatter, LF line endings."""
    newline: str = "\n"
    """The file's own line ending, kept on write so git sees no churn."""

    @field_validator("updated_on")
    @classmethod
    def _not_in_future(cls, value: datetime.date) -> datetime.date:
        if value > datetime.date.today():
            raise ValueError(f"{value} is in the future")
        return value

    @classmethod
    def parse(cls, path: str, text: str, newline: str) -> Doc:
        meta, body = split(text)
        return cls.model_validate(
            {**meta, "path": path, "body": body, "newline": newline}
        )

    @property
    def globs(self) -> list[str]:
        value = self.glob.removeprefix("[").removesuffix("]")
        return [part.strip().strip("\"'") for part in value.split(",") if part.strip()]

    def text(self) -> str:
        """The whole file, LF line endings."""
        return (
            f"---\ndescription: {self.description}\nglob: {self.glob}\n"
            f"updated_on: {self.updated_on}\n---\n\n{self.body}"
        )


Generator = Callable[[], Doc]
"""Builds a docs/generated/ document dated today; a copy already on disk keeps its
date, which `bump` moves when the body changes."""


def split(text: str) -> tuple[dict[str, str], str]:
    """(flat `key: value` frontmatter, body). Three scalar keys need no YAML library. A
    text without a closed `---` block has no frontmatter."""
    head, closed, body = text.removeprefix("---\n").partition("\n---\n")
    if not text.startswith("---\n") or not closed:
        return {}, text
    pairs = (line.partition(":") for line in head.splitlines())
    meta = {key.strip(): unquoted(value.strip()) for key, _, value in pairs}
    return meta, body.lstrip("\n")


def unquoted(value: str) -> str:
    """`value` without one pair of matching quotation marks around all of it. A mark at
    one end only is part of the value: a title ending in a quoted word."""
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def load_docs(generated: Sequence[Doc]) -> tuple[list[Doc], list[str]]:
    """Every mapped document, generator output in place of what is on disk, plus the
    frontmatter problems found."""
    docs = {doc.path: doc for doc in generated}
    problems: list[str] = []
    paths = sorted((ROOT / "docs").rglob("*.md"))
    if (ROOT / "ARCHITECTURE.md").is_file():
        paths.insert(0, ROOT / "ARCHITECTURE.md")
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        text, newline = read(path)
        try:
            on_disk = Doc.parse(rel, text, newline)
        except ValidationError as error:
            problems += [
                f"{rel}: `{'.'.join(map(str, e['loc']))}` {e['msg']}. {FRONTMATTER_FIX}"
                for e in error.errors()
            ]
            continue
        if rel in docs:
            docs[rel].updated_on, docs[rel].newline = on_disk.updated_on, newline
        else:
            docs[rel] = on_disk
    return sorted(docs.values(), key=lambda doc: doc.path), problems


def bump(doc: Doc) -> None:
    """Date `doc` today the first time its body differs from HEAD's.

    "First time" is what makes it stable: once updated_on differs from the committed
    value the change has been dated, so re-running tomorrow changes nothing. A file HEAD
    does not have keeps the date its author wrote.
    """
    shown = git("show", f"HEAD:./{doc.path}")
    if shown.returncode != 0:
        return
    meta, body = split(shown.stdout.replace("\r\n", "\n"))
    if body.strip() != doc.body.strip() and meta.get("updated_on") == str(
        doc.updated_on
    ):
        doc.updated_on = datetime.date.today()


def map_table(docs: Sequence[Doc]) -> str:
    rows = [
        "| Path | Description | Glob | Updated |",
        "|------|-------------|------|---------|",
    ]
    for doc in docs:
        globs = ", ".join(f"`{glob}`" for glob in doc.globs).replace("|", "\\|")
        description = doc.description.replace("|", "\\|")
        rows.append(f"| `{doc.path}` | {description} | {globs} | {doc.updated_on} |")
    return "\n".join(rows)


def plan(generators: Sequence[Generator]) -> tuple[dict[Path, str], list[str]]:
    """Every file update.py writes, mapped to its new text, plus the problems that stop
    it. Only a file whose text would change is included."""
    docs, problems = load_docs([generate() for generate in generators])
    agents, newline = read(ROOT / "AGENTS.md")
    head, found, _ = agents.partition("\n## Map\n")
    if not found:
        problems.append(
            "AGENTS.md has no `## Map` heading. FIX: add it as the last of the four "
            "sections; update.py owns everything under it."
        )
    if problems:
        return {}, problems

    writes: dict[Path, str] = {}
    for doc in docs:
        bump(doc)
        path = ROOT / doc.path
        if not path.is_file() or read(path)[0] != doc.text():
            writes[path] = doc.text().replace("\n", doc.newline)
    # Map is the last section by contract, so the table runs to the end of the file.
    mapped = f"{head}\n## Map\n\n{map_table(docs)}\n"
    if mapped != agents:
        writes[ROOT / "AGENTS.md"] = mapped.replace("\n", newline)
    return writes, []


def update_docs(generators: Sequence[Generator]) -> None:
    """Write what `plan` returns, or print its problems and exit 1."""
    writes, problems = plan(generators)
    if problems:
        console.print("update FAILED: the Map cannot be built.", style="red")
        for problem in problems:
            console.print(f"  {problem}")
        raise SystemExit(1)
    for path, text in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        console.print(f"  wrote {path.relative_to(ROOT).as_posix()}")
    console.print(f"update {ROOT.name}: {len(writes)} doc(s) written.", style="green")


########################################################################################
# Tools


class NotRun(Exception):
    """A check that could not run. Never a pass: it is reported, and verify exits 2."""


def tool_env() -> dict[str, str]:
    """The environment every tool runs in.

    No VIRTUAL_ENV: `uv run tools/verify.py` exports the script's own isolated
    environment, and a nested `uv run` warns that it is not the project's. UTF-8 mode
    because on Windows isort otherwise warns "Unable to parse file" on a non-cp1252
    character and skips the file without failing it."""
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    return {**env, "PYTHONUTF8": "1"}


def uv_run(*command: str) -> list[str]:
    """`uv run --locked <command>`, started from ROOT: uv picks this repository's own
    project and `.venv` wherever the script was called from, syncs the `dev` group into
    it, and fails on a stale `uv.lock` instead of rewriting it."""
    if not (ROOT / "pyproject.toml").is_file():
        raise NotRun(
            f"{ROOT.name} has no pyproject.toml, so `uv run` would walk up into an "
            f"enclosing project's environment. FIX: add one listing the tools in "
            f"`[dependency-groups] dev`, then run `uv lock`."
        )
    return ["uv", "run", "--locked", *command]


def module(*command: str) -> list[str]:
    """`python -m <command>` in this repository's environment."""
    return uv_run("python", "-m", *command)


def node(script: str, *args: str) -> list[str]:
    """node running a package's own CLI from node_modules. Never npx: it downloads a
    missing package instead of failing, and its .cmd shim caps a Windows command line
    at 8191 characters."""
    path = ROOT / "node_modules" / script
    if not path.is_file():
        raise NotRun(f"node_modules/{script} is missing. Run `npm ci`, then rerun.")
    executable = shutil.which("node")
    assert executable, "node is not on PATH"
    return [executable, str(path), *args]


def run_fix(command: Sequence[str], files: Sequence[str]) -> None:
    """Rewrite `files` in place with `command`; nothing to do without files."""
    if files:
        subprocess.run([*command, *files], cwd=ROOT, env=tool_env(), check=True)


def format_python(files: Sequence[str]) -> None:
    """isort, then black, which leaves isort's output alone."""
    run_fix(module("isort", "--quiet"), files)
    run_fix(module("black", "--quiet"), files)


LOCATION = re.compile(
    r"^(?P<path>.+?\.[A-Za-z]+):(?P<line>\d+)(?::\d+)?\s*[:-]?\s*(?P<rest>.*)$"
)


def run_tool(
    command: Sequence[str], keep: Callable[[str], bool], files: Sequence[str] = ()
) -> list[Finding]:
    """A failing tool's complaints, one finding per output line `keep` accepts, located
    as `path:line` whenever the line starts with one so unchanged lines can be dropped.
    """
    done = subprocess.run(
        [*command, *files],
        cwd=ROOT,
        env=tool_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if done.returncode == 0:
        return []
    lines = [line.strip() for line in (done.stdout + done.stderr).splitlines()]
    found = [locate(line) for line in lines if keep(line)]
    last = lines[-1] if lines else ""
    return found or [Finding(problem=f"exited {done.returncode}: {last}")]


def locate(line: str) -> Finding:
    match = LOCATION.match(line)
    if not match:
        return Finding(problem=line)
    path = Path(match["path"])
    if path.is_absolute():
        if not path.resolve().is_relative_to(ROOT):
            return Finding(problem=line)
        path = path.resolve().relative_to(ROOT)
    return Finding(where=f"{path.as_posix()}:{match['line']}", problem=match["rest"])


########################################################################################
# Rules


class Finding(BaseModel):
    where: str = ""
    """`path:line`, `path`, or empty for the repository as a whole."""
    problem: str


class Rule(BaseModel):
    id: str
    fix: str
    """The remedy, printed after `FIX:` whenever the rule is broken."""
    check: Callable[[list[str]], list[Finding]]
    """Takes the changed files matching `files`."""
    files: tuple[str, ...] = ()
    """Globs: the rule runs only when a changed file matches one. With none it runs
    every time, on no files."""
    exclude: tuple[str, ...] = ()


class Outcome(BaseModel):
    rule: Rule
    findings: list[Finding] = Field(default_factory=list)
    not_run: str = ""
    """Why the check could not run."""
    skipped: bool = False
    """No changed file matched the rule's `files`."""

    @property
    def status(self) -> str:
        if self.not_run:
            return "NOT RUN"
        return "FAIL" if self.findings else "SKIP" if self.skipped else "PASS"


STYLES = {"PASS": "green", "FAIL": "red", "SKIP": "dim", "NOT RUN": "yellow"}


def docs_rules(
    generators: Sequence[Generator], sections: Sequence[str] = SECTIONS
) -> list[Rule]:
    """What every repository checks of its documents."""
    return [
        Rule(
            id="docs-current",
            fix="run `uv run tools/update.py`; if it reports a frontmatter problem, "
            "fix that document's frontmatter first.",
            check=lambda _: docs_current(generators),
        ),
        Rule(
            id="glob",
            fix="point `glob` at the files the document governs; a pattern that "
            "matches nothing tells an agent never to load it.",
            check=lambda _: unmatched_globs(),
        ),
        Rule(
            id="agents-md",
            fix=f"AGENTS.md holds exactly {', '.join(sections)}, in that order. A fact "
            f"that fits none belongs in a document named from Map.",
            check=lambda _: agents_md_sections(sections),
        ),
    ]


def docs_current(generators: Sequence[Generator]) -> list[Finding]:
    writes, problems = plan(generators)
    return [Finding(problem=problem) for problem in problems] + [
        Finding(
            where=path.relative_to(ROOT).as_posix(), problem="update.py rewrites it"
        )
        for path in writes
    ]


def unmatched_globs() -> list[Finding]:
    docs, _problems = load_docs([])  # docs-current reports the problems
    return [
        Finding(where=doc.path, problem=f"glob `{pattern}` matches no file")
        for doc in docs
        for pattern in doc.globs
        if not any(ROOT.glob(pattern))
    ]


def agents_md_sections(sections: Sequence[str]) -> list[Finding]:
    text = read(ROOT / "AGENTS.md")[0]
    headings = [
        line[3:].strip() for line in text.splitlines() if line.startswith("## ")
    ]
    if headings == list(sections):
        return []
    return [Finding(where="AGENTS.md", problem=f"sections are {headings}")]


def black(*files: str, exclude: Sequence[str] = ()) -> Rule:
    return Rule(
        id="black",
        fix=FORMAT_FIX,
        files=files,
        exclude=tuple(exclude),
        check=lambda found: run_tool(
            module("black", "--check"),
            lambda line: line.startswith("would reformat"),
            found,
        ),
    )


def isort(*files: str, exclude: Sequence[str] = ()) -> Rule:
    return Rule(
        id="isort",
        fix=FORMAT_FIX,
        files=files,
        exclude=tuple(exclude),
        check=lambda found: run_tool(
            module("isort", "--check-only", "--quiet"),
            lambda line: line.startswith("ERROR"),
            found,
        ),
    )


def flake8(*files: str, exclude: Sequence[str] = ()) -> Rule:
    return Rule(
        id="flake8",
        fix="fix each reported line; never add a `# noqa`.",
        files=files,
        exclude=tuple(exclude),
        check=lambda found: run_tool(module("flake8"), lambda line: ":" in line, found),
    )


def pyright(*files: str, exclude: Sequence[str] = ()) -> Rule:
    return Rule(
        id="pyright",
        fix="fix each type error at its origin; never `cast` or `# type: ignore` it.",
        files=files,
        exclude=tuple(exclude),
        check=lambda found: run_tool(
            module("pyright"), lambda line: " - error:" in line, found
        ),
    )


def check(rules: Sequence[Rule]) -> list[Outcome]:
    """Every rule run on the changed files it matches."""
    files, lines = changed(), changed_lines()
    return [
        outcome(rule, matching(files, rule.files, rule.exclude), lines)
        for rule in rules
    ]


def outcome(rule: Rule, files: list[str], lines: dict[str, set[int]]) -> Outcome:
    """A finding on an unchanged line is old debt, not this change's: it is dropped."""
    if rule.files and not files:
        return Outcome(rule=rule, skipped=True)
    try:
        found = rule.check(files)
    except NotRun as error:
        return Outcome(rule=rule, not_run=str(error))
    return Outcome(rule=rule, findings=[f for f in found if touched(f, lines)])


def touched(finding: Finding, lines: dict[str, set[int]]) -> bool:
    path, _, line = finding.where.partition(":")
    return not line.isdigit() or path not in lines or int(line) in lines[path]


def report(outcomes: Sequence[Outcome]) -> int:
    """A table of every rule, then each broken rule's FIX and findings. Returns the exit
    code: 0 pass, 1 a rule broken, 2 a check could not run."""
    table = Table(title=f"verify {ROOT.name}", title_justify="left")
    table.add_column("Rule")
    table.add_column("Status")
    table.add_column("Findings", justify="right")
    for done in outcomes:
        count = str(len(done.findings)) if done.findings else ""
        table.add_row(done.rule.id, Text(done.status, style=STYLES[done.status]), count)
    console.print(table)

    for done in outcomes:
        if done.not_run:
            console.print(f"[{done.rule.id}] NOT RUN: {done.not_run}", style="yellow")
        if done.findings:
            console.print(f"[{done.rule.id}] FIX: {done.rule.fix}", style="bold")
        for finding in done.findings[:SHOWN_PER_RULE]:
            where = f"{finding.where}  " if finding.where else ""
            console.print(f"  {where}{finding.problem}")
        if len(done.findings) > SHOWN_PER_RULE:
            console.print(f"  ... and {len(done.findings) - SHOWN_PER_RULE} more")

    broken = [done for done in outcomes if done.findings]
    not_run = [done for done in outcomes if done.not_run]
    status = "FAIL" if broken else "NOT RUN" if not_run else "PASS"
    console.print(
        f"verify {ROOT.name}: {status} - {sum(len(d.findings) for d in broken)} "
        f"finding(s) in {len(broken)} rule(s), {len(not_run)} not run.",
        style=STYLES[status],
    )
    return 1 if broken else 2 if not_run else 0
