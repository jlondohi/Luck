# SPDX-License-Identifier: GPL-3.0-or-later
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
import copy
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
from MyPackages.AdminPolicy import AdminPolicy, policyFilePath
from MyPackages.core.packImport import userPacksFolder
from MyPackages.core.policyOptions import policyOptions, withProposals
from MyPackages.core.settingPacks import (choosePack, defaultPackSetting, inheritedFileName, layeredFiles, syncSessionOptions
    , syncSettings)
from MyPackages.utils.file_methods import isolateBundledGio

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

def readAppliedOptions() -> dict:
    """
    Return the options that LUCK gave to the user the last time (``inherited.yaml``), read before
    the debug log exists; none when the file is missing or damaged.
    """
    try:
        with open(settingsDir / inheritedFileName, 'r', encoding='utf-8') as file:
            applied = (yaml.safe_load(file) or {}).get('applied')
    except (OSError, UnicodeError, yaml.YAMLError, AttributeError):
        #prepareEnvironment reads it again and logs what is wrong
        return {}
    return applied if isinstance(applied, dict) else {}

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
    policy = AdminPolicy()
    maxBytes, backupCount, description, policyProblems = readLogLimits(
        policy, withProposals(userSettings, policy.defaults, readAppliedOptions()))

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

#The arguments of each mode of the command line: required and optional (dest names)
modeArguments = {
    'silent': (('path', 'dsn'), ('params', 'params_file', 'output', 'format', 'limit', 'log', 'summary', 'stop_on_stdin',
                                 'statements', 'expect_sha256')),
    'check-dsn': (('check_dsn',), ()),
    'list-params': (('list_params',), ('params_file', 'statements', 'expect_sha256')),
    'list-statements': (('list_statements',), ('dsn',)),
}
#What each mode does and an example of a complete call, for the guide of a missing argument
modeTexts = {
    'silent': ('The silent mode (--silent) runs a .sql file without opening the window.',
               '--silent --path report.sql --dsn MY_DSN --output results'),
    'check-dsn': ('--check-dsn connects to an ODBC data source and disconnects, without opening the '
                  'window. --list-dsn lists the names of the data sources.',
                  '--check-dsn MY_DSN'),
    'list-params': ('--list-params writes the parameters of a .sql file as JSON, without connecting nor '
                    'running it.',
                    '--list-params report.sql --params-file values.sqlp'),
    'list-statements': ('--list-statements writes the statements of a .sql file as JSON, with their places and what the '
                        'window would ask before running them, without connecting nor running them.',
                        '--list-statements report.sql --dsn MY_DSN'),
}

def guideAction(action):
    """Return a copy of the argument `action` without the note of the modes that it requires, said by the guide."""
    shown = copy.copy(action)
    shown.help = (action.help or '').replace(' (Requires --silent).', '.').replace(' (Requires --silent or --list-params).', '.')
    return shown

def modeGuide(parser, mode: str) -> str:
    """
    Return the guide of a mode of the command line (`mode`: 'silent', 'check-dsn', 'list-params' or 'list-statements'): what it
    does, its required and optional arguments with their description, and an example.

    Args:
        parser (argparse.ArgumentParser): The parser of LUCK, whose arguments are described.
        mode (str): The mode.
    """
    required, optional = modeArguments[mode]
    actions = {action.dest: action for action in parser._actions}
    text, example = modeTexts[mode]
    formatter = argparse.HelpFormatter(parser.prog)
    formatter.add_text(text)
    for title, names in (('Required arguments', required), ('Optional arguments', optional)):
        if names:
            formatter.start_section(title)
            formatter.add_arguments([guideAction(actions[name]) for name in names])
            formatter.end_section()
    formatter.start_section('Example')
    formatter.add_text(f'{parser.prog} {example}')
    formatter.end_section()
    return formatter.format_help()

class LuckArgumentParser(argparse.ArgumentParser):
    """
    The parser of the command line of LUCK. When a mode is called without one of its required
    arguments (``missingArguments``), or one of its arguments has no value, it writes what is
    missing and the guide of that mode (``modeGuide``) instead of one line, and ends with the
    exit code 2 of argparse, so that scripts keep their behavior.
    """
    given = []

    def parse_args(self, args=None, namespace=None):
        """Parses `args` (the command line by default), keeping them for the guide of an error."""
        self.given = list(sys.argv[1:] if args is None else args)
        return super().parse_args(args, namespace)

    def givenMode(self):
        """Return the mode named in the command line ('silent', 'check-dsn', 'list-params', 'list-statements'), or None."""
        if any(argument in ('-s', '--silent') for argument in self.given):
            return 'silent'
        if any(argument == '--check-dsn' or argument.startswith('--check-dsn=') for argument in self.given):
            return 'check-dsn'
        if any(argument == '--list-params' or argument.startswith('--list-params=') for argument in self.given):
            return 'list-params'
        if any(argument == '--list-statements' or argument.startswith('--list-statements=') for argument in self.given):
            return 'list-statements'
        return None

    def error(self, message):
        """Ends with code 2; an argument of a mode without its value also writes the guide of the mode."""
        mode = self.givenMode()
        if mode and 'expected one argument' in message:
            self.missingArguments(mode, message)
        super().error(message)

    def missingArguments(self, mode: str, message: str):
        """Writes `message`, as an error of argparse, and the guide of `mode`, and ends with code 2."""
        self.print_usage(sys.stderr)
        self.exit(2, f'{self.prog}: error: {message}\n\n{modeGuide(self, mode)}')

#Largest value of --limit: one more row is read to know whether there are more, and the ODBC
##library takes that number as a whole number of 32 bits
rowLimitMax = 2**31 - 2

def rowLimit(text: str) -> int:
    """Return the value of ``--limit``, a whole number from 1; anything else is an error of argparse."""
    if not (text.isascii() and text.isdigit() and 1 <= int(text[:20]) <= rowLimitMax and len(text) <= 20):
        raise argparse.ArgumentTypeError(f"'{text}' is not a whole number from 1 to {rowLimitMax}")
    return int(text)

def statementNumbers(text: str) -> list[int]:
    """Return the value of ``--statements``, whole numbers from 1 separated by commas, without repeating one."""
    parts = text.split(',')
    if not all(part.isascii() and part.isdigit() and len(part) <= 9 and int(part) for part in parts):
        raise argparse.ArgumentTypeError(f"'{text}' is not a list of whole numbers from 1, as 2,5")
    numbers = [int(part) for part in parts]
    if len(set(numbers)) != len(numbers):
        raise argparse.ArgumentTypeError(f"'{text}' repeats a number")
    return numbers

def sha256Text(text: str) -> str:
    """Return the value of ``--expect-sha256``, 64 hexadecimal digits; anything else is an error of argparse."""
    if len(text) != 64 or not all(char in '0123456789abcdefABCDEF' for char in text):
        raise argparse.ArgumentTypeError(f"'{text}' is not a SHA-256: 64 hexadecimal digits")
    return text.lower()

def parseArguments():
    """Manages Command Line Arguments (CLI) natively."""
    parser = LuckArgumentParser(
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
        '--limit',
        type=rowLimit,
        metavar='N',
        help='Most rows of each query saved in --output, from 1; without it, every row is saved '
             '(Requires --silent).'
    )
    parser.add_argument(
        '--summary',
        type=str,
        help='JSON file where the result of each statement is written (Requires --silent).'
    )
    parser.add_argument(
        '--stop-on-stdin',
        action='store_true',
        help='Stop the run, as Ctrl+C does, when the line "stop" arrives through the standard '
             'input: for a program that starts LUCK (Requires --silent).'
    )
    parser.add_argument(
        '--statements',
        type=statementNumbers,
        metavar='N,N',
        help='Run only the statements with these numbers, in the order of the file, as --list-statements '
             'gives them, as 2,5 (Requires --silent or --list-params).'
    )
    parser.add_argument(
        '--expect-sha256',
        type=sha256Text,
        metavar='HASH',
        help='Run nothing, with the exit code 2, when the SHA-256 of the .sql file is not this one '
             '(Requires --silent or --list-params).'
    )
    parser.add_argument(
        '--list-params',
        type=str,
        metavar='FILE.sql',
        help='Write the parameters of a .sql file as JSON, with their types and the values that a run '
             'would use, without connecting nor running it; only --params-file, --statements and '
             '--expect-sha256 can go with it.'
    )
    parser.add_argument(
        '--list-statements',
        type=str,
        metavar='FILE.sql',
        help='Write the statements of a .sql file as JSON, with their places and what the window would ask '
             'before running them, without connecting nor running them; only --dsn can go with it.'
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
    parser.add_argument(
        '--check-pack',
        type=str,
        metavar='FOLDER',
        help='Check the pack of an organization or of an area, without opening the window. '
             'Exit code: 0 LUCK can use it, 2 it has problems.'
    )
    parser.add_argument(
        '--check-policy',
        type=str,
        nargs='?',
        const='',
        metavar='FILE',
        help='Check the policy file of an administrator and say what it sets, without opening the window; '
             'the one of this computer without FILE. Exit code: 0 it is right, 2 it has problems.'
    )
    
    args = parser.parse_args()
    
    # Validation block for CLI constraints
    silentOptions = ('path', 'params', 'dsn', 'output', 'log', 'params_file', 'format', 'limit', 'summary', 'stop_on_stdin',
                     'statements', 'expect_sha256')
    if args.check_policy is not None:
        if (args.silent or args.list_dsn or args.check_dsn is not None or args.list_params is not None or args.files
                or args.list_statements is not None or args.check_pack is not None or any(getattr(args, name) for name in silentOptions)):
            parser.error("--check-policy is used alone.")
        policyFile = Path(args.check_policy) if args.check_policy else policyFilePath()
        if not policyFile.is_file():
            parser.error(f"The policy file does not exist: '{policyFile}'")
        return args
    if args.check_pack is not None:
        if (args.silent or args.list_dsn or args.check_dsn is not None or args.list_params is not None or args.files
                or args.list_statements is not None or any(getattr(args, name) for name in silentOptions)):
            parser.error("--check-pack is used alone.")
        if not Path(args.check_pack).is_dir():
            parser.error(f"The folder of the pack does not exist: '{args.check_pack}'")
        return args
    if args.list_statements is not None:
        if (args.silent or args.list_dsn or args.check_dsn is not None or args.list_params is not None or args.files
                or any(getattr(args, name) for name in silentOptions if name != 'dsn')):
            parser.error("--list-statements is used alone or with --dsn.")
        if args.dsn is not None and not args.dsn.strip():
            parser.error("--dsn needs the name of a data source.")
        checkSqlFile(parser, args.list_statements)
        return args
    if args.list_params is not None:
        if (args.silent or args.list_dsn or args.check_dsn is not None or args.files
                or any(getattr(args, name) for name in silentOptions
                       if name not in ('params_file', 'statements', 'expect_sha256'))):
            parser.error("--list-params is used alone or with --params-file, --statements and --expect-sha256.")
        if args.params_file and not Path(args.params_file).is_file():
            parser.error(f"The specified path does not exist: '{args.params_file}'")
        checkSqlFile(parser, args.list_params)
        return args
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
    if args.check_dsn is not None and not args.check_dsn.strip():
        parser.missingArguments('check-dsn', "--check-dsn needs the name of a data source.")
    if args.silent:
        missing = [option for option, value in (('--path', args.path), ('--dsn', args.dsn))
                   if not value or not value.strip()]
        if missing:
            parser.missingArguments('silent', f"The silent mode needs {' and '.join(missing)}.")
            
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
        if args.limit and not args.output:
            parser.error("--limit needs --output, the folder where the files are saved.")
            
    elif any(getattr(args, name) for name in silentOptions):
        parser.error("The arguments --path, --params, --params-file, --dsn, --output, --format, --limit, --log, "
                     "--summary, --stop-on-stdin, --statements and --expect-sha256 require --silent to be enabled.")
        
    return args

def checkSqlFile(parser, name: str):
    """End with an error of `parser` when `name` is not an existing ``.sql`` file."""
    if not Path(name).is_file():
        parser.error(f"The specified path does not exist: '{name}'")
    if Path(name).suffix.lower() != '.sql':
        parser.error(f"Invalid file format: '{name}'. Only .sql files are allowed.")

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
##subfolder, so that the copies are not taken as settings files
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
    
    #A distributed file is missing. By name: another file in the folder would hide it from a count
    isIncomplete = not {f.name for f in srcFiles} <= {f.name for f in destFiles}

    missing = {f.name for f in srcFiles} - {f.name for f in destFiles}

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
                    #The ones with layers are merged below, also with what the user removed
                    elif versionChanged and item.name not in layeredFiles and mergeSettingsFile(item, destFile):
                        logging.debug(f"File merged: {item.name}")
                        
            logging.info("Environment synchronization completed successfully.")
        except Exception as e:
            logging.error(f"Critical failure when copying configurations to user environment: {e}")
    else:
        logging.info("The user environment is complete and up-to-date. No copy was required.")

    #5. What LUCK and the pack of the organization have now, over which the user has theirs
    try:
        syncSettingLayers(srcSettingsDir, missing | {name for name, _ in restored}, versionChanged)
    except Exception as e:
        logging.error(f"The settings of the organization could not be applied: {e}")
    return restored

def syncSettingLayers(srcSettingsDir: Path, fresh: set, versionChanged: bool):
    """
    Bring to the user's settings what LUCK, its default pack (unless ``default-pack`` turns
    it off) and the pack of the organization (``choosePack``) have now (``core.settingPacks.syncSettings``). With a policy file that cannot be read,
    nothing changes: it is not known whether there is a pack.

    Args:
        srcSettingsDir (Path): Settings folder of the distribution.
        fresh (set): Names of the files that were just copied from it.
        versionChanged (bool): Whether the settings come from another version of LUCK.
    """
    policy = AdminPolicy()
    if policy.damaged:
        logging.warning(f"The administrator's policy {policy.path} cannot be read; the settings are kept as they are")
        return
    bundledDir = AppPaths(baseDir).settingPacksDir
    userSettings = YamlHandler(str(settingsDir / 'config_app.yaml')).index
    userSettings = userSettings if isinstance(userSettings, dict) else None
    proposals = {name: value for name, value in policy.defaults.items()
                 if name in policyOptions and policyOptions[name].isValid(value)}
    userSettings = withProposals(userSettings, proposals, readAppliedOptions())
    identifier, packsDirs, _ = choosePack(policy, userSettings, policy.path.parent / 'packs',
                                          settingsDir.parent / userPacksFolder, bundledDir)
    useDefault, _ = policy.resolveBool(defaultPackSetting, userSettings, True)
    for problem in policy.warnings:
        logging.warning(problem)
    version = YamlHandler(str(srcSettingsDir / 'version.yaml')).index.get('version', '0.0.0')
    state = syncSettings(srcSettingsDir, settingsDir, packsDirs, identifier, version,
                         fresh, versionChanged, bundledDir if useDefault else None, proposals)
    if state.get('pack'):
        logging.info(f"Settings pack: {state['pack']} {state.get('version', '')}")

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
def prepareOutput(environ=None):
    """
    Makes the standard streams able to write any text, so that a message never ends a run.

    Without a console (another program or a file reads them), Windows gives them the code page
    of the system, which lacks many characters: they are written in UTF-8, unless
    `PYTHONIOENCODING` chooses the encoding. The built program does not read that variable, so it
    always writes UTF-8 there. A character that the encoding lacks is written
    escaped (``\\u540d``) instead of raising an exception.
    """
    environ = os.environ if environ is None else environ
    for stream in (sys.stdout, sys.stderr):
        #Only the text streams of Python can change their encoding
        if not hasattr(stream, 'reconfigure'):
            continue
        if stream.isatty() or (environ.get('PYTHONIOENCODING') and not getattr(sys, 'frozen', False)):
            stream.reconfigure(errors='backslashreplace')
        else:
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')

def main():
    """
    Starts LUCK. Reads the command-line options and, with ``--silent``, runs the file without
    windows; otherwise prepares the debug log and the user folder and shows the splash screen,
    which opens the main window. The process ends with the exit code of the application.
    """
    #The windowed executable of the Windows build has no console: without streams, the
    ##messages of the command line (argparse, silent mode) would fail instead of being
    ##discarded. Luck-cli.exe, the same program with a console, shows them
    for name in ('stdout', 'stderr'):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, 'w', encoding='utf-8'))
    prepareOutput()
    #The Linux package: its GLib must not load the GIO modules of the system, before Qt
    isolateBundledGio()
    #1. Capturing console arguments
    args = parseArguments()
    
    #1.1 flow if application is activated with special parameters
    if (args.silent):
        sys.exit(runSilent(args))
    if args.list_params is not None:
        sys.exit(runListParameters(args))
    if args.list_statements is not None:
        sys.exit(runListStatements(args))
    if args.list_dsn or args.check_dsn is not None:
        sys.exit(runDsnCommand(args))
    if args.check_policy is not None:
        sys.exit(runPolicyCheck(args))
    if args.check_pack is not None:
        sys.exit(runPackCheck(args))
    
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
    applyDebugLevel(args)
    logging.info("==================================================")

    #3. Initialize PyQt6 lifecycle
    loadInterface()
    app = QApplication(sys.argv)

    #3.1 One LUCK per user: a running LUCK opens the files of this start, which ends
    startFiles = [str(Path(name).resolve()) for name in args.files]
    instanceServer = startSingleInstance(app, startFiles)
    if instanceServer is False:
        sys.exit(0)
    #3.2 The options of the packs for the session settings: only now, because the window of a
    ##running LUCK writes them too
    try:
        paths = AppPaths(baseDir)
        syncSessionOptions(paths.settingsDir, settingsDir, paths.profilesDir)
    except Exception as e:
        logging.error(f"The options of the organization could not be given to the session: {e}")
    
    #4. Starting SplashScreen
    splash = MySplashScreen(baseDir, UserDataDir, restoredSettings, startFiles=startFiles,
                            instanceServer=instanceServer)
    splash.show()
    #Linking system/app shutdown
    sys.exit(app.exec())

def applyDebugLevel(args) -> None:
    """Write the detailed entries of the debug log too, when the command line has ``--debug``."""
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logging.debug("Detailed debugging mode enabled via console.")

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
    from MyPackages.core.stopRequest import StopRequest, listenForStop
    setupLogging()
    applyDebugLevel(args)
    stop = None
    if args.stop_on_stdin:
        stop = StopRequest()
        listenForStop(stop)
    restoredSettings = prepareEnvironment()
    for name, copy in restoredSettings:
        logging.warning(f"Silent mode: the damaged settings file {name} was restored; its copy is {copy}")
    try:
        return SilentRun.runSilent(args.path, args.dsn, args.params, args.output, args.log,
                                   settingsDir=settingsDir,
                                   i18nDir=AppPaths(baseDir).i18nDir,
                                   paramsFile=args.params_file,
                                   outputFormat=args.format or 'csv',
                                   summaryPath=args.summary, rowLimit=args.limit, stop=stop,
                                   #A person in a console gives the values that are missing
                                   ask=SilentRun.askInConsole if stop is None and SilentRun.hasConsole() else None,
                                   numbers=args.statements, expectedHash=args.expect_sha256)
    except KeyboardInterrupt:
        logging.warning("Silent mode: stopped by the user")
        return SilentRun.exitInterrupted

def runListParameters(args) -> int:
    """
    Write the parameters of a .sql file (``--list-params``), without the window, with the debug
    log of a normal start.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    applyDebugLevel(args)
    return SilentRun.listParameters(args.list_params, args.params_file, args.statements, args.expect_sha256)

def runListStatements(args) -> int:
    """
    Write the statements of a .sql file (``--list-statements``), without the window, with the
    settings of the user and the packs of a normal start, which say what the window would ask.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    applyDebugLevel(args)
    prepareEnvironment()
    return SilentRun.listStatements(args.list_statements, args.dsn, settingsDir=settingsDir)

def runPolicyCheck(args) -> int:
    """
    Check a policy file (``--check-policy``), without the window nor the settings of the user.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    applyDebugLevel(args)
    return SilentRun.reportPolicyCheck(Path(args.check_policy) if args.check_policy else policyFilePath())

def runPackCheck(args) -> int:
    """
    Check the pack of a folder (``--check-pack``), without the window nor the settings of the
    user, with the debug log of a normal start.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    applyDebugLevel(args)
    version = YamlHandler(str(AppPaths(baseDir).settingsDir / 'version.yaml')).index.get('version', '0.0.0')
    return SilentRun.reportPackCheck(Path(args.check_pack), version)

def runDsnCommand(args) -> int:
    """
    List the ODBC data sources (``--list-dsn``) or check one (``--check-dsn``), without the
    window, with the user's settings and the debug log of a normal start.

    Returns:
        int: The exit code (see MyPackages.SilentRun).
    """
    from MyPackages import SilentRun
    setupLogging()
    applyDebugLevel(args)
    prepareEnvironment()
    if args.list_dsn:
        return SilentRun.listDataSources()
    return SilentRun.checkDsn(args.check_dsn, settingsDir=settingsDir)

if __name__ == '__main__':
    main()