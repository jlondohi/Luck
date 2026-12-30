# SPDX-License-Identifier: GPL-3.0-or-later
"""What the user sees of the pack of their organization: the tree, the About window and its problems."""
import dataclasses
from unittest.mock import MagicMock

from PyQt6.QtWidgets import QMessageBox

from MyPackages.AboutWidget import AboutWidget
from MyPackages.core.settingPacks import readInherited, writeInherited
from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


def withInherited(window, monkeypatch, **state):
    context = dataclasses.replace(window.appContext, inheritedSettings=state)
    monkeypatch.setattr(window, 'appContext', context)
    return context


def testTheAboutWindowSaysForWhomLuckIsConfigured(qtbot, mainWindow, monkeypatch):
    about = AboutWidget(withInherited(mainWindow, monkeypatch, pack='acme', name='Acme <b>', version='2.0'))
    qtbot.addWidget(about)
    assert about.lbl_status.text().endswith('<b>Configured for:</b> Acme &lt;b&gt; 2.0')


def testTheProblemOfThePackIsToldOnce(mainWindow, userDataDir, monkeypatch):
    shown = MagicMock()
    monkeypatch.setattr(QMessageBox, 'exec', lambda self: shown(self.text(), self.informativeText()))
    state = {'pack': 'acme', 'problem': 'newer', 'detail': 'format 2', 'told': False, 'files': {}}
    writeInherited(userDataDir / 'Settings', state)
    withInherited(mainWindow, monkeypatch, **state)
    window_methods.reportPackProblem(mainWindow)
    text, detail = shown.call_args.args
    assert 'newer version of LUCK' in text and detail == 'format 2'
    told = readInherited(userDataDir / 'Settings')
    assert told['told'] is True
    withInherited(mainWindow, monkeypatch, **told)
    window_methods.reportPackProblem(mainWindow)
    assert shown.call_count == 1


def testRestoringEverythingForgetsWhatWasInherited(mainWindow, userDataDir):
    writeInherited(userDataDir / 'Settings', {'pack': 'acme', 'files': {}})
    window_methods.copyDistributedSettings(mainWindow)
    assert readInherited(userDataDir / 'Settings') == {}
