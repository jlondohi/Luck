<!--
Audit preservation file.
- Audit date: 2026-12-02
- Branch analyzed: dev_1.2.0 (latest commit: cde5219)
- Analysis author: Claude Code (Opus 5.5), at the developer's request.
- Nature: static analysis (code reading). Neither the application nor the tests were run.
- Content: the original report, without altering its conclusions. The report was originally
  delivered in Spanish and has been translated into English following the project's
  language policy (CLAUDE.md, section 1).
- Note: file links in the original report are relative to the repository root
  (for example, src/Luck.py), not to this folder.
- Corrections made after this report are in 2026-12-02_audit_part2_pending_modules.md
  (section "Corrections to the previous report").
-->

# LUCK Technical Audit — Part 1: Architecture and General Analysis

# LUCK Technical Report (branch `dev_1.2.0`)

**Summary:** LUCK would not start on Linux today, because of two faults I confirmed by reading the code, not by running it:
- [window_methods.py:3](src/MyPackages/utils/window_methods.py#L3) imports `winreg`, a module that only exists on Windows.
- [SessionHandler.py:48](src/MyPackages/SessionHandler.py#L48) builds the sessions path from `LOCALAPPDATA`, which does not exist on Linux.

On Windows it works, but it has threading and data-integrity risks that should be addressed before adding new features.

I did not modify, create or delete any file, and I did not run the application or the tests. Everything below comes from reading the code.

## 1. General architecture

It is a monolithic PyQt6 application of about 11,000 lines of Python, organized as follows:

```
Luck.py (root) ─► src/Luck.py (main)
                    ├─ paths, logging, copy of Settings → user data folder
                    └─ QApplication ─► MySplashScreen ─(1 s)─► MainWindow
MainWindow (central class)
  ├─ methods "injected" from utils/*.py  (MainWindow.x = module.x)
  ├─ Workers: AsyncExecute (QThread), AsyncConnectionManager (QThread),
  │           AsynTree (QThread), AsyncEditor (QObject moved to a QThread)
  ├─ Custom widgets: MyPlainTextEdit, MyResultTable, MyTreeView, MyParamsManager,
  │                  MyTitleBar, MySearchWidget, MyTooltip, ...
  └─ Configuration: YamlHandler (Settings), CssHandler (themes), SessionHandler (pickle)
```

- **Main pattern:** `MainWindow` defines almost none of its own behavior. More than 150 functions from `utils/*_methods.py` are assigned to it as methods at the end of [MainWindow.py:641-797](src/MyPackages/MainWindow.py#L641-L797). All of them receive `self` and access the window's global state (`self.tabInfo`, `self.conn`, `self.cfg_session`…).
- **Communication:** threads communicate with the interface through `pyqtSignal`. Widgets receive `parent` (the `MainWindow`) and read its attributes directly, so they are tightly coupled.
- **Interface:** `uic.loadUi` loads the `.ui` files from `src/Guis`, which are then completed in code: custom title bar, menus and shortcuts.
- **Languages:** `src/i18n/*.yaml` is accessed through `i18nNes(...)`, which is `YamlHandler.getNested`.

## 2. Modules and responsibilities

| Module | Responsibility |
|---|---|
| [src/Luck.py](src/Luck.py) | Entry point: command-line arguments, user paths, logging, Settings copy and Windows AppUserModelID |
| [MainWindow.py](src/MyPackages/MainWindow.py) | Global state, configuration loading, themes, worker threads and session restore |
| `utils/execute_methods.py` | DSN connection, query preparation and queue, CSV/Excel export, query log recording |
| `utils/window_methods.py` | Language and profiles, open/save files, drag and drop, updater, moving and resizing the frameless window |
| `utils/plain_text_edit_methods.py` | Editor tab creation, `{x}` parameters, search and multi-cursor |
| `utils/ecosystem_methods.py` | "Ecosystem" tab: database tree, table description, history |
| `utils/tabs_methods.py`, `create_menus.py`, `set_shortcuts.py` | Tabs, menus and shortcuts (read from `config_shortcut.yaml`) |
| `AsyncExecute` | Runs the query queue (a Polars DataFrame of tasks) in a thread: `console` mode (result in table) or `file` mode (export) |
| `AsyncConnectionManager` | `pyodbc.connect(DSN=…)` in a thread |
| `AsynTree` | Runs `SHOW DATABASES` / `SHOW TABLES` for the tree |
| `AsyncEditor` | Computes the matching pair of each parenthesis for coloring |
| `SessionHandler` | Saves tabs, tree and history to `.pkl` files |
| `YamlHandler` / `CssHandler` / `JsonHandler` | Read and write configuration; CSS with `--app:` variables |
| `Updater` + `src/Update.py` | Checks GitHub for updates and downloads them in a `cmd` console |
| `UploadDBWidget` | CSV/XLSX upload through `sparky_bc` (dependency removed; the menu entry is disabled) |
| `SQLAnalyzer.py`, `ai_methods.py` | Empty or pending (the AI menu exists but has no connected actions) |

## 3. Execution flow

1. `Luck.py` (root) imports `src/Luck.py`. On import, the module already resolves `baseDir` (accounting for PyInstaller's `_internal`) and **creates the folders** `Settings`, `Sessions` and `Logs` in the user data folder: `LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on Linux.
2. `main()` reads the arguments. With `--silent`, `runSilent()` reads the `.sql` file but **does not run anything**; the code is commented out as `#PENDING`.
3. In normal mode:
   - `setupLogging()` configures the log.
   - `prepareEnvironment()` copies `src/Settings` into the user folder if the version changed or files are missing.
   - `setApplicationId()` registers the AppUserModelID (Windows only).
4. `QApplication` shows `MySplashScreen` and, after one second, opens `MainWindow(baseDir, UserDataDir)`. It:
   - loads the YAML files, languages, profiles and CSS;
   - reads `dataPath` (the `~/Downloads` folder) and opens the session;
   - loads `MainWindow.ui`, creates the threads, the title bar, the menus and the shortcuts;
   - restores the tabs;
   - starts `asyncConnMan.start()`.
5. On connection, `firstConexionSignal` triggers `downloadTree`, which refreshes the tree if it is more than 7 days old.

**SQL execution**:
1. `runShortTask` and the other run actions pass the text through `cleanQ` (removes comments and collapses whitespace).
2. `runQueries` splits it by `;`, validates the parameters and builds the task DataFrame.
3. `AsyncExecute.run` substitutes the `{param}` placeholders and runs `cursor.execute`. For a single query, it does `fetchmany(fetch+1)` and emits a Polars DataFrame to `MyResultTable`.

**Export**:
- **Quick:** CSV in `~/Downloads`, with the separator chosen from the regional settings; it is then opened with `os.startfile` or `xdg-open`.
- **"Save as":** CSV with `,`, `;` or `|` separators, or XLSX through pandas + xlsxwriter. Above one million rows it falls back to CSV.

## 4. Dependencies and requirements

- **Actually used at runtime:**
  - PyQt6 6.7.1, Polars, pandas + pyarrow (for `to_excel`), xlsxwriter, pyodbc, PyYAML, pycryptodome, requests.
  - `tqdm` is only used by `Update.py`.
- **Installed in `.venv`:** Python 3.13.12, PyQt6 6.7.1, polars 1.41.1, pandas 3.0.3, pyodbc 5.3.0.
- **Problems in `requirements.txt`:**
  - It mixes runtime, build (nuitka, pyarmor, cython, PyInstaller twice) and documentation dependencies.
  - The comment says Python 3.13.7, but the environment uses 3.13.12.
  - Almost everything uses `>=` with no upper bound. pandas is already at 3.x, so there is a risk of regressions.
  - I found no import of `regex`, `numpy`, `openpyxl`, `PyJWT` or `cryptography`. `datetime>=5.5` is a different PyPI package (Zope), not the standard module.
- **External requirement:** an ODBC driver (`version.yaml` requires Cloudera ODBC ≥ 2.6) and a DSN already configured on the system. The syntax of the tree and the templates (`SHOW DATABASES`, `COMPUTE STATS`) is Impala/Hive.

## 5. Windows and Linux compatibility

| Area | Windows | Linux |
|---|---|---|
| Startup | OK | ❌ Unconditional `import winreg` ([window_methods.py:3](src/MyPackages/utils/window_methods.py#L3)) |
| Sessions | OK | ❌ `Path(os.getenv('LOCALAPPDATA'))` raises `TypeError` because the variable does not exist ([SessionHandler.py:48](src/MyPackages/SessionHandler.py#L48)); it also does not use the path that `Luck.py` already computes |
| `ctypes.wintypes` ([execute_methods.py:3](src/MyPackages/utils/execute_methods.py#L3)) | OK | ⚠️ To verify: it defines `VARIANT_BOOL` with type `"v"`, which historically failed to import outside Windows |
| Updater | ⚠️ `cmd /k python Update.py` needs Python on the PATH; it does not exist in the packaged executable | ❌ Uses `cmd` |
| MSIX detection | ⚠️ Depends on the `APPX_PACKAGE_FAMILY_NAME` variable; it must be confirmed that it actually exists inside the package | — |
| Frameless window | OK (the system menu uses `windll`, guarded) | ⚠️ Manual `move()` does not work on Wayland; `startSystemMove()` would be needed |
| System tray | OK | ⚠️ Does not check `isSystemTrayAvailable()` (GNOME has no tray) |
| Fonts | Segoe UI / Consolas | ⚠️ Qt substitutes other fonts; cosmetic only |
| Opening files or folders | `os.startfile` | `xdg-open` (correct) |
| Dragging text with `file:///` | OK | ⚠️ `split('file:///')` removes the leading `/` from the path |
| ODBC | Windows Registry | Needs unixODBC + driver + `odbc.ini` (not documented) |
| Tests | — | ❌ The uppercase `'SRC'` path does not exist on Linux, which is case-sensitive |

Everything else is fine on both systems: the user data path in `Luck.py` (LOCALAPPDATA / XDG) and not writing to the installation folder, which is correct for MSIX.

## 6. Technical problems, by priority

### 🔴 Critical
1. **Linux does not start:** caused by `winreg` and by `LOCALAPPDATA` in `SessionHandler`, the two points in the previous section.
2. **`cleanQ` changes the content of queries** ([execute_methods.py:311](src/MyPackages/utils/execute_methods.py#L311)):
   - `\s+ → ' '` also collapses whitespace inside quoted strings: `WHERE x = 'a  b'` becomes `'a b'`.
   - `--.*` deletes whatever follows a `--` inside a quoted string.
   - `split(';')` cuts queries that contain `;` inside a quoted string.

   As a result, queries different from the ones written can be executed, without any warning.

### 🟠 High
3. **The same pyodbc connection is shared across threads.** It is used at the same time by `AsyncExecute`, `AsynTree` and the interface thread (`describeOfTree`, `runAssist`, `updateTables`), and pyodbc does not guarantee safety in that case (`threadsafety=1`). In addition, the automatic reconnection every ~30 minutes and the DSN change replace `self.conn` **without closing the previous one**, so open connections accumulate.
4. **SQL queries block the interface.** `describeOfTree`, `runAssist` (DESCRIBE) and `MyTreeView.updateTables` run SQL on the main thread. `reportLog` also does `time.sleep(0.5)` on that thread.
5. **`AsyncEditor` modifies the editor document from another thread.** It calls `QTextBlock.setUserData` on the `QTextDocument`, which is not thread-safe, so it can cause random crashes.
6. **`AsynTree` error handling is broken.** It uses `self.i18nNes`, which does not exist in that class, touches `lbl_status` from the thread and emits `None` on a signal typed as `dict`. If `SHOW DATABASES` fails, the thread raises an exception and the interface is never notified.
7. **When the version changes, all user Settings are overwritten** ([Luck.py:166-179](src/Luck.py#L166-L179)). The chosen DSN, theme, fonts, shortcuts and custom templates are lost.
8. **Insecure updater:** it downloads `assets[0]` without verifying a signature or checksum (`checksum:` is empty) and extracts it with `extractall` into the working folder, leaving it exposed to a zip with malicious paths. The final extraction step is pending.

### 🟡 Medium
9. **Application shutdown:** `closeEvent` calls `quit()` on QThreads that have their own `run()`, which does not stop them. If a query is running, Qt may abort with the error "QThread destroyed while running". `deleteLater` is written without parentheses in two places, so it does nothing.
10. **`finished` signal replaced:** `AsyncExecute` defines its own `finished = pyqtSignal(str)`, which hides the original `QThread.finished` signal.
11. **Sessions in pickle:** `pickle.load(open(...))` does not close the file, and pickle executes code if the file were tampered with. The risk is low because the file is local, but it is fragile across versions.
12. **The `Luck-Debug.log` log grows without limit:** `RotatingFileHandler` is imported but not used.
13. **The `--silent` mode does nothing** and returns `None`.
14. **Outdated tests:**
    - `MainWindow()` is called without the arguments it now requires.
    - They expect an `onScreenChanged` that no longer exists.
    - They use `Qt.LeftButton`, which in PyQt6 is `Qt.MouseButton.LeftButton`.
    - Building `MainWindow` would touch the user's real configuration and try to connect.

### 🟢 Low
15. **`objectName` without parentheses as the `tabInfo` key:** the function is used instead of the name. It works by accident, because that reference identifies each widget, but it is confusing.
16. **`tabInfoTemplate.copy()` is a shallow copy**, and `tabInfo` and other dictionaries are class attributes, shared between instances.
17. **Hidden message (`disguiseFrame`):** it writes to `%TEMP%/Luck/`, a folder nobody creates, so on a fresh system it fails when opening the file. It decrypts with an AES key written in the code; it only serves to hide the message and protects nothing.
18. **`UploadDBWidget`:** passes a `CssHandler` object to `setStyleSheet` (`TypeError`), calls `self.quit()` on a `QMainWindow` and redirects `sys.stdout` globally from a thread. It is disabled in the menu.
19. **`MyTitleBar.nativeEvent`:** compares `eventType` with a `str` when PyQt6 delivers `bytes`, so that code never runs.
20. **Possible shortcut inversion:** `actionNextTab` uses the `pt` key (Ctrl+PgUp) and `actionPreviousTab` uses `nt`. The intent needs to be confirmed.
21. **Silenced errors:** several `except: return` / `None` without logging, for example in `toFile` when opening the file, `changeFetch` and `runAssist`.

## 7. Strengths

- SQL execution, the connection and the tree run in threads and communicate with the interface through signals.
- Paths with `pathlib` at startup and user data outside the installation folder, which is correct for MSIX.
- Configuration, languages, themes and shortcuts are in YAML, with no hard-coded text in the code.
- Polars as the internal data format, with `fetch+1` to detect truncated results.
- Docstrings in most classes and a fairly consistent camelCase convention.

## 8. Improvement opportunities (proposals only)

1. **Linux compatibility:**
   - Import `winreg` and `ctypes.wintypes` only on Windows.
   - Make `SessionHandler` receive `UserDataDir` instead of computing its own path.
   - Fix the test path.
2. **Query preparation:** use an SQL splitter and cleaner that respect quoted strings.
3. **Connections:** a single owner of the connection, one cursor or connection per thread, close the previous one on reconnect, and move the DESCRIBE queries to a thread.
4. **`AsyncEditor`:** compute in the thread, but apply `setUserData` on the interface thread.
5. **Update Settings without losing the user's data:** merge the new YAML files with the existing ones instead of overwriting them.
6. **Updater:** verify the checksum or signature, extract safely, and do not depend on `cmd` or on `python` being on the PATH.
7. **Dependencies:** split `requirements` into runtime, development and build, and pin tested versions.
8. **Tests:** rewrite them with `pytest-qt` and data isolated in a temporary folder.
9. **Frameless window:** use `startSystemMove`/`startSystemResize`.
10. **Tray and log:** check `isSystemTrayAvailable()` and use log rotation.

## 9. Scope of the review

- **Fully reviewed:**
  - `Luck.py` (both), `Update.py`, `MainWindow`, `MySplashScreen`.
  - `YamlHandler`, `JsonHandler`, `CssHandler`, `SessionHandler`, `Updater`.
  - `AsyncConnectionManager`, `AsyncExecute`, `AsynTree`, `AsyncEditor`, `UploadDBWidget`.
  - `utils/`: `execute_methods`, `window_methods`, `ecosystem_methods`, `polars_methods`, `results_table_methods`, `ai_methods`.
  - Settings (YAML), `requirements.txt`, `.gitignore`, test.
- **Partially reviewed:** `MyTitleBar`, `MyTreeView`, `MyResultTable`, `MyPlainTextEdit`, `plain_text_edit_methods`, `tabs_methods`, `create_menus` and `set_shortcuts`. I read the structure and the I/O, SQL and threading parts.
- **Pending:**
  - `MySyntaxHighlighter`, `MyParamsManager`, `MyTooltip`, `MySearchWidget`, `AboutWidget`, `MyLineNumberArea`.
  - The `.ui` files, the CSS and profiles, the full i18n texts and `docs/`.
- **Not run:**
  - Tests: they build the real window on top of the user's configuration and are also outdated.
  - The application.
  - No tests on Linux. The `ctypes.wintypes` point remains to be verified there.

If you want, I can finish reviewing the pending modules. I will not make any change until you tell me where to start. My recommendation would be points 1 and 2 of section 6.
