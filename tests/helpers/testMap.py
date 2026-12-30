# SPDX-License-Identifier: GPL-3.0-or-later
"""Map of the tests: which files of the repository each test runs or reads.

With ``--test-map``, every test records the functions of the repository whose code it
runs (through ``sys.monitoring``, which reports the first call of each function in a test
at almost no cost) and the files of the repository it opens (through an audit hook: the
resources, the wiki, the sources read by the convention tests). ``tests/selectTests.py``
reads the map to choose the tests that a change can affect.

With pytest-xdist each worker writes its part, and the controller joins them at the end.
The map is a JSON file, kept out of Git with the cache of pytest:

    {"commit": "<HEAD when it was built>", "platform": "win32",
     "functions": {"src/MyPackages/x.py": {"name": [test ids]}},
     "files": {"src/resources/i18n/en-US.yaml": [test ids]},
     "tests": [every test id of the run]}

Test ids are numbers into ``tests``, to keep the file small.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

repoDir = Path(__file__).resolve().parents[2]
mapDir = repoDir / '.pytest_cache' / 'luck'
mapFile = mapDir / 'testMap.json'
#A tool id of sys.monitoring without a predefined use (coverage.py takes 1, debuggers 0)
mapToolId = 3
#Prefixes of the absolute paths recorded, normalized as in os.path.normcase
repoPrefix = os.path.normcase(str(repoDir)) + os.sep
#Folders of the repository whose files are not part of LUCK nor of its tests
skippedFolders = tuple(os.path.normcase(str(repoDir / name)) + os.sep
                       for name in ('.venv', '.git', '.pytest_cache', 'build', 'dist', 'htmlcov'))


def relativePath(path: str) -> str | None:
    """Return ``path`` relative to the repository, with ``/``, or None outside it.

    Code without a file (``<string>``, ``<frozen ...>``) is outside it.
    """
    if path.startswith('<'):
        return None
    normalized = os.path.normcase(os.path.abspath(path))
    if not normalized.startswith(repoPrefix) or normalized.startswith(skippedFolders):
        return None
    return os.path.relpath(path, repoDir).replace(os.sep, '/')


class TestMapRecorder:
    """Records the functions and files of the repository that each test uses."""

    def __init__(self, toolId: int = mapToolId):
        """Start with an empty map; nothing is recorded until ``start``.

        Args:
            toolId (int, optional): The tool id of ``sys.monitoring`` to use.
        """
        self.toolId = toolId
        self.tests: list[str] = []
        self.functions: dict[str, dict[str, set[int]]] = {}
        self.files: dict[str, set[int]] = {}
        self.current: int | None = None
        self.pathCache: dict[str, str | None] = {}

    def pathOf(self, fileName: str) -> str | None:
        """Return the relative path of a file, cached: many calls share a few files."""
        try:
            return self.pathCache[fileName]
        except KeyError:
            path = self.pathCache[fileName] = relativePath(fileName) if fileName else None
            return path

    def onStart(self, code, offset):
        """Record the function of ``code`` for the current test, once per test."""
        if self.current is not None:
            path = self.pathOf(code.co_filename)
            if path is not None:
                self.functions.setdefault(path, {}).setdefault(code.co_qualname, set()).add(self.current)
        return sys.monitoring.DISABLE

    def onAudit(self, event, args):
        """Record a file of the repository opened by the current test."""
        if event == 'open' and self.current is not None and args and isinstance(args[0], (str, os.PathLike)):
            path = self.pathOf(os.fspath(args[0]))
            if path is not None:
                self.files.setdefault(path, set()).add(self.current)

    def start(self):
        """Register the monitoring tool and the audit hook."""
        sys.monitoring.use_tool_id(self.toolId, 'luck-test-map')
        sys.monitoring.register_callback(self.toolId, sys.monitoring.events.PY_START, self.onStart)
        sys.monitoring.set_events(self.toolId, sys.monitoring.events.PY_START)
        #An audit hook cannot be removed: it does nothing once current is None
        sys.addaudithook(self.onAudit)

    def stop(self):
        """Stop recording."""
        self.current = None
        sys.monitoring.set_events(self.toolId, 0)
        sys.monitoring.register_callback(self.toolId, sys.monitoring.events.PY_START, None)
        sys.monitoring.free_tool_id(self.toolId)

    def beginTest(self, nodeId: str):
        """Record from now on for the test ``nodeId``; every function counts again."""
        self.tests.append(nodeId)
        self.current = len(self.tests) - 1
        sys.monitoring.restart_events()

    def endTest(self):
        """Stop recording for the current test."""
        self.current = None

    def part(self) -> dict:
        """Return what was recorded, with the test ids, as plain JSON data."""
        return {'tests': self.tests,
                'functions': {path: {name: sorted(ids) for name, ids in names.items()}
                              for path, names in self.functions.items()},
                'files': {path: sorted(ids) for path, ids in self.files.items()}}


def joinParts(parts: list[dict]) -> dict:
    """Join the parts of the workers into one map, renumbering their test ids."""
    joined = {'tests': [], 'functions': {}, 'files': {}}
    for part in parts:
        offset = len(joined['tests'])
        joined['tests'].extend(part['tests'])
        for path, names in part['functions'].items():
            target = joined['functions'].setdefault(path, {})
            for name, ids in names.items():
                target.setdefault(name, []).extend(i + offset for i in ids)
        for path, ids in part['files'].items():
            joined['files'].setdefault(path, []).extend(i + offset for i in ids)
    return joined


def currentCommit() -> str:
    """Return the commit of HEAD, or an empty text when Git cannot tell it."""
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=repoDir, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


recorderKey = pytest.StashKey()


def pytest_addoption(parser):
    """Add ``--test-map``."""
    parser.addoption('--test-map', action='store_true', default=False,
                     help='Record which functions and files of the repository each test uses, '
                          'for tests/selectTests.py.')


def isWorker(config) -> bool:
    """Return True in a worker of pytest-xdist."""
    return hasattr(config, 'workerinput')


def pytest_configure(config):
    """Start the recorder (in each worker with pytest-xdist; in the process without it)."""
    if not config.getoption('--test-map'):
        return
    if not isWorker(config):
        mapDir.mkdir(parents=True, exist_ok=True)
        for old in mapDir.glob('testMap-*.json'):
            old.unlink()
    usesWorkers = getattr(config.option, 'numprocesses', None) and not isWorker(config)
    if not usesWorkers:
        recorder = TestMapRecorder()
        recorder.start()
        config.stash[recorderKey] = recorder


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    """Record the setup, call and teardown of each test."""
    recorder = item.config.stash.get(recorderKey, None)
    if recorder is not None:
        recorder.beginTest(item.nodeid)
    try:
        yield
    finally:
        if recorder is not None:
            recorder.endTest()


def pytest_sessionfinish(session, exitstatus):
    """Write the part of this process; the controller (or the only process) joins the parts."""
    config = session.config
    if not config.getoption('--test-map'):
        return
    recorder = config.stash.get(recorderKey, None)
    if recorder is not None:
        recorder.stop()
        name = config.workerinput['workerid'] if isWorker(config) else 'main'
        (mapDir / f'testMap-{name}.json').write_text(json.dumps(recorder.part()), encoding='utf-8')
    if isWorker(config):
        return
    parts = [json.loads(path.read_text(encoding='utf-8')) for path in sorted(mapDir.glob('testMap-*.json'))]
    joined = joinParts(parts)
    joined['commit'] = currentCommit()
    joined['platform'] = sys.platform
    mapFile.write_text(json.dumps(joined), encoding='utf-8')
    for path in mapDir.glob('testMap-*.json'):
        path.unlink()
