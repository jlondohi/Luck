# SPDX-License-Identifier: GPL-3.0-or-later
"""
The pack of the organization in the menus: choosing it, importing one from a file and removing
it (``core.packImport``), and its help. Its functions are bound to ``MainWindow`` as
methods, so they take the window as ``self``.
"""
import logging
import os
from functools import partial
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.core.packImport import (availablePacks, importPacks, readPackArchive, removePack, userPacksFolder)
from MyPackages.core.settingPacks import PackError, choosePack, inheritedSettings, packFileName, packSetting
from MyPackages.utils.window_methods import openWithSystem, saveAppSetting

lockedSource = 'administrator (locked)'


def packPlaces(self) -> tuple:
    """The pack in use, the folders of the administrator, the user and the build, and who chose it."""
    policy = AdminPolicy()
    folders = [policy.path.parent / 'packs', Path(self.UserDataDir) / userPacksFolder, self.paths.settingPacksDir]
    identifier, _, source = choosePack(policy, self.cfg_app.index, *folders)
    return identifier, folders, source


def packBox(self, icon, text: str, details: str = '') -> QMessageBox:
    """A message box of the packs, with the style of LUCK."""
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('organization-pack', 'title'))
    msg.setText(text)
    msg.setInformativeText(details)
    return msg


def fillPackMenu(self, *args):
    """
    Fills the menu of the pack of the organization: none, the ones that can be used, importing
    one and removing the one imported. When the administrator fixed the pack, it is only
    shown, with a line that says so. It runs again when the language or the packs change.
    """
    menu = self.menuOrganizationPack
    menu.clear()
    former = menu.findChild(QActionGroup)
    if former is not None:
        former.deleteLater()
    current, folders, source = packPlaces(self)
    fixed = source == lockedSource
    group = QActionGroup(menu)
    packs = availablePacks(folders, self.version.index.get('version', ''))
    for identifier, name in {'': self.i18nNes('organization-pack', 'none'), **packs}.items():
        action = QAction(name.replace('&', '&&'), menu)
        action.setData(identifier)
        action.setCheckable(True)
        action.setChecked(identifier == current)
        action.setEnabled(not fixed)
        group.addAction(action)
        action.triggered.connect(partial(self.usePack, identifier))
        menu.addAction(action)
    menu.addSeparator()
    imported = bool(current) and (folders[1] / current / packFileName).is_file()
    for key, function, enabled in (('import', self.importPack, not fixed), ('remove', self.removeImportedPack,
                                                                            not fixed and imported)):
        action = QAction(self.i18nNes('organization-pack', key), menu)
        action.setEnabled(enabled)
        action.triggered.connect(function)
        menu.addAction(action)
    if fixed:
        #Why nothing can be chosen
        menu.addSeparator()
        menu.addAction(self.i18nNes('organization-pack', 'fixed')).setEnabled(False)


def usePack(self, identifier, *args):
    """
    Keeps the pack to use from the next start and offers a restart. None (not an empty text)
    goes back to the one that the administrator or the build proposes.
    """
    if not saveAppSetting(self, packSetting, identifier):
        packBox(self, QMessageBox.Icon.Critical, self.i18nNes('organization-pack', 'failed')).exec()
        self.fillPackMenu()
        return
    logging.info(f"Pack of the organization from the next start: {identifier or 'none'}")
    self.fillPackMenu()
    msg = packBox(self, QMessageBox.Icon.Question,
                  self.i18nNes('organization-pack', 'restart' if identifier else 'restart-none'))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    if msg.exec() == QMessageBox.StandardButton.Yes:
        self.restartApp()


def importPack(self, *args):
    """
    Asks for a ``.zip`` file, shows what its packs have before it takes them, and lets the user
    choose the area when there are several. A file that LUCK cannot use changes nothing.
    """
    fileName, _ = QFileDialog.getOpenFileName(self, self.i18nNes('organization-pack', 'import-title'), '',
                                              f"{self.i18nNes('organization-pack', 'file')} (*.zip)")
    if not fileName:
        return
    _, folders, _ = packPlaces(self)
    version = self.version.index.get('version', '')
    try:
        packs = readPackArchive(Path(fileName))
        msg = packBox(self, QMessageBox.Icon.Question, self.i18nNes('organization-pack', 'confirm').format(
            os.path.basename(fileName)), ', '.join(packs))
        #The whole content, to read it before accepting it
        msg.setDetailedText('\n'.join(f"--- {identifier}/{name}\n{content.decode('utf-8', 'replace')}"
                                      for identifier, files in packs.items() for name, content in files.items()))
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        if msg.exec() != QMessageBox.StandardButton.Yes:
            return
        importPacks(packs, folders[1], [folders[0], folders[2]], version)
    except (PackError, OSError) as exc:
        logging.warning(f'The pack cannot be imported: {exc}')
        key = f'problem-{exc.problem}' if isinstance(exc, PackError) else 'failed'
        packBox(self, QMessageBox.Icon.Warning, self.i18nNes('organization-pack', key),
                getattr(exc, 'detail', str(exc))).exec()
        return
    logging.info(f"Packs imported: {', '.join(packs)}")
    names = {identifier: name for identifier, name in availablePacks(folders, version).items() if identifier in packs}
    chosen = next(iter(names))
    if len(names) > 1:
        name, accepted = QInputDialog.getItem(self, self.i18nNes('organization-pack', 'title'),
                                              self.i18nNes('organization-pack', 'choose'), list(names.values()), 0, False)
        if not accepted:
            self.fillPackMenu()
            return
        chosen = next(identifier for identifier, shown in names.items() if shown == name)
    self.usePack(chosen)


def removeImportedPack(self, *args):
    """Deletes the imported pack in use, after asking, and goes back to the one that LUCK would use without it."""
    current, folders, _ = packPlaces(self)
    msg = packBox(self, QMessageBox.Icon.Question, self.i18nNes('organization-pack', 'remove-confirm').format(current))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    if msg.exec() != QMessageBox.StandardButton.Yes:
        return
    try:
        removePack(folders[1], current)
    except OSError as exc:
        logging.error(f'The pack {current} could not be removed: {exc}')
        packBox(self, QMessageBox.Icon.Critical, self.i18nNes('organization-pack', 'failed'), str(exc)).exec()
        return
    self.usePack(None)


def fillPackHelp(self, *args):
    """
    Adds to the help menu the help of the pack in use: the contact and the links of the
    organization. It runs again when the language changes.
    """
    for action in getattr(self, 'packHelpActions', []):
        self.menuHelp.removeAction(action)
        action.deleteLater()
    self.packHelpActions = []
    state = inheritedSettings(self)
    content = state.get('help') if isinstance(state.get('help'), dict) else {}
    entries = [(link['name'], partial(self.openPackLink, link['url']), link['url']) for link in content.get('links') or []]
    if content.get('contact'):
        entries.insert(0, (self.i18nNes('organization-pack', 'contact').format(state.get('name', '')), self.showPackContact, ''))
    if not entries:
        return
    self.packHelpActions.append(self.menuHelp.addSeparator())
    for text, function, address in entries:
        action = QAction(text.replace('&', '&&'), self)
        action.setToolTip(address)
        action.triggered.connect(function)
        self.menuHelp.addAction(action)
        self.packHelpActions.append(action)
    #The address of a link is seen before it is opened
    self.menuHelp.setToolTipsVisible(True)


def showPackContact(self, *args):
    """Shows who to ask in the organization, as plain text that can be copied."""
    state = inheritedSettings(self)
    msg = packBox(self, QMessageBox.Icon.Information, state['help']['contact'])
    msg.setTextFormat(Qt.TextFormat.PlainText)
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()


def openPackLink(self, address, *args):
    """Opens a link of the organization in the browser; without one, shows its address."""
    if address.startswith('https://') and openWithSystem(address, True):
        return
    msg = packBox(self, QMessageBox.Icon.Warning, self.i18nNes('organization-pack', 'link-failed'), address)
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    msg.exec()
