# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional automatic update check at start, disabled by default.

When ``update-check-days`` is greater than 0, LUCK checks for a newer version at
start, at most once every that many days, in a helper thread. The user is only told
when a newer version exists; a failure is only logged. The setting can be set or
locked by the administrator's policy, and nothing is checked in the
Microsoft Store version. ``Updater.checkForUpdate`` (the request) and the dialogs are
mocked: no network is used. The policy files are temporary files.
"""
import logging
import textwrap
import threading
import time
from datetime import date
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QMessageBox

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.utils import window_methods
from helpers.fakes import FakeConfig, fakeI18n

today = date(2026, 12, 10)


class FakeWindow(QObject):
    """MainWindow with the update check methods of LUCK and a real signal."""

    updateCheckFinished = pyqtSignal(object, object)
    startAutomaticUpdateCheck = window_methods.startAutomaticUpdateCheck
    endAutomaticUpdateCheck = window_methods.endAutomaticUpdateCheck

    def __init__(self, userSettings=None, lastCheck=None):
        super().__init__()
        self.i18nNes = fakeI18n
        self.icon = None
        self.dict_styledSheets = {'QMessageBox': ''}
        self.cfg_app = FakeConfig(userSettings or {})
        self.cfg_session = FakeConfig({'last-update-check': lastCheck} if lastCheck else {})
        self.cfg_session.save = MagicMock()
        self.version = FakeConfig({'version': '1.1.0', 'github_url': 'https://github.com/jlondohi/Luck/tags'})
        self.updateCheckFinished.connect(self.endAutomaticUpdateCheck)


@pytest.fixture
def checks(monkeypatch):
    """Replace the request of the latest version; record the calls and their thread."""
    monkeypatch.delenv('APPX_PACKAGE_FAMILY_NAME', raising=False)
    state = {'calls': [], 'answer': 'v1.1.0', 'release': threading.Event()}
    state['release'].set()
    updaterClass = window_methods.Updater

    def checkForUpdate(updater):
        state['calls'].append(threading.current_thread() is threading.main_thread())
        state['release'].wait(5)
        return state['answer']
    monkeypatch.setattr(updaterClass, 'checkForUpdate', checkForUpdate)
    return state


@pytest.fixture
def dialogs(monkeypatch):
    messageBox = MagicMock()
    messageBox.StandardButton = QMessageBox.StandardButton
    messageBox.Icon = QMessageBox.Icon
    messageBox.return_value.exec.return_value = QMessageBox.StandardButton.No
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    return messageBox


def noPolicy(tmp_path):
    return AdminPolicy(tmp_path / 'missing' / 'policy.yaml')


def policyWith(tmp_path, text):
    path = tmp_path / 'policy.yaml'
    path.write_text(textwrap.dedent(text), encoding='utf-8')
    return AdminPolicy(path)


#When a check is due
@pytest.mark.parametrize('lastCheck, days, due', [
    (None, 7, True),                        #never checked
    ('2026-12-03', 7, True),                #exactly 7 days ago
    ('2026-12-04', 7, False),
    ('2026-12-10', 1, False),               #already checked today
    ('2026-12-09', 1, True),
    ('2027-01-01', 7, True),                #date in the future: the clock was changed
    ('not a date', 7, True),
    (None, 0, False),                       #disabled
    ('2020-01-01', 0, False),
])
def testWhenACheckIsDue(lastCheck, days, due):
    assert window_methods.isUpdateCheckDue(lastCheck, days, today) is due


#Start of LUCK
def testNothingIsRequestedByDefault(qapp, checks, tmp_path, srcPath):
    import yaml
    distributed = yaml.safe_load((srcPath / 'resources' / 'settings' / 'config_app.yaml').read_text(encoding='utf-8'))
    assert distributed['update-check-days'] == 0
    for settings in ({}, distributed):
        window = FakeWindow(settings)

        window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)

        assert checks['calls'] == []
        window.cfg_session.save.assert_not_called()


def testNothingIsRequestedInTheMicrosoftStoreVersion(qapp, checks, tmp_path, monkeypatch):
    monkeypatch.setenv('APPX_PACKAGE_FAMILY_NAME', 'Luck_test')
    window = FakeWindow({'update-check-days': 1})

    window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)

    assert checks['calls'] == []


def testWhenEnabledTheCheckRunsInAHelperThreadAndKeepsTheDate(qapp, qtbot, checks, tmp_path, caplog):
    checks['release'].clear()                       #the request does not answer yet
    window = FakeWindow({'update-check-days': 7})

    started = time.monotonic()
    with caplog.at_level(logging.INFO):
        window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)
    elapsed = time.monotonic() - started
    qtbot.waitUntil(lambda: checks['calls'] != [], timeout=5000)
    checks['release'].set()

    assert elapsed < 0.5                            #the interface is not blocked
    assert checks['calls'] == [False]               #not on the interface thread
    assert window.cfg_session.index['last-update-check'] == '2026-12-10'
    window.cfg_session.save.assert_called_once()
    assert 'Automatic update check (every 7 days, user)' in caplog.text


def testTheCheckRunsAtMostOnceEveryNDays(qapp, checks, tmp_path):
    window = FakeWindow({'update-check-days': 7}, lastCheck='2026-12-05')

    window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)

    assert checks['calls'] == []
    window.cfg_session.save.assert_not_called()


def testTheAdministratorCanLockTheCheckOff(qapp, checks, tmp_path):
    policy = policyWith(tmp_path, '''
        locked:
          update-check-days: 0
    ''')
    window = FakeWindow({'update-check-days': 1})

    window.startAutomaticUpdateCheck(policy, today)

    assert checks['calls'] == []


def testTheAdministratorCanEnableTheCheckByDefault(qapp, qtbot, checks, tmp_path, caplog):
    policy = policyWith(tmp_path, '''
        defaults:
          update-check-days: 30
    ''')
    window = FakeWindow({})

    with caplog.at_level(logging.INFO):
        window.startAutomaticUpdateCheck(policy, today)
    qtbot.waitUntil(lambda: checks['calls'] != [], timeout=5000)

    assert 'Automatic update check (every 30 days, administrator (default))' in caplog.text


def testAnInvalidValueIsLoggedAndTheCheckStaysOff(qapp, checks, tmp_path, caplog):
    window = FakeWindow({'update-check-days': 'weekly'})

    with caplog.at_level(logging.WARNING):
        window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)

    assert checks['calls'] == []
    assert "Invalid value 'weekly' of 'update-check-days' (user)" in caplog.text


#Result of the check
def runCheck(qtbot, checks, tmp_path, answer):
    checks['answer'] = answer
    window = FakeWindow({'update-check-days': 1})
    with qtbot.waitSignal(window.updateCheckFinished, timeout=5000):
        window.startAutomaticUpdateCheck(noPolicy(tmp_path), today)
    return window


def testANewerVersionIsOfferedToTheUser(qapp, qtbot, checks, dialogs, tmp_path):
    runCheck(qtbot, checks, tmp_path, 'v1.2.0')

    dialogs.return_value.setText.assert_called_once_with('update-app.outdated: v1.2.0')
    dialogs.return_value.exec.assert_called_once()


@pytest.mark.parametrize('answer', ['v1.1.0', None, 'error: no route to host'])
def testNothingIsShownWithoutANewerVersionOrWhenTheCheckFails(qapp, qtbot, checks, dialogs, tmp_path, answer):
    runCheck(qtbot, checks, tmp_path, answer)

    dialogs.assert_not_called()


def testTheReleasePageIsOpenedWhenTheUserAccepts(qapp, dialogs, monkeypatch):
    dialogs.return_value.exec.return_value = QMessageBox.StandardButton.Yes
    opened = MagicMock()
    monkeypatch.setattr(window_methods, 'openReleasePage', opened)
    window = FakeWindow()
    updater = MagicMock()
    updater.releasePageUrl.return_value = 'https://github.com/jlondohi/Luck/releases/tag/v1.2.0'

    window.endAutomaticUpdateCheck(updater, 'v1.2.0')

    opened.assert_called_once_with(window, 'https://github.com/jlondohi/Luck/releases/tag/v1.2.0')
