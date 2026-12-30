# SPDX-License-Identifier: GPL-3.0-or-later
"""The environment of the programs of the system that LUCK starts: the file manager, the
application of an exported file and the browser.

In the Linux package, the environment of LUCK points to its bundled libraries and Qt
plugins; the programs it starts must get the environment of the system. No program is
really started: the openers are replaced by mocks.
"""
import os
import sys
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QUrl

from MyPackages.utils import execute_methods, file_methods, window_methods
from helpers.fakes import FakeConfig, makeFakeMain

bundleDir = '/opt/Luck/_internal'
sep = os.pathsep


def packageEnvironment(**extra) -> dict:
    """The environment of LUCK started from its Linux package, as PyInstaller leaves it."""
    environment = {'HOME': '/home/user', 'PATH': '/usr/bin:/bin',
                   'LD_LIBRARY_PATH': bundleDir,
                   'QT_PLUGIN_PATH': f'{bundleDir}/PyQt6/Qt6/plugins',
                   'QML2_IMPORT_PATH': f'{bundleDir}/PyQt6/Qt6/qml'}
    environment.update(extra)
    return environment


def testThePackageLibrariesAreRemovedFromTheEnvironment():
    """Without a library path before LUCK, the program gets none, nor the Qt paths of LUCK."""
    environment = file_methods.externalProgramEnvironment(packageEnvironment(), bundleDir)

    assert environment == {'HOME': '/home/user', 'PATH': '/usr/bin:/bin'}


def testTheLibraryPathOfTheSystemIsRestored():
    """The library path that the bootloader kept before changing it is given back."""
    environment = file_methods.externalProgramEnvironment(
        packageEnvironment(LD_LIBRARY_PATH=f'{bundleDir}{sep}/usr/local/lib', LD_LIBRARY_PATH_ORIG='/usr/local/lib'),
        bundleDir)

    assert environment['LD_LIBRARY_PATH'] == '/usr/local/lib'
    assert 'LD_LIBRARY_PATH_ORIG' not in environment


def testAListOfPathsKeepsThePathsOutsideThePackage():
    """Only the paths inside the package leave a list such as XDG_DATA_DIRS."""
    environment = file_methods.externalProgramEnvironment(
        packageEnvironment(XDG_DATA_DIRS=f'{bundleDir}/share{sep}/usr/share{sep}/usr/local/share'), bundleDir)

    assert environment['XDG_DATA_DIRS'] == f'/usr/share{sep}/usr/local/share'


def testTheEnvironmentOfTheProcessIsNotChanged():
    """The environment of LUCK itself keeps its values: the result is a copy."""
    original = packageEnvironment()

    file_methods.externalProgramEnvironment(original, bundleDir)

    assert original == packageEnvironment()


def testOutsideTheLinuxPackageTheEnvironmentIsUnchanged(monkeypatch):
    """From the source, and in the Windows package, the programs get the environment as it is."""
    monkeypatch.delattr(sys, 'frozen', raising=False)
    assert not file_methods.bundledOnLinux()
    assert file_methods.externalProgramEnvironment(packageEnvironment()) == packageEnvironment()

    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, '_MEIPASS', bundleDir, raising=False)
    monkeypatch.setattr(sys, 'platform', 'win32')
    assert not file_methods.bundledOnLinux()
    assert file_methods.externalProgramEnvironment(packageEnvironment()) == packageEnvironment()


def testTheRunningLinuxPackageIsRecognized(monkeypatch):
    """In the Linux package the folder of the package is taken from PyInstaller."""
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, '_MEIPASS', bundleDir, raising=False)
    monkeypatch.setattr(sys, 'platform', 'linux')

    assert file_methods.bundledOnLinux()
    assert 'LD_LIBRARY_PATH' not in file_methods.externalProgramEnvironment(packageEnvironment())


class FakeProcess:
    """A QProcess that records what it would start, and starts as told by ``started``."""

    started = True
    instances = []

    def __init__(self):
        self.program, self.arguments, self.environment = None, None, None
        FakeProcess.instances.append(self)

    def setProgram(self, program):
        self.program = program

    def setArguments(self, arguments):
        self.arguments = arguments

    def setProcessEnvironment(self, environment):
        self.environment = {name: environment.value(name) for name in environment.keys()}

    def startDetached(self):
        return FakeProcess.started, 123


@pytest.fixture
def linuxPackage(monkeypatch):
    """LUCK as run from its Linux package, with QProcess and QDesktopServices replaced."""
    FakeProcess.instances, FakeProcess.started = [], True
    services = MagicMock(name='QDesktopServices')
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(window_methods, 'bundledOnLinux', lambda: True)
    monkeypatch.setattr(window_methods, 'externalProgramEnvironment', lambda: {'HOME': '/home/user'})
    monkeypatch.setattr(window_methods, 'QProcess', FakeProcess)
    monkeypatch.setattr(window_methods, 'QDesktopServices', services)
    monkeypatch.setattr(window_methods, 'QMessageBox', messageBox)
    return services, messageBox.return_value


def testInTheLinuxPackageTheFolderIsOpenedWithTheEnvironmentOfTheSystem(linuxPackage, tmp_path):
    """xdg-open is started detached with the environment of the system, not QDesktopServices."""
    services, shownMessage = linuxPackage

    window_methods.openDownloadsFolder(makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path)})))

    process, = FakeProcess.instances
    assert (process.program, process.arguments) == ('xdg-open', [str(tmp_path)])
    assert process.environment == {'HOME': '/home/user'}
    services.openUrl.assert_not_called()
    shownMessage.exec.assert_not_called()


def testInTheLinuxPackageAMissingOpenerShowsTheWarning(linuxPackage, tmp_path):
    """Without xdg-open, the warning with the path of the folder is shown."""
    services, shownMessage = linuxPackage
    FakeProcess.started = False

    window_methods.openDownloadsFolder(makeFakeMain(cfg_app=FakeConfig({'dataPath': str(tmp_path)})))

    shownMessage.setText.assert_called_once_with('open-file.folder-error')
    shownMessage.exec.assert_called_once()


def testInTheLinuxPackageAnAddressIsOpenedWithTheEnvironmentOfTheSystem(linuxPackage):
    """The page of a release is opened the same way."""
    services, shownMessage = linuxPackage
    url = 'https://github.com/jlondohi/Luck/releases/latest'

    window_methods.openReleasePage(makeFakeMain(), url)

    process, = FakeProcess.instances
    assert (process.program, process.arguments) == ('xdg-open', [url])
    shownMessage.exec.assert_not_called()


def testOutsideTheLinuxPackageQDesktopServicesOpensTheAddress(monkeypatch):
    """From the source or on Windows the opener of Qt is kept."""
    services = MagicMock(name='QDesktopServices')
    services.openUrl.return_value = True
    monkeypatch.setattr(window_methods, 'bundledOnLinux', lambda: False)
    monkeypatch.setattr(window_methods, 'QDesktopServices', services)

    assert window_methods.openWithSystem('https://example.org', isUrl=True)
    services.openUrl.assert_called_once_with(QUrl('https://example.org'))


def testThePackageGioModulesFolderIsSetOnlyInTheLinuxPackage():
    """The bundled GLib gets a module folder inside the package; a value of the user is kept."""
    environment = {'HOME': '/home/user'}
    assert file_methods.isolateBundledGio(environment, bundleDir)
    assert environment['GIO_MODULE_DIR'] == os.path.join(bundleDir, 'gio-modules')

    own = {'GIO_MODULE_DIR': '/home/user/gio'}
    assert not file_methods.isolateBundledGio(own, bundleDir)
    assert own == {'GIO_MODULE_DIR': '/home/user/gio'}


def testOutsideTheLinuxPackageTheGioModulesAreNotChanged(monkeypatch):
    """From the source, and in the Windows package, nothing is set."""
    monkeypatch.delattr(sys, 'frozen', raising=False)
    environment = {}
    assert not file_methods.isolateBundledGio(environment)
    assert environment == {}


def testTheProgramsStartedByLuckDoNotGetTheGioModulesFolder():
    """The file manager keeps the GIO modules of the system, such as gvfs."""
    environment = packageEnvironment()
    file_methods.isolateBundledGio(environment, bundleDir)
    assert 'GIO_MODULE_DIR' not in file_methods.externalProgramEnvironment(environment, bundleDir)


def testLuckIsolatesTheGioModulesBeforeAnythingElse(monkeypatch):
    """The start sets the folder before reading its options, long before Qt loads GLib."""
    import Luck
    steps = []

    class Stop(Exception):
        pass

    def parseArguments():
        steps.append('options')
        raise Stop
    monkeypatch.setattr(Luck, 'isolateBundledGio', lambda: steps.append('gio'))
    monkeypatch.setattr(Luck, 'parseArguments', parseArguments)
    with pytest.raises(Stop):
        Luck.main()
    assert steps == ['gio', 'options']


@pytest.mark.parametrize('system, opener', [('Linux', 'xdg-open'), ('Darwin', 'open')])
def testAnExportedFileIsOpenedWithTheEnvironmentOfTheSystem(monkeypatch, system, opener):
    """The application of an exported file is started with the environment for programs."""
    calls = []
    monkeypatch.setattr(execute_methods.platform, 'system', lambda: system)
    monkeypatch.setattr(execute_methods, 'externalProgramEnvironment', lambda: {'HOME': '/home/user'})
    monkeypatch.setattr(execute_methods.subprocess, 'call', lambda command, **options: calls.append((command, options)) or 0)

    execute_methods.openExportedFile('/home/user/Downloads/result.csv')

    assert calls == [([opener, '/home/user/Downloads/result.csv'], {'env': {'HOME': '/home/user'}})]
