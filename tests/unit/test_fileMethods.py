"""Atomic writes shared by the session and settings files (LUCK-035, LUCK-095).

Every test writes in a temporary folder.
"""
import os
import sys

import pytest

from MyPackages.utils import file_methods
from MyPackages.utils.file_methods import writeAtomically


def leftovers(folder, name):
    return [path.name for path in folder.iterdir() if path.name != name]


def testWritesTheContentAndLeavesNoTemporaryFile(tmp_path):
    path = tmp_path / 'config.yaml'

    writeAtomically(path, lambda file: file.write(b'a: 1\n'))

    assert path.read_bytes() == b'a: 1\n'
    assert leftovers(tmp_path, 'config.yaml') == []


def testReplacesThePreviousFile(tmp_path):
    path = tmp_path / 'config.yaml'
    path.write_bytes(b'old: 1\n')

    writeAtomically(str(path), lambda file: file.write(b'new: 2\n'))

    assert path.read_bytes() == b'new: 2\n'
    assert leftovers(tmp_path, 'config.yaml') == []


def testAFailedWriterKeepsThePreviousFile(tmp_path):
    path = tmp_path / 'config.yaml'
    path.write_bytes(b'old: 1\n')

    def failingWriter(file):
        file.write(b'new: half')
        raise OSError('No space left on device (test)')

    with pytest.raises(OSError, match='No space left'):
        writeAtomically(path, failingWriter)

    assert path.read_bytes() == b'old: 1\n'
    assert leftovers(tmp_path, 'config.yaml') == []


def testAFailedReplacementKeepsThePreviousFile(tmp_path, monkeypatch):
    path = tmp_path / 'config.yaml'
    path.write_bytes(b'old: 1\n')

    def failingReplace(source, destination):
        raise PermissionError('The file is in use (test)')

    monkeypatch.setattr(file_methods.os, 'replace', failingReplace)
    with pytest.raises(PermissionError):
        writeAtomically(path, lambda file: file.write(b'new: 2\n'))

    assert path.read_bytes() == b'old: 1\n'
    assert leftovers(tmp_path, 'config.yaml') == []


def testTheContentReachesTheDiskBeforeTheReplacement(tmp_path, monkeypatch):
    path = tmp_path / 'config.yaml'
    calls = []
    fsync, replace = os.fsync, os.replace
    monkeypatch.setattr(file_methods.os, 'fsync', lambda fd: (calls.append('fsync'), fsync(fd))[1])
    monkeypatch.setattr(file_methods.os, 'replace', lambda a, b: (calls.append('replace'), replace(a, b))[1])

    writeAtomically(path, lambda file: file.write(b'a: 1\n'))

    assert calls == ['fsync', 'replace']


@pytest.mark.skipif(sys.platform == 'win32', reason='Windows only keeps the read-only flag')
def testTheReplacedFileKeepsItsPermissions(tmp_path):
    path = tmp_path / 'config.yaml'
    path.write_bytes(b'old: 1\n')
    path.chmod(0o640)

    writeAtomically(path, lambda file: file.write(b'new: 2\n'))

    assert path.stat().st_mode & 0o777 == 0o640


def testAMissingFolderIsNotCreated(tmp_path):
    path = tmp_path / 'missing' / 'config.yaml'

    with pytest.raises(FileNotFoundError):
        writeAtomically(path, lambda file: file.write(b'a: 1\n'))

    assert not path.parent.exists()
