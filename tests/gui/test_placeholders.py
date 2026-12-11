"""Pieces without a feature are not shown.

The export and unlink buttons of the title bar were visible and only printed to the
console, and the AI button was shown disabled. They are now hidden until their
features exist (the export and unlink buttons have their features now); the AI menu is kept. The empty
``SQLAnalyzer`` module and the empty ``disguisiFrame`` were removed. The real
MainWindow of test_MainWindow is used (temporary user folder, mocked ODBC).
"""
import importlib

import pytest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.mark.parametrize('name', ['bt_export', 'bt_unlink'])
def testTheExportAndUnlinkButtonsHaveTheirFeatureNow(mainWindow, name):
    """The two buttons have their features now: they are shown and connected."""
    button = getattr(mainWindow.fm_title, name)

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


def testTheUploadToDatabaseFeatureWasRetired(mainWindow, srcPath):
    """The upload window depended on upload_library and was broken; it was retired."""
    import yaml
    from MyPackages.AppPaths import AppPaths

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module('MyPackages.UploadDBWidget')
    assert not hasattr(mainWindow, 'actionFile_to_lz')
    assert not hasattr(mainWindow, 'runFile_to_lz')
    paths = AppPaths(srcPath)
    assert not (paths.uiDir / 'UploadDB.ui').exists()
    for language in ('en-US', 'es-CO'):
        texts = yaml.safe_load((paths.i18nDir / f'{language}.yaml').read_text(encoding='utf-8'))
        assert 'upload-to-db' not in texts and 'ufftlz' not in texts['sql'], language
    shortcuts = yaml.safe_load((paths.settingsDir / 'config_shortcut.yaml').read_text(encoding='utf-8'))
    assert 'ufftlz' not in shortcuts['sql']
