# SPDX-License-Identifier: GPL-3.0-or-later
"""Choose the tests that a change can affect, from the map of the tests.

Usage (from the root of the repository)::

    python tests/selectTests.py              # the changes not committed yet
    python tests/selectTests.py --base release/1.3.0_c   # and the commits since that branch
    python tests/selectTests.py --run        # and run the tests chosen

The map (``.pytest_cache/luck/testMap.json``) is written by a full run with
``--test-map``: for each test, the functions of the repository it ran and the files it
opened (``tests/helpers/testMap.py``). For each changed file:

- a test file runs whole;
- a function of a source file runs the tests that ran it; a change outside the functions
  (imports, constants, the body of a class) or a new function runs the tests that used
  the file;
- another file runs the tests that opened it, and needs no test when none did;
- the shared configuration of the tests, the requirements, a new source module or a
  resource of ``src`` that no test opened through Python ask for the full suite, as does
  a missing map.

The tests chosen are written to ``.pytest_cache/luck/selected.txt``, which pytest reads
with ``python -m pytest @.pytest_cache/luck/selected.txt``.
"""
import argparse
import ast
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

repoDir = Path(__file__).resolve().parents[1]
mapFile = repoDir / '.pytest_cache' / 'luck' / 'testMap.json'
selectionFile = repoDir / '.pytest_cache' / 'luck' / 'selected.txt'
#Changes that can affect any test: they ask for the full suite
fullSuitePaths = ('tests/conftest.py', 'tests/helpers/', 'tests/selectTests.py', 'pytest.ini',
                  'requirements.txt', 'requirements-dev.txt', 'constraints.txt', '.coveragerc')
#From this number of tests on, --run spreads them over the cores
parallelFrom = 100
#Each process takes about 1 GB of memory: more than eight can exhaust it on Windows
workerOptions = ['-n', 'auto', '--maxprocesses', '8']


@dataclass
class Selection:
    """The tests chosen for a change, or the reason to run the full suite."""

    tests: set[str] = field(default_factory=set)
    fullReasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def full(self) -> bool:
        """Whether the full suite must run."""
        return bool(self.fullReasons)


def git(*args: str) -> str:
    """Run Git in the repository and return its output."""
    return subprocess.run(['git', *args], cwd=repoDir, capture_output=True, text=True, encoding='utf-8',
                          check=True).stdout


def changedFiles(base: str | None) -> dict[str, str]:
    """Return the changed files and their state: ``A`` added, ``D`` deleted, ``M`` changed.

    Without ``base`` the changes are those not committed (staged or not) and the files
    not tracked yet; with it, also the commits since its common ancestor with HEAD.
    """
    reference = git('merge-base', base, 'HEAD').strip() if base else 'HEAD'
    changes = {}
    for line in git('diff', '--name-status', '--no-renames', reference).splitlines():
        state, path = line.split('\t', 1)
        changes[path] = state[0]
    for path in git('ls-files', '--others', '--exclude-standard').splitlines():
        changes[path] = 'A'
    return changes


def changedLines(path: str, base: str | None) -> tuple[set[int], set[int]]:
    """Return the lines changed in ``path``: those of the old version and those of the new."""
    reference = git('merge-base', base, 'HEAD').strip() if base else 'HEAD'
    old, new = set(), set()
    for match in re.finditer(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', git('diff', '-U0', reference, '--', path),
                             re.M):
        oldStart, oldCount = int(match[1]), int(match[2] or 1)
        newStart, newCount = int(match[3]), int(match[4] or 1)
        #A pure insertion touches the line before it in the old version
        old.update(range(oldStart, oldStart + oldCount) if oldCount else {oldStart})
        new.update(range(newStart, newStart + newCount) if newCount else {newStart})
    return old, new


def functionSpans(source: str) -> list[tuple[int, int, str]]:
    """Return the span of every function of ``source`` with its qualified name.

    The names follow ``co_qualname``: ``Class.method``, ``function.<locals>.inner``. The
    span goes from the ``def`` line to the last line; the decorators run with the module.
    """
    spans = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                spans.append((child.lineno, child.end_lineno, name))
                visit(child, name + '.<locals>.')
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + '.')
            else:
                visit(child, prefix)

    visit(ast.parse(source), '')
    return spans


def namesOfLines(source: str, lines: set[int]) -> tuple[set[str], bool]:
    """Return the innermost functions holding ``lines``, and whether a line is outside them."""
    spans = functionSpans(source)
    names, outside = set(), False
    for line in lines:
        holding = [(end - start, name) for start, end, name in spans if start <= line <= end]
        if holding:
            names.add(min(holding)[1])
        else:
            outside = True
    return names, outside


def fileSource(path: str, revision: str | None) -> str | None:
    """Return a version of ``path``: of ``revision``, or of the working tree without it."""
    if revision is None:
        file = repoDir / path
        return file.read_text(encoding='utf-8') if file.exists() else None
    try:
        return git('show', f'{revision}:{path}')
    except subprocess.CalledProcessError:
        return None


def testsOfFile(testMap: dict, path: str) -> set[int]:
    """Return the tests that ran a function of ``path`` or opened it."""
    ids = set(testMap['files'].get(path, ()))
    for tests in testMap['functions'].get(path, {}).values():
        ids.update(tests)
    return ids


def selectForSource(testMap: dict, path: str, base: str | None, selection: Selection) -> set[int]:
    """Return the tests that a change of the source file ``path`` can affect."""
    functions = testMap['functions'].get(path)
    if not functions:
        readers = set(testMap['files'].get(path, ()))
        selection.notes.append(f'{path}: no test runs its code; only the tests that read it')
        return readers
    reference = git('merge-base', base, 'HEAD').strip() if base else 'HEAD'
    oldLines, newLines = changedLines(path, base)
    oldSource, newSource = fileSource(path, reference), fileSource(path, None)
    try:
        oldNames, oldOutside = namesOfLines(oldSource, oldLines) if oldSource else (set(), True)
        newNames, newOutside = namesOfLines(newSource, newLines) if newSource else (set(), True)
    except SyntaxError:
        return testsOfFile(testMap, path)
    if oldOutside or newOutside:
        return testsOfFile(testMap, path)
    ids = set(testMap['files'].get(path, ()))
    oldDefined = {name for _, _, name in functionSpans(oldSource)}
    for name in oldNames | newNames:
        if name in functions:
            ids.update(functions[name])
        elif name not in oldDefined:
            #A new function: the tests of the file, which reach its callers
            return testsOfFile(testMap, path)
        else:
            selection.notes.append(f'{path}: no test runs {name}')
    return ids


def select(testMap: dict | None, changes: dict[str, str], base: str | None) -> Selection:
    """Return the tests to run for ``changes``, or the reasons to run them all."""
    selection = Selection()
    if testMap is None:
        selection.fullReasons.append('there is no map of the tests: run the full suite with --test-map')
        return selection
    ids: set[int] = set()
    for path, state in sorted(changes.items()):
        if path.startswith(fullSuitePaths):
            selection.fullReasons.append(f'{path} can affect every test')
        elif path.startswith('tests/') and Path(path).name.startswith('test_') and path.endswith('.py'):
            if state != 'D':
                selection.tests.add(path)
        elif path.startswith('src/') and path.endswith('.py'):
            if state == 'A':
                selection.fullReasons.append(f'{path} is a new module, not in the map')
            elif state == 'D':
                ids.update(testsOfFile(testMap, path))
            else:
                ids.update(selectForSource(testMap, path, base, selection))
        elif path in testMap['files']:
            ids.update(testMap['files'][path])
        elif path.startswith('src/'):
            selection.fullReasons.append(f'{path}: no test opened it through Python (Qt may read it)')
    names = testMap['tests']
    for testId in ids:
        nodeId = names[testId]
        if (repoDir / nodeId.split('::', 1)[0]).exists():
            selection.tests.add(nodeId)
    return selection


def loadMap() -> dict | None:
    """Return the map of the tests, or None when there is none."""
    try:
        return json.loads(mapFile.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def compactTests(tests: set[str]) -> list[str]:
    """Return the tests sorted, with a whole file in place of its tests."""
    files = {test for test in tests if '::' not in test}
    return sorted(files | {test for test in tests if test.split('::', 1)[0] not in files})


def main(arguments: list[str] | None = None) -> int:
    """Print the tests a change can affect and, with ``--run``, run them."""
    parser = argparse.ArgumentParser(description='Choose the tests that the changes can affect.')
    parser.add_argument('--base', help='Also the commits since this branch or commit (its common ancestor).')
    parser.add_argument('--run', action='store_true', help='Run the tests chosen (or the full suite).')
    options, pytestArguments = parser.parse_known_args(arguments)
    testMap = loadMap()
    changes = changedFiles(options.base)
    selection = select(testMap, changes, options.base)
    if testMap is not None and testMap.get('commit') and testMap['commit'] != git('rev-parse', 'HEAD').strip():
        print(f"The map was built at {testMap['commit'][:8]}; build it again with a full run with --test-map "
              'when the tests have changed a lot.')
    for note in selection.notes:
        print(f'Note: {note}')
    command = [sys.executable, '-m', 'pytest']
    if selection.full:
        print('Full suite:')
        for reason in selection.fullReasons:
            print(f'  - {reason}')
        command += [*workerOptions, '--test-map']
    elif not selection.tests:
        print(f'{len(changes)} changed files: no test is affected.')
        return 0
    else:
        tests = compactTests(selection.tests)
        selectionFile.parent.mkdir(parents=True, exist_ok=True)
        selectionFile.write_text('\n'.join(tests) + '\n', encoding='utf-8')
        print(f'{len(changes)} changed files: {len(tests)} tests or whole test files chosen, written to '
              f'{selectionFile.relative_to(repoDir).as_posix()}.')
        command += [f'@{selectionFile.relative_to(repoDir).as_posix()}']
        if len(selection.tests) >= parallelFrom:
            command += workerOptions
    command += pytestArguments
    print('Command: python ' + ' '.join(command[1:]), flush=True)
    if not options.run:
        return 0
    return subprocess.run(command, cwd=repoDir).returncode


if __name__ == '__main__':
    sys.exit(main())
