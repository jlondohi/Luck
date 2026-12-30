# SPDX-License-Identifier: GPL-3.0-or-later
"""Colors that were written in the code and now come from the style profile.

The selections of several cursors in the editor take ``editor-multicursor`` of the profile
(orange, half transparent, as before, in every distributed profile); a profile without the
key, such as an older one, uses that color. The working button without a state has no color
of its own. The real MainWindow of test_MainWindow is used (temporary user folder, mocked
ODBC); the colors are those painted by Qt.
"""
import copy

import pytest
import yaml
from PyQt6.QtGui import QColor, QTextCursor
from PyQt6.QtWidgets import QApplication

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.AppPaths import AppPaths
from MyPackages.MyPlainTextEdit import defaultMultiCursorColor, multiCursorColor, multiCursorKey

formerColor = QColor(255, 165, 0, 127)


def distributedProfiles(srcPath) -> dict:
    return {path.stem: yaml.safe_load(path.read_text(encoding='utf-8'))
            for path in sorted(AppPaths(srcPath).profilesDir.glob('*.yaml'))}


def testTheDistributedProfilesKeepTheFormerColor(srcPath):
    for name, profile in distributedProfiles(srcPath).items():
        assert multiCursorColor(profile) == formerColor, name
    assert QColor(defaultMultiCursorColor) == formerColor


@pytest.mark.parametrize('profile', [{}, {multiCursorKey: None}, {multiCursorKey: 'not a color'}, None])
def testAProfileWithoutAValidColorUsesTheDefault(profile):
    assert multiCursorColor(profile) == formerColor


def paintedSelection(editor):
    """The color painted in the middle of a selection of several cursors, over the text."""
    editor.setPlainText('select aaaa from t')
    cursor = QTextCursor(editor.document())
    cursor.setPosition(7)
    cursor.setPosition(11, QTextCursor.MoveMode.KeepAnchor)
    editor.multiCursorList = [cursor]
    editor.multiCursorEnabled = True
    editor.viewport().update()
    QApplication.processEvents()
    #Another cursor measures the selection: moving the one of the list would clear it
    measure = QTextCursor(editor.document())
    measure.setPosition(7)
    left = editor.cursorRect(measure)
    measure.setPosition(11)
    right = editor.cursorRect(measure)
    image = editor.viewport().grab().toImage()
    #Between two letters, on the background, below the middle of the line
    x = (left.right() + right.left()) // 2
    y = left.top() + max(1, left.height() // 8)
    assert right.left() > left.right()
    return image.pixelColor(x, y), image.pixelColor(x, left.bottom() + 6)


def testAProfileWithTheKeyChangesTheSelectionsWithoutARestart(mainWindow):
    editor = mainWindow.current_etlEditor
    editor.resize(600, 300)
    before, background = paintedSelection(editor)
    #The former orange over the background
    assert before != background, (before.name(), background.name())
    assert before.red() > before.blue()

    name = mainWindow.cfg_session.index['internal_profile']
    profile = copy.deepcopy(mainWindow.dict_profiles[name])
    profile[multiCursorKey] = '#FF00C000'
    mainWindow.dict_profiles['Test colors'] = profile
    mainWindow.cfg_session.index['internal_profile'] = 'Test colors'
    mainWindow.applyProfileFormat('Test colors')

    after, _ = paintedSelection(editor)
    assert editor.multiCursorColor == QColor('#FF00C000')
    assert after.name() == '#00c000'


def testTheWorkingButtonWithoutAStateHasTheStyleOfTheTheme(mainWindow):
    button = mainWindow.bt_working
    QApplication.processEvents()
    themed = button.grab().toImage()

    mainWindow.updateTrayIcon(mainWindow.i18nNes('execution', 'status', 'running'))
    assert button.grab().toImage() != themed
    mainWindow.updateTrayIcon(None)

    assert button.styleSheet() == ''
    assert button.grab().toImage() == themed
