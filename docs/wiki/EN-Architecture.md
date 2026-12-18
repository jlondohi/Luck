# Architecture

[Español](ES-Arquitectura)

LUCK is a PyQt6 application written in Python. This page is a map of the code for a developer who starts working on it. The [code reference](EN-Development-setup-and-tests#code-reference), built with Sphinx, has a page for each module, grouped in the same areas as this page.

## Layout of the repository

| Path | Content |
|---|---|
| `src/Luck.py` | Entry point: command-line options, logging, the user folder, the splash screen, the main window and silent mode |
| `src/MyPackages/` | The application: windows, widgets and workers |
| `src/MyPackages/utils/` | Functions that become methods of the main window (see below) |
| `src/resources/` | Files that are not code: windows (`ui`), icons, fonts, styles, languages (`i18n`), default settings and examples |
| `tests/` | The test suite (see [Development setup and tests](EN-Development-setup-and-tests)) |
| `packaging/` | The PyInstaller build |
| `docs/` | Development guide, ODBC requirements, roadmap, log, audits, Sphinx sources and this wiki (`docs/wiki`) |

## Start

`src/Luck.py` reads the options, sets up the debug log and prepares the user folder: it copies the default settings of `src/resources/settings` there on the first start, merges the new keys into them when the version changes, and restores a settings file that cannot be read. Then it shows the splash screen and opens `MainWindow`. With `--silent` it runs a file through `SilentRun` instead, without creating any window.

The user folder is `%LOCALAPPDATA%\Luck` on Windows and `$XDG_DATA_HOME/Luck` (by default `~/.local/share/Luck`) on Linux, with the folders `Settings`, `Sessions` and `Logs`. LUCK never writes to its installation folder. Every file distributed with LUCK is found through `AppPaths`, which works the same from the source code and from the PyInstaller build.

## The main window

`MainWindow` (`src/MyPackages/MainWindow.py`) builds the interface from the Qt Designer files of `src/resources/ui` and holds the state of the session: the tabs (`tabInfo`), the connection, the settings and the workers.

Most of its methods are written as functions in `src/MyPackages/utils/*_methods.py` and bound to the class at the end of `MainWindow.py` (for example `MainWindow.runQueries = execute_methods.runQueries`). Each module groups one area:

| Module | Area |
|---|---|
| `execute_methods.py` | Connection, running queries, block execution, history, exports, log recording |
| `plain_text_edit_methods.py` | The editor: parameters, search, navigation, fonts |
| `results_table_methods.py` | Font and fetch limit of the results tables (the table itself is `MyResultTable`) |
| `tabs_methods.py` | Tabs and saving files |
| `window_methods.py` | The window, styles and profiles, languages, files, updates |
| `ecosystem_methods.py` | The Ecosystem tab and the database tree |
| `create_menus.py`, `set_shortcuts.py` | Menus and their shortcuts |

The functions take the window as `self`, so a test can call them with a fake window (see `tests/README.md`).

A widget does not need to receive the whole window. `AppContext` (`src/MyPackages/AppContext.py`) holds the services that widgets use: the texts of the interface (`i18nNes`), the folders (`paths`), the shortcuts (`cfg_shortcut`), the version, the settings (`cfg_app`, `cfg_session`), the style profiles (`dict_profiles`), the assistants of the user (`list_assist`) and the style sheets of the widgets (`dict_styledSheets`). The main window builds it once (`appContext`); a widget that takes it can be built and tested without a `MainWindow`. The About window (`AboutWidget`), the syntax highlighting of the editor (`MySyntaxHighlighter`) and its search window (`MySearchWidget`) take it. So does the title bar (`MyTitleBar`), which only moves, maximizes and closes its own window: its buttons emit signals (`downloadsRequested`, `exportRequested`, `unlinkRequested` and the others), and each window that shows it connects them to its own functions. The parameter bar of a tab (`MyParamsManager`) works the same way: it emits `openRequested`, `saveRequested` and `paramsChanged` (the parameters pasted or cleared), and the window stores them in the tab of that bar and draws them again. The database tree (`MyTreeView`) also receives the two functions of the metadata worker that it uses (`requestMetadata` and `verifyConn`), and tells the window what happened through signals: the title of a description, its columns for the autocompletion, the texts of the status bar, the tree to save after updating a database, and the request to download every database again. The result table (`MyResultTable`), its data model (`PolarsModel`), its cell painter (`CustomDelegate`) and the window of a cell (`MyTooltip`) take the context too. The window creates each result table with `createResultTable`, which connects its signals: the rows, columns and selected cells for the status bar (`selectionCounted`), the menu of a status table (`statusMenuRequested`), and the Profile and Compare actions (`profileRequested`, `compareRequested`). The SQL editor (`MyPlainTextEdit`) takes the context too; `newScriptTab` connects its signals: the texts of the status bar (`totalLinesText`, `lineBlockText`) and each change of its text (`textModified`), which marks the tab that owns it as not saved. The second window of the unlinked results and the background workers still receive the window. A new widget takes the context when it does not need the window itself, and the fields of the context grow with the widgets that need them.

The windows of LUCK have no system frame. `MyTitleBar` gives them their title bar, which moves the window, and `WindowEdges` (`src/MyPackages/WindowEdges.py`) their edges: an event filter on the native window of each one (the main window, the copies of results and the window of the unlinked results) shows the resize cursor on the edges and corners and asks the system to resize the window, with a resize done by LUCK when the system refuses.

## Threads

The interface never waits for the database or the network. Each slow task runs in a worker that reports back with signals, and only the interface thread touches widgets.

| Worker | Kind | Task |
|---|---|---|
| `AsyncExecute` | `QThread` | Runs the queries of a tab, one after another, and reports the status of each one |
| `AsyncConnectionManager` | `QThread` | Opens the connection to the DSN |
| `AsyncMetadata` | `QObject` in its own `QThread` | Quick metadata queries (the tables of a database, the columns of a table) with a connection of its own |
| `AsyncTree` | `QThread` | Reads the databases and tables of the tree: with `SHOW` statements in Impala and Hive, with the ODBC catalog otherwise (`core/metadataCatalog.py`) |
| `AsyncEditor` | `QObject` in its own `QThread` | Matches the parentheses of the editor |
| `Updater` | `QObject` | Asks GitHub for the latest version |
| `SessionBackupWriter` | Python thread | Writes the backup copy of the session in the folder chosen by the user |

`AsyncExecute` keeps the tasks of a block in a queue guarded by a lock, so the menu of the status table can add queries while the block runs. Cancelling a query runs in a short-lived Python thread, because the ODBC call blocks until the server answers.

## Settings, languages and styles

- `YamlHandler` reads and writes the YAML settings of the user folder: `config_app.yaml`, `config_session.yaml`, `config_shortcut.yaml`, the templates and the assistants. `AdminPolicy` applies the policy file of an administrator over them.
- The texts of the interface come from `src/resources/i18n/<language>.yaml`, read with `self.i18nNes(section, key)`. Shortcuts are read with `self.shc(section, key)`.
- Styles combine a theme (`src/resources/styles/themes`, CSS variables), the style sheets of the widgets (`styles/widgets`), rendered by `CssHandler`, and the colors of a style profile (`styles/profiles`).

See [Adding a language or a style profile](EN-Adding-a-language-or-a-style-profile).

## Sessions and history

`SessionHandler` saves the tabs, the tree and the history in the `Sessions` folder: JSON for the data and Arrow IPC for the polars tables of the results and the history. Each file is written to a temporary file and then moved over the previous one, and nothing that is read runs code.

When the user chooses a backup folder (`session-backup-folder` of `config_app.yaml`), each save of the session also copies its JSON file there, in a thread of its own so that a slow network or cloud folder never blocks the interface; the results, the tree and the history stay in the local folder. A restore from that copy is left in the `Sessions` folder and applied at the next start, keeping the replaced session as `session_previous.json`.

## Silent mode

`SilentRun` (`src/MyPackages/SilentRun.py`) runs a `.sql` file without Qt: it does not load PyQt6 at all, so it needs no display and no Qt libraries. It shares with the window the preparation of the queries (`cleanSql`, which `cleanQ` uses, `splitSqlStatements`, `applyParams`), the execution of each statement (`runStatement`, which executes it, fetches its rows and gives the text of an error), the conversion of rows (`rowsToFrame`) and the format of the log (`formatLogEntry`), so both write the same results and the same log entries. These functions are in `src/MyPackages/core`, which never imports Qt. For the same reason, the package `src/MyPackages` imports nothing when it loads (each class is imported from its module), and `Luck.py` loads the interface only when it opens the window.
