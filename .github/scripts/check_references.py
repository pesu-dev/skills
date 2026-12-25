"""Check that a project folder names only files, tests and code that exist in the project's repository.

Usage: python .github/scripts/check_references.py <project> <checkout>

<project> is the project's folder in this repository (auth), and <checkout> a clone of the repository it
describes (pesu-dev/auth, at its default branch). Every inline code span in <project>/**/*.md outside code blocks is read,
and three kinds of span are checked:

- a path (`app/pesu.py`, `tests/unit/`, `.agents/pesudev-skills/auth/docs/testing.md`) exists in the
  checkout, or in this repository: a path into the submodule, or one from this repository's root such as
  `auth/AGENTS.md`;
- a test name (`test_wrong_password_is_a_401_with_the_standard_body`) is defined under the checkout's
  tests/;
- a code name (`_upstream_call`, `PESUAcademy`, `PESU_AUTH_IP_RATE_LIMIT`, `upstreamCircuitState`) appears
  as a whole word in a file the checkout tracks, as written or, for a camelCase name, in snake_case.

A span with a placeholder (`<name>`), a wildcard, an ellipsis or a space is an example and is not checked,
nor is a plain word. What the checks would flag on purpose, such as an example test name or a file in
another repository, is listed with its reason in check_references.allow; an entry there that nothing needs
any more is an error too, so the list stays short.
"""

import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST = Path(__file__).with_name("check_references.allow")

SPAN = re.compile(r"(?<!`)`([^`]+)`(?!`)")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
TEST_DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)", re.MULTILINE)
TEST_NAME = re.compile(r"test_\w+")
IDENTIFIER = re.compile(r"[A-Za-z_]\w*")
CODE = re.compile(r"[A-Za-z_][\w.]*")
LINE_SUFFIX = re.compile(r":\d+(?:-\d+)?$")
EXAMPLE = re.compile(r"[<>*{}$…\s|]|\.\.\.|://")
FILE_SUFFIXES = {
    ".py",
    ".md",
    ".yml",
    ".yaml",
    ".toml",
    ".html",
    ".json",
    ".txt",
    ".lock",
    ".cfg",
    ".ini",
    ".sh",
    ".example",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".css",
    ".ipynb",
}
SUBMODULE = ".agents/pesudev-skills"
# The checkout's .github/agents/ is generated from this repository's roles, so a name found only there
# proves nothing about the project
GENERATED = (".github/agents/",)


def git_files(repository: Path, *options: str) -> list[tuple[str, str]]:
    """List the files git knows in a repository, with their modes.

    Args:
        repository (Path): The working tree.
        *options (str): Extra `git ls-files` options.

    Returns:
        list[tuple[str, str]]: (mode, path) pairs, paths relative to the repository with forward slashes;
        the mode is empty for an untracked file.
    """
    # -z: paths unquoted and NUL-separated, whatever characters they contain
    listing = subprocess.run(
        ["git", "-C", str(repository), "ls-files", "-z", *options], check=True, capture_output=True, text=True
    ).stdout
    entries = []
    for entry in filter(None, listing.split("\0")):
        if "\t" in entry:
            mode, path = entry.split(" ", 1)[0], entry.split("\t", 1)[1]
        else:
            mode, path = "", entry
        entries.append((mode, path))
    return entries


def with_folders(paths: set[str]) -> set[str]:
    """Add every folder the paths are in.

    Args:
        paths (set[str]): File paths.

    Returns:
        set[str]: The paths and their folders, without trailing slashes.
    """
    return paths | {str(parent) for path in paths for parent in Path(path).parents if str(parent) != "."}


def snake_case(name: str) -> str:
    """Convert a camelCase name to snake_case, as the projects' models do for their JSON aliases.

    Args:
        name (str): A camelCase name, such as upstreamCircuitState.

    Returns:
        str: The snake_case name, such as upstream_circuit_state.
    """
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).lower()


def is_code_name(word: str) -> bool:
    """Say whether a word is distinctive enough to be checked as a code name.

    A plain word (`profile`, `dev`, `Event`) could be anything, so only names with an underscore and names
    that mix cases (`PESUAcademy`, `upstreamCircuitState`) are checked.

    Args:
        word (str): One identifier.

    Returns:
        bool: Whether to check it.
    """
    if not IDENTIFIER.fullmatch(word) or word in {"self", "cls"}:
        return False
    mixed_case = any(c.islower() for c in word) and any(c.isupper() for c in word[1:])
    return "_" in word or mixed_case


def code_spans(path: Path) -> Iterator[tuple[int, str]]:
    """Yield the inline code spans of a Markdown file, leaving out code blocks.

    A code block ends only at a fence of its own character that is at least as long, so a ```` block
    showing a ``` block is skipped whole. A span never runs past a blank line, so one stray backtick
    cannot pair up the rest of the file.

    Args:
        path (Path): The Markdown file.

    Yields:
        tuple[int, str]: The line the span starts on, and its text.
    """
    lines, fence = [], ""
    for line in path.read_text(encoding="utf-8").splitlines():
        match = FENCE.match(line)
        if not fence and match:
            fence = match.group(1)
            line = ""
        elif fence:
            marker = match.group(1) if match else ""
            if marker[:1] == fence[0] and len(marker) >= len(fence) and not match.group(2).strip():
                fence = ""
            line = ""
        # Blanked rather than dropped, so that line numbers still count from the top of the file
        lines.append(line)
    start = 0
    for number, line in enumerate([*lines, ""], start=1):
        if line.strip():
            continue
        paragraph = "\n".join(lines[start : number - 1])
        for match in SPAN.finditer(paragraph):
            yield start + paragraph.count("\n", 0, match.start()) + 1, match.group(1).strip()
        start = number


class Checker:
    """The facts about one checkout of a project's repository that the spans are checked against."""

    def __init__(self, project: str, checkout: Path) -> None:
        """Read what the checkout tracks, and what this repository holds.

        Args:
            project (str): The project's folder in this repository.
            checkout (Path): The project repository's working tree.
        """
        self.project = project
        tracked = git_files(checkout, "--cached", "-s") + git_files(checkout, "--others", "--exclude-standard")
        # 160000 is a submodule, a commit rather than a file; 120000 a link, whose target is not ours to read
        files = {path for mode, path in tracked if mode != "160000"}
        self.paths = with_folders(files)
        self.basenames = {Path(path).name for path in files}
        texts = []
        for mode, path in tracked:
            # An untracked link has no mode, so links are also caught on disk
            if mode in {"160000", "120000"} or path.startswith(GENERATED) or (checkout / path).is_symlink():
                continue
            try:
                texts.append((checkout / path).read_text(encoding="utf-8"))
            except (UnicodeDecodeError, OSError):
                continue
        text = "\n".join(texts)
        # Whole words, so that a name cut short (`_upstream_cal`) is not found inside the real one
        self.words = set(IDENTIFIER.findall(text))
        self.tests = set(TEST_DEF.findall(text))
        own = {path for _, path in git_files(ROOT, "--cached", "--others", "--exclude-standard")}
        self.own_paths = with_folders(own)
        self.own_basenames = {Path(path).name for path in own}
        self.top_level = {path.split("/", 1)[0] for path in self.paths | self.own_paths} | {".agents"}
        self.checked = {"path": 0, "test": 0, "name": 0}

    def problem(self, span: str) -> tuple[str, str] | None:
        """Check one span.

        Args:
            span (str): The text between the backticks.

        Returns:
            tuple[str, str] | None: The name or path that is missing and what is wrong with it, or None.
        """
        if EXAMPLE.search(span) or span.startswith("-"):
            return None
        path, _, member = LINE_SUFFIX.sub("", span).partition("::")
        if self.is_path(path):
            return self.path_problem(path) or (self.name_problem(member) if member else None)
        return self.name_problem(span)

    def name_problem(self, span: str) -> tuple[str, str] | None:
        """Check a test name, or the code names in a span such as `PESUAcademy._login_breaker`.

        Args:
            span (str): The span, or what follows `::` in one.

        Returns:
            tuple[str, str] | None: The missing name and what is wrong with it, or None.
        """
        if TEST_NAME.fullmatch(span):
            return self.test_problem(span)
        name = span.removesuffix("()").split("=", 1)[0]
        if not CODE.fullmatch(name):
            return None
        for word in filter(is_code_name, name.split(".")):
            self.checked["name"] += 1
            if word not in self.words and snake_case(word) not in self.words:
                return word, "is in no file the project tracks"
        return None

    def is_path(self, text: str) -> bool:
        """Say whether a span names a file or folder rather than something else with a slash in it.

        A path is one that starts at the root of a repository, or that ends like a file. The second catches a
        path cut short, such as `app/rag.py` for `services/api/app/rag.py`, which an agent would not find.

        Args:
            text (str): The span, without a line number.

        Returns:
            bool: True for `app/pesu.py`, `tests/unit/` or `pyproject.toml`; False for `origin/dev` and for a
            route such as `/openapi.json`.
        """
        if text.startswith("/"):
            return False
        if "/" in text:
            return text.split("/", 1)[0] in self.top_level or Path(text).suffix in FILE_SUFFIXES
        return Path(text).suffix in FILE_SUFFIXES and bool(re.fullmatch(r"[\w.-]+", text))

    def path_problem(self, text: str) -> tuple[str, str] | None:
        """Check that a path exists where it points.

        Args:
            text (str): A path from the project repository's root, into its submodule, or from this one's root.

        Returns:
            tuple[str, str] | None: The path and what is wrong with it, or None.
        """
        self.checked["path"] += 1
        path = text.split("#", 1)[0].rstrip("/")
        if path in self.paths or path in self.own_paths:
            return None
        if "/" not in path:
            found = path in self.basenames or path in self.own_basenames
            return None if found else (path, "is no file in the project or here")
        if path == SUBMODULE or path.startswith(SUBMODULE + "/"):
            target = path.removeprefix(SUBMODULE).lstrip("/")
            return None if not target or target in self.own_paths else (path, "is no file here")
        if path == ".agents/skills" or path.startswith(".agents/skills/"):
            target = self.project + "/skills" + path.removeprefix(".agents/skills")
            return None if target in self.own_paths else (path, "is no skill here")
        return path, "is no file or folder in the project"

    def test_problem(self, name: str) -> tuple[str, str] | None:
        """Check that a test of that name exists.

        Args:
            name (str): A test function's name.

        Returns:
            tuple[str, str] | None: The name and what is wrong with it, or None.
        """
        self.checked["test"] += 1
        return None if name in self.tests else (name, "is no test in the project's tests/")


def read_allowlist(project: str) -> dict[str, int]:
    """Read the names and paths a project may cite though the checks would flag them.

    Args:
        project (str): The project's folder.

    Returns:
        dict[str, int]: Each allowed name or path, with the line it is on.
    """
    allowed = {}
    for number, line in enumerate(ALLOWLIST.read_text(encoding="utf-8").splitlines(), start=1):
        entry = line.split("#", 1)[0].split()
        if len(entry) == 2 and entry[0] == project:
            allowed[entry[1]] = number
    return allowed


def main(argv: list[str]) -> int:
    """Check every inline code span of a project folder.

    Args:
        argv (list[str]): The project's folder and the path to a checkout of its repository.

    Returns:
        int: 0 if every reference resolves, 1 otherwise.
    """
    if len(argv) != 2:
        print(__doc__.split("\n\n", 2)[1], file=sys.stderr)
        return 2
    project, checkout = argv[0], Path(argv[1])
    if not (ROOT / project / "AGENTS.md").is_file():
        print(f"{project}/AGENTS.md does not exist: {project} is no project folder here.", file=sys.stderr)
        return 2
    try:
        checker = Checker(project, checkout)
    except subprocess.CalledProcessError as error:
        print(f"{checkout} is not a clone of the project's repository: {error.stderr.strip()}", file=sys.stderr)
        return 2
    allowed = read_allowlist(project)
    used, failures = set(), []
    for markdown in sorted((ROOT / project).rglob("*.md")):
        for line, span in code_spans(markdown):
            found = checker.problem(span)
            if found is None:
                continue
            name, reason = found
            if name in allowed:
                used.add(name)
                continue
            failures.append(f"{markdown.relative_to(ROOT)}:{line}: `{name}` {reason}")
    for name, line in sorted(allowed.items(), key=lambda item: item[1]):
        if name not in used:
            failures.append(f"{ALLOWLIST.relative_to(ROOT)}:{line}: `{name}` is cited nowhere any more, or resolves")
    for failure in failures:
        print(failure)
    if failures:
        print(
            f"\n{len(failures)} problem(s). Fix the reference, or, if it is right as it is (an example, a file in"
            f" another repository), add `{project} <name>  # why` to {ALLOWLIST.relative_to(ROOT)}."
        )
        return 1
    counts = checker.checked
    print(
        f"{project}/ refers {counts['path']} times to a path, {counts['test']} to a test and {counts['name']} to a"
        f" code name, and every one resolves in {checkout}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
