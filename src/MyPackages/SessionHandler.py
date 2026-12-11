"""
Saving and loading the session: the tabs, the tree and the query history, in the
``Sessions`` folder of the user (JSON, and Arrow IPC for the tables). Each file is
written to a temporary file and then moved over the previous one.
"""
import os, json, uuid
import io
import logging
from datetime import date, datetime
from pathlib import Path

import polars as pl

from MyPackages.utils.file_methods import writeAtomically

#==================================================================
### Creating a session handler to load and save system configuration
#==================================================================
#Version of the format of the session files (LUCK-035)
sessionFormat = 1

class SessionHandler:
    """
    Handler for loading and saving user session, tree, and history data.

    The data is stored in formats that never run code when they are read (LUCK-035):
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
        ##a session equal to the last one, so it can run often (LUCK-142)
        self.writtenResults = []
        self.lastSessionContent = None

        #Language. Before loading: the load errors are logged with these messages
        self.i18nNes = parent.i18nNes
        #MSGs
        self._errorS = self.i18nNes('log-messages', 'error-save')
        self._errorL = self.i18nNes('log-messages', 'error-load')

        #Defining the paths
        self.sessionPath          = str(self.path / 'session.json')
        self.sessionTreePath      = str(self.path / 'session_tree.json')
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
        #Shared with the settings files (LUCK-095)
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
        and other values that JSON cannot store become texts.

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

        return json.dumps(data, ensure_ascii=False, indent=1, default=toText).encode('utf-8')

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
        except Exception as exc:
            logging.error(f'{self._errorL}: {self.sessionPath}: {exc}')
            self.sessionExists = False
            return None

        #Note: there are sessions that are incompatible due to the changes made
        if not self.checkVersion(version):
            logging.info(f'The saved session of version {version} is not compatible and was not restored')
            self.sessionExists = False
            return None

        session = {'version': version}
        for count, tab in enumerate(tabs):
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

    #Function to check the shape of a tree
    def checkSessionTree(self, tree, *args):
        """
        Checks that `tree` has the shape written by AsynTree (LUCK-097): an object with a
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
        read or does not have the expected shape (LUCK-097) is logged and treated as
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
        """
        #Extracting information from the session
        count = 0
        session = {'version': self.version}
        for tab_index in range(self.parent.tabWidget.count()):
            tab_name = self.parent.tabWidget.widget(tab_index).objectName()
            #Verifying that the information of the log or ecosystem will not be saved
            tab_text = self.parent.tabWidget.tabText(tab_index)
            if ( tab_text.startswith('Log') or
                tab_text == self.i18nNes('tab-eco', 'eco') ):
                continue

            tab_data = tabInfo.get(tab_name)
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
        else:
            self.sessionExists = True

    #Function to write the session and the results of its tabs
    def writeSessionFiles(self, session, *args):
        """
        Writes the session: the result of each tab to its own Arrow IPC file and the
        rest to the JSON session file, which names those files. A new result gets a file
        with a new name; a result already written (the same DataFrame, whose file still
        exists) keeps its file, so a save without new results only writes the JSON
        (LUCK-142). The files no longer named are removed after the session file is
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
                #The file of the same DataFrame, when it was already written (LUCK-142)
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
        #The same session as the last one written: nothing to write (LUCK-142)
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

    #Function to save the tree
    def saveSessionTree(self, object, *args):
        """
        Saves the tree data to the session tree file.

        Args:
            object: The tree object to save.
            *args: Additional arguments (unused).
        """
        if not object:
            return

        try:
            self.writeJson(self.sessionTreePath, object)
        except Exception as exc:
            logging.error(f'{self._errorS}: {exc}')
            self.sessionTreeExists = False
        else:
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
        #'is None': comparing a DataFrame with '==' is done cell by cell (LUCK-079)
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
            bool: True if compatible, False otherwise.
        """
        if version is None:
            return False
        majorS, minorS, _ = map(int, version.split('.'))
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