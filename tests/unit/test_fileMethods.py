# SPDX-License-Identifier: GPL-3.0-or-later
"""Atomic writes shared by the session and settings files.

Every test writes in a temporary folder.
"""
import os
import sys

import pytest

from MyPackages.utils import file_methods
from MyPackages.utils.file_methods import copyDistributedFile, restoreDistributedSettings, writeAtomically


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


# --- Restoring the distributed settings ---------------------------------------------------

@pytest.fixture
def settingsFolders(tmp_path):
    """A distributed settings folder and a user folder with changed and extra files."""
    source, user = tmp_path / 'dist', tmp_path / 'user' / 'Settings'
    source.mkdir()
    (source / 'config_app.yaml').write_text('fetch: 10000\n', encoding='utf-8')
    (source / 'config_session.yaml').write_text("prede_dsn: ''\n", encoding='utf-8')
    (source / 'nested').mkdir()
    user.mkdir(parents=True)
    (user / 'config_app.yaml').write_text('fetch: 5\n', encoding='utf-8')
    (user / 'mine.yaml').write_text('own: true\n', encoding='utf-8')
    return source, user


def testEveryDistributedFileReplacesTheFileOfTheUser(settingsFolders):
    source, user = settingsFolders

    copied = restoreDistributedSettings(source, user)

    assert copied == ['config_app.yaml', 'config_session.yaml']
    for name in copied:
        assert (user / name).read_bytes() == (source / name).read_bytes()
    assert (user / 'mine.yaml').read_text(encoding='utf-8') == 'own: true\n'
    assert not (user / 'nested').exists()
    assert sorted(path.name for path in user.iterdir()) == ['config_app.yaml', 'config_session.yaml', 'mine.yaml']


def testAMissingUserFolderIsCreated(settingsFolders, tmp_path):
    source, _ = settingsFolders

    restoreDistributedSettings(source, tmp_path / 'new' / 'Settings')

    assert (tmp_path / 'new' / 'Settings' / 'config_app.yaml').is_file()


def testAFailedCopyRaisesAndKeepsTheFilesCopiedBefore(settingsFolders, monkeypatch):
    source, user = settingsFolders
    written = []

    def failingWrite(path, writer, *args):
        if path.name == 'config_session.yaml':
            raise PermissionError('read-only')
        written.append(path.name)
        writeAtomically(path, writer)
    monkeypatch.setattr(file_methods, 'writeAtomically', failingWrite)

    with pytest.raises(PermissionError):
        restoreDistributedSettings(source, user)

    assert written == ['config_app.yaml']
    assert (user / 'config_app.yaml').read_text(encoding='utf-8') == 'fetch: 10000\n'


def testOneDistributedFileReplacesOnlyItsFile(settingsFolders):
    source, user = settingsFolders
    (user / 'config_app.yaml').write_text('fetch: 5\n', encoding='utf-8')
    (user / 'config_session.yaml').write_text('mine: true\n', encoding='utf-8')

    copyDistributedFile(source, user, 'config_app.yaml')

    assert (user / 'config_app.yaml').read_bytes() == (source / 'config_app.yaml').read_bytes()
    assert (user / 'config_session.yaml').read_text(encoding='utf-8') == 'mine: true\n'


def testAMissingDistributedFileRaisesAndKeepsTheUserFile(settingsFolders):
    source, user = settingsFolders
    (user / 'config_app.yaml').write_text('fetch: 5\n', encoding='utf-8')

    with pytest.raises(FileNotFoundError):
        copyDistributedFile(source, user, 'missing.yaml')

    assert (user / 'config_app.yaml').read_text(encoding='utf-8') == 'fetch: 5\n'
    assert not (user / 'missing.yaml').exists()
