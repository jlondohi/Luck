# SPDX-License-Identifier: GPL-3.0-or-later
"""A file that cannot be read opens nothing and leaves the window as it was.

LUCK reads UTF-8. A script in another encoding (windows-1252 is common on Windows) used to
leave an empty tab that could not be closed and the wait cursor. The window is the real one.
"""
import pytest
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import userDataDir  # noqa: F401  (fixture)
from test_dsnPerTab import driver, keptConnections, window  # noqa: F401  (fixtures)

notUtf8 = "SELECT 'año'".encode('cp1252')


@pytest.fixture
def messages(monkeypatch):
    """The text and the reason of every message box shown."""
    shown = []
    monkeypatch.setattr(QMessageBox, 'exec', lambda box: shown.append((box.text(), box.informativeText())))
    return shown


def file(folder, name, content):
    path = folder / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
    return path.as_posix()


def testAScriptThatIsNotUtf8OpensNoTab(window, tmp_path, messages):
    path = file(tmp_path, 'sales.sql', notUtf8)
    tabs = window.tabWidget.count()

    window.openFile(False, [path])

    assert window.tabWidget.count() == tabs
    assert window.app.overrideCursor() is None
    assert messages == [(window.i18nNes('open-file', 'read-error').format(path), window.i18nNes('open-file', 'not-utf8'))]


def testTheOtherFilesAreOpened(window, tmp_path, messages):
    bad, good = file(tmp_path, 'a.sql', notUtf8), file(tmp_path, 'b.sql', 'SELECT 1')

    assert window.openReceivedFiles([bad, good]) == [good]
    assert window.current_etlEditor.toPlainText() == 'SELECT 1'
    assert len(messages) == 1


def testABlockWithAFileThatIsNotUtf8OpensNothing(window, tmp_path, messages):
    window.cfg_app.index['dataPath'] = str(tmp_path)
    files = [file(tmp_path, 'a.sql', 'SELECT 1'), file(tmp_path, 'b.sql', notUtf8)]
    tabs = window.tabWidget.count()

    window.openBlockFiles(False, files)

    assert window.tabWidget.count() == tabs and len(messages) == 1
    assert window.app.overrideCursor() is None
    assert not (tmp_path / 'combined_script.sql').exists()


@pytest.mark.parametrize('content', [b"'{x}': a\xf1o", '- 1\n- 2\n', "'{x}': [unclosed"])
def testAScriptOpensWithoutACompanionFileThatCannotBeUsed(window, tmp_path, messages, content):
    path = file(tmp_path, 'a.sql', 'SELECT {x}')
    file(tmp_path, 'a.sqlp', content)

    window.openFile(False, [path])

    data = window.tabInfo[window.current_tabName]
    assert data['text_editor'].toPlainText() == 'SELECT {x}'
    assert data['origin_param'] == ''            #a later save does not replace that file
    assert window.app.overrideCursor() is None and len(messages) == 1


def testAnEmptyCompanionFileHasNoParameters(window, tmp_path, messages):
    path = file(tmp_path, 'a.sql', 'SELECT 1')
    companion = file(tmp_path, 'a.sqlp', '')

    window.openFile(False, [path])

    assert window.tabInfo[window.current_tabName]['origin_param'] == companion
    assert messages == []


@pytest.mark.parametrize('several', [False, True])
def testParametersThatCannotBeUsedChangeNothing(window, tmp_path, messages, several):
    window.cfg_app.index['dataPath'] = str(tmp_path)
    good, bad = file(tmp_path, 'a.sqlp', "'{x}': 1"), file(tmp_path, 'b.sqlp', '- 1\n')
    window.openFileP(False, good)

    if several:
        window.openBlockFilesP(False, [good, bad])
    else:
        window.openFileP(False, bad)

    data = window.tabInfo[window.current_tabName]
    assert (data['origin_param'], data['dict_paramsEtl']) == (good, {'{x}': '1'})
    assert window.app.overrideCursor() is None and len(messages) == 1
