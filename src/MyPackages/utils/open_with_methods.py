# SPDX-License-Identifier: GPL-3.0-or-later
"""
The option that offers LUCK in "Open with" for the ``.sql`` files of Windows.

It writes only in the part of the registry of the user (``HKEY_CURRENT_USER``), so it needs no
administrator, and it does not make LUCK the default program. It is offered in the builds outside
the Microsoft Store. On Linux the menu entry of the package declares the files
(``packaging/linux/luck.desktop.in``).
"""
import ctypes
import logging
import sys
from pathlib import Path

from PyQt6.QtWidgets import QMessageBox

from MyPackages.core.storePackage import isStorePackage

#The kind of file of LUCK, and the list of the programs offered for a .sql file
classesKey = r'Software\Classes'
progId = 'Luck.sql'
commandKey = rf'{classesKey}\{progId}\shell\open\command'
iconKey = rf'{classesKey}\{progId}\DefaultIcon'
offeredKey = rf'{classesKey}\.sql\OpenWithProgids'
#Tells the Explorer that the kinds of files changed (SHCNE_ASSOCCHANGED)
associationsChanged = 0x08000000


#Function to know the program that the files would open
def windowsExecutable() -> Path | None:
    """
    Return the windowed executable of the build that is running, or None when the option does
    not apply: another system, the source code, or the Microsoft Store.
    """
    if sys.platform != 'win32' or not getattr(sys, 'frozen', False):
        return None
    folder = Path(sys.executable).resolve().parent
    if isStorePackage() or 'WindowsApps' in folder.parts:
        return None
    #Luck-cli.exe is the same program with a console
    executable = folder / 'Luck.exe'
    return executable if executable.is_file() else None


#Function to read the program that is written
def offeredExecutable(registry) -> Path | None:
    """Return the program that the option wrote in `registry` (``winreg``), or None."""
    try:
        with registry.OpenKey(registry.HKEY_CURRENT_USER, offeredKey) as key:
            registry.QueryValueEx(key, progId)
        with registry.OpenKey(registry.HKEY_CURRENT_USER, commandKey) as key:
            command = registry.QueryValueEx(key, '')[0]
    except OSError:
        return None
    parts = str(command).split('"')
    return Path(parts[1]) if len(parts) > 2 else None


#Function to write the option
def offer(registry, executable: Path):
    """Offer `executable` for the ``.sql`` files of the user, in `registry` (``winreg``)."""
    for path, name, value in ((rf'{classesKey}\{progId}', '', 'SQL'),
                              (iconKey, '', f'"{executable}",0'),
                              (commandKey, '', f'"{executable}" "%1"'),
                              (offeredKey, progId, '')):
        with registry.CreateKeyEx(registry.HKEY_CURRENT_USER, path, 0, registry.KEY_SET_VALUE) as key:
            registry.SetValueEx(key, name, 0, registry.REG_SZ, value)


#Function to remove the option
def withdraw(registry):
    """
    Remove from `registry` (``winreg``) what ``offer`` wrote and nothing else: the key of the
    ``.sql`` files and the other programs stay.
    """
    try:
        with registry.OpenKey(registry.HKEY_CURRENT_USER, offeredKey, 0, registry.KEY_SET_VALUE) as key:
            registry.DeleteValue(key, progId)
    except FileNotFoundError:
        logging.debug('LUCK was not in the list of programs of the .sql files')
    #A key is deleted only when it has no other inside
    for path in (commandKey, rf'{classesKey}\{progId}\shell\open', rf'{classesKey}\{progId}\shell',
                 iconKey, rf'{classesKey}\{progId}'):
        try:
            registry.DeleteKey(registry.HKEY_CURRENT_USER, path)
        except FileNotFoundError:
            logging.debug(f'The registry key {path} was already gone')


#Function to tell the Explorer
def tellExplorer():
    """Make the Explorer read the kinds of files again."""
    ctypes.windll.shell32.SHChangeNotify(associationsChanged, 0, None, None)


#Function to show the option with its state
def showOpenWithState(self, *args):
    """
    Shows the option only where it applies, marked when the files are offered to this LUCK. The
    entry of a LUCK that is no longer in its folder (moved or replaced) is written again.
    """
    executable = windowsExecutable()
    self.actionOpenWith.setVisible(executable is not None)
    self.actionOpenWith.setEnabled(executable is not None)
    if executable is None:
        return
    import winreg
    offered = offeredExecutable(winreg)
    if offered is not None and offered != executable and not offered.is_file():
        try:
            offer(winreg, executable)
            tellExplorer()
            offered = executable
            logging.info('The program of the .sql files had moved: its path was written again')
        except OSError as exc:
            logging.warning(f'The path of the program of the .sql files could not be written: {exc}')
    self.actionOpenWith.setChecked(offered == executable)


#Function to turn the option on or off
def changeOpenWith(self, checked: bool, *args):
    """
    Offers LUCK in "Open with" for the ``.sql`` files, or stops doing it.

    Args:
        checked (bool): The state that the user chose.
    """
    executable = windowsExecutable()
    if executable is None:
        return
    import winreg
    try:
        if checked:
            offer(winreg, executable)
        else:
            withdraw(winreg)
        tellExplorer()
    except OSError as exc:
        logging.warning(f'The option to open the .sql files could not be changed: {exc}')
        QMessageBox.warning(self, self.i18nNes('settings', 'open-with'), self.i18nNes('settings', 'open-with-failed'))
        showOpenWithState(self)
        return
    self.lbl_status.setText(self.i18nNes('settings', 'open-with-on' if checked else 'open-with-off'))
