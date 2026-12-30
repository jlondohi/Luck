# SPDX-License-Identifier: GPL-3.0-or-later
"""Parameter files dropped on the parameter bar.

A tab has one parameter file: several dropped files are always combined into one, saved
in the folder of LUCK's files, without asking. Before, answering No to the question
loaded the list of files as if it were one file and failed with TypeError. These tests
use the real window; the folder of LUCK's files is a temporary folder.
"""
from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def parameterFiles(folder, contents):
    folder.mkdir()
    paths = []
    for name, text in contents:
        path = folder / name
        path.write_text(text, encoding='utf-8')
        paths.append(path)
    return paths


def dropFiles(window, paths):
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    event = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, data,
                       Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    window.dropEventParam(event)
    return event


def prepare(window, tmp_path, monkeypatch):
    downloads = tmp_path / 'downloads'
    downloads.mkdir()
    window.cfg_app.index['dataPath'] = str(downloads)
    #A question would wait for the user: it is answered No, the answer that failed
    questions = []
    def answerNo(box):
        questions.append(box.text())
        return QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, 'exec', answerNo)
    return downloads, questions


def currentTabData(window):
    return window.tabInfo[window.tabWidget.currentWidget().objectName()]


def testSeveralFilesAreCombinedWithoutAsking(mainWindow, tmp_path, monkeypatch):
    downloads, questions = prepare(mainWindow, tmp_path, monkeypatch)
    paths = parameterFiles(tmp_path / 'params', [('a.sqlp', 'year: 2024\nregion: north\n'),
                                                 ('b.sqlp', 'region: south\n')])

    event = dropFiles(mainWindow, paths)

    assert questions == []
    assert event.isAccepted()
    tabData = currentTabData(mainWindow)
    assert tabData['origin_param'] == str(downloads / 'combined_params.sqlp')
    #The last file wins for a parameter that is in several
    assert tabData['dict_paramsEtl'] == {'year': '2024', 'region': 'south'}


def testOneFileIsLoadedAsItIs(mainWindow, tmp_path, monkeypatch):
    downloads, questions = prepare(mainWindow, tmp_path, monkeypatch)
    paths = parameterFiles(tmp_path / 'params', [('a.sqlp', 'year: 2024\n')])

    dropFiles(mainWindow, paths)

    assert questions == []
    tabData = currentTabData(mainWindow)
    assert tabData['origin_param'] == paths[0].as_posix()
    assert tabData['dict_paramsEtl'] == {'year': '2024'}
    assert list(downloads.iterdir()) == []
