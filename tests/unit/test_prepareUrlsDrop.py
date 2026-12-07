"""Tests for window_methods.prepareUrlsDrop: files dragged onto LUCK (LUCK-048).

The dragged data is a real QMimeData. When it has no URLs, its text holds one path or
``file://`` URL per line; cutting ``file:///`` lost the leading ``/`` of the Linux
paths and kept the ``%20`` of the spaces.
"""
from pathlib import Path

import pytest
from PyQt6.QtCore import QMimeData, QUrl

from MyPackages.utils import window_methods


def prepare(data, types='.sql'):
    return window_methods.prepareUrlsDrop(None, data, types)


def textData(text: str) -> QMimeData:
    data = QMimeData()
    data.setText(text)
    return data


@pytest.fixture
def existingPaths(monkeypatch):
    """Every path exists; the paths asked for are recorded."""
    asked = []

    def exists(path):
        asked.append(path)
        return True

    monkeypatch.setattr(window_methods.os.path, 'exists', exists)
    return asked


def testLinuxFileUrlKeepsTheLeadingSlash(existingPaths):
    assert prepare(textData('file:///home/user/query.sql')) == ['/home/user/query.sql']
    assert '/home/user/query.sql' in existingPaths
    assert 'home/user/query.sql' not in existingPaths


@pytest.mark.windows_only
def testWindowsFileUrlBecomesADrivePath(existingPaths):
    """On Linux, Qt gives /C:/... for this URL: a drive is not a local path there."""
    assert prepare(textData('file:///C:/Users/user/query.sql')) == ['C:/Users/user/query.sql']


def testEncodedSpacesAreDecoded(existingPaths):
    assert prepare(textData('file:///home/user/my%20query.sql')) == ['/home/user/my query.sql']


def testRealFileDraggedAsUrlText(tmp_path):
    script = tmp_path / 'my query.sql'
    script.write_text('select 1', encoding='utf-8')
    url = QUrl.fromLocalFile(str(script)).toString(QUrl.ComponentFormattingOption.FullyEncoded)

    result = prepare(textData(url))

    assert len(result) == 1
    assert Path(result[0]) == script


def testSeveralLinesWithPlainPathsAndWindowsLineBreaks(tmp_path):
    first = tmp_path / 'first.sql'
    second = tmp_path / 'second.SQL'
    other = tmp_path / 'notes.md'
    for path in (first, second, other):
        path.write_text('', encoding='utf-8')
    lines = [QUrl.fromLocalFile(str(first)).toString(), '', f'  {second}  ', str(other),
             str(tmp_path / 'missing.sql')]

    result = prepare(textData('\r\n'.join(lines)))

    assert [Path(path) for path in result] == [first, second]


def testSeveralExtensionsAreAccepted(existingPaths):
    text = 'file:///home/user/params.sqlp\nfile:///home/user/params.txt\nfile:///home/user/query.sql'

    assert prepare(textData(text), ('.sqlp', '.txt')) == ['/home/user/params.sqlp', '/home/user/params.txt']


def testExplorerUrlsHavePriorityOverTheText(tmp_path):
    script = tmp_path / 'from explorer.sql'
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(script))])
    data.setText('file:///home/user/from-text.sql')

    assert [Path(path) for path in prepare(data)] == [script]


def testEmptyTextGivesNoFiles():
    assert prepare(textData('')) == []
