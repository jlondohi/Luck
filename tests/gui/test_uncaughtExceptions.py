# SPDX-License-Identifier: GPL-3.0-or-later
"""Uncaught exceptions do not close LUCK silently.

PyQt6 ends the application when an exception escapes from a slot and the default
``sys.excepthook`` is in use. ``Luck.py`` installs ``handleUncaughtException``: the
traceback goes to the debug log, the user gets a message and LUCK keeps running.
The message box is mocked, so no dialog blocks the tests.
"""
import importlib
import logging
import subprocess
import sys
import textwrap
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QObject, QThread, pyqtSignal


@pytest.fixture
def Luck(monkeypatch):
    """The Luck module, imported after conftest isolated the user folders, with a mocked
    message box."""
    module = importlib.import_module('Luck')
    messageBox = MagicMock()
    messageBox.Icon = MagicMock()
    monkeypatch.setattr(module, 'QMessageBox', messageBox)
    monkeypatch.setattr(module, 'showingUncaughtException', False)
    return module


class Emitter(QObject):
    fired = pyqtSignal()


class FailingThread(QThread):
    def run(self):
        raise ValueError('failure in a worker thread')


def failingSlot():
    raise ValueError('failure in a slot')


@pytest.mark.qt_no_exception_capture
def testAnExceptionInASlotIsLoggedAndShown(Luck, qapp, monkeypatch, caplog):
    monkeypatch.setattr(sys, 'excepthook', Luck.handleUncaughtException)
    emitter = Emitter()
    emitter.fired.connect(failingSlot)

    with caplog.at_level(logging.CRITICAL):
        emitter.fired.emit()

    assert 'Uncaught exception, LUCK keeps running' in caplog.text
    assert 'ValueError: failure in a slot' in caplog.text      #full traceback
    Luck.QMessageBox.return_value.exec.assert_called_once()


@pytest.mark.qt_no_exception_capture
def testAnExceptionInAWorkerThreadIsOnlyLogged(Luck, qapp, monkeypatch, caplog):
    monkeypatch.setattr(sys, 'excepthook', Luck.handleUncaughtException)
    thread = FailingThread()

    with caplog.at_level(logging.CRITICAL):
        thread.start()
        assert thread.wait(5000)

    assert 'ValueError: failure in a worker thread' in caplog.text
    Luck.QMessageBox.assert_not_called()


def testTheMessageUsesTheLanguageOfTheMainWindow(Luck, qapp, monkeypatch):
    window = MagicMock(i18nNes=lambda *keys: '/'.join(keys), dict_styledSheets={'QMessageBox': 'css'})
    monkeypatch.setattr(Luck, 'findMainWindow', lambda: window)

    Luck.showUncaughtExceptionMessage()

    msg = Luck.QMessageBox.return_value
    msg.setWindowTitle.assert_called_once_with('msgs/msg3')
    msg.setText.assert_called_once_with('msgs/msg4')
    msg.setStyleSheet.assert_called_once_with('css')


def testAVisibleMainWindowIsTheParentOfTheMessage(Luck, qapp, monkeypatch):
    window = MagicMock(i18nNes=lambda *keys: '/'.join(keys), dict_styledSheets={})
    window.isVisible.return_value = True
    monkeypatch.setattr(Luck, 'findMainWindow', lambda: window)

    Luck.showUncaughtExceptionMessage()

    Luck.QMessageBox.assert_called_once_with(window)


def testAClosedMainWindowIsNotTheParentButGivesTheTexts(Luck, qapp, monkeypatch):
    """A dialog with a parent does not end the application when closed."""
    window = MagicMock(i18nNes=lambda *keys: '/'.join(keys), dict_styledSheets={'QMessageBox': 'css'})
    window.isVisible.return_value = False
    monkeypatch.setattr(Luck, 'findMainWindow', lambda: window)

    Luck.showUncaughtExceptionMessage()

    Luck.QMessageBox.assert_called_once_with(None)
    msg = Luck.QMessageBox.return_value
    msg.setText.assert_called_once_with('msgs/msg4')
    msg.setStyleSheet.assert_called_once_with('css')


def testWithoutTheMainWindowTheMessageIsInEnglish(Luck, qapp, monkeypatch):
    monkeypatch.setattr(Luck, 'findMainWindow', lambda: None)

    Luck.showUncaughtExceptionMessage()

    Luck.QMessageBox.return_value.setText.assert_called_once_with(Luck.uncaughtExceptionMessage['text'])


def testNoSecondMessageWhileOneIsShown(Luck, qapp, monkeypatch, caplog):
    monkeypatch.setattr(Luck, 'showingUncaughtException', True)

    with caplog.at_level(logging.CRITICAL):
        Luck.handleUncaughtException(ValueError, ValueError('again'), None)

    assert 'Uncaught exception' in caplog.text
    Luck.QMessageBox.assert_not_called()


def testAFailingMessageIsLoggedAndReleased(Luck, qapp, monkeypatch, caplog):
    Luck.QMessageBox.side_effect = RuntimeError('no dialog')

    with caplog.at_level(logging.ERROR):
        Luck.showUncaughtExceptionMessage()

    assert 'Unable to show the message of an uncaught exception' in caplog.text
    assert Luck.showingUncaughtException is False


def testKeyboardInterruptKeepsTheDefaultBehavior(Luck, monkeypatch, caplog):
    default = MagicMock()
    monkeypatch.setattr(sys, '__excepthook__', default)

    Luck.handleUncaughtException(KeyboardInterrupt, KeyboardInterrupt(), None)

    default.assert_called_once()
    assert 'Uncaught exception' not in caplog.text
    Luck.QMessageBox.assert_not_called()


#A real application run: without a handler PyQt6 ends the process; with the handler of
##LUCK the event loop goes on. Run in a child process, because PyQt6 would end pytest.
##PyQt6 ends it with abort(): on Linux the child is made not dumpable first, because the
##crash handler of WSL writes a core dump of every aborted process, whatever its core limit
appScript = textwrap.dedent('''
    import sys
    if sys.platform.startswith('linux'):
        import ctypes
        prSetDumpable = 4
        ctypes.CDLL(None).prctl(prSetDumpable, 0, 0, 0, 0)
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    import Luck
    if sys.argv[1] == 'luck':
        sys.excepthook = Luck.handleUncaughtException
        Luck.showUncaughtExceptionMessage = lambda: print('message shown')
    app = QApplication(sys.argv)
    def failingSlot():
        raise ValueError('failure in a slot')
    QTimer.singleShot(0, failingSlot)
    QTimer.singleShot(200, lambda: (print('still running'), app.quit()))
    sys.exit(app.exec())
''')


def runApplication(srcPath, handler):
    return subprocess.run([sys.executable, '-c', appScript, handler], cwd=srcPath,
                          capture_output=True, text=True, timeout=60)


def testWithoutAHandlerPyQtEndsTheApplication(srcPath):
    result = runApplication(srcPath, 'default')

    assert result.returncode != 0
    assert 'still running' not in result.stdout


def testWithTheHandlerOfLuckTheApplicationKeepsRunning(srcPath):
    result = runApplication(srcPath, 'luck')

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ['message', 'shown', 'still', 'running']


#An error raised while the main window closes: the message is shown and,
##once it is accepted, the application ends instead of staying alive without windows.
##The message is accepted by a timer; a safety timer ends a process that stays alive.
closeScript = textwrap.dedent('''
    import os, sys
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication, QMainWindow
    import Luck
    sys.excepthook = Luck.handleUncaughtException
    app = QApplication(sys.argv)
    window = QMainWindow()
    window.i18nNes = lambda *keys: ''
    window.dict_styledSheets = {}
    window.show()
    def acceptMessage():
        dialog = QApplication.activeModalWidget()
        print('message shown' if dialog else 'no message')
        if dialog:
            dialog.accept()
    def stillAlive():
        print('still alive')
        sys.stdout.flush()
        os._exit(3)
    def closeThenFail():
        QTimer.singleShot(300, acceptMessage)
        QTimer.singleShot(5000, stillAlive)
        window.close()
        raise ValueError('failure while closing')
    QTimer.singleShot(0, closeThenFail)
    app.exec()
    print('ended')
''')


def testAnErrorWhileClosingDoesNotLeaveTheProcessAlive(srcPath):
    result = subprocess.run([sys.executable, '-c', closeScript], cwd=srcPath,
                            capture_output=True, text=True, timeout=60)

    assert result.stdout.split() == ['message', 'shown', 'ended'], result.stdout + result.stderr
    assert result.returncode == 0


#An error raised from a slot connected directly to QApplication.lastWindowClosed:
##PyQt calls the hook with the error still set, so the message box raises
##SystemError when it returns and the failure to show it is logged. The user still sees
##the message and the application ends. Showing the message later (QTimer) was tried
##and discarded: the message was lost and the process stayed alive.
lastWindowClosedScript = textwrap.dedent('''
    import os, sys
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication, QMainWindow
    import Luck
    sys.excepthook = Luck.handleUncaughtException
    app = QApplication(sys.argv)
    window = QMainWindow()
    window.i18nNes = lambda *keys: ''
    window.dict_styledSheets = {}
    window.show()
    def acceptMessage():
        dialog = QApplication.activeModalWidget()
        print('message shown' if dialog else 'no message')
        if dialog:
            dialog.accept()
    def stillAlive():
        print('still alive')
        sys.stdout.flush()
        os._exit(3)
    def failingSlot():
        raise ValueError('failure from lastWindowClosed')
    app.lastWindowClosed.connect(failingSlot)
    def closeWindow():
        QTimer.singleShot(300, acceptMessage)
        QTimer.singleShot(5000, stillAlive)
        window.close()
    QTimer.singleShot(0, closeWindow)
    app.exec()
    print('ended')
''')


def testAnErrorFromLastWindowClosedShowsTheMessageAndEnds(srcPath):
    result = subprocess.run([sys.executable, '-c', lastWindowClosedScript], cwd=srcPath,
                            capture_output=True, text=True, timeout=60)

    assert result.stdout.split() == ['message', 'shown', 'ended'], result.stdout + result.stderr
    assert result.returncode == 0


def testLuckDoesNotConnectToLastWindowClosed(srcPath):
    #Why that case is not handled: no slot of LUCK can take that path
    users = [path.name for path in srcPath.rglob('*.py') if 'lastWindowClosed' in path.read_text(encoding='utf-8')]

    assert users == []
