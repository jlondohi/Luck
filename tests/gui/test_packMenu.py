# SPDX-License-Identifier: GPL-3.0-or-later
"""The pack of the organization in the menu: choosing it, importing one and removing it."""
import zipfile

import pytest
import yaml
from PyQt6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from MyPackages.MainWindow import MainWindow
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

files = {'acme/pack.yaml': 'id: acme\nname: Acme\nformat: 1\n', 'acme/config_assistant.yaml': 'Sales: SELECT 1\n',
         'acme-finance/pack.yaml': 'id: acme-finance\nname: Finance\nformat: 1\nextends: acme\n'}


@pytest.fixture
def policy(monkeypatch, tmp_path):
    path = tmp_path / 'system' / 'policy.yaml'
    path.parent.mkdir()
    monkeypatch.setattr('MyPackages.AdminPolicy.policyFilePath', lambda: path)
    return path


@pytest.fixture
def openWindow(qtbot, srcPath, userDataDir, connectCalls, policy, monkeypatch):
    windows = []

    def build():
        window = MainWindow(srcPath, userDataDir)
        windows.append(window)
        qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
        window.restarts = []
        monkeypatch.setattr(window, 'restartApp', lambda: window.restarts.append(True))
        return window
    yield build
    for window in windows:
        window.close()


@pytest.fixture
def answers(monkeypatch):
    """The message boxes: their texts are kept and they answer Yes."""
    shown = []
    monkeypatch.setattr(QMessageBox, 'exec', lambda box: shown.append((box.text(), box.detailedText())) or QMessageBox.StandardButton.Yes)
    return shown


def entries(window) -> dict:
    return {action.text(): action for action in window.menuOrganizationPack.actions() if not action.isSeparator()}


def saved(userDataDir):
    return yaml.safe_load((userDataDir / 'Settings' / 'config_app.yaml').read_text(encoding='utf-8')).get('settings-pack')


def chooseFile(monkeypatch, tmp_path, content):
    with zipfile.ZipFile(tmp_path / 'packs.zip', 'w') as archive:
        for path, text in content.items():
            archive.writestr(path, text)
    monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *args: (str(tmp_path / 'packs.zip'), ''))


def testAUserImportsThePackOfTheirArea(openWindow, answers, monkeypatch, tmp_path, userDataDir):
    window = openWindow()
    assert list(entries(window)) == ['None', 'Import a pack...', 'Remove the imported pack...']
    assert entries(window)['None'].isChecked() and not entries(window)['Remove the imported pack...'].isEnabled()
    chooseFile(monkeypatch, tmp_path, files)
    offered = []
    monkeypatch.setattr(QInputDialog, 'getItem', lambda *args: (offered.extend(args[3]) or args[3][1], True))

    entries(window)['Import a pack...'].trigger()

    assert offered == ['Acme', 'Acme — Finance']
    assert 'packs.zip' in answers[0][0] and 'Sales: SELECT 1' in answers[0][1]
    assert saved(userDataDir) == 'acme-finance' and window.restarts == [True]
    assert entries(window)['Acme — Finance'].isChecked()

    #And removes it: the one of the organization stays, not chosen
    entries(window)['Remove the imported pack...'].trigger()
    assert not (userDataDir / 'Packs' / 'acme-finance').exists() and saved(userDataDir) is None
    assert entries(window)['None'].isChecked()


def testAWrongFileChangesNothingAndIsSaid(openWindow, answers, monkeypatch, tmp_path, userDataDir):
    window = openWindow()
    chooseFile(monkeypatch, tmp_path, {'acme-finance/pack.yaml': files['acme-finance/pack.yaml']})
    entries(window)['Import a pack...'].trigger()
    assert answers[-1][0] == window.i18nNes('organization-pack', 'problem-missing')
    assert window.restarts == [] and saved(userDataDir) is None and list((userDataDir / 'Packs').iterdir()) == []


def testAPackOfTheAdministratorCanBeFixedOrProposed(openWindow, policy, answers, userDataDir):
    for path, text in files.items():
        (policy.parent / 'packs' / path).parent.mkdir(parents=True, exist_ok=True)
        (policy.parent / 'packs' / path).write_text(text, encoding='utf-8')
    policy.write_text('locked: {settings-pack: acme}', encoding='utf-8')
    fixed = entries(openWindow())
    assert fixed['Acme'].isChecked() and not any(action.isEnabled() for action in fixed.values())
    assert list(fixed)[-1] == 'Set by the administrator'
    policy.write_text('defaults: {settings-pack: acme}', encoding='utf-8')
    window = openWindow()
    assert entries(window)['Acme'].isChecked() and 'Set by the administrator' not in entries(window)
    entries(window)['None'].trigger()
    assert saved(userDataDir) == '' and entries(window)['None'].isChecked()
    assert answers.pop()[0] == window.i18nNes('organization-pack', 'restart-none')
    entries(window)['Acme'].trigger()
    assert answers.pop()[0] == window.i18nNes('organization-pack', 'restart')


def testTheMenuFollowsTheLanguage(openWindow):
    window = openWindow()
    window.changeLanguage('es-CO')
    assert list(entries(window)) == ['Ninguno', 'Importar un paquete...', 'Quitar el paquete importado...']


#The help of the organization
#----------------------------
def testTheHelpMenuHasTheContactAndTheLinks(openWindow, answers, monkeypatch, userDataDir):
    from MyPackages.core.settingPacks import writeInherited
    from MyPackages.utils import pack_methods
    writeInherited(userDataDir / 'Settings', {'pack': 'acme', 'name': 'Acme & Co', 'files': {}, 'help': {
        'contact': '<b>Data team</b>', 'links': [{'name': 'Guide', 'url': 'https://acme.example/guide'}]}})
    window = openWindow()
    help_ = lambda: {action.text(): action for action in window.menuHelp.actions() if action.text()}
    assert list(help_())[-2:] == ['Help from Acme && Co...', 'Guide']
    assert help_()['Guide'].toolTip() == 'https://acme.example/guide'
    opened = []
    monkeypatch.setattr(pack_methods, 'openWithSystem', lambda *args: opened.append(args) or len(opened) == 1)
    help_()['Guide'].trigger()
    assert opened == [('https://acme.example/guide', True)] and answers == []
    #Without a browser, the address is shown
    help_()['Guide'].trigger()
    assert answers.pop()[0] == window.i18nNes('organization-pack', 'link-failed')
    help_()['Help from Acme && Co...'].trigger()
    assert answers.pop()[0] == '<b>Data team</b>'

    window.changeLanguage('es-CO')
    assert list(help_())[-2:] == ['Ayuda de Acme && Co...', 'Guide'] and len(help_()) == 6


def testWithoutAPackTheHelpMenuIsTheUsualOne(openWindow):
    assert [action.text() for action in openWindow().menuHelp.actions() if action.text()] == [
        'Documentation', 'Report a problem', 'About', 'Update']
