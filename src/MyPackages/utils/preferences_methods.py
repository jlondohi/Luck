# SPDX-License-Identifier: GPL-3.0-or-later
"""
Exporting the preferences of the user to a file and importing them (``core.preferences``). Its
functions are bound to ``MainWindow`` as methods, so they take the window as ``self``.
"""
import logging
import os
from functools import partial
from pathlib import Path

import yaml

from PyQt6.QtWidgets import QFileDialog, QMessageBox

from MyPackages.core.preferences import (PreferencesError, applyPreferences, collectPreferences, countPreferences,
                                         readPreferences, shortcutFileName)
from MyPackages.core.settingsCheck import checkSettingsText
from MyPackages.utils.file_methods import writeAtomically
from MyPackages.utils.settings_tab_methods import shortcutProblem
from MyPackages.utils.window_methods import askSaveFileName

preferencesFilter = '(*.yaml)'
#Name proposed for the file
preferencesFileName = 'Luck-preferences.yaml'


def preferencesBox(self, icon, text: str, details: str = '') -> QMessageBox:
    """A message box of the preferences, with the style of LUCK."""
    #A dialog of a closed window would not end LUCK when it is closed
    msg = QMessageBox(self if self.isVisible() else None)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(icon)
    msg.setWindowTitle(self.i18nNes('preferences', 'title'))
    msg.setText(text)
    msg.setInformativeText(details)
    return msg


def preferencesSummary(self, counts: dict) -> str:
    """One line for each kind of preference that the file has."""
    return '\n'.join(f"{self.i18nNes('preferences', kind)}: {count}" for kind, count in counts.items() if count)


def exportPreferences(self, *args):
    """
    Asks for a file and writes in it what the user changed in LUCK. Without any change, the
    user is told and no file is written.
    """
    preferences = collectPreferences(self.paths.settingsDir, Path(self.UserDataDir) / 'Settings',
                                     self.version.index.get('version', ''), self.dict_languages)
    summary = preferencesSummary(self, countPreferences(preferences))
    if not summary:
        preferencesBox(self, QMessageBox.Icon.Information, self.i18nNes('preferences', 'nothing')).exec()
        return
    fileName, _ = askSaveFileName(self, self.i18nNes('preferences', 'export-title'), preferencesFileName,
                                  f"{self.i18nNes('preferences', 'file')} {preferencesFilter}")
    if not fileName:
        return
    text = yaml.safe_dump(preferences, allow_unicode=True, sort_keys=False)
    try:
        writeAtomically(fileName, lambda file: file.write(text.encode('utf-8')))
    except OSError as exc:
        logging.error(f'The preferences could not be exported: {exc}')
        preferencesBox(self, QMessageBox.Icon.Critical, self.i18nNes('preferences', 'export-failed'), str(exc)).exec()
        return
    logging.info('Preferences exported')
    preferencesBox(self, QMessageBox.Icon.Information,
                   self.i18nNes('preferences', 'exported').format(os.path.basename(fileName)), summary).exec()


def importPreferences(self, *args):
    """
    Asks for a file of preferences, shows what it has and lets the user complete their own or
    replace them. It is applied once the window is closed, because the window saves its own
    settings when it closes, and LUCK starts again. A file that cannot be used changes nothing.
    """
    fileName, _ = QFileDialog.getOpenFileName(self, self.i18nNes('preferences', 'import-title'), '',
                                              f"{self.i18nNes('preferences', 'file')} {preferencesFilter}")
    if not fileName:
        return
    try:
        preferences = readPreferences(Path(fileName))
    except PreferencesError as exc:
        logging.warning(f'The preferences cannot be imported: {exc}')
        preferencesBox(self, QMessageBox.Icon.Warning, self.i18nNes('preferences', f'problem-{exc.problem}')).exec()
        return
    summary = preferencesSummary(self, countPreferences(preferences))
    if not summary:
        preferencesBox(self, QMessageBox.Icon.Information, self.i18nNes('preferences', 'empty')).exec()
        return
    msg = preferencesBox(self, QMessageBox.Icon.Question, self.i18nNes('preferences', 'import-text'), summary)
    #The SQL of the file, to read it before accepting it
    msg.setDetailedText(yaml.safe_dump(preferences, allow_unicode=True, sort_keys=False))
    complete = msg.addButton(self.i18nNes('preferences', 'complete'), QMessageBox.ButtonRole.AcceptRole)
    replace = msg.addButton(self.i18nNes('preferences', 'replace'), QMessageBox.ButtonRole.DestructiveRole)
    msg.setDefaultButton(msg.addButton(self.i18nNes('preferences', 'cancel'), QMessageBox.ButtonRole.RejectRole))
    msg.exec()
    if msg.clickedButton() in (complete, replace):
        self.restartApp(beforeStart=partial(writeImportedPreferences, self, preferences, msg.clickedButton() is replace,
                                            self.current_etlEditor.reservedShortcuts))


def writeImportedPreferences(self, preferences: dict, replace: bool, reserved=(), *args):
    """
    Writes the imported preferences (``importPreferences``), once the window is closed. LUCK
    starts again anyway: after a failure, with the settings that it had.

    Args:
        preferences (dict): What ``core.preferences.readPreferences`` returned.
        replace (bool): Replace what the user changed, instead of completing it.
        reserved: The keys that the editor keeps for itself.
    """
    check = lambda shortcuts: checkSettingsText(shortcutFileName, yaml.safe_dump(shortcuts, sort_keys=False), (),
                                                partial(shortcutProblem, reserved=reserved))
    try:
        folder, skipped = applyPreferences(preferences, replace, self.paths.settingsDir,
                                           Path(self.UserDataDir) / 'Settings', set(self.dict_profiles),
                                           set(self.dict_languages), check)
    except OSError as exc:
        logging.error(f'The preferences could not be imported: {exc}')
        preferencesBox(self, QMessageBox.Icon.Critical, self.i18nNes('preferences', 'import-failed'), str(exc)).exec()
        return
    logging.info(f'Preferences imported (replace={replace}); copy of the previous ones: {folder}')
    if skipped:
        logging.warning(f'Shortcuts of the preferences left out: {"; ".join(skipped)}')
        preferencesBox(self, QMessageBox.Icon.Information, self.i18nNes('preferences', 'skipped'),
                       '\n'.join(skipped)).exec()
