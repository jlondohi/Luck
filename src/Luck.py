#==================================================================
# Author: Julian D. Londoño H.
# Title: 'Luck'. It is the name of my beloved departed pet. 
#        The name of this application is a loving tribute that reflects 
#        the energy and joy he brought to my life.
# RIP: 2024-03-13
# Version:
#================================================================== 
"""
Entry point of LUCK.

Reads the command-line options, sets up the debug log and prepares the user folder:
copies the default settings on the first start, merges the new keys into them when the
version changes and restores a settings file that cannot be read. Then it shows the
splash screen and opens the main window. With ``--silent`` it runs a ``.sql`` file
through ``MyPackages.SilentRun`` instead, without any window.

Importing this module creates the ``Settings``, ``Sessions`` and ``Logs`` folders of the
user folder.
"""

import argparse
import ctypes
import json
import logging
import os
import shutil
import sys
import threading
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
import yaml

#Own packages
from MyPackages.YamlHandler import YamlHandler
from MyPackages.AppPaths import AppPaths
from MyPackages.AdminPolicy import AdminPolicy

#==============================================================================
#1. ROUTE AND ENVIRONMENT CONFIGURATION
#==============================================================================
def resolveBaseDir() -> Path:
    """
    Return the application folder: the folder that holds the ``resources`` folder.

    From the source code it is the folder of this file. In the PyInstaller build it is
    the folder where PyInstaller puts the data files (``sys._MEIPASS``: the ``_internal``
    folder next to the executable), where ``packaging/pyinstaller/luck.spec`` puts
    ``resources``.
    """
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parent

#Secure base directory resolution
baseDir = resolveBaseDir()

#Critical File System Infrastructure Validations
if not baseDir.exists():
    raise FileNotFoundError(f"Base directory does not exist: {baseDir}")
if not baseDir.is_dir():
    raise NotADirectoryError(f"Base directory is not a directory: {baseDir}")
if not os.access(baseDir, os.R_OK):
    raise PermissionError(f"Base directory is not readable: {baseDir}")

#Determining standard user paths based on the OS
if sys.platform == "win32": #Windows
    userDir = os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')
elif sys.platform == "darwin": # macOS (Apple)
    userDir = Path.home() / 'Library' / 'Application Support'
else: #Linux y otros sistemas Unix
    userDir = os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share')

#Defining user folders
UserDataDir = Path(userDir) / 'Luck'
settingsDir = UserDataDir / 'Settings'
sessionsDir = UserDataDir / 'Sessions'
logsDir     = UserDataDir / 'Logs'

#Creating user folders
settingsDir.mkdir(parents=True, exist_ok=True)
sessionsDir.mkdir(parents=True, exist_ok=True)
logsDir.mkdir(parents=True, exist_ok=True)

#Size limit of the debug log: when it is reached, the file is renamed to .1 (the
##older ones to .2, .3, ...) and a new one is started, so the logs use at most
##about logMaxBytes * (logBackupCount + 1) bytes. These are the built-in
##values: the user and the administrator can change them
logMaxBytes    = 5 * 1024 * 1024
logBackupCount = 3
#Settings of config_app.yaml and their valid ranges. At least one older
##file: with none, RotatingFileHandler never rotates and the log grows without limit
logMaxMbSetting       = 'log-max-mb'
logMaxMbRange         = (1, 100)
logBackupCountSetting = 'log-backup-count'
logBackupCountRange   = (1, 20)

def createLogHandler(logPath, maxBytes=None, backupCount=None):
    """Create the handler of the debug log: it appends to the file and rotates it when it
    reaches maxBytes, keeping backupCount older files (logMaxBytes and logBackupCount
    when they are not given)."""
    return RotatingFileHandler(
        str(logPath),
        mode='a',
        maxBytes=logMaxBytes if maxBytes is None else maxBytes,
        backupCount=logBackupCount if backupCount is None else backupCount,
        encoding='utf-8'
    )

def readUserAppSettings() -> tuple[dict | None, list[str]]:
    """
    Read config_app.yaml of the user before the debug log exists.

    On the first start the file does not exist yet (prepareEnvironment copies it later),
    and a damaged file is repaired later by prepareEnvironment: in both cases
    the built-in values are used.

    Returns:
        tuple[dict | None, list[str]]: The settings (None when they cannot be used) and
        the problems found, to be logged once the log exists.
    """
    path = settingsDir / 'config_app.yaml'
    try:
        with open(path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        return None, []
    except (OSError, UnicodeError, yaml.YAMLError) as e:
        return None, [f"The debug log limits of {path.name} cannot be read, the default ones are used: {e}"]
    if not isinstance(data, dict):
        return None, [f"The debug log limits of {path.name} cannot be read, the default ones are used"]
    return data, []

def readLogLimits(policy: AdminPolicy | None = None, userSettings: dict | None = None):
    """
    Return the size limit and the number of older files of the debug log, from the
    administrator's policy, the user's settings or the built-in values.

    Args:
        policy (AdminPolicy | None): The administrator's policy; read from the system
            when None.
        userSettings (dict | None): The user's config_app.yaml; None when there is none.

    Returns:
        tuple[int, int, str, list[str]]: Size limit in bytes, number of older files, a
        description of the values and their sources, and the problems found.
    """
    if policy is None:
        policy = AdminPolicy()
    maxMb, maxMbSource = policy.resolveInt(logMaxMbSetting, userSettings, logMaxBytes // (1024 * 1024),
                                           *logMaxMbRange)
    backupCount, backupSource = policy.resolveInt(logBackupCountSetting, userSettings, logBackupCount,
                                                  *logBackupCountRange)
    description = (f"Debug log limits: {maxMb} MB per file ({maxMbSource}), "
                   f"{backupCount} older files ({backupSource})")
    return maxMb * 1024 * 1024, backupCount, description, list(policy.warnings)

def setupLogging():
    """Configure the registration system (Log) under the international standard."""
    #Limits of the debug log. Nothing is logged before basicConfig, which
    ##would otherwise install a console handler instead of the file
    userSettings, problems = readUserAppSettings()
    maxBytes, backupCount, description, policyProblems = readLogLimits(userSettings=userSettings)

    #We configure the industrial standard format
    logging.basicConfig(
        handlers=[createLogHandler(logsDir / 'Luck-Debug.log', maxBytes, backupCount)],
        level=logging.INFO, #Change to logging.DEBUG if you need to see the internals
        format='%(asctime)s - [%(levelname)s] - %(message)s'
    )
    #We silence the noise of third-party libraries (like PyQt)
    logging.getLogger('PyQt6').setLevel(logging.WARNING)
    for problem in problems + policyProblems:
        logging.warning(problem)
    logging.info(description)

def parseArguments():
    """Manages Command Line Arguments (CLI) natively."""
    parser = argparse.ArgumentParser(
        description="Luck Application - A professional queries management software."
    )
    
    #Main arguments
    #--------------
    parser.add_argument(
        'files',
        nargs='*',
        help='SQL files to open, each in its own tab. When LUCK is already running, they are '
             'opened there and this start ends.'
    )
    parser.add_argument(
        '-d', '--debug', 
        action='store_true', 
        help='Enable debug mode to display detailed logs.'
    )
    parser.add_argument(
        '-s', '--silent', 
        action='store_true', 
        help='Run a .sql file without opening the window (requires --path and --dsn). '
             'Exit code: 0 executed, 1 SQL error, 2 invalid arguments, 3 no connection, '
             '4 assertion not met.'
    )
    
    #Additional parameters
    #---------------------
    parser.add_argument(
        '-p', '--path',
        type=str,
        help='Target path for the .sql file (Requires --silent).'
    )
    parser.add_argument(
        '-j', '--params',
        type=str,
        help='Query parameters as a JSON object, as {"year": 2026} (Requires --silent).'
    )
    parser.add_argument(
        '--dsn',
        type=str,
        help='ODBC data source name to run the file on (Requires --silent).'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Folder where each query that returns rows is saved as a CSV file; '
             'without it, the rows are discarded (Requires --silent).'
    )
    parser.add_argument(
        '-l', '--log',
        type=str,
        help='File where the log of each query is appended (Requires --silent).'
    )
    parser.add_argument(
        '--params-file',
        type=str,
        help='Parameter file (.sqlp) with the values of the parameters; --params replaces '
             'its values (Requires --silent).'
    )
    parser.add_argument(
        '--format',
        choices=('csv', 'parquet', 'ndjson'),
        help='Format of the files saved in --output: csv (default), parquet or ndjson (Requires --silent).'
    )
    parser.add_argument(
        '--summary',
        type=str,
        help='JSON file where the result of each statement is written (Requires --silent).'
    )
    parser.add_argument(
        '--list-dsn',
        action='store_true',
        help='List the ODBC data sources and their drivers, without opening the window.'
    )
    parser.add_argument(
        '--check-dsn',
        type=str,
        metavar='DSN',
        help='Connect to the data source and disconnect, without opening the window. '
             'Exit code: 0 connected, 3 no connection.'
    )
    
    args = parser.parse_args()
    
    # Validation block for CLI constraints
    silentOptions = ('path', 'params', 'dsn', 'output', 'log', 'params_file', 'format', 'summary')
    if (args.list_dsn or args.check_dsn is not None) and (args.silent or any(getattr(args, name) for name in silentOptions)):
        parser.error("--list-dsn and --check-dsn are used alone, without --silent and its arguments.")
    if args.list_dsn and args.check_dsn is not None:
        parser.error("Use --list-dsn or --check-dsn, not both.")
    if args.files and (args.silent or args.list_dsn or args.check_dsn is not None):
        parser.error("The files to open are not used with --silent, --list-dsn or --check-dsn; "
                     "in silent mode, give the file with --path.")
    for name in args.files:
        if not Path(name).is_file():
            parser.error(f"The file to open does not exist: '{name}'")
    if args.silent:
        if not args.path:
            parser.error("The --path argument is required when running in silent mode.")
        if not args.dsn or not args.dsn.strip():
            parser.error("The --dsn argument is required when running in silent mode.")
            
        file_path = Path(args.path)
        if not file_path.is_file():
            parser.error(f"The specified path does not exist: '{args.path}'")
        if file_path.suffix.lower() != '.sql':
            parser.error(f"Invalid file format: '{args.path}'. Only .sql files are allowed. Encoding='utf-8'")
        if args.params:
            try:
                params = json.loads(args.params)
            except json.JSONDecodeError as exc:
                parser.error(f"--params is not valid JSON: {exc}")
            if not isinstance(params, dict):
                parser.error('--params must be a JSON object, as {"year": 2026}')
        if args.output and Path(args.output).exists() and not Path(args.output).is_dir():
            parser.error(f"--output must be a folder: '{args.output}'")
        if args.log and Path(args.log).is_dir():
            parser.error(f"--log must be a file: '{args.log}'")
        if args.params_file and not Path(args.params_file).is_file():
            parser.error(f"The parameter file does not exist: '{args.params_file}'")
        if args.summary and Path(args.summary).is_dir():
            parser.error(f"--summary must be a file: '{args.summary}'")
        if args.format and not args.output:
            parser.error("--format needs --output, the folder where the files are saved.")
            
    elif any(getattr(args, name) for name in silentOptions):
        parser.error("The arguments --path, --params, --params-file, --dsn, --output, --format, --log "
                     "and --summary require --silent to be enabled.")
        
    return args

def setApplicationId(app=None):
    """Establishes the identity and icon of the application natively according to the Operating System."""
    #1. Exclusive configuration for WINDOWS (Icon grouping in taskbar)
    if os.name == 'nt':
        try:
            version_path = AppPaths(baseDir).settingsDir / 'version.yaml'
            if version_path.exists():
                version = YamlHandler(str(version_path))
                _version = version.index.get('version', '1.0.0')
                major_version = _version.split('.')[0]
                myappid = f'luck.luck.{major_version}'
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception as exc:
            logging.error(f"Failed to register Windows AppUserModelID: {exc}")

#Settings files owned by the application: replaced by the distributed version on a
##version change, instead of being merged with the user's file. Files that
##are not YAML cannot be merged and are replaced too.
replacedSettingsFiles = ('version.yaml', 'config_syntax_list.yaml')

def isReplacedSettingsFile(item: Path) -> bool:
    """Return True if the settings file `item` is replaced instead of merged."""
    return item.name in replacedSettingsFiles or item.suffix.lower() != '.yaml'

def mergeSettings(userValue, distValue):
    """
    Merge a distributed settings value into the user's value.

    Dictionaries are merged key by key: the user's values are kept, keys that only the
    distributed version has are added, and keys that only the user has are kept. Any other
    value (lists included) keeps the user's value, unless the distributed value is a
    dictionary and the user's is not (the structure changed).

    Args:
        userValue: Value of the user's settings.
        distValue: Value of the distributed settings.

    Returns:
        The merged value.
    """
    if isinstance(distValue, dict):
        if not isinstance(userValue, dict):
            return distValue
        merged = dict(userValue)
        for key, value in distValue.items():
            merged[key] = mergeSettings(userValue[key], value) if key in userValue else value
        return merged
    return userValue

def mergeSettingsFile(srcFile: Path, destFile: Path) -> bool:
    """
    Merge the distributed settings file `srcFile` into the user's file `destFile`.
    The user's file is only rewritten when the merge adds something, so an unchanged
    file keeps its comments. A file that cannot be read is kept as it is.

    Args:
        srcFile (Path): Settings file of the distribution.
        destFile (Path): Settings file of the user.

    Returns:
        bool: True if the user's file was rewritten.
    """
    try:
        with open(srcFile, 'r', encoding='utf-8') as file:
            distData = yaml.safe_load(file)
        with open(destFile, 'r', encoding='utf-8') as file:
            userData = yaml.safe_load(file)
    except (OSError, yaml.YAMLError) as e:
        logging.error(f"Unable to merge {destFile.name}, the user's file is kept: {e}")
        return False

    merged = mergeSettings(userData, distData)
    if merged == userData:
        return False
    handler = YamlHandler(str(destFile))
    handler.index = merged
    return handler.save()

def backupSettings(version: str) -> Path | None:
    """
    Copy the user's settings files to `Settings/backup-<version>` before they are
    changed by a version update.

    Args:
        version (str): Version of the user's settings.

    Returns:
        Path | None: The backup folder, or None if the backup failed.
    """
    backupDir = settingsDir / f'backup-{version}'
    try:
        backupDir.mkdir(exist_ok=True)
        for item in settingsDir.iterdir():
            if item.is_file():
                shutil.copy2(item, backupDir / item.name)
    except OSError as e:
        logging.error(f"Unable to back up the user's settings: {e}")
        return None
    return backupDir

#Settings files whose keys are items created by the user (assistant actions, templates):
##any dictionary is valid, so a missing key is not a sign of damage
collectionSettingsFiles = ('config_assistant.yaml', 'config_templates.yaml')

#Subfolder of the user's Settings folder that keeps the damaged settings files. A
##subfolder, because the missing files are detected by counting the files
damagedSettingsFolder = 'damaged'

def readSettingsFile(path: Path) -> dict | None:
    """
    Read a YAML settings file of the user.

    Args:
        path (Path): The settings file.

    Returns:
        dict | None: Its content, or None if it cannot be read, is empty or is not a
        dictionary. The reason is logged.
    """
    try:
        with open(path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
    except (OSError, UnicodeError, yaml.YAMLError) as e:
        logging.error(f"The settings file {path.name} cannot be read: {e}")
        return None
    if not isinstance(data, dict):
        logging.error(f"The settings file {path.name} is damaged: it holds {type(data).__name__}, not a dictionary")
        return None
    return data

def restoreSettingsFile(srcFile: Path, destFile: Path) -> Path | None:
    """
    Keep a copy of the damaged user's file `destFile` in the damaged folder and replace
    it with the distributed file `srcFile`.

    Args:
        srcFile (Path): Settings file of the distribution.
        destFile (Path): Damaged settings file of the user.

    Returns:
        Path | None: The copy of the damaged file, or None if the file was not restored.
    """
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    damagedCopy = destFile.parent / damagedSettingsFolder / f'{destFile.stem}.{stamp}{destFile.suffix}'
    try:
        damagedCopy.parent.mkdir(exist_ok=True)
        shutil.copy2(destFile, damagedCopy)
    except OSError as e:
        logging.error(f"The damaged settings file {destFile.name} was not restored, its copy failed: {e}")
        return None
    try:
        shutil.copy2(srcFile, destFile)
    except OSError as e:
        logging.error(f"The damaged settings file {destFile.name} could not be restored: {e}")
        return None
    logging.warning(f"The damaged settings file {destFile.name} was restored. Copy of the damaged file: {damagedCopy}")
    return damagedCopy

def repairSettingsFiles(srcSettingsDir: Path, completeKeys: bool = True) -> list[tuple[str, Path]]:
    """
    Check the user's YAML settings files that the distribution also has.

    A file that cannot be read, is empty or is not a dictionary is copied to the damaged
    folder and replaced by the distributed file. When `completeKeys` is True, the
    top-level keys that a readable file lacks (a truncated file) are added from the
    distributed file, keeping the user's values; the files of `collectionSettingsFiles`
    are not completed. Missing files are left to `prepareEnvironment`.

    Args:
        srcSettingsDir (Path): Settings folder of the distribution.
        completeKeys (bool): Whether to add the missing top-level keys.

    Returns:
        list[tuple[str, Path]]: Name and copy of each restored file.
    """
    restored = []
    for item in sorted(srcSettingsDir.iterdir()):
        destFile = settingsDir / item.name
        if not item.is_file() or item.suffix.lower() != '.yaml' or not destFile.is_file():
            continue
        userData = readSettingsFile(destFile)
        if userData is None:
            damagedCopy = restoreSettingsFile(item, destFile)
            if damagedCopy is not None:
                restored.append((item.name, damagedCopy))
            continue
        if not completeKeys or item.name in collectionSettingsFiles:
            continue
        try:
            with open(item, 'r', encoding='utf-8') as file:
                distData = yaml.safe_load(file)
        except (OSError, UnicodeError, yaml.YAMLError) as e:
            logging.error(f"The distributed settings file {item.name} cannot be read: {e}")
            continue
        missingKeys = [key for key in distData if key not in userData] if isinstance(distData, dict) else []
        if missingKeys and mergeSettingsFile(item, destFile):
            logging.warning(f"The settings file {item.name} lacked the keys {missingKeys}; they were added with their default values")
    return restored

def prepareEnvironment():
    """
    Prepare the user environment. Copy the initial settings from the 
    base directory to AppData if files are missing. When the version changed,
    merge the user's settings with the distributed ones, keeping the user's
    values, after backing them up. A damaged user file is replaced by the
    distributed one after a copy of it is kept.

    Returns:
        list[tuple[str, Path]]: Name and copy of each damaged file that was restored,
        to tell the user once the main window is open.
    """

    srcSettingsDir = AppPaths(baseDir).settingsDir
    #1. If the configuration source folder does not exist, there is nothing to copy
    if not srcSettingsDir.exists():
        logging.warning(f"The configuration source folder was not found in: {srcSettingsDir}")
        return []

    #2. Version Control (Comparison between Source and Destination)
    srcVersionPath = srcSettingsDir / 'version.yaml'
    destVersionPath = settingsDir / 'version.yaml'
    
    #By default we assume it changed if we cannot verify it
    versionChanged = True
    destVersion = 'unknown'
    
    if srcVersionPath.exists() and destVersionPath.exists():
        try:
            srcVersion  = YamlHandler(str(srcVersionPath)) .index.get('version', '0.0.0')
            destVersion = YamlHandler(str(destVersionPath)).index.get('version', '0.0.0')
            
            #If the versions are exactly the same, it is not mandatory to update by version
            if srcVersion == destVersion:
                versionChanged = False
        except Exception as e:
            logging.error(f"Error comparing configuration versions: {e}")

    #2.1 Damaged files are restored. After the comparison, so that a damaged
    ##version.yaml still counts as a version change. On a version change the keys are
    ##added later by the merge, after the backup of the user's settings.
    restored = repairSettingsFiles(srcSettingsDir, completeKeys=not versionChanged)

    #3. Integrity Control (Check if all files are complete)
    srcFiles = [f for f in srcSettingsDir.iterdir() if f.is_file()]
    destFiles = [f for f in settingsDir.iterdir() if f.is_file()]
    
    #Integrity is missing if the destination has fewer files than the source
    isIncomplete = len(destFiles) < len(srcFiles)

    #4. Execute copy/update if any condition is met
    if versionChanged or isIncomplete:
        logging.info(f"Updating Luck configuration files (Reason: Different version={versionChanged}, Incomplete={isIncomplete})")
        
        try:
            #Backing up the user's settings before a version update changes them
            if versionChanged and any(f.is_file() for f in settingsDir.iterdir()):
                backupDir = backupSettings(destVersion)
                if backupDir:
                    logging.info(f"User settings backed up in: {backupDir}")

            for item in srcSettingsDir.iterdir():
                if item.is_file():
                    destFile = settingsDir / item.name
                    
                    #Missing files are copied. On a version change, the application files
                    ##are replaced and the user's files are merged, keeping the user's values.
                    if not destFile.exists() or (versionChanged and isReplacedSettingsFile(item)):
                        shutil.copy2(item, destFile)
                        logging.debug(f"File copied/updated: {item.name}")
                    elif versionChanged and mergeSettingsFile(item, destFile):
                        logging.debug(f"File merged: {item.name}")
                        
            logging.info("Environment synchronization completed successfully.")
        except Exception as e:
            logging.error(f"Critical failure when copying configurations to user environment: {e}")
    else:
        logging.info("The user environment is complete and up-to-date. No copy was required.")
    return restored

#==============================================================================
#2. UNCAUGHT EXCEPTIONS
#==============================================================================
#PyQt6 ends the application when an exception escapes from a slot and the default
##sys.excepthook is in use. LUCK installs its own: the error is logged, the user is
##told and LUCK keeps running.
uncaughtExceptionMessage = {'title': 'Oops! Something went wrong',
                            'text': 'An unexpected error occurred. LUCK is still running and the details '
                                    'were written to the debug log. If something does not respond, '
                                    'save your work and restart LUCK.'}
showingUncaughtException = False

#The interface (PyQt6 widgets and the splash screen) is loaded only when the window starts:
##the silent mode runs without it, so without a display and without the Qt libraries
QApplication = None
QMessageBox = None
MySplashScreen = None

def loadInterface():
    """Import the classes of the interface that this module uses, once."""
    global QApplication, QMessageBox, MySplashScreen
    if QApplication is None:
        from PyQt6.QtWidgets import QApplication
    if QMessageBox is None:
        from PyQt6.QtWidgets import QMessageBox
    if MySplashScreen is None:
        from MyPackages.MySplashScreen import MySplashScreen

def findMainWindow():
    """Return the main window of LUCK if it is already open, otherwise None."""
    loadInterface()
    app = QApplication.instance()
    if app is None:
        return None
    for widget in app.topLevelWidgets():
        if hasattr(widget, 'i18nNes') and hasattr(widget, 'dict_styledSheets'):
            return widget
    return None

def showUncaughtExceptionMessage():
    """
    Tell the user that an unexpected error occurred. Only from the interface
    thread, and never while the same message is already shown.
    """
    global showingUncaughtException
    loadInterface()
    if (QApplication.instance() is None or showingUncaughtException
            or threading.current_thread() is not threading.main_thread()):
        return
    showingUncaughtException = True
    try:
        window = findMainWindow()
        title, text = uncaughtExceptionMessage['title'], uncaughtExceptionMessage['text']
        #A closed main window is not used as the parent: a dialog with a parent does not
        ##end the application when it is closed, so the process would stay alive
        ##without windows
        parent = window if window is not None and window.isVisible() else None
        msg = QMessageBox(parent)
        if window is not None:
            title = window.i18nNes('msgs', 'msg3') or title
            text = window.i18nNes('msgs', 'msg4') or text
            msg.setStyleSheet(window.dict_styledSheets.get('QMessageBox', ''))
            msg.setWindowIcon(window.windowIcon())
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(title)
        msg.setText(text)
        msg.exec()
    except Exception:
        logging.exception('Unable to show the message of an uncaught exception')
    finally:
        showingUncaughtException = False

def handleUncaughtException(excType, excValue, excTraceback):
    """
    sys.excepthook of LUCK: write the full traceback to the debug log and
    tell the user, instead of letting PyQt6 end the application. KeyboardInterrupt
    keeps the default behavior.
    """
    if issubclass(excType, KeyboardInterrupt):
        sys.__excepthook__(excType, excValue, excTraceback)
        return
    logging.critical('Uncaught exception, LUCK keeps running',
                     exc_info=(excType, excValue, excTraceback))
    showUncaughtExceptionMessage()

#==============================================================================
#3. MAIN ENTRY POINT
#==============================================================================
def main():
    """
    Starts LUCK. Reads the command-line options and, with ``--silent``, runs the file without
    windows; otherwise prepares the debug log and the user folder and shows the splash screen,
    which opens the main window. The process ends with the exit code of the application.
    """
    #The Windows build has no console: without streams, the messages of the command
    ##line (argparse, silent mode) would fail instead of being discarded
    for name in ('stdout', 'stderr'):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, 'w', encoding='utf-8'))
    #1. Capturing console arguments
    args = parseArguments()
    
    #1.1 flow if application is activated with special parameters
    if (args.silent):
        sys.exit(runSilent(args))
    if args.list_dsn or args.check_dsn is not None:
        sys.exit(runDsnCommand(args))
    
    #2. Initialize environment and Logs before the interface
    setupLogging()
    sys.excepthook = handleUncaughtException
    restoredSettings = prepareEnvironment()
    setApplicationId()
    
    #Standard Boot Log (INFO Level)
    logging.info("==================================================")
    logging.info("'Luck' application started successfully.")
    logging.info(f"Execution path: {baseDir}")
    logging.info(f"User storage: {UserDataDir}")
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logging.debug("Detailed debugging mode enabled via console.")
    logging.info("==================================================")

    #3. Initialize PyQt6 lifecycle
    loadInterface()
    app = QApplication(sys.argv)

    #3.1 One LUCK per user: a running LUCK opens the files of this start, which ends
    startFiles = [str(Path(name).resolve()) for name in args.files]
    instanceServer = startSingleInstance(app, startFiles)
    if instanceServer is False:
        sys.exit(0)
    
    #4. Starting SplashScreen
    splash = MySplashScreen(baseDir, UserDataDir, restoredSettings, startFiles=startFiles,
                            instanceServer=instanceServer)
    splash.show()
    #Linking system/app shutdown
    sys.exit(app.exec())

def startSingleInstance(app, startFiles: list[str]):
    """
    Hand ``startFiles`` to the LUCK of this user that is running, or listen for later starts.

    The setting ``single-instance`` (true by default; an administrator can lock it) turns
    this off: then every start opens its own window.

    Returns:
        InstanceServer | None | bool: False when a running LUCK received the files (this
        start ends); otherwise the server that listens for later starts, or None when it is
        off or cannot listen.
    """
    from MyPackages.SingleInstance import InstanceServer, instanceName, sendToRunning, singleInstanceSetting
    userSettings, _ = readUserAppSettings()
    policy = AdminPolicy()
    enabled, source = policy.resolveBool(singleInstanceSetting, userSettings, True)
    for problem in policy.warnings:
        logging.warning(problem)
    if not enabled:
        logging.info(f"Single instance off ({source}): this start opens its own window")
        return None
    name = instanceName(UserDataDir)
    if sendToRunning(name, startFiles):
        logging.info(f"LUCK is already running: {len(startFiles)} files handed to it; this start ends")
        return False
    server = InstanceServer(app)
    return server if server.start(name) else None

def runSilent(args) -> int:
    """
    Run the .sql file of the command line without the window: prepare the
    user's settings and the debug log as a normal start does, then run the file.

    Returns:
        int: The exit code of the silent mode (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    restoredSettings = prepareEnvironment()
    for name, copy in restoredSettings:
        logging.warning(f"Silent mode: the damaged settings file {name} was restored; its copy is {copy}")
    try:
        return SilentRun.runSilent(args.path, args.dsn, args.params, args.output, args.log,
                                   settingsDir=settingsDir,
                                   i18nDir=AppPaths(baseDir).i18nDir,
                                   paramsFile=args.params_file,
                                   outputFormat=args.format or 'csv',
                                   summaryPath=args.summary)
    except KeyboardInterrupt:
        logging.warning("Silent mode: stopped by the user")
        return SilentRun.exitInterrupted

def runDsnCommand(args) -> int:
    """
    List the ODBC data sources (``--list-dsn``) or check one (``--check-dsn``), without the
    window, with the user's settings and the debug log of a normal start.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    prepareEnvironment()
    if args.list_dsn:
        return SilentRun.listDataSources()
    return SilentRun.checkDsn(args.check_dsn, settingsDir=settingsDir)

if __name__ == '__main__':
    main()