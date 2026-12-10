"""Pieces without a feature are not shown (LUCK-003).

The export and unlink buttons of the title bar were visible and only printed to the
console, and the AI button was shown disabled. They are now hidden until their
features exist (LUCK-109 for the two buttons; LUCK-111 gave the export button its
feature); the AI menu is kept. The empty
``SQLAnalyzer`` module and the empty ``disguisiFrame`` were removed. The real
MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import importlib

import pytest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def testTheButtonWithoutAFeatureIsHiddenAndNotConnected(mainWindow):
    button = mainWindow.fm_title.bt_unlink

    assert button.isHidden()
    assert button.receivers(button.clicked) == 0


def testTheExportButtonHasItsFeatureNow(mainWindow):
    """LUCK-111 gave the export button its feature: it is shown and connected."""
    button = mainWindow.fm_title.bt_export

    assert not button.isHidden()
    assert button.receivers(button.clicked) == 1


def testTheAiButtonIsHiddenAndItsMenuIsKept(mainWindow):
    assert mainWindow.fm_title.bt_ai.isHidden()
    assert len(mainWindow.menuAI.actions()) == 2


def testTheOtherTitleButtonsAreStillShown(mainWindow):
    for name in ('bt_downloads', 'bt_expand', 'bt_help', 'bt_sql'):
        assert not getattr(mainWindow.fm_title, name).isHidden(), name


def testTheEmptyPiecesWereRemoved(mainWindow):
    assert not hasattr(mainWindow, 'disguisiFrame')
    assert callable(mainWindow.disguiseFrame)      #the working one is kept
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module('MyPackages.SQLAnalyzer')
