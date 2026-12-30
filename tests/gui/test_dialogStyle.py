# SPDX-License-Identifier: GPL-3.0-or-later
"""The messages and dialogs that LUCK builds take the colors of the style profile.

Every message box and dialog built in src/MyPackages gets the message stylesheet
(``dict_styledSheets['QMessageBox']``), which styles any ``QDialog``: before, six messages had
none and the scheduling dialogs, which are not message boxes, kept the light colors of the
system. The colors painted by Qt are compared with the profile, with two profiles. The real
MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import re
from pathlib import Path

import pytest
from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication, QMessageBox

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.ScheduleDialogs import ScheduledRunsDialog, ScheduleRunDialog

packageDir = Path(__file__).resolve().parents[2] / 'src' / 'MyPackages'
builtDialog = re.compile(r'(\w+)\s*=\s*(QMessageBox|QDialog|ScheduleRunDialog|ScheduledRunsDialog)\(')
#Lines after the construction where its stylesheet is set
styleWindow = 8


def unstyledDialogs(folder) -> list[str]:
    """The dialogs built in the code without a stylesheet in the lines that follow."""
    found = []
    for file in sorted(Path(folder).rglob('*.py')):
        lines = file.read_text(encoding='utf-8').splitlines()
        for number, line in enumerate(lines):
            match = builtDialog.search(line)
            if match and f'{match.group(1)}.setStyleSheet(' not in '\n'.join(lines[number:number + styleWindow]):
                found.append(f'{file.name}:{number + 1}')
    return found


def testTheCheckFindsADialogWithoutStyle(tmp_path):
    (tmp_path / 'module.py').write_text(
        "msg = QMessageBox(self)\nmsg.setText('a')\nmsg.exec()\n"
        "box = QMessageBox(self)\nbox.setStyleSheet(sheet)\n", encoding='utf-8')

    assert unstyledDialogs(tmp_path) == ['module.py:1']


def testEveryDialogBuiltByLuckGetsTheStyleOfTheProfile():
    assert unstyledDialogs(packageDir) == []


def paintedBackground(widget) -> str:
    """The color painted at the first point of the widget where no child is drawn."""
    widget.show()
    QApplication.processEvents()
    image = widget.grab().toImage()
    try:
        for y in range(4, widget.height() - 4, 3):
            for x in range(4, widget.width() - 4, 3):
                if widget.childAt(QPoint(x, y)) is None:
                    return image.pixelColor(x, y).name()
    finally:
        widget.close()
    raise AssertionError('no point without children')


def useProfile(window, name):
    window.cfg_session.index['internal_profile'] = name
    window.applyProfileFormat(name)
    return window.dict_profiles[name]


def buildMessage(window):
    msg = QMessageBox(window)
    msg.setStyleSheet(window.dict_styledSheets['QMessageBox'])
    msg.setText('A message')
    return msg


def buildScheduleRun(window):
    dialog = ScheduleRunDialog(window.i18nNes, window.scheduleClock(), True, 3, window)
    dialog.setStyleSheet(window.dict_styledSheets['QMessageBox'])
    return dialog


def buildScheduledRuns(window):
    dialog = ScheduledRunsDialog(window)
    dialog.setStyleSheet(window.dict_styledSheets['QMessageBox'])
    return dialog


@pytest.mark.parametrize('build', [buildMessage, buildScheduleRun, buildScheduledRuns])
def testTheDialogsPaintTheBackgroundOfEachProfile(mainWindow, build):
    painted = {}
    for name in ('dark-gray', 'classic'):
        profile = useProfile(mainWindow, name)
        painted[name] = paintedBackground(build(mainWindow))
        assert painted[name] == QColor(profile['editor-background-color']).name(), name

    assert painted['dark-gray'] != painted['classic']


def testTheListOfScheduledRunsTakesTheColorsOfTheResults(mainWindow):
    painted = {}
    for name in ('dark-gray', 'classic'):
        profile = useProfile(mainWindow, name)
        dialog = buildScheduledRuns(mainWindow)
        dialog.show()
        QApplication.processEvents()
        assert dialog.table.verticalHeader().isHidden()
        viewport = dialog.table.viewport()
        image = viewport.grab().toImage()
        header = dialog.table.horizontalHeader()
        headerImage = header.grab().toImage()
        dialog.close()
        painted[name] = image.pixelColor(viewport.width() // 2, viewport.height() - 4).name()
        assert painted[name] == QColor(profile['result-background-color']).name(), name
        assert headerImage.pixelColor(header.width() - 8, header.height() // 2).name() == \
            QColor(profile['result-header-color']).name(), name

    assert painted['dark-gray'] != painted['classic']


def testTheButtonsOfAMessageTakeTheColorsOfTheProfile(mainWindow):
    profile = useProfile(mainWindow, 'dark-gray')
    msg = buildMessage(mainWindow)
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    msg.show()
    QApplication.processEvents()
    button = msg.button(QMessageBox.StandardButton.No)
    image = button.grab().toImage()
    msg.close()

    #Its border has the color of the text and its inside the background of the profile
    assert image.pixelColor(button.width() // 2, 0).name() == QColor(profile['editor-color_text']).name()
    assert image.pixelColor(4, button.height() // 2).name() == QColor(profile['editor-background-color']).name()
