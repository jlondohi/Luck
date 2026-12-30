# SPDX-License-Identifier: GPL-3.0-or-later
"""
Saving and loading the session: the tabs, the tree and the query history, in the
``Sessions`` folder of the user (JSON, and Arrow IPC for the tables). Each file is
written to a temporary file and then moved over the previous one.

The text of the session (the JSON file) can also be copied, at each save, to a backup
folder chosen by the user, and restored from it at the next start.
"""
import os, json, uuid
import copy
import io
import logging
import shutil
import tempfile
import threading
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import polars as pl

from MyPackages.utils.file_methods import writeAtomically

#Backup copy of the session: setting of config_app.yaml with the folder chosen by the
##user (empty for no backup), name of the copy, and how long the close waits for it
backupSetting = 'session-backup-folder'
backupFileName = 'luck_session_backup.json'
backupWaitSeconds = 3
#A restore from the backup waits in this file for the next start; the session it
##replaces is kept as the previous one
pendingRestoreName = 'session_restore.json'
previousSessionName = 'session_previous.json'

def checkBackupFolder(folder) -> str | None:
    """
    Tells whether LUCK can keep the backup copy of the session in `folder`: it must be an
    existing folder where a file can be written and removed.

    Args:
        folder (str or Path): The folder chosen by the user.

    Returns:
        str | None: None when the folder can be used, otherwise the reason.
    """
    path = Path(folder)
    if not str(folder).strip() or not path.is_dir():
        return f'{path}: not an existing folder'
    try:
        with tempfile.NamedTemporaryFile(dir=path, prefix='.luck-write-test-', suffix='.tmp') as test:
            test.write(b'LUCK')
            test.flush()
    except OSError as exc:
        return str(exc)
    return None

class SessionBackupWriter:
    """
    Writes the backup copies of the session in a helper thread, so that a slow folder
    (a network or cloud drive) never blocks the interface. Only the newest copy waiting is
    written; a copy equal to the last one written in the same folder is skipped.

    Attributes:
        onFailure (callable): Called from the helper thread with the folder and the error
            when a copy cannot be written.
        lastWritten (tuple | None): (folder, content) of the last copy written.
    """
    def __init__(self, onFailure):
        """
        Initializes the writer, without a thread until the first copy.

        Args:
            onFailure (callable): Receives (folder, exception) when a copy fails.
        """
        self.onFailure = onFailure
        self.lastWritten = None
        self.condition = threading.Condition()
        self.pending = None
        self.busy = False
        self.thread = None

    def submit(self, folder: str, content: bytes):
        """
        Asks for a copy of `content` in `folder`, replacing a copy still waiting.

        Args:
            folder (str): The backup folder.
            content (bytes): The content of the session file.
        """
        with self.condition:
            if (folder, content) == self.lastWritten and not self.busy:
                return
            self.pending = (folder, content)
            if self.thread is None:
                self.thread = threading.Thread(target=self.run, name='session-backup', daemon=True)
                self.thread.start()
            self.condition.notify_all()

    def run(self):
        """Writes the copies waiting, one after another, and ends when none is left."""
        while True:
            with self.condition:
                if self.pending is None:
                    self.thread = None
                    self.condition.notify_all()
                    return
                folder, content = self.pending
                self.pending = None
                self.busy = True
            try:
                #The folder is never created: a missing drive must not become a new folder
                if not Path(folder).is_dir():
                    raise FileNotFoundError(f'the backup folder does not exist: {folder}')
                writeAtomically(Path(folder) / backupFileName, lambda file: file.write(content))
            except Exception as exc:
                logging.warning(f'The backup copy of the session was not written in {folder}: {exc}')
                try:
                    self.onFailure(folder, exc)
                except Exception as callbackExc:
                    logging.warning(f'The failure of the session backup was not reported: {callbackExc}')
            else:
                with self.condition:
                    self.lastWritten = (folder, content)
            finally:
                with self.condition:
                    self.busy = False
                    self.condition.notify_all()

    def wait(self, timeout: float) -> bool:
        """
        Waits until no copy is waiting or being written, at most `timeout` seconds.

        Args:
            timeout (float): The time limit in seconds.

        Returns:
            bool: True when every copy was written or failed; False after the time limit.
        """
        with self.condition:
            return self.condition.wait_for(lambda: self.pending is None and not self.busy, timeout)

#==================================================================
### Creating a session handler to load and save system configuration
#==================================================================
#Version of the format of the session files
sessionFormat = 1

class SessionHandler:
    """
    Handler for loading and saving user session, tree, and history data.

    The data is stored in formats that never run code when they are read:
    JSON for the session and the tree, and Arrow IPC for the polars DataFrames (the
    result of each tab and the history), which keeps the column types. Every file is
    written to a temporary file of the same folder and then replaces the previous one,
    so a failed write never loses the saved data. The previous ``.pkl`` files are not
    read.

    Attributes:
        parent (object): Parent object.
        path (Path): Directory path for session files.
        resultsPath (Path): Directory for the results of the tabs.
        version (str): Application version string.
        session (dict or None): Loaded session data.
        tree (object or None): Loaded tree data.
        history (object or None): Loaded history data.
        sessionPath (str): Path to the session file.
        sessionTreePath (str): Path to the session tree file.
        sessionHistoryPath (str): Path to the session history file.
        sessionExists (bool): Whether the session file exists.
        sessionTreeExists (bool): Whether the session tree file exists.
        sessionHistoryExists (bool): Whether the session history file exists.
        i18nNes (callable): Internationalization function.
        _errorS (str): Localized error message for save errors.
        _errorL (str): Localized error message for load errors.

    Methods:
        __init__(self, parent): Initializes the SessionHandler and loads session data if available.
        loadSession(self, *args): Loads the session data from file.
        loadSessionTree(self, *args): Loads the session tree data from file.
        loadSessionHistory(self, *args): Loads the session history data from file.
        saveSession(self, tabInfo, *args): Saves the current session data to file.
        saveSessionTree(self, object, *args): Saves the tree data to file.
        saveSessionHistory(self, object=None, *args): Saves the history data to file.
        checkVersion(self, version, *args): Checks version compatibility between session and application.
        keepUnusableSession(self, *args): Copies a session that cannot be used before it is replaced.
        backupFolder(self, *args) -> str: The backup folder chosen by the user.
        backupPath(self, *args) -> Path | None: The backup copy of the session.
        backupSession(self, *args): Copies the text of the session to the backup folder.
        waitForBackup(self, timeout, *args) -> bool: Waits for the backup copy being written.
        reportBackupFailure(self, folder, exc, *args): Reports a failed backup copy.
        readBackup(self, *args) -> tuple[bytes, float]: Reads and checks the backup copy.
        prepareRestore(self, *args): Leaves the backup copy waiting for the next start.
        cancelRestore(self, *args): Removes a restore that is waiting.
        applyPendingRestore(self, *args): Replaces the session with a restore that is waiting.
    """
    def __init__(self, parent):
        """
        Initializes the SessionHandler and loads session, tree, and history data if available.

        Args:
            parent (object): The parent object containing configuration and user information.
        """
        self.parent       = parent
        #Same user data folder computed in Luck.py for each OS (LOCALAPPDATA, XDG_DATA_HOME, ...)
        self.path         = Path(parent.UserDataDir) / 'Sessions'
        self.resultsPath  = self.path / 'results'
        self.version      = parent.version.index.get('version')
        self.session      = None
        self.tree         = None
        self.history      = None
        #Results already in a file of the session, as (DataFrame, file name) pairs, and the
        ##last JSON written: a save reuses the file of a result that did not change and skips
        ##a session equal to the last one, so it can run often
        self.writtenResults = []
        self.lastSessionContent = None
        #Copy of the saved session that this start could not use (keepUnusableSession)
        self.unusableSession = None

        #Language. Before loading: the load errors are logged with these messages
        self.i18nNes = parent.i18nNes
        #MSGs
        self._errorS = self.i18nNes('log-messages', 'error-save')
        self._errorL = self.i18nNes('log-messages', 'error-load')

        #Backup copy of the text of the session, in the folder chosen by the user
        self.backupWriter = SessionBackupWriter(self.reportBackupFailure)

        #Defining the paths
        self.sessionPath          = str(self.path / 'session.json')
        #A restore from the backup, asked before the restart, replaces the session now
        self.applyPendingRestore()
        #One tree per DSN, in the folder of the trees; the tree of the DSN of the window is
        ##the one in use (useTree). The single tree of earlier versions becomes the tree of the
        ##default DSN
        self.treesPath            = self.path / 'trees'
        self.legacyTreePath       = str(self.path / 'session_tree.json')
        settings = getattr(parent, 'cfg_session', None)
        dsn = settings.index.get('prede_dsn') if settings is not None else None
        self.adoptLegacyTree(dsn)
        self.sessionTreePath      = self.treePathFor(dsn)
        self.sessionHistoryPath   = str(self.path / 'session_history.arrow')
        #Confirming if the file exists
        self.sessionExists        = os.path.exists(self.sessionPath)
        self.sessionTreeExists    = os.path.exists(self.sessionTreePath)
        self.sessionHistoryExists = os.path.exists(self.sessionHistoryPath)
        #Requesting opening if it exists
        if self.sessionExists:
            self.session = self.loadSession()
        if self.sessionTreeExists:
            self.tree    = self.loadSessionTree()
        if self.sessionHistoryExists:
            self.history = self.loadSessionHistory()

    #Function to tell the tree file of a DSN
    def treePathFor(self, dsn, *args) -> str:
        """
        Return the file of the tree of `dsn`, in the folder of the trees: its name is the DSN
        with the characters that a file name cannot hold written as ``%XX``. Without a DSN, the
        single tree file of earlier versions.
        """
        if not dsn:
            return self.legacyTreePath
        return str(self.treesPath / f"{quote(dsn, safe='')}.json")

    #Function to keep the tree of an earlier version
    def adoptLegacyTree(self, dsn, *args):
        """
        Moves the single tree file of earlier versions to the folder of the trees, as the tree of
        `dsn` (the default DSN, the one it was read from), unless that DSN already has a tree. A
        tree that cannot be moved stays where it is, with a warning.
        """
        legacy = Path(self.legacyTreePath)
        if not dsn or not legacy.exists():
            return
        target = Path(self.treePathFor(dsn))
        if target.exists():
            return
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(legacy, target)
        except OSError as exc:
            logging.warning(f'The tree of an earlier version could not be moved to the folder of the trees: {exc}')

    #Function to use the tree of a DSN
    def useTree(self, dsn, *args):
        """
        Makes the tree of `dsn` the tree in use: ``sessionTreePath``, ``tree`` and
        ``sessionTreeExists`` become the ones of its file (no tree when it has none yet).
        """
        self.sessionTreePath = self.treePathFor(dsn)
        self.tree = None
        self.sessionTreeExists = os.path.exists(self.sessionTreePath)
        if self.sessionTreeExists:
            self.tree = self.loadSessionTree()

    #Function to write a file without losing the previous one if the write fails
    def writeAtomically(self, path, writer, *args):
        """
        Writes a file through a temporary file of the same folder that then replaces it.

        If `writer` fails, the previous file is kept and the temporary file is removed.

        Args:
            path (str or Path): The file to write.
            writer (callable): Receives the open binary file and writes the content.
            *args: Additional arguments (unused).
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        #Shared with the settings files
        writeAtomically(path, writer)

    #Function to write a JSON file
    def writeJson(self, path, data, *args):
        """
        Writes `data` as UTF-8 JSON. Dates become ISO texts and other values that JSON
        cannot store become texts.

        Args:
            path (str or Path): The file to write.
            data (object): The data to write.
            *args: Additional arguments (unused).
        """
        content = self.jsonContent(data)
        self.writeAtomically(path, lambda file: file.write(content))

    #Function to turn data into the content of a JSON file
    def jsonContent(self, data, *args):
        """
        Returns `data` as UTF-8 JSON bytes, as ``writeJson`` writes them: dates become ISO texts
        and other values that JSON cannot store become texts. A character that UTF-8 cannot
        store (half of a surrogate pair, from a damaged text pasted in the editor) becomes ``?``:
        it would make every save of the session fail.

        Args:
            data (object): The data to turn into JSON.
            *args: Additional arguments (unused).

        Returns:
            bytes: The JSON content.
        """
        def toText(value):
            """
            Return `value` as text for JSON: dates in ISO format, any other value with ``str``
            (logged at debug level).
            """
            if isinstance(value, (date, datetime)):
                return value.isoformat()
            logging.debug(f'Session value of type {type(value).__name__} saved as text')
            return str(value)

        return json.dumps(data, ensure_ascii=False, indent=1, default=toText).encode('utf-8', 'replace')

    #Function to read a JSON file
    def readJson(self, path, *args):
        """
        Reads a UTF-8 JSON file.

        Args:
            path (str or Path): The file to read.
            *args: Additional arguments (unused).

        Returns:
            object: The data read.
        """
        with open(path, 'r', encoding='utf-8') as file:
            return json.load(file)

    #Function to write a DataFrame
    def writeFrame(self, path, frame, *args):
        """
        Writes a polars DataFrame as Arrow IPC, keeping the column types.

        Args:
            path (str or Path): The file to write.
            frame (pl.DataFrame): The DataFrame to write.
            *args: Additional arguments (unused).
        """
        self.writeAtomically(path, frame.write_ipc)

    #Function to read a DataFrame
    def readFrame(self, path, *args):
        """
        Reads a polars DataFrame from an Arrow IPC file. The file is read into memory
        and closed: a memory-mapped file could not be replaced later on Windows.

        Args:
            path (str or Path): The file to read.
            *args: Additional arguments (unused).

        Returns:
            pl.DataFrame: The DataFrame read.
        """
        with open(path, 'rb') as file:
            return pl.read_ipc(io.BytesIO(file.read()), memory_map=False)

    #Function to load the session
    def loadSession(self, *args):
        """
        Loads the session data from the session file.

        Args:
            *args: Additional arguments (unused).

        Returns:
            dict or None: The loaded session data if compatible, otherwise None. The
            tabs are under the keys 0, 1, ... and their results are DataFrames.
        """
        try:
            stored = self.readJson(self.sessionPath)
            version = stored.get('version', '0.0.0')
            tabs = stored['tabs']
            if not isinstance(tabs, list) or not all(isinstance(tab, dict) for tab in tabs):
                raise ValueError('the tabs of the session are not a list of objects')
            if not all(isinstance(tab.get('text_editor', ''), str) for tab in tabs):
                raise ValueError('the script of a tab of the session is not a text')
        except Exception as exc:
            logging.error(f'{self._errorL}: {self.sessionPath}: {exc}')
            self.keepUnusableSession()
            self.sessionExists = False
            return None

        #Note: there are sessions that are incompatible due to the changes made
        if not self.checkVersion(version):
            logging.info(f'The saved session of version {version} is not compatible and was not restored')
            self.keepUnusableSession()
            self.sessionExists = False
            return None

        session = {'version': version}
        for count, tab in enumerate(tabs):
            #A session of an earlier version has no fingerprint of the saved text, nor a DSN
            ##per tab (the window gives its tabs the default DSN)
            tab.setdefault('savedFingerprint', None)
            tab.setdefault('dsn', None)
            #A tab without some of its data takes the values of a new tab, so that it does not
            ##stop the start of LUCK
            tab.setdefault('text_editor', '')
            for name, value in self.parent.tabInfoTemplate.items():
                tab.setdefault(name, copy.deepcopy(value))
            resultFile = tab.pop('resultFile', None)
            tab['result_data'] = {}
            if resultFile:
                try:
                    tab['result_data'] = self.readFrame(self.resultsPath / resultFile)
                except Exception as exc:
                    logging.error(f'{self._errorL}: {resultFile}: {exc}')
                    tab['rType'] = 'base'
                else:
                    #The first save keeps this file while the result does not change
                    self.writtenResults.append((tab['result_data'], resultFile))
            session[count] = tab
        return session

    #Function to keep the session that cannot be used
    def keepUnusableSession(self, *args):
        """
        Copies the session file that cannot be used (damaged, or of an incompatible version),
        and its backup copy when there is one, to the folder of the sessions with the date in
        their names: the next save replaces both files, and with them the text of every tab.
        ``unusableSession`` becomes the copy of the session, to tell the user where it is. A
        copy that fails is logged.
        """
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        kept = self.path / f'session-unusable-{stamp}.json'
        try:
            shutil.copy2(self.sessionPath, kept)
        except OSError as exc:
            logging.error(f'The session that cannot be used was not copied: {exc}')
        else:
            self.unusableSession = kept
            logging.warning(f'The session that cannot be used is kept in {kept}')
        backup = self.backupPath()
        if backup is None:
            return
        try:
            shutil.copy2(backup, self.path / f'session-unusable-{stamp}-backup.json')
        except OSError as exc:
            logging.warning(f'The backup copy of the session was not kept: {exc}')

    #Function to check the shape of a tree
    def checkSessionTree(self, tree, *args):
        """
        Checks that `tree` has the shape written by AsyncTree: an object with a
        `date` text in the form YYYY-MM-DD and a `tree` object whose value for each
        database is an object of tables.

        Args:
            tree (object): The data read from the session tree file.
            *args: Additional arguments (unused).

        Raises:
            ValueError: If the shape is not the expected one.
        """
        if not isinstance(tree, dict):
            raise ValueError(f'the tree is {type(tree).__name__}, not an object')
        date = tree.get('date')
        if not isinstance(date, str):
            raise ValueError('the tree has no date')
        datetime.strptime(date, '%Y-%m-%d')
        databases = tree.get('tree')
        if not isinstance(databases, dict):
            raise ValueError('the databases of the tree are not an object')
        if not all(isinstance(tables, dict) for tables in databases.values()):
            raise ValueError('the tables of a database of the tree are not an object')

    #Function to load the tree
    def loadSessionTree(self, *args):
        """
        Loads the session tree data from the session tree file. A file that cannot be
        read or does not have the expected shape is logged and treated as
        missing, so the tree is downloaded again on the next connection.

        Args:
            *args: Additional arguments (unused).

        Returns:
            object or None: The loaded tree data, or None if loading fails.
        """
        try:
            tree = self.readJson(self.sessionTreePath)
            self.checkSessionTree(tree)
        except Exception as exc:
            logging.error(f'{self._errorL}: {self.sessionTreePath}: {exc}')
            self.sessionTreeExists = False
            return None
        else:
            return tree

    #Function to read the tree of a DSN without using it
    def readTree(self, dsn, *args):
        """
        Return the saved tree of `dsn`, or None when it has none or its file cannot be read or
        does not have the expected shape (logged). The tree in use does not change.

        Args:
            dsn (str | None): The DSN of the tree.
        """
        path = self.treePathFor(dsn)
        if path == self.sessionTreePath:
            return self.tree if self.sessionTreeExists else None
        if not os.path.exists(path):
            return None
        try:
            tree = self.readJson(path)
            self.checkSessionTree(tree)
        except Exception as exc:
            logging.error(f'{self._errorL}: {path}: {exc}')
            return None
        return tree

    #Function to load history
    def loadSessionHistory(self, *args):
        """
        Loads the session history data from the session history file.

        Args:
            *args: Additional arguments (unused).

        Returns:
            object or None: The loaded history data, or None if loading fails.
        """
        try:
            history = self.readFrame(self.sessionHistoryPath)
        except Exception as exc:
            logging.error(f'{self._errorL}: {self.sessionHistoryPath}: {exc}')
            self.sessionHistoryExists = False
            return None
        else:
            return history

    #Function to save the session
    def saveSession(self, tabInfo, *args):
        """
        Saves the current session data to the session file.

        Args:
            tabInfo (dict): Dictionary containing tab information to save.
            *args: Additional arguments (unused).

        Returns:
            bool: False when the session could not be written (the error is logged).
        """
        #Extracting information from the session
        count = 0
        session = {'version': self.version}
        for tab_index in range(self.parent.tabWidget.count()):
            tab_name = self.parent.tabWidget.widget(tab_index).objectName()
            #Only script tabs are saved: the Ecosystem tab has no data in tabInfo. Its title
            ##is not used, so a script such as 'Logistics.sql' is saved
            tab_data = tabInfo.get(tab_name)
            if tab_data is None:
                continue
            #Saving all the information in a dictionary
            template = self.parent.tabInfoTemplate.copy()
            session[count] = template
            for key in template.keys():
                #Exceptions because they are references to widgets
                ##Exception 1
                if key == 'text_editor':
                    session[count][key] = tab_data[key].toPlainText()
                ##Exception 2
                elif key in ('result', 'params_manager'):
                    None
                else:
                    #Save all other values
                    session[count][key] = tab_data[key]
            count += 1
        try:
            self.writeSessionFiles(session)
        except Exception as exc:
            logging.error(f'{self._errorS}: {exc}')
            self.sessionExists = False
            return False
        else:
            self.sessionExists = True
            #The local session is written: its text is also copied to the backup folder
            self.backupSession()
            return True

    #Function to write the session and the results of its tabs
    def writeSessionFiles(self, session, *args):
        """
        Writes the session: the result of each tab to its own Arrow IPC file and the
        rest to the JSON session file, which names those files. A new result gets a file
        with a new name; a result already written (the same DataFrame, whose file still
        exists) keeps its file, so a save without new results only writes the JSON.
        The files no longer named are removed after the session file is
        written, so the saved session never names a missing or newer result. Nothing is
        written when the session is the same as the last one written. A result that
        cannot be written is left out with a warning.

        Args:
            session (dict): The session, with the tabs under the keys 0, 1, ...
            *args: Additional arguments (unused).
        """
        tabs = []
        written = []
        for key, tab in session.items():
            if key == 'version':
                continue
            stored = {name: value for name, value in tab.items() if name != 'result_data'}
            stored['resultFile'] = None
            result = tab.get('result_data')
            if isinstance(result, pl.DataFrame) and result.width:
                #The file of the same DataFrame, when it was already written
                resultFile = next((name for frame, name in self.writtenResults
                                   if frame is result and (self.resultsPath / name).exists()), None)
                if resultFile is None:
                    resultFile = f'{uuid.uuid4().hex}.arrow'
                    try:
                        self.writeFrame(self.resultsPath / resultFile, result)
                    except Exception as exc:
                        logging.warning(f'The result of the tab {key} was not saved in the session: {exc}')
                        stored['rType'] = 'base'
                        resultFile = None
                if resultFile:
                    stored['resultFile'] = resultFile
                    written.append((result, resultFile))
            tabs.append(stored)
        #Only the results of this save are kept: the replaced DataFrames are released
        self.writtenResults = written

        content = self.jsonContent({'format': sessionFormat, 'version': session['version'],
                                    'tabs': tabs})
        #The same session as the last one written: nothing to write
        if content == self.lastSessionContent and os.path.exists(self.sessionPath):
            return
        self.writeAtomically(self.sessionPath, lambda file: file.write(content))
        self.lastSessionContent = content

        #Removing the results of the previous saves
        named = {tab['resultFile'] for tab in tabs if tab['resultFile']}
        if self.resultsPath.exists():
            for path in self.resultsPath.glob('*.arrow'):
                if path.name not in named:
                    try:
                        path.unlink()
                    except OSError as exc:
                        logging.warning(f'The previous session result {path.name} was not removed: {exc}')

    #Functions of the backup copy of the session
    def backupFolder(self, *args) -> str:
        """
        The backup folder chosen by the user (``session-backup-folder`` of
        ``config_app.yaml``), or an empty text when there is no backup.

        Returns:
            str: The folder.
        """
        folder = self.parent.cfg_app.index.get(backupSetting)
        return str(folder).strip() if folder else ''

    def backupPath(self, *args) -> Path | None:
        """
        The backup copy of the session in the chosen folder.

        Returns:
            Path | None: The file, or None when there is no backup folder.
        """
        folder = self.backupFolder()
        return Path(folder) / backupFileName if folder else None

    def backupSession(self, *args):
        """
        Copies the text of the last session written (the JSON file only: the results, the
        history and the tree stay in the local folder) to the backup folder, in a helper
        thread. A failure never affects the local session: it is logged and reported. No
        copy is written while a restore waits for the next start, so the close before the
        restart does not replace the copy being restored.
        """
        folder = self.backupFolder()
        #While a restore waits for the restart, the copy being restored is not replaced
        if (folder and self.lastSessionContent is not None
                and not (self.path / pendingRestoreName).exists()):
            self.backupWriter.submit(folder, self.lastSessionContent)

    def waitForBackup(self, timeout: float = backupWaitSeconds, *args) -> bool:
        """
        Waits for the backup copy being written, when LUCK closes.

        Args:
            timeout (float): The time limit in seconds.

        Returns:
            bool: True when no copy is left; False after the time limit.
        """
        return self.backupWriter.wait(timeout)

    def reportBackupFailure(self, folder, exc, *args):
        """
        Tells the main window that a backup copy failed (``sessionBackupFailed``, delivered
        in the interface thread). Called from the helper thread of the copies.

        Args:
            folder (str): The backup folder.
            exc (Exception): The error.
        """
        signal = getattr(self.parent, 'sessionBackupFailed', None)
        if signal is not None:
            signal.emit(f'{folder}: {exc}')

    def readBackup(self, *args) -> tuple[bytes, float]:
        """
        Reads and checks the backup copy of the session: it must be a session file of LUCK
        (JSON with a list of tabs) of a compatible version.

        Returns:
            tuple[bytes, float]: The content of the copy and the time it was written.

        Raises:
            ValueError: When there is no backup folder or the copy cannot be restored.
        """
        path = self.backupPath()
        if path is None:
            raise ValueError('there is no backup folder')
        try:
            content = path.read_bytes()
            modified = path.stat().st_mtime
            stored = json.loads(content.decode('utf-8'))
        except (OSError, UnicodeError, ValueError) as exc:
            raise ValueError(f'{path}: {exc}') from exc
        tabs = stored.get('tabs') if isinstance(stored, dict) else None
        if not isinstance(tabs, list) or not all(isinstance(tab, dict) for tab in tabs):
            raise ValueError(f'{path}: the tabs of the session are not a list of objects')
        version = stored.get('version', '0.0.0')
        if not self.checkVersion(version):
            raise ValueError(f'{path}: the session of version {version} is not compatible')
        return content, modified

    def prepareRestore(self, *args):
        """
        Leaves the checked backup copy waiting to replace the session at the next start
        (``applyPendingRestore``).

        Raises:
            ValueError: When the copy cannot be restored (``readBackup``).
            OSError: When the copy cannot be written in the local folder.
        """
        content, _ = self.readBackup()
        self.writeAtomically(self.path / pendingRestoreName, lambda file: file.write(content))

    def cancelRestore(self, *args):
        """Removes a restore that is waiting, when the restart was refused."""
        try:
            (self.path / pendingRestoreName).unlink(missing_ok=True)
        except OSError as exc:
            logging.warning(f'The pending restore of the session was not removed: {exc}')

    def applyPendingRestore(self, *args):
        """
        At the start, replaces the session with a restore that is waiting: the current
        session is kept as the previous one, and the copy becomes the session.
        """
        pending = self.path / pendingRestoreName
        if not pending.exists():
            return
        try:
            if os.path.exists(self.sessionPath):
                os.replace(self.sessionPath, self.path / previousSessionName)
            os.replace(pending, self.sessionPath)
        except OSError as exc:
            logging.error(f'The session was not restored from the backup copy: {exc}')
        else:
            logging.info('The session was restored from the backup copy; the replaced one is '
                         f'kept as {previousSessionName}')

    #Function to save the tree
    def saveSessionTree(self, object, dsn=None, *args):
        """
        Saves the tree data to the tree file of `dsn`, or to the tree in use when it is None.
        The tree in use only changes when the file is its own.

        Args:
            object: The tree object to save.
            dsn (str | None): The DSN the tree was read from.
            *args: Additional arguments (unused).
        """
        if not object:
            return
        path = self.treePathFor(dsn) if dsn is not None else self.sessionTreePath
        inUse = path == self.sessionTreePath

        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            self.writeJson(path, object)
        except Exception as exc:
            logging.error(f'{self._errorS}: {exc}')
            if inUse:
                self.sessionTreeExists = False
        else:
            if inUse:
                self.tree = object
                self.sessionTreeExists = True

    #Function to save history
    def saveSessionHistory(self, object=None, *args):
        """
        Saves the history data to the session history file.

        Args:
            object (pl.DataFrame, optional): The history to save. If None, saves self.history.
            *args: Additional arguments (unused).
        """
        #'is None': comparing a DataFrame with '==' is done cell by cell
        history = self.history if object is None else object
        if history is None:
            return
        try:
            self.writeFrame(self.sessionHistoryPath, history)
        except Exception as exc:
            logging.error(f'{self._errorS}: {exc}')
            self.sessionHistoryExists = False
        else:
            self.sessionHistoryExists = True

    #Function to verify version compatibility
    def checkVersion(self, version, *args):
        """
        Checks version compatibility between the session and the application.

        Args:
            version (str): Version string from the session.
            *args: Additional arguments (unused).

        Returns:
            bool: True if compatible, False otherwise. A version that is not three numbers
            (a session file edited by hand or damaged) is not compatible, with a warning.
        """
        if version is None:
            return False
        try:
            majorS, minorS, _ = map(int, version.split('.'))
        except (AttributeError, TypeError, ValueError):
            logging.warning(f'The version {version!r} of the saved session is not valid: the session is not compatible')
            return False
        majorA, minorA, _ = map(int, self.version.split('.'))
        versionS = majorS*100 + minorS
        versionA = majorA*100 + minorA
        
        if versionA == versionS:
            return True
        #Old apps versions are not compatible with new sessions
        elif versionA < versionS:
            return False
        #Apss versions are comptaible with some old sessions
        elif versionA > versionS:
            if versionS >= 63:
                return True
            else:
                return False