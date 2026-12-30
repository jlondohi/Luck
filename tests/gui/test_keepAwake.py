# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings > Keep computer awake and Show Luck in the real window, with fakes instead of the system.

``ScreenAwake`` of the window is created with fake providers that record their calls, so no
test asks the real system to stay awake; the Moon Chase animation is a fake that records whether
it runs (the animation itself is tested in ``test_moonChase.py``).
"""
import pytest
import yaml
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import connectCalls, fakeDsn, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.ScreenAwake import ScreenAwake


class FakeProvider:
    """A provider that accepts or refuses and records its calls."""

    name = 'fake'

    def __init__(self, accept=True):
        self.accept = accept
        self.calls = []

    def acquire(self):
        self.calls.append('acquire')
        return self.accept

    def release(self):
        self.calls.append('release')


class FakeMoonChase:
    """The animation: records its starts and stops; `starts` False when its frames cannot be read."""

    def __init__(self, *args, starts=True):
        self.starts = starts
        self.isRunning = False
        self.calls = []

    def start(self):
        self.calls.append('start')
        self.isRunning = self.starts
        return self.starts

    def stop(self):
        self.calls.append('stop')
        self.isRunning = False


@pytest.fixture
def shown(monkeypatch):
    """The texts of the message boxes, answered at once."""
    texts = []

    def exec_(box):
        texts.append(box.text())
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(QMessageBox, 'exec', exec_)
    return texts


@pytest.fixture
def provider():
    return FakeProvider()


@pytest.fixture
def window(mainWindow, provider, shown):
    """The window with a fake provider and a fake animation."""
    mainWindow.screenAwake = ScreenAwake([provider])
    mainWindow.moonChase.stop()
    mainWindow.moonChase = FakeMoonChase()
    return mainWindow


def savedChoice(userDataDir, key='keepAwake'):
    session = yaml.safe_load((userDataDir / 'Settings' / 'config_session.yaml').read_text(encoding='utf-8'))
    return session.get(key)


def testTheSettingsMenuOffersTheOptionOff(window):
    action = window.actionKeepAwake

    assert action in window.menuSettings.actions()
    assert action.text() == 'Keep computer awake'
    assert action.isCheckable() and action.isVisible()
    assert not action.isChecked()
    assert not window.screenAwake.isActive


def testTurningItOnAsksTheSystemWithoutSavingTheChoice(window, provider, userDataDir):
    window.actionKeepAwake.trigger()
    window.cfg_session.save()

    assert window.actionKeepAwake.isChecked()
    assert provider.calls == ['acquire']
    assert window.screenAwake.isActive
    assert savedChoice(userDataDir) is None
    assert window.lbl_status.text() == 'The computer is kept awake while LUCK is open.'


def testTurningItOffGivesTheRequestBack(window, provider, userDataDir):
    window.actionKeepAwake.trigger()
    window.actionKeepAwake.trigger()

    assert not window.actionKeepAwake.isChecked()
    assert provider.calls == ['acquire', 'release']
    assert not window.screenAwake.isActive
    assert savedChoice(userDataDir) is None


def testARefusedRequestTellsTheUserAndStaysOff(window, provider, shown, userDataDir):
    provider.accept = False

    window.actionKeepAwake.trigger()

    assert not window.actionKeepAwake.isChecked()
    assert len(shown) == 1 and 'did not accept the request to stay awake' in shown[0]
    assert savedChoice(userDataDir) is not True


def testClosingLuckGivesTheRequestBack(window, provider):
    window.actionKeepAwake.trigger()

    window.close()

    assert provider.calls == ['acquire', 'release']
    assert not window.screenAwake.isActive


def startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, enabled=True, saved=True,
                moonEnabled=True, moonSaved=None, moonChase=None):
    """
    A window started with the option saved on in the session (`saved`, as an earlier version left
    it; None leaves the session as it is), `enabled` in config_app.yaml, a fake provider and a fake animation (`moonChase`);
    `moonEnabled` and `moonSaved` are those of Show Luck.
    """
    import MyPackages.MainWindow as mainWindowModule
    settings = userDataDir / 'Settings'
    app = yaml.safe_load((settings / 'config_app.yaml').read_text(encoding='utf-8'))
    app['keep-awake-enabled'] = enabled
    app['moon-chase-enabled'] = moonEnabled
    (settings / 'config_app.yaml').write_text(yaml.safe_dump(app, allow_unicode=True), encoding='utf-8')
    session = yaml.safe_load((settings / 'config_session.yaml').read_text(encoding='utf-8'))
    if saved is not None:
        session['keepAwake'] = saved
    if moonSaved is not None:
        session['moonChase'] = moonSaved
    (settings / 'config_session.yaml').write_text(yaml.safe_dump(session, allow_unicode=True), encoding='utf-8')
    monkeypatch.setattr(mainWindowModule, 'ScreenAwake', lambda: ScreenAwake([provider]))
    fake = moonChase or FakeMoonChase()
    monkeypatch.setattr(mainWindowModule, 'MoonChaseController', lambda *args: fake)
    window = mainWindowModule.MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    return window


def testAChoiceSavedByAnEarlierVersionIsIgnoredAndRemovedAtStart(qtbot, srcPath, userDataDir, connectCalls,
                                                                  monkeypatch, provider, shown):
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider)
    try:
        assert provider.calls == []
        assert not window.actionKeepAwake.isChecked()
        assert not window.screenAwake.isActive
        assert shown == []
    finally:
        window.close()
    assert provider.calls == []
    assert savedChoice(userDataDir) is None


def testANewStartAfterTurningItOnStartsWithItOff(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider,
                                                 shown):
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, saved=None)
    window.actionKeepAwake.trigger()
    assert window.screenAwake.isActive
    window.close()
    assert savedChoice(userDataDir) is None

    again = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, FakeProvider(), saved=None)
    try:
        assert not again.actionKeepAwake.isChecked()
        assert not again.screenAwake.isActive
    finally:
        again.close()


def testThePolicyHidesTheOptionAndIgnoresTheSavedChoice(qtbot, srcPath, userDataDir, connectCalls,
                                                        monkeypatch, provider, shown):
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, enabled=False)
    try:
        assert not window.keepAwakeEnabled
        assert not window.actionKeepAwake.isVisible()
        assert provider.calls == []
        window.changeKeepAwake(True)
        assert provider.calls == []
        assert not window.actionKeepAwake.isChecked()
    finally:
        window.close()


# --- Show Luck (Moon Chase) -------------------------------------------------------------------

def testShowLuckIsOfferedCheckedAndLuckComesWithTheComputerKeptAwake(window):
    action = window.actionMoonChase
    assert action in window.menuSettings.actions()
    assert action.text() == 'Show Luck'
    assert action.isCheckable() and action.isVisible() and action.isChecked()
    assert not window.moonChase.isRunning

    window.actionKeepAwake.trigger()

    assert window.moonChase.isRunning


def testUncheckingShowLuckHidesHimAndKeepsTheComputerAwake(window, userDataDir):
    window.actionKeepAwake.trigger()

    window.actionMoonChase.trigger()

    assert not window.moonChase.isRunning
    assert window.screenAwake.isActive
    assert savedChoice(userDataDir, 'moonChase') is False
    assert window.lbl_status.text() == 'Luck rests: the computer is still kept awake.'
    window.actionMoonChase.trigger()
    assert window.moonChase.isRunning
    assert window.lbl_status.text() == 'Luck chases the moon while the computer is kept awake.'


def testShowLuckAloneDoesNotShowHim(window, userDataDir):
    window.actionMoonChase.trigger()
    window.actionMoonChase.trigger()

    assert window.moonChase.calls == []
    assert savedChoice(userDataDir, 'moonChase') is True


def testTurningKeepAwakeOffHidesLuck(window):
    window.actionKeepAwake.trigger()
    window.actionKeepAwake.trigger()

    assert window.moonChase.calls == ['start', 'stop']


def testClosingLuckStopsTheAnimationBeforeGivingTheRequestBack(window, provider):
    window.actionKeepAwake.trigger()

    window.close()

    assert window.moonChase.calls == ['start', 'stop']
    assert not window.screenAwake.isActive


def testAnAnimationThatCannotStartKeepsTheComputerAwake(window, provider, shown):
    window.moonChase = FakeMoonChase(starts=False)

    window.actionKeepAwake.trigger()

    assert window.screenAwake.isActive and window.actionKeepAwake.isChecked()
    assert window.moonChase.calls == ['start']
    assert shown == []


def testLuckDoesNotStartAtStartAndComesWhenTheOptionIsTurnedOn(qtbot, srcPath, userDataDir, connectCalls,
                                                                monkeypatch, provider, shown):
    fake = FakeMoonChase()
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, moonChase=fake)
    try:
        assert not fake.isRunning
        window.actionKeepAwake.trigger()
        assert fake.isRunning
    finally:
        window.close()
    assert fake.calls == ['start', 'stop']


def testLuckSavedHiddenStaysHiddenAtStart(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, shown):
    fake = FakeMoonChase()
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, moonSaved=False,
                         moonChase=fake)
    try:
        assert not window.actionMoonChase.isChecked()
        window.actionKeepAwake.trigger()
        assert window.screenAwake.isActive
        assert 'start' not in fake.calls
    finally:
        window.close()


def testThePolicyOfShowLuckHidesTheOptionAndLuck(qtbot, srcPath, userDataDir, connectCalls, monkeypatch,
                                                  provider, shown):
    fake = FakeMoonChase()
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, moonEnabled=False,
                         moonChase=fake)
    try:
        assert not window.moonChaseEnabled
        assert not window.actionMoonChase.isVisible()
        window.actionKeepAwake.trigger()
        assert window.screenAwake.isActive
        window.changeMoonChase(True)
        assert 'start' not in fake.calls
        assert not window.actionMoonChase.isChecked()
    finally:
        window.close()


def testHidingKeepAwakeHidesShowLuckToo(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, shown):
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, enabled=False)
    try:
        assert not window.actionMoonChase.isVisible()
        assert not window.moonChase.isRunning
    finally:
        window.close()


# --- The button of the status bar -------------------------------------------------------------

def iconOf(window, button):
    return button.icon().pixmap(20, 20).toImage()


def testTheButtonOfTheStatusBarStartsOffNextToTheRecordButton(window):
    button = window.bt_keepAwake
    layout = button.parentWidget().layout()

    assert layout.indexOf(button) == layout.indexOf(window.bt_log) + 1
    assert button.isCheckable() and not button.isChecked()
    assert not button.isHidden() and button.isEnabled()
    assert button.toolTip() == window.i18nNes('tooltips', 'sb12')
    assert iconOf(window, button) == window.keepAwakeIconOff.pixmap(20, 20).toImage()


def testTheButtonTurnsItOnAndOffAndTheMenuFollows(window, provider, qtbot):
    button = window.bt_keepAwake

    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert window.actionKeepAwake.isChecked() and button.isChecked()
    assert provider.calls == ['acquire']
    assert button.toolTip() == window.i18nNes('tooltips', 'sb13')
    assert iconOf(window, button) == window.keepAwakeIconOn.pixmap(20, 20).toImage()

    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert not window.actionKeepAwake.isChecked() and not button.isChecked()
    assert provider.calls == ['acquire', 'release']
    assert button.toolTip() == window.i18nNes('tooltips', 'sb12')


def testTheMenuEntryTurnsItOnAndTheButtonFollows(window):
    window.actionKeepAwake.trigger()

    assert window.bt_keepAwake.isChecked()
    assert window.bt_keepAwake.toolTip() == window.i18nNes('tooltips', 'sb13')

    window.actionKeepAwake.trigger()
    assert not window.bt_keepAwake.isChecked()


def testARefusedRequestFromTheButtonLeavesBothOff(window, provider, shown, qtbot):
    provider.accept = False

    qtbot.mouseClick(window.bt_keepAwake, Qt.MouseButton.LeftButton)

    assert not window.actionKeepAwake.isChecked() and not window.bt_keepAwake.isChecked()
    assert len(shown) == 1 and 'did not accept the request to stay awake' in shown[0]
    assert window.bt_keepAwake.toolTip() == window.i18nNes('tooltips', 'sb12')


def testThePolicyHidesTheButton(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, shown):
    window = startWindow(qtbot, srcPath, userDataDir, connectCalls, monkeypatch, provider, enabled=False, saved=None)
    try:
        assert window.bt_keepAwake.isHidden() and not window.bt_keepAwake.isEnabled()
    finally:
        window.close()
