# SPDX-License-Identifier: GPL-3.0-or-later
"""The choice of the tests that a change can affect (``tests/selectTests.py``) and the
map of the tests it reads (``tests/helpers/testMap.py``)."""
import sys
import types
from pathlib import Path

import pytest

from helpers import testMap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import selectTests  # noqa: E402

sample = '''\
import os

LIMIT = 3

def first(value):
    return value + 1

class Window:
    size = 2

    def show(self):
        def inner():
            return 1
        return inner()

    async def load(self):
        return lambda: 2
'''


def codeNames(source: str) -> set[str]:
    """Return the ``co_qualname`` of every function compiled from ``source``."""
    names, pending = set(), [compile(source, 'sample.py', 'exec')]
    while pending:
        code = pending.pop()
        for constant in code.co_consts:
            if isinstance(constant, types.CodeType):
                pending.append(constant)
                if constant.co_qualname != '<lambda>' and not constant.co_qualname.endswith('.<lambda>') \
                        and not constant.co_name.startswith('<'):
                    names.add(constant.co_qualname)
    return names


def testTheNamesOfTheFunctionsAreThoseOfPython():
    """The names found in the source are the qualified names that the map records."""
    names = {name for _, _, name in selectTests.functionSpans(sample)}
    assert names == codeNames(sample) - {'Window'}
    assert names == {'first', 'Window.show', 'Window.show.<locals>.inner', 'Window.load'}


def testALineInsideAFunctionNamesTheInnermostOne():
    """A line names the function that holds it; a nested function wins over its parent."""
    assert selectTests.namesOfLines(sample, {6}) == ({'first'}, False)
    assert selectTests.namesOfLines(sample, {13}) == ({'Window.show.<locals>.inner'}, False)
    assert selectTests.namesOfLines(sample, {14}) == ({'Window.show'}, False)


def testALineOutsideTheFunctionsIsReported():
    """Imports, constants and the body of a class run with the module."""
    assert selectTests.namesOfLines(sample, {3})[1]
    assert selectTests.namesOfLines(sample, {9})[1]


@pytest.fixture
def fakeMap():
    """A map of four tests over one source file, one resource and the wiki."""
    return {'commit': '', 'platform': sys.platform,
            'tests': ['tests/unit/test_a.py::testFirst', 'tests/unit/test_a.py::testShow',
                      'tests/gui/test_b.py::testWindow', 'tests/unit/test_wiki.py::testPages'],
            'functions': {'src/MyPackages/sample.py': {'first': [0], 'Window.show': [1, 2],
                                                       '<module>': [0]}},
            'files': {'src/resources/i18n/en-US.yaml': [2], 'docs/wiki/EN-Home.md': [3]}}


@pytest.fixture
def sources(monkeypatch):
    """Let the tests give the old and new versions and the changed lines of the sample."""
    versions = {}

    def fileSource(path, revision):
        return versions.get('old' if revision else 'new')

    monkeypatch.setattr(selectTests, 'fileSource', fileSource)
    monkeypatch.setattr(selectTests, 'git', lambda *args: 'HEAD\n')
    monkeypatch.setattr(selectTests, 'repoDir', Path(__file__).resolve().parents[2])

    def give(old, new, oldLines, newLines):
        versions.update(old=old, new=new)
        monkeypatch.setattr(selectTests, 'changedLines', lambda path, base: (oldLines, newLines))

    return give


def chosen(selection) -> set[str]:
    """Return the test functions chosen, without their file."""
    return {test.split('::')[-1] for test in selection.tests}


def testAChangedFunctionRunsTheTestsThatRanIt(fakeMap, sources, monkeypatch):
    """Changing the body of a function runs only the tests that ran it."""
    monkeypatch.setattr(selectTests.Path, 'exists', lambda self: True)
    sources(sample, sample.replace('return inner()', 'return inner() + 1'), {14}, {14})
    selection = selectTests.select(fakeMap, {'src/MyPackages/sample.py': 'M'}, None)
    assert not selection.full
    assert chosen(selection) == {'testShow', 'testWindow'}


def testAChangeOutsideTheFunctionsRunsTheTestsOfTheFile(fakeMap, sources, monkeypatch):
    """A change of a constant runs every test that used the file."""
    monkeypatch.setattr(selectTests.Path, 'exists', lambda self: True)
    sources(sample, sample.replace('LIMIT = 3', 'LIMIT = 4'), {3}, {3})
    selection = selectTests.select(fakeMap, {'src/MyPackages/sample.py': 'M'}, None)
    assert chosen(selection) == {'testFirst', 'testShow', 'testWindow'}


def testANewFunctionRunsTheTestsOfTheFile(fakeMap, sources, monkeypatch):
    """A function that is not in the old version runs the tests of its file."""
    monkeypatch.setattr(selectTests.Path, 'exists', lambda self: True)
    new = sample + '\ndef added():\n    return 0\n'
    sources(sample, new, {17}, {18, 19, 20})
    selection = selectTests.select(fakeMap, {'src/MyPackages/sample.py': 'M'}, None)
    assert chosen(selection) == {'testFirst', 'testShow', 'testWindow'}


def testAFunctionThatNoTestRunsIsReported(fakeMap, sources, monkeypatch):
    """A change in a function no test runs chooses nothing for it, and says so."""
    sources(sample, sample.replace('return lambda: 2', 'return lambda: 3'), {17}, {17})
    selection = selectTests.select(fakeMap, {'src/MyPackages/sample.py': 'M'}, None)
    assert not selection.tests
    assert any('Window.load' in note for note in selection.notes)


def testAFileOpenedByTestsRunsThem(fakeMap, monkeypatch):
    """A resource or a page of the wiki runs the tests that opened it."""
    monkeypatch.setattr(selectTests.Path, 'exists', lambda self: True)
    selection = selectTests.select(fakeMap, {'docs/wiki/EN-Home.md': 'M',
                                             'src/resources/i18n/en-US.yaml': 'M'}, None)
    assert chosen(selection) == {'testPages', 'testWindow'}


def testAFileThatNoTestReadsNeedsNoTest(fakeMap):
    """A document outside the code that no test opens needs no test."""
    selection = selectTests.select(fakeMap, {'docs/notes.md': 'M'}, None)
    assert not selection.full and not selection.tests


def testAChangedTestFileRunsWhole(fakeMap):
    """A test file runs whole; a deleted one is not run."""
    selection = selectTests.select(fakeMap, {'tests/gui/test_new.py': 'A', 'tests/gui/test_old.py': 'D'}, None)
    assert selection.tests == {'tests/gui/test_new.py'}


@pytest.mark.parametrize('path, state', [('tests/conftest.py', 'M'), ('tests/helpers/fakes.py', 'M'),
                                         ('pytest.ini', 'M'), ('requirements-dev.txt', 'M'),
                                         ('constraints.txt', 'M'), ('src/MyPackages/NewModule.py', 'A'),
                                         ('src/resources/images/new.png', 'A')])
def testTheSharedFilesAskForTheFullSuite(fakeMap, path, state):
    """The configuration of the tests, the requirements, a new module or an unread resource."""
    selection = selectTests.select(fakeMap, {path: state}, None)
    assert selection.full


def testWithoutAMapTheFullSuiteRuns():
    """Without a map nothing can be chosen."""
    assert selectTests.select(None, {'src/MyPackages/sample.py': 'M'}, None).full


def testAWholeFileReplacesItsTests():
    """The list given to pytest names a file once, not its tests too."""
    tests = {'tests/gui/test_b.py', 'tests/gui/test_b.py::testWindow', 'tests/unit/test_a.py::testFirst'}
    assert selectTests.compactTests(tests) == ['tests/gui/test_b.py', 'tests/unit/test_a.py::testFirst']


#A tool id apart from the one of a run with --test-map
testToolId = 4


def testTheRecorderNotesEachFunctionOncePerTest():
    """The functions run in a test are recorded for it, and again for the next test."""
    recorder = testMap.TestMapRecorder(testToolId)
    recorder.start()
    try:
        recorder.beginTest('first')
        selectTests.compactTests({'a'})
        selectTests.compactTests({'b'})
        recorder.beginTest('second')
        selectTests.compactTests({'c'})
        recorder.endTest()
        selectTests.compactTests({'d'})
    finally:
        recorder.stop()
    part = recorder.part()
    assert part['tests'] == ['first', 'second']
    assert part['functions']['tests/selectTests.py']['compactTests'] == [0, 1]


def testTheRecorderNotesTheFilesOpened():
    """A file of the repository opened in a test is recorded; files elsewhere are not."""
    recorder = testMap.TestMapRecorder(testToolId)
    recorder.start()
    try:
        recorder.beginTest('reads')
        (testMap.repoDir / 'pytest.ini').read_text(encoding='utf-8')
        recorder.endTest()
    finally:
        recorder.stop()
    assert recorder.part()['files'].get('pytest.ini') == [0]


def testThePartsOfTheWorkersAreJoined():
    """The test ids of each part are renumbered after those of the parts before it."""
    first = {'tests': ['a', 'b'], 'functions': {'src/x.py': {'f': [0, 1]}}, 'files': {'r.yaml': [1]}}
    second = {'tests': ['c'], 'functions': {'src/x.py': {'f': [0]}}, 'files': {'r.yaml': [0]}}
    joined = testMap.joinParts([first, second])
    assert joined['tests'] == ['a', 'b', 'c']
    assert joined['functions']['src/x.py']['f'] == [0, 1, 2]
    assert joined['files']['r.yaml'] == [1, 2]


def testPathsOutsideTheRepositoryAreNotRecorded(tmp_path):
    """Only the files of LUCK and its tests are recorded, never the environment nor Git."""
    assert testMap.relativePath(str(testMap.repoDir / 'src' / 'Luck.py')) == 'src/Luck.py'
    assert testMap.relativePath(str(tmp_path / 'x.py')) is None
    assert testMap.relativePath(str(testMap.repoDir / '.venv' / 'lib.py')) is None
    assert testMap.relativePath('<frozen importlib._bootstrap>') is None
