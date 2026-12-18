# LUCK — Development Master Plan (Roadmap)

> **Primary source of LUCK's pending tasks.**
> Every intervention in the project starts from this document and must leave it up to date.
> The detailed history of completed work is kept in the internal development log, which is not published in `main`.

- **Created:** 2026-12-02
- **Basis:** technical audit of 2026-12-02 on branch `dev_1.2.0` (commit `cde5219`), extended by the audit of 2026-12-13 on branch `release/1.3.0` (commit `8e7f036`).
- **Branch names:** the development branch of version 1.2.0, `dev_1.2.0`, was renamed `release/1.2.0` on 2026-12-11; the entries written before keep the old name, and the commits they cite are in that branch.
- **Original reports:**
  - [audits/2026-12-02_audit_part1_architecture.md](audits/2026-12-02_audit_part1_architecture.md) (hereafter **A1**)
  - [audits/2026-12-02_audit_part2_pending_modules.md](audits/2026-12-02_audit_part2_pending_modules.md) (hereafter **A2**)
  - [audits/2026-12-13_audit_part3_evolution.md](audits/2026-12-13_audit_part3_evolution.md) (hereafter **A3**): technical state and product evolution, on branch `release/1.3.0` (commit `8e7f036`); its tasks are LUCK-153 to LUCK-204.
- **Paths:** all paths in this document are relative to the repository root.
- **Line numbers:** in the tasks up to LUCK-152 they refer to commit `cde5219`, and in the tasks of A3 (LUCK-153 to LUCK-204) to commit `8e7f036`; they may shift. Always confirm the symbol (class, method) before modifying.

---

## 1. Conventions

### 1.1 Priorities

| Priority | Meaning |
|---|---|
| 🔴 **P0** | Critical. Prevents using the application on a supported platform, or alters data or queries without warning. |
| 🟠 **P1** | High. Risk of unexpected crashes, loss of data or configuration, incorrect results, or a security risk. |
| 🟡 **P2** | Medium. Limited incorrect behavior, debt that makes verification or maintenance harder, partial compatibility. |
| 🔵 **P3** | Low. Latent bugs, minor inconsistencies, cleanup or optional improvements. |

For tasks of type **Feature** (section 1.2), the priority expresses product value, following the evolution strategy ([AI/LUCK_EVOLUTION_STRATEGY.md](AI/LUCK_EVOLUTION_STRATEGY.md)): 🟠 **P1** a foundation or a high-value refinement of an existing feature, 🟡 **P2** a strategic data-engineering capability, 🔵 **P3** a long-term capability (advanced integrations, automation, AI, editor integration).

### 1.2 Finding type

So that hypotheses are not presented as confirmed bugs, each task states its type:

| Type | Meaning |
|---|---|
| **Confirmed (code reading)** | Defect confirmed by reading the code. **It has not been reproduced by running the application.** |
| **Confirmed (test)** | Defect reproduced by an automated test, kept in the suite as `xfail` (its reason describes the defect, and the task names the test) until it is fixed. |
| **To verify** | Well-founded suspicion that requires a test (execution, another platform) before it is treated as a bug. |
| **Improvement** | Improvement opportunity or technical debt; the current behavior is not necessarily incorrect. |
| **Incomplete feature** | Code marked as pending or connected to a placeholder. |
| **Decision** | Requires a decision from the developer; may not require a code change. |
| **Feature** | New capability proposed by an audit or by the developer; it does not correct a defect. |

### 1.3 Statuses

| Status | Meaning |
|---|---|
| ⬜ **PENDING** | Not started. |
| 🟦 **IN PROGRESS** | Authorized and being implemented. |
| 🟨 **IMPLEMENTED** | Code changed, but the tests in the completion criteria have not yet been run or have not all passed. |
| 🟩 **VERIFIED** | Implemented, with all tests in its criteria run successfully and recorded in the log. |
| 🟥 **BLOCKED** | Cannot move forward (unresolved dependency, missing environment, pending decision). State the reason. |
| ⬛ **DISCARDED** | Only with the developer's explicit authorization, stating the reason. |

A task only becomes **VERIFIED** if the tests were actually run. It is never marked as verified by deduction.

Since 2026-12-13, "the full suite passes on Windows and Linux" in the completion criteria is met with the tiered test runs of `CLAUDE.md` (section 12): the tests of the change; the full suite on Windows when the code, the tests or the dependencies change; the full suite on Linux too when the change depends on the operating system. The CI workflow runs the full suite on both systems for every pull request into `main` (LUCK-205), before each version is integrated.

### 1.4 Dependencies

- **Depends on:** the task must not be started until those tasks are VERIFIED (or IMPLEMENTED, if stated).
- **Related to:** affects the same code or topic; worth keeping in mind, but not blocking.

### 1.5 Phases

From the audit A3 on, related tasks are grouped in phases, marked with a letter in the line "Registered" of each task and in section 5. A phase is an order of work, not a dependency: a task can start when its own dependencies are resolved.

| Phase | Content |
|---|---|
| **A** | Correctness: defects that can give wrong results, lose data or block the application. |
| **B** | Tests as an enabler: measurement, real databases and missing tests that later tasks need. |
| **C** | Responsiveness and robustness of the interface. |
| **D** | Foundations: code that can run and be tested without Qt, documented limits. |
| **E** | Data-engineering capabilities. |
| **F** | Automation and integration with other tools (command line, editors). |
| **G** | AI assistance. |
| **Language** | English source code and consistent names (CLAUDE.md, section 1). |

---

## 2. Task summary

| ID | Name | Category | Type | Priority | Depends on | Status |
|---|---|---|---|---|---|---|
| LUCK-000 | Automated test infrastructure | Quality | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-001 | Mutable class-level state shared in MainWindow | Architecture | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-002 | `objectName` used without calling it as the tab key | Architecture | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-003 | Incomplete features and placeholders | Architecture | Incomplete feature | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-004 | `--silent` mode not implemented | Architecture | Incomplete feature | 🟡 P2 | LUCK-028 | 🟩 VERIFIED |
| LUCK-005 | Silenced exceptions without logging | Quality | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-006 | Debug `print` calls in production code | Quality | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-007 | Outdated and non-isolated tests | Quality | Confirmed (code reading) | 🟡 P2 | LUCK-000 | 🟩 VERIFIED |
| LUCK-008 | Sphinx configuration probably broken | Quality | To verify | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-009 | Language keys used in code that do not exist | Quality | Confirmed (code reading + script) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-010 | Hard-coded `'Clasico'` profile in `lightenFrame` | Quality | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-011 | Ctrl+PgUp shortcut = next tab (reversed convention) | Quality | Decision | 🔵 P3 | — | ⬛ DISCARDED |
| LUCK-012 | `AsyncEditor` modifies the `QTextDocument` from another thread | PyQt6 | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-013 | `AsynTree` error path broken | PyQt6 | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-014 | Incorrect thread shutdown in `closeEvent` | PyQt6 | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-015 | `AsyncExecute` hides the `QThread.finished` signal | PyQt6 | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-016 | `MyLineNumberArea.sizeHint` uses a nonexistent attribute | PyQt6 | Confirmed (code reading), latent | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-017 | `MyTitleBar.nativeEvent` never runs (str vs bytes) | PyQt6 | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-018 | `MyResultTable.cellMenu` replaces the method of the same name | PyQt6 | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-019 | `UploadDBWidget` broken (feature disabled) | PyQt6 | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-020 | Parameters restored in the wrong tab | Interface | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-021 | `MyTooltip` does not escape HTML | Interface | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-022 | Hidden numeric filters (between, top 10, average) | Interface | Confirmed (code reading) | 🟡 P2 | LUCK-032 | 🟩 VERIFIED |
| LUCK-023 | Minor syntax highlighting defects | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-024 | Minor `MyParamsManager` defects | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-025 | Minor `MyTreeView` defects | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-026 | Copy as filter and non-rectangular selection | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-027 | `replaceAll` does not group undo | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-028 | `cleanQ` and `split(';')` alter SQL | SQL | Confirmed (code reading) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-029 | pyodbc connection shared across threads | SQL | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-030 | Reconnection and DSN change do not close the previous connection | SQL | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-031 | SQL queries run on the interface thread | SQL | Confirmed (code reading) | 🟠 P1 | LUCK-029 | 🟩 VERIFIED |
| LUCK-032 | Numeric filters with `Float32` and unvalidated input | SQL / Results | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-033 | Text filters interpret the input as regex | SQL / Results | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-034 | Updater without integrity verification and with unsafe extraction | Security | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-035 | Sessions serialized with `pickle` | Security | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-036 | `SessionHandler` depends on `LOCALAPPDATA` | Files and paths | Confirmed (code reading) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-037 | All user Settings are overwritten when the version changes | Files and paths | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-038 | `Luck-Debug.log` grows without limit | Files and paths | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-039 | `disguiseFrame` writes to a temporary folder that does not exist | Files and paths | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-040 | Updater depends on `cmd` and on `python` being on the PATH | Windows | Confirmed (code reading) | 🟡 P2 | LUCK-034 | 🟩 VERIFIED |
| LUCK-041 | MSIX detection through `APPX_PACKAGE_FAMILY_NAME` | Windows | To verify | 🟡 P2 | — | ⬜ PENDING |
| LUCK-042 | Unconditional `import winreg` prevents startup on Linux | Linux | Confirmed (code reading) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-043 | `import ctypes.wintypes` on Linux | Linux | To verify | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-044 | Validate full startup on Linux | Linux | To verify | 🔴 P0 | LUCK-036, LUCK-042, LUCK-043 | 🟩 VERIFIED |
| LUCK-045 | Moving and resizing the frameless window on Wayland | Linux | To verify | 🟡 P2 | LUCK-044 | 🟩 VERIFIED |
| LUCK-046 | System tray not available on some desktops | Linux | Improvement | 🟡 P2 | LUCK-044 | 🟩 VERIFIED |
| LUCK-047 | Default fonts depend on the operating system: bundle the fonts with LUCK | Linux | Improvement | 🔵 P3 | LUCK-098 ✅ | 🟩 VERIFIED |
| LUCK-048 | Dragging `file:///` text loses the leading `/` on Linux | Linux | Confirmed (code reading) | 🔵 P3 | — | ⬛ DISCARDED |
| LUCK-049 | `time.sleep(0.5)` on the interface thread (`reportLog`) | Performance | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-050 | Cell-by-cell clipboard copy | Performance | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-051 | `requirements.txt` mixes runtime, build and documentation | Dependencies | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-052 | Unpinned dependency versions | Dependencies | Improvement | 🟡 P2 | LUCK-051 | 🟩 VERIFIED |
| LUCK-053 | Declared dependencies with no apparent use | Dependencies | To verify | 🔵 P3 | LUCK-051 | 🟩 VERIFIED |
| LUCK-054 | Undocumented ODBC requirements (Windows and Linux) | Dependencies | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-055 | `PolarsModel` row/column counts ignore the parent index | PyQt6 | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-056 | Malformed debug log call in `CssHandler` | Quality | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-057 | A `--` comment in a selection deletes the rest of the selection | SQL | Confirmed (test) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-058 | Previous/next query navigation ignores quotes | SQL | Confirmed (code reading) | 🔵 P3 | LUCK-028 | 🟩 VERIFIED |
| LUCK-059 | "Run below" drops the last character of the text | SQL | Confirmed (test) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-060 | Running with nothing to execute closes the application | SQL | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-061 | Editing any editor marks the active tab as unsaved | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-062 | `getFullUsername` raises `OSError` on Linux without a terminal | Linux | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-063 | Log closing line is appended to the last entry | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-064 | Opening the downloads folder closes LUCK when the opener fails | Linux | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-065 | Save dialogs do not add the file extension on Linux | Linux | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-066 | "Save as" CSV filters write a different separator than their label | SQL / Results | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-067 | Saving results to Excel closes LUCK on Windows (native crash loading pyarrow) | Windows | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-068 | A name completed with the filter extension overwrites an existing file without warning | Linux | Confirmed (test) | 🟠 P1 | LUCK-065 | 🟩 VERIFIED |
| LUCK-069 | Parenthesis colors remain on a line after its parentheses are deleted | Interface | Confirmed (test) | 🟡 P2 | LUCK-012 | 🟩 VERIFIED |
| LUCK-070 | Text typed while the parentheses are being computed is not processed | Interface | Confirmed (test) | 🟡 P2 | LUCK-012 | 🟩 VERIFIED |
| LUCK-071 | Table assistants are not available in the tree context menu | Interface | Improvement | 🔵 P3 | LUCK-031 | 🟩 VERIFIED |
| LUCK-072 | Restarting LUCK after a language change skips the closing tasks | Interface | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-073 | The update check fails when HTTPS is inspected by an antivirus or a proxy | Security | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-074 | No message when the release page cannot be opened | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-075 | Optional automatic update check, disabled by default | Interface | Improvement | 🔵 P3 | LUCK-073 ✅ | 🟩 VERIFIED |
| LUCK-076 | Connection errors never reach the recorded log | Quality | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-077 | LUCK closes when a query runs after a language change (history columns) | Interface | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-078 | An uncaught exception in a slot closes LUCK silently | PyQt6 | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-079 | `saveSessionHistory(object)` fails with a DataFrame | Quality | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-080 | Restarting the packaged application passes its own path as an argument: LUCK does not reopen after a language change | Interface | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-081 | The process stays alive after an error message shown once the main window is closed | PyQt6 | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-082 | Abandon a running query and keep working with a new connection | SQL | Improvement | 🔵 P3 | LUCK-014 | 🟩 VERIFIED |
| LUCK-083 | Stop execution freezes the interface and a new query undoes the stop | SQL | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-084 | The uncaught exception message raises `SystemError` when the error comes from a signal emitted during the close | PyQt6 | To verify | 🔵 P3 | — | ⬛ DISCARDED |
| LUCK-085 | `AsyncEditor` and `AsyncMetadata` hide the `QThread.finished` signal | PyQt6 | Confirmed (code reading) | 🔵 P3 | — | ⬛ DISCARDED |
| LUCK-086 | Stopping a block of queries whose current query is not cancelled ends the execution with an error and leaves LUCK unable to run queries | SQL | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-087 | The cell tooltip uses a proportional font, so aligned text (the `^` of SQL errors) is not aligned | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-088 | Size limit and number of copies of the debug log configurable by the user and by an administrator | Files and paths | Improvement | 🔵 P3 | LUCK-038 ✅ | 🟨 IMPLEMENTED |
| LUCK-089 | Copying a large selection is slowed down by the Qt selection queries | Performance | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-090 | Docstrings that break the reStructuredText of the Sphinx build | Quality | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-091 | The privacy policy only mentions the Windows Registry for the DSNs | Security | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-092 | A query run in a new tab executes the text of the previous tab | Interface | Confirmed (test) | 🔴 P0 | — | 🟩 VERIFIED |
| LUCK-093 | Damaged or missing style profiles prevent LUCK from starting | Files and paths | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-094 | A damaged settings file prevents LUCK from starting or silently disables features | Files and paths | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-095 | Settings files are not saved atomically | Files and paths | Confirmed (code review) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-096 | `JsonHandler` saves non-atomically and is not used by the application | Quality | Confirmed (code review) | 🔵 P3 | LUCK-095 | 🟩 VERIFIED |
| LUCK-097 | A session tree file with an unexpected shape prevents LUCK from starting | Files and paths | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-098 | Distributed resources are not organized by type and their paths are built in many places | Architecture | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-099 | Legacy `.sqlfluff` settings file that nothing uses | Quality | Confirmed (code review) | 🔵 P3 | LUCK-098 ✅ | 🟩 VERIFIED |
| LUCK-100 | The PyInstaller build is not in the repository and no longer matches the resources layout | Distribution | Confirmed (code review) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-101 | MSIX package and its local test installation built by hand and with an unsafe test certificate | Distribution | Confirmed (code review) | 🟡 P2 | LUCK-100 | ⬜ PENDING |
| LUCK-102 | No development guide: environment, run, Qt Designer, tests, documentation and build | Distribution | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-103 | No distribution format for Linux | Distribution | Decision | 🔵 P3 | LUCK-100 | 🟩 VERIFIED |
| LUCK-104 | No continuous integration: tests and packages are only built by hand | Distribution | Improvement | 🔵 P3 | LUCK-100 | 🟩 VERIFIED |
| LUCK-105 | The Windows build is not code-signed: Smart App Control and corporate policies block it | Distribution | Confirmed (test) | 🟠 P1 | LUCK-100 | ⬜ PENDING |
| LUCK-106 | No portable zip package for Windows, the main distribution channel | Distribution | Improvement | 🟠 P1 | LUCK-100, LUCK-105 | ⬜ PENDING |
| LUCK-107 | Indirect dependency versions are not pinned | Dependencies | Confirmed (test) | 🔵 P3 | LUCK-052 | 🟩 VERIFIED |
| LUCK-108 | The update check shows a connection error when the repository has no release | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-109 | The export and unlink buttons of the title bar have no feature | Interface | Incomplete feature | 🔵 P3 | LUCK-003 | 🟩 VERIFIED |
| LUCK-110 | The windows with the content of a cell stay in memory after they close | Performance | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-111 | Copy the results of a tab to an independent window with a note | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-112 | Unlink the results: code in the main window, results in a second window | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-113 | Parameters listed by the length of their name, then alphabetically | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-114 | The copy and unlinked results windows do not take the style of the main window correctly | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-115 | Pin button in the copy window: on top of LUCK while LUCK is active | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-116 | Closing the unlinked results window does not bring back the split of the main window | Interface | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-117 | The unlinked results window has the buttons of the main window, without its menus | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-118 | The copies of results follow the changes of font, profile and light and dark | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-119 | The LUCK icon of the title bar is not at the center of the window | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-120 | The copy of results fits its size to small results | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-121 | Context menu of the status table: go to the query, stop, abandon and run rows again | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-122 | Sorting a status table by a column raises an error | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-123 | No wiki: structure, languages and publishing of the GitHub wiki | Documentation | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-124 | No user guide | Documentation | Improvement | 🔵 P3 | LUCK-123 | 🟩 VERIFIED |
| LUCK-125 | No guide for other developers beyond the setup guide | Documentation | Improvement | 🔵 P3 | LUCK-123 | 🟩 VERIFIED |
| LUCK-126 | The user guide has no screenshots | Documentation | Improvement | 🔵 P3 | LUCK-124 | 🟩 VERIFIED |
| LUCK-127 | "Open in block" writes the heading of each file in Spanish | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-128 | "Go to line, block" calls the column a block | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-129 | The Sphinx build writes to the user folder, imports every module twice and fails with -W | Documentation | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-130 | The Sphinx reference lacks 17 modules and repeats the functions of utils in MainWindow | Documentation | Confirmed (test) | 🔵 P3 | LUCK-129 | 🟩 VERIFIED |
| LUCK-131 | The Sphinx reference is not connected to the rest of the documentation | Documentation | Improvement | 🔵 P3 | LUCK-130 | 🟩 VERIFIED |
| LUCK-132 | 40 modules have no description, and nothing keeps the docstrings from decreasing | Documentation | Improvement | 🔵 P3 | LUCK-130 | 🟩 VERIFIED |
| LUCK-133 | The Sphinx reference is only built by hand: nobody can read it without building it | Documentation | Decision | 🔵 P3 | LUCK-131 | 🟩 VERIFIED |
| LUCK-134 | About 260 classes and functions have no docstring | Documentation | Improvement | 🔵 P3 | LUCK-132 | 🟩 VERIFIED |
| LUCK-135 | `Updater.checkForUpdate_render` and `server_url` are never used | Quality | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-136 | The search window: Replace opens in another editor's window, and a selection of several lines becomes the text to find | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-137 | Go > Previous block does not wrap: with no block heading before the cursor, nothing is found | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-138 | Ctrl+V in the editor with no text in the clipboard raises an error | Interface | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-139 | Shift+Tab on selected lines removes one space more than a tab | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-140 | The autocompletion list is one key behind: it appears at the fourth letter, filtered by the first three | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-141 | Tab does not complete the word chosen in the autocompletion list: it inserts the spaces of a tab | Interface | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-142 | The session is only saved on a few events: text typed since the last query is lost if LUCK is closed by force | Files and paths | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-143 | The text cursor of the editor stops being drawn after intensive use, while the editor keeps working | Interface | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-144 | The tooltip of a tab never says whether its result is partial or full | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-145 | Dropping several parameter files and not combining them fails | Interface | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-146 | The test of debug `print` calls does not check the entry point `src/Luck.py` | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-147 | Unused Sphinx make files in `docs` build without treating warnings as errors | Documentation | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-148 | The `^` that points to the position of an SQL error is not highlighted in the cell window | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-149 | No backup copy of the editor session in a folder chosen by the user | Files and paths | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-150 | No menu to convert permanently the keywords the editor shows in uppercase | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-151 | The resize cursors of the window edges stay on after the pointer leaves the edge | Interface | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-152 | The GitHub release of a version is made by hand from the artifacts of its workflow run | Distribution | Improvement | 🔵 P3 | LUCK-104 | 🟨 IMPLEMENTED |
| LUCK-153 | Changing the DSN while a connection is being opened can leave the queries on the previous database | SQL | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-154 | The query thread may never report its end, and it writes the tab data of the interface | PyQt6 | Confirmed (code reading) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-155 | A tab whose title starts with "Log" cannot be closed and is not saved in the session | Interface | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-156 | Optimizer hints written as comments are removed before the query runs | SQL | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-157 | Saving a script writes over the file directly | Files and paths | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-158 | Closed tabs are never freed | Performance | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-159 | The silent mode runs statements with parameters that have no value | SQL | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-160 | CSV and Excel exports are written on the interface thread | Performance | Confirmed (code reading) | 🟡 P2 | LUCK-171 | 🟩 VERIFIED |
| LUCK-161 | The update check can pick the wrong release and fails on pre-release tags | Security | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-162 | A session file with a malformed version stops LUCK at start | Files and paths | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-163 | A full garbage collection runs before every query of a block | Performance | Confirmed (code reading) | 🔵 P3 | LUCK-171 | 🟩 VERIFIED |
| LUCK-164 | The schema tree only works with Impala and Hive | Data engineering | Confirmed (code reading) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-165 | The assistants, templates and default DSN belong to one organization: an optional profile | Data engineering | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-166 | The limits of the SQL splitter and of the parameter substitution are not documented | Documentation | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-167 | The silent mode and the SQL helpers depend on the Qt widget stack | Architecture | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-168 | The test runs measure no coverage and have no protection against hangs | Quality | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-169 | No test runs against a real ODBC database | Quality | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-170 | Missing direct tests: parameters, versions and dialect cases of the splitter | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-171 | No performance baseline before optimizing | Quality | Improvement | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-172 | A metadata test may be flaky on slow machines | Quality | To verify | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-173 | Painting the results table does work for roles and rows that do not need it | Performance | Confirmed (code reading) | 🟡 P2 | LUCK-171 | 🟩 VERIFIED |
| LUCK-174 | The editor processes the whole document on almost every pause while typing | Performance | Confirmed (code reading) | 🟡 P2 | LUCK-171 | 🟩 VERIFIED |
| LUCK-175 | The tree search filters on every keystroke | Performance | Confirmed (code reading) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-176 | The conversion of the rows to a DataFrame is done in Python and guesses the column types | Performance | Confirmed (test) | 🟡 P2 | LUCK-171 | 🟩 VERIFIED |
| LUCK-177 | The syntax highlighter runs more regular expressions than needed per line | Performance | Confirmed (code reading) | 🔵 P3 | LUCK-171 | 🟩 VERIFIED |
| LUCK-178 | Excel exports go through pandas, which also makes pandas and pyarrow load at start | Dependencies | Confirmed (test) | 🔵 P3 | — | 🟨 IMPLEMENTED |
| LUCK-179 | The window and the silent mode run the statements with two different loops | Architecture | Improvement | 🔵 P3 | LUCK-167 | 🟩 VERIFIED |
| LUCK-180 | Widgets can only be built with a full `MainWindow` | Architecture | Improvement | 🔵 P3 | LUCK-179 | 🟩 VERIFIED |
| LUCK-181 | Five comments in Spanish in the source code | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-182 | Internal identifiers with typos: `manuTemplates`, `actionAnalize`, `actionFluffAnalize` | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-183 | Identifiers in Spanish or with typos used outside their module, renamed with compatibility aliases | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-184 | The style profile names are shown in Spanish in every language | Interface | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-185 | Autocompletion with the names of the tables and columns | Data engineering | Feature | 🟡 P2 | LUCK-164 | 🟩 VERIFIED |
| LUCK-186 | A richer, searchable query history | Data engineering | Feature | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-187 | Profile a result: nulls, distinct values, ranges and the most frequent values | Data engineering | Feature | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-188 | Export results to Parquet and NDJSON | Data engineering | Feature | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-189 | Data-quality assertions in a block of queries | Data engineering | Feature | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-190 | Optional typed parameters with default values | Data engineering | Feature | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-191 | Compare two results | Data engineering | Feature | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-192 | View the execution plan of a query | Data engineering | Feature | 🔵 P3 | LUCK-164 | 🟩 VERIFIED |
| LUCK-193 | SQL over the results and local files | Data engineering | Feature | 🔵 P3 | LUCK-179 | 🟩 VERIFIED |
| LUCK-194 | One data source per tab | Data engineering | Feature | 🔵 P3 | LUCK-153, LUCK-179 | ⬜ PENDING |
| LUCK-195 | Copy data from one database to another | Data engineering | Feature | 🔵 P3 | LUCK-179, LUCK-194 | ⬜ PENDING |
| LUCK-196 | The silent mode has no machine-readable output, ignores the parameter files and cannot list data sources | Integration | Feature | 🔵 P3 | LUCK-159 | 🟩 VERIFIED |
| LUCK-197 | The Windows build has no console, so the command line writes nothing | Integration | Feature | 🔵 P3 | LUCK-196 | ⬜ PENDING |
| LUCK-198 | A Visual Studio Code extension that runs SQL files through LUCK | Integration | Feature | 🔵 P3 | LUCK-196, LUCK-197 | ⬜ PENDING |
| LUCK-199 | Open a file in the running LUCK | Integration | Feature | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-200 | A local service for editors (deferred) | Integration | Decision | 🔵 P3 | LUCK-179, LUCK-196 | ⬜ PENDING |
| LUCK-201 | Review a query with deterministic rules before it runs | AI | Feature | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-202 | The administrator policy only accepts whole numbers | AI | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-203 | Optional AI assistance: explain a query and diagnose an error | AI | Feature | 🔵 P3 | LUCK-202 | ⬜ PENDING |
| LUCK-204 | AI assistance with the schema as context | AI | Feature | 🔵 P3 | LUCK-164, LUCK-203 | ⬜ PENDING |
| LUCK-205 | The CI workflow runs for every push to any branch, and twice while a pull request is open | Distribution | Improvement | 🔵 P3 | — | 🟨 IMPLEMENTED |
| LUCK-206 | Opening a connection has no time limit, and an administrator cannot set one | SQL | Improvement | 🔵 P3 | — | 🟨 IMPLEMENTED |
| LUCK-207 | A script saved with a UTF-8 BOM sends the BOM to the database | SQL | Confirmed (test) | 🟡 P2 | — | 🟩 VERIFIED |
| LUCK-208 | No test detects invalid escape sequences in the code | Quality | Improvement | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-209 | A CSV opened in Excel runs the texts that start with `=` as formulas | Security | Recommendation | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-210 | Remove the deprecated aliases of the renamed names | Quality | Improvement | 🔵 P3 | LUCK-183 | ⬜ PENDING |
| LUCK-211 | The schema tree of file data sources (Access, Excel) | Data engineering | Improvement | 🔵 P3 | LUCK-164 | 🟩 VERIFIED |
| LUCK-212 | The test that the documentation build does not write to the user folder failed once | Quality | To verify | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-213 | Without pandas, Windows has no time zone data: dates with a time zone break the Excel export and the results table | Dependencies | Confirmed (test) | 🟠 P1 | — | 🟩 VERIFIED |
| LUCK-214 | A test of the profile window fails during any minute :25 | Quality | Confirmed (test) | 🔵 P3 | — | 🟩 VERIFIED |
| LUCK-215 | The SQL editor can only be built with a full `MainWindow` | Architecture | Improvement | 🔵 P3 | LUCK-180 | 🟩 VERIFIED |

**Totals**

| Priority | ⬜ Pending | 🟨 Implemented | 🟩 Verified | ⬛ Discarded | Verified / total |
|---|---|---|---|---|---|
| 🔴 P0 | 0 | 0 | 8 | 0 | 8/8 |
| 🟠 P1 | 2 | 0 | 26 | 0 | 26/28 |
| 🟡 P2 | 2 | 0 | 55 | 0 | 55/57 |
| 🔵 P3 | 8 | 5 | 106 | 4 | 106/119 |
| **Total** | **12** | **5** | **195** | **4** | **195/212** |

Discarded tasks are not counted in "Verified / total".

---

## 3. Tasks by category

### 3.1 Architecture and project structure

#### LUCK-001 — Mutable class-level state shared in MainWindow
- **Type:** Improvement (latent risk) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Problem:** `tabInfo`, `dict_languages`, `dict_profiles`, `dict_themeSheets`, `dict_styleSheets`, `dict_styledSheets`, `dict_paths` and `dict_MySearchWidget` are **class** attributes, shared between instances. In addition, `tabInfoTemplate.copy()` is a shallow copy: the template's mutable values (`dict_paramsEtl: {}`, `result_data: {}`) are the same object in every tab until they are reassigned. It works today because there is only one `MainWindow` per process and the values are reassigned, but it is fragile.
- **Evidence:** `src/MyPackages/MainWindow.py` (class attributes, approx. lines 136-175); `src/MyPackages/utils/plain_text_edit_methods.py` → `newScriptTab` (`self.tabInfoTemplate.copy()`); `src/MyPackages/SessionHandler.py` → `saveSession`. Source: A1 §6 point 16.
- **Recommended solution:** initialize the mutable dictionaries in `__init__` (instance attributes) and use `copy.deepcopy` (or build the dictionary) for each new tab, without changing the names or the shape of the dictionary.
- **Dependencies:** related to LUCK-002 and LUCK-007.
- **Confirmed while implementing (2026-12-07):** with the class attributes, a second `MainWindow` built in the same process (as the tests do) failed while restoring the session of the first one: it walked the class-level `tabInfo`, which still held the tabs of the first window, so it had more tabs than the saved session and raised `TypeError: 'NoneType' object is not subscriptable` (`MainWindow.__init__`, session restore). And `result_data` was the same dictionary in every new tab and in the template: a change made through one tab changed the template. LUCK runs one window per process (`restartApp` starts a new process), so the application itself was not affected.
- **Implementation (2026-12-07, branch `fix/LUCK-001-instance-state`):** authorized by the developer, one task at a time with LUCK-097 and LUCK-090.
  - `MainWindow`: `tabInfo`, `current_paramsEtl`, `current_result`, `dict_MySearchWidget`, `dict_languages`, `dict_profiles`, `dict_themeSheets`, `dict_styleSheets`, `dict_styledSheets` and `dict_paths` are no longer defined on the class; they are created empty at the start of `__init__`, right after `super().__init__()`, with the same names and shapes (`dict_profiles` was already replaced by an instance dictionary since LUCK-093). The immutable class defaults (`current_tabName`, `lgg`, flags and others) are kept.
  - New `MainWindow.newTabInfo()`, which returns `copy.deepcopy(tabInfoTemplate)`; `newScriptTab` uses it instead of the shallow `tabInfoTemplate.copy()`.
  - Not changed: the shallow copy of the template in `SessionHandler.saveSession`, because it is only a dictionary of the saved values and every mutable value of it is replaced by the value of the tab.
- **Completion criteria:**
  - The mutable dictionaries are instance attributes. ✅ (2026-12-07: new `tests/gui/test_instanceState.py`: the 10 dictionaries are not in `vars(MainWindow)`.)
  - Two new tabs do not share mutable objects from the template (automated test). ✅ (2026-12-07, same file: two new tabs have their own `dict_paramsEtl` and `result_data`, different from the template's; a change made through a tab does not change the template; two windows built one after the other share none of the 10 dictionaries, and the second one does not see the tabs of the first one. The 13 tests fail before the change. Full suite: Windows 669 passed, 3 skipped; Linux 670 passed, 2 skipped. 8 starts of the real LUCK, offscreen, in a temporary `LOCALAPPDATA`: all of them opened the main window.)
  - Opening, editing, saving and restoring a session still work (manual test recorded). ✅ (2026-12-07, LUCK started from the branch with a temporary user folder and the test DSN `dsn_impala`; confirmed by the developer. On Windows and on Linux (WSL2, X11), three tabs were created: one query on `default.luck_dogs`, run; one on `default.luck_owners` with the parameter `{p1} = 1`, run; and one on `default.luck_visits`, not run. After closing, `session.json` held each tab with its own text, parameters and result file; after opening LUCK again, each tab showed its own text, parameters and result, and a new tab started empty. Every run ended with exit code 0 and without errors in the debug log.)

#### LUCK-002 — `objectName` used without calling it as the tab key
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows)
- **Problem:** `widget.objectName` (the method, without parentheses) is used as the key of `tabInfo` and `dict_MySearchWidget`. It works by accident, because the bound method identifies each widget, but it is confusing and fragile.
- **Evidence:** `MainWindow.bindCurrentTab`; `SessionHandler.saveSession`; `tabs_methods.closeTab`, `savingChanges`, `savingChangesP`; `plain_text_edit_methods.newScriptTab`, `searchText`, `findSearched`, `replaceOne`, `replaceAll`, `closeMySearchWidget`; `window_methods.createCustomCloseButton`, `onTabCloseClicked`, `updateTabTooltips`, `updateTabIcons`; `execute_methods.runTemplate`; `MyParamsManager.actionPaste`, `actionDelAll`; `MyPlainTextEdit.onTextChanged`. Source: A1 §6 point 15.
- **Recommended solution:** assign an explicit, stable identifier to each tab (for example, `setObjectName` with a counter) and use `objectName()` everywhere, consistently and in a single intervention.
- **Dependencies:** related to LUCK-001 and LUCK-020.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):**
  - `plain_text_edit_methods.newScriptTab` names each script tab `scriptTab<n>` and its editor `scriptEditor<n>`, with `num_Stab`, which only grows, so a name is never reused after a close. `ecosystem_methods.ecosystemTab` names its tab `ecosystemTab` (it has no entry in `tabInfo`).
  - Every key of `tabInfo` and `dict_MySearchWidget` is `objectName()` (25 places): `MainWindow.bindCurrentTab`, `SessionHandler.saveSession`, `MyParamsManager.actionPaste` and `actionDelAll`, `tabs_methods`, `plain_text_edit_methods`, `window_methods` and `execute_methods.runTemplate`. `MyPlainTextEdit.onTextChanged`, listed in the evidence, no longer uses it.
  - Tests that used the uncalled method as a key now call it (`test_instanceState`, `test_newScriptTab`, `test_paramsManagerMenu`, `test_replaceAll`, `test_unsavedTabMark`, `test_SessionHandler`). In `test_instanceState`, two windows may now have the same key (each counts its own tabs): the test checks that they do not share tab data.
- **Completion criteria:**
  - No reference to an uncalled `.objectName` used as a key. ✅ (2026-12-10, search of `src`)
  - Tabs, search, close with warning, saving and session restore verified manually. ✅ (2026-12-10, Windows, case 4 of the batch: two tabs with their own results and their own search, a tab saved to a file, the close with warning (Cancel keeps the tab, Don't save closes it), a new tab after a close, and the session restored with the text and names of the tabs; confirmed by the developer, "El caso 4 funcionó"; no error in the log)
  - Automated test that creates, closes and looks up tabs by key. ✅ (2026-12-10, `tests/gui/test_tabKeys.py` with the real MainWindow, Windows and Linux)

#### LUCK-003 — Incomplete features and placeholders
- **Type:** Incomplete feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Problem:** there are visible or importable pieces without functionality:
  - `src/MyPackages/SQLAnalyzer.py` is empty (its import is commented out).
  - `src/MyPackages/utils/ai_methods.py` is practically empty; the AI menu has actions created but not connected, and `bt_ai` is disabled.
  - `MyTitleBar`: `bt_export` and `bt_unlink` are connected to `print` (features planned for 1.2.0).
  - `window_methods.disguisiFrame` is marked `#PENDING` and does nothing (it is called in `MainWindow.__init__`).
- **Evidence:** the files cited; `create_menus.createPMenu` ("AI Menu Actions" section); `MyTitleBar.creatingBottons`. Source: A1 §2, A2 §1.
- **Recommended solution:** decide for each piece whether it is implemented (in its own new task) or hidden until ready. Do not remove code without authorization.
- **Dependencies:** none.
- **Decisions of the developer (2026-12-10), per piece:**
  - `bt_export` and `bt_unlink`: hidden and no longer connected to `print`; their code, icons, tooltips and shortcuts are kept. Their features are a new task, LUCK-109.
  - AI: the `bt_ai` button is hidden; the AI menu, its two actions and `ai_methods.py` are kept for the future.
  - `SQLAnalyzer.py`: removed, together with its commented import in `MyPackages/__init__.py`, the comment in the imports of `MainWindow.py` and its entry in `docs/source/src.MyPackages.rst`.
  - `disguisiFrame`: the empty function, its binding to `MainWindow` and its two calls are removed. `disguiseFrame`, which works, is not changed.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):** `MyTitleBar.py`, `MainWindow.py`, `window_methods.py`, `MyPackages/__init__.py`, `docs/source/src.MyPackages.rst`; `SQLAnalyzer.py` removed.
- **Completion criteria:**
  - Decision per piece recorded in the log. ✅ (2026-12-10)
  - No visible button connected to `print`. ✅ (2026-12-10, `tests/gui/test_placeholders.py`: both buttons hidden, with no receiver)
  - The interface still starts without errors. ✅ in the tests with the real MainWindow (2026-12-10, Windows and Linux); manual start ✅ (2026-12-10: LUCK started on Windows and Linux in every manual case of the batch; on Windows, case 4, the title bar shows neither the AI button nor the export and unlink buttons, and the other buttons work as before; confirmed by the developer).

#### LUCK-004 — `--silent` mode not implemented
- **Type:** Incomplete feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-10: completion criteria run on Windows and Linux; confirmed by the developer)
- **Problem:** `runSilent` reads the `.sql` file but does not run it (code commented out as `#PENDING`) and returns `None`. The CLI advertises a feature that does not exist.
- **Evidence:** `src/Luck.py` → `parseArguments`, `main`, `runSilent`. Source: A1 §3 step 2 and §6 point 13.
- **Recommended solution:** define the expected behavior (connection, `--params` parameters as JSON, output and return code) and reuse the SQL preprocessing fixed in LUCK-028, without depending on the graphical interface. Until it exists, state it clearly in the help or exit with a non-zero code.
- **Dependencies:** depends on LUCK-028. Related to LUCK-029 and LUCK-054.
- **Completion criteria:**
  - Behavior agreed and documented. ✅ (2026-12-10: decisions below; `docs/DEVELOPMENT.md`, section 4, "Silent mode"; `--help`)
  - Real console run recorded (success, SQL error, nonexistent file) with its exit codes. ✅ (2026-12-10, below)
  - Tested on Windows; on Linux after LUCK-044. ✅ (2026-12-10, from the source code on both; LUCK-044 is verified)
- **Developer decisions (2026-12-10):**
  - `--dsn` is required: the file runs on the DSN of the command line, not on the default DSN of the session.
  - The rows of the queries that return them are saved as CSV files with the new option `--output <folder>`; without it, they are discarded.
  - The new option `--log <file>` appends the log of each query to that file; without it, the run is only in the debug log of LUCK.
- **Implementation (2026-12-10, branch `feat/LUCK-004-silent-mode`):**
  - New `src/MyPackages/SilentRun.py`, without Qt objects (no window or display needed): `parseParams` (`--params` as a JSON object; the key `year` or `{year}` replaces `{year}`), `readStatements` (`cleanQ` and `splitSqlStatements` of LUCK-028), `missingParams`, `readLabels` (labels of the query log in the language of the user's session, English when it cannot be read), `say` (console output, skipped when there is no console), `runSilent` and `runStatements`. The statements run in order on `pyodbc.connect('DSN=...', autocommit=True)` and the run stops at the first one that fails, as in the window. A parameter without a value is left as written, as in the window, with a warning. With `--output`, each query that returns rows is saved as `<file name>-<number>.csv` with the separator of the window's direct export (`;` where the decimal point is a comma); the folder is created when missing. With `--log`, each query gets the entry of the query log recorded from the window (type "Silent mode"), with its parameters replaced. Each query is also written to the debug log, without its text, and to the console. Ctrl+C cancels the running query.
  - Exit codes: 0 executed; 1 a statement failed or its rows could not be saved; 2 invalid arguments, file, parameters, output folder or log file; 3 the DSN could not be connected; 130 stopped with Ctrl+C.
  - `src/Luck.py`: new options `--dsn`, `-o`/`--output` and `-l`/`--log`; `--silent` requires `--path` and `--dsn`; `--params` must be a JSON object, `--output` a folder and `--log` a file; the silent options without `--silent` are an error. `runSilent(args)` prepares the debug log and the user's settings as a normal start does (a damaged settings file restored is logged) and returns the exit code, which `main` passes to `sys.exit`. The old `runSilent`, which read the file and did nothing, is replaced. `main` gives the Windows build, which has no console, empty streams, so the messages of the command line are discarded instead of failing.
  - Shared with the window (no change of behavior): `applyParams`, `rowsToFrame` and `formatLogEntry` in `AsyncExecute.py`, used by `AsyncExecute`; `defaultCsvSeparator` in `execute_methods.py`, used by `toFile`.
  - Text `execution.msgs.msgS` ("Silent mode" / "Modo silencioso"). `docs/DEVELOPMENT.md`: the options and a "Silent mode" section (example, behavior, exit codes, how to read the exit code of the Windows build).
  - Tests: new `tests/unit/test_silentRun.py` (35 tests). `test_noDebugPrints.py` allows only the console output of the silent mode (`SilentRun.say`), with a test of that exception; `test_developmentGuide.py` reads options documented without a short form (`--dsn`).
- **Console runs (2026-12-10, from the source code, each with an empty temporary user folder; only SELECT statements):**
  - Windows, DSN `dsn_impala` (test VM): success with `--params`, `--output` and `--log` → code 0, two CSV files (`1;"a;b"` and `2026`), two log entries; SQL error (missing table, second of three statements) → code 1, the third did not run, the Impala error in the console, `--log` and the debug log; nonexistent file → code 2; nonexistent DSN → code 3.
  - Linux (WSL), DSN `LUCK_TEST` (SQLite, fictitious data): the same four cases → codes 0, 1, 2 and 3; the CSV files with `,` as separator; the log with the query with its parameters replaced (`SELECT 2026 AS y`).
  - The Windows build (LUCK-100) was not run: Smart App Control blocks it on the development machine (LUCK-105). Its exit code is read with `start /wait` or `Start-Process -Wait -PassThru`.
- **Full suite:** Windows 1107 passed, 1 skipped; Linux 1106 passed, 2 skipped (2026-12-10).

#### LUCK-098 — Distributed resources are not organized by type and their paths are built in many places
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Registered (2026-12-07):** at the developer's request, because LUCK-047 adds new kinds of resources (fonts and their licenses).
- **Problem:**
  - The files distributed with LUCK that are not code are spread out:
    - `src/Guis/` holds the `.ui` files and `About.html`.
    - `src/Guis/Resources/` mixes 46 interface icons (`.png`), the four application icons (`.ico`) and the Flaticon license (`0-license-84186104.pdf`, "Free License (with attribution)"). No code refers to the PDF; the attribution is in `About.html` and `README.md`.
    - `src/Styles/`, `src/i18n/`, `src/Settings/` and `src/Examples.sql` are at the top of `src`.
  - The paths are built by hand in many places:
    - `MainWindow.__init__` (`guisPath`, `i18nPath`, `stylesPath`, the `resourcesPath` value passed to the CSS) and about 25 more references in `MainWindow`.
    - `AboutWidget`, `MySearchWidget`, `MySplashScreen`, `MyTitleBar`, `MyTooltip`, `MyTreeView`, `UploadDBWidget` and `Luck.py` (`baseDir / 'Settings'`).
    - The `.ui` files refer to `Resources/<file>.png`, relative to their own folder (16 references).
    - The CSS themes use `--app:resourcesPath`.
  - Without an agreed place for each kind of file, each new kind ends up in the same folder.
  - The folder names mix upper and lower case (`Guis`, `Resources`, `Styles`, `Settings`, `i18n`), which is easy to get wrong on Linux, where paths are case-sensitive.
- **Evidence:** `src/Luck.py` (`baseDir`, approx. lines 36 and 358); `src/MyPackages/MainWindow.py` (approx. lines 290–348); `src/Guis/*.ui`; `src/Styles/themes/dark.css` (approx. line 35); 16 test files under `tests/` and `docs/source/conf.py` refer to these folders (code review, 2026-12-07).
- **Agreed layout (2026-12-07, chosen by the developer):** the layout most used in Python desktop applications keeps every distributed non-code file in one `resources` folder inside the package, with one subfolder per kind of file and lowercase names:
  ```
  src/
    resources/
      ui/          .ui files and About.html
      icons/       interface icons (.png)
        app/       application icons (.ico and icon.png)
      images/      other images, only if needed
      fonts/       one folder per family, each with its OFL.txt (LUCK-047)
      licenses/    third-party licenses (the Flaticon PDF) and a THIRD_PARTY_NOTICES.md
      styles/      themes, profiles and widgets
      i18n/        translations
      settings/    distributed default settings
      examples/    example SQL files (Examples.sql), added on 2026-12-07
  ```
  - One module builds every path from `baseDir` (name to be agreed, for example `MyPackages/utils/path_methods.py`), and every class uses it instead of building paths by hand.
  - Qt compiled resources (`.qrc`) are not used: PyQt6 no longer includes `pyrcc`, and the files must stay readable from the packaged builds.
  - Decision (2026-12-07): `styles`, `i18n` and `settings` also move, so one single rule applies to every distributed file (the developer accepted the recommendation; the other option was to move only the contents of `src/Guis/`). The name of the paths module is still to be agreed.
  - Only the distributed tree moves. The names of the user data folders (for example `Settings` and `Sessions` under the user folder) do not change, so existing user data keeps working.
- **Risks:**
  - The packaged builds (PyInstaller data files, MSIX, Linux package) must be updated in the same change.
  - The relative paths of the `.ui` files and the `resourcesPath` value of the CSS must follow the new tree.
  - The updater (LUCK-034) may leave the old folders in an installation updated in place; to be checked. Checked on 2026-12-07: the updater no longer downloads or extracts files (it only opens the release page), so it cannot leave old folders.
- **Dependencies:** none. LUCK-047 depends on it (location of the fonts folder). Related to LUCK-034 (updater) and LUCK-067 (packaged build).
- **Implementation (2026-12-07, branch `refactor/LUCK-098-resources-layout`):** authorized by the developer.
  - New `src/MyPackages/AppPaths.py`: the class `AppPaths(baseDir)` is the only place that knows the layout. It holds `resourcesDir`, `uiDir`, `iconsDir`, `appIconsDir`, `imagesDir`, `licensesDir`, `stylesDir`, `themesDir`, `profilesDir`, `widgetsDir`, `i18nDir` and `settingsDir`. The name follows the convention of `MyPackages` (one module per class). `fontsDir` is left to LUCK-047, which creates that folder.
  - The files were moved with `git mv`, so their history is kept: the `.ui` files and `About.html` to `resources/ui/`; the application icons (`icon0`–`icon3.ico`, `icon.png`) to `resources/icons/app/`; `start.png` (splash screen) to `resources/images/`; the other 41 images to `resources/icons/`; the Flaticon PDF to `resources/licenses/`; `Styles`, `i18n` and `Settings` to `resources/styles`, `resources/i18n` and `resources/settings`. No file was renamed or removed; `close-tab0.png`, `close-tab4.png` and `paw.png` are not used by the code and were moved as they are.
  - `MainWindow` creates `self.paths = AppPaths(baseDir)`, which replaces `guisPath`, `i18nPath` and `stylesPath`; `AboutWidget`, `MySearchWidget`, `MyTitleBar`, `MyTooltip`, `MyTreeView` and `UploadDBWidget` use `parent.paths`. `MySplashScreen` and `Luck.py` (`setApplicationId`, `prepareEnvironment`) build their own `AppPaths(baseDir)`; `prepareEnvironment` still reads `baseDir` when it runs, so the tests that replace it keep working. The `resourcesPath` value of the CSS now points to `resources/icons`.
  - The `.ui` files refer to `../icons/<file>`: `uic` reads them relative to the folder of the `.ui` file.
  - New `resources/licenses/THIRD_PARTY_NOTICES.md` (Flaticon source, license, authors and files). `README.md` (logo path and a pointer to the licenses folder), `docs/source/conf.py` (version file through `AppPaths`) and `docs/source/src.MyPackages.rst` (new module) were updated.
  - The user data folders (`Settings`, `Sessions`, `Logs` under the user folder) did not change.
  - Not moved at first: `src/Examples.sql`, which the code does not use and which was not part of the agreed layout. Follow-up (2026-12-07, branch `refactor/LUCK-098-examples-file`): the developer decided to move it ("src/Examples.sql pasa a resources"); it is now `resources/examples/Examples.sql`, `AppPaths` has `examplesDir`, and `tests/unit/test_AppPaths.py` checks that `src/Examples.sql` is gone (13 tests). Full suite: Windows 682 passed, 3 skipped; Linux 683 passed, 2 skipped.
  - Not in the repository: the build configuration of the packaged versions (PyInstaller, MSIX). It must copy `src/resources` as `resources` next to the executable instead of `Guis`, `Styles`, `i18n` and `Settings`.
- **Completion criteria:**
  - Layout agreed with the developer and documented. ✅ (2026-12-07)
  - No path to a distributed resource is built outside the paths module (code search). ✅ (2026-12-07: checked by a test that searches the source files)
  - Test: every file named by the code, the `.ui` files and the CSS exists in the new tree. ✅ (2026-12-07: new `tests/unit/test_AppPaths.py`, 12 tests. It found that `MyTitleBar` looked for `icon.png` in `icons/` after the icon had moved to `icons/app/`; fixed before the commit.)
  - Real start on Windows and on Linux (WSL), with an empty user folder and with an existing one; the icons, the About window and the styles show as before. ✅ (2026-12-07, manual review by the developer: case 1, Windows with an empty user folder, including a restart; case 2, Windows with the user folder of case 1, which holds no install paths, so it stands for a user of the previous version; case 3, Linux (WSL2, X11) with an empty user folder. The developer confirmed the splash screen, the icons, the search widget, the cell tooltip, the About window and the theme change; the debug logs had no errors or warnings.)
  - Full suite on Windows and Linux; Sphinx build with no new warnings. ✅ (2026-12-07: Windows 681 passed, 3 skipped; Linux 682 passed, 2 skipped; Sphinx on Windows with no warnings)
  - Packaged build checked when one is available (as in LUCK-067). Pending: no packaged build is available, and its build configuration is not in the repository; it must copy `src/resources` as `resources`.

#### LUCK-167 — The silent mode and the SQL helpers depend on the Qt widget stack
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests, Sphinx build, full suite on Windows and Linux, silent runs without Qt on Linux and Windows)
- **Registered (2026-12-13):** audit A3 §3 C10 and §4 H1; phase D, and stage 0 of the integration with other tools (A3 §9).
- **Problem:** the silent mode says that it uses no Qt objects, but it imports `splitSqlStatements`, `cleanQ` and `defaultCsvSeparator` from `execute_methods`, which imports `QtWidgets`, `MyPlainTextEdit` and `window_methods` (and through it `Crypto`, `Updater` and `AboutWidget`). `MyPackages/__init__.py` also imports every widget. Every run of `--silent` therefore loads the whole widget stack, and the pure SQL functions cannot be used or tested without it. On a minimal Linux server without the Qt system libraries (libGL, xkb), the silent mode may fail at import (to verify).
- **Evidence:** `src/MyPackages/SilentRun.py:27-28`; `src/MyPackages/utils/execute_methods.py:27-33` (imports), `:50-165` (pure helpers); `src/MyPackages/AsyncExecute.py:16-53` (`applyParams`, `rowsToFrame`, `formatLogEntry`); `src/MyPackages/__init__.py`.
- **Recommended solution:**
  - Move the pure SQL helpers (`iterSqlSegments`, `findQuotedEnd`, `splitSqlStatements`, `cleanQ`'s logic, `defaultCsvSeparator`, `applyParams`, `rowsToFrame`, `formatLogEntry`) to a module without Qt imports (for example `MyPackages/core/sqlText.py`), and import them again in their current modules so that the names, the methods injected in `MainWindow` and the tests keep working.
  - Make the imports of `MyPackages/__init__.py` lazy, or let the silent mode import the core without the package's eager imports. Check the imports of the tests and of the Sphinx reference.
  - A test that imports `SilentRun` and checks that `PyQt6.QtWidgets` is not in `sys.modules`.
- **Dependencies:** none. Enables LUCK-179, LUCK-196 and LUCK-197.
- **Completion criteria:**
  - Importing `SilentRun` does not load `PyQt6.QtWidgets` (automated test).
  - The full suite passes on Windows and Linux; the Sphinx build passes.
  - The silent mode runs on Linux without a display and without the Qt widget libraries (H1 verified, manual check recorded).
- **Result (2026-12-14, branch `refactor/LUCK-167-core-without-qt`):**
  - **Before:** importing `SilentRun` loaded `PyQt6.QtWidgets` (through `MyPackages/__init__.py` and `execute_methods`), and `Luck.py` imported `QtWidgets` and the splash screen at module level, also for `--silent`.
  - **Change:** new package `src/MyPackages/core` without Qt: `sqlText.py` (the SQL scanning and splitting, `defaultCsvSeparator`, `cleanSql` with the logic of `cleanQ`, `applyParams`, `formatLogEntry`) and `queryRows.py` (`uniqueColumnNames`, `rowsToFrame`). `execute_methods` and `AsyncExecute` import them again, so every former name works (`cleanQ` calls `cleanSql`). `SilentRun` imports only the core. `MyPackages/__init__.py` imports nothing when it loads: the classes are loaded when asked for (PEP 562), and a module subclass keeps the class, not the module, as the attribute of the package after its module is imported, as before (found by `test_autosave.py` in the first full run, fixed in commit `d0be9ec`). The modules of the package import each class from its module. `Luck.py` loads `QApplication`, `QMessageBox` and the splash screen in `loadInterface`, called only on the path of the window. Sphinx pages for the three new modules; wiki "Architecture" (EN/ES).
  - **Tests:** `tests/unit/test_coreWithoutQt.py` (6 tests, each in a new process): importing `SilentRun` and the core loads no PyQt6 module; the package still gives its classes, also after their modules were imported; an unknown name is an `AttributeError`; `Luck.py --silent` runs with every import of PyQt6 blocked (exit code 3 for an unknown DSN, no PyQt6 error); the window path still needs Qt. `test_startupImports.py`: `Luck.py` imports no PyQt6 at module level. All 47 modules of `src/MyPackages` import alone in a new process. Full suite: Windows 1840 passed, 14 skipped (includes the Sphinx build without warnings); Linux (WSL) 1843 passed, 11 skipped.
  - **Manual checks:** Linux (WSL), without `DISPLAY`/`WAYLAND_DISPLAY` and with every import of PyQt6 blocked, `Luck.py --silent` of two queries on the SQLite test DSN: exit code 0, CSV files identical (`cmp`) to those of a normal silent run. Windows, PyQt6 blocked: silent run of a `SELECT` of literals on `dsn_impala`, exit code 0 and the expected CSV. The real window still starts, runs a query on `dsn_impala` and closes. Note: the Qt system libraries were not uninstalled; blocking the import of PyQt6 is a stronger condition (no Qt module at all is loaded).

#### LUCK-179 — The window and the silent mode run the statements with two different loops
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: runner tests, full suite on Windows and Linux, the same block in the window and in silent mode)
- **Registered (2026-12-13):** audit A3 §5, step 3 of the core without Qt; phase D.
- **Problem:** `AsyncExecute.run` (window) and `SilentRun.runStatements` (silent mode) each have their own loop: connect, execute, fetch, convert, log, stop at the first error. They share some helpers, but the order of the steps, the error handling and the conversion of the rows are written twice and can drift apart (for example, the "file" mode uses `pl.read_database` and the silent mode `fetchall` + `rowsToFrame`, A3 §4 H3).
- **Evidence:** `src/MyPackages/AsyncExecute.py` (`run`, `downloadFetchedResult`, `downloadResult`); `src/MyPackages/SilentRun.py` (`runStatements`).
- **Recommended solution:** a query runner without Qt (for example `MyPackages/core/queryRunner.py`) that takes the connection (or a connect function, as `runSilent(connect=)` does), runs one statement and returns a result object (status, frame, error, time, truncated). `AsyncExecute` calls it from its thread and emits the signals; `SilentRun` calls it in its loop. No public name changes; the existing sql tests cover the execution path.
- **Dependencies:** depends on LUCK-167. Related to LUCK-154 and LUCK-176. Enables LUCK-180, LUCK-193 and LUCK-194.
- **Completion criteria:**
  - Both paths use the same runner (code review).
  - Unit tests of the runner with a fake connection, without Qt.
  - The full suite passes on Windows and Linux; a manual run of a block in the window and of the same file in silent mode gives the same statuses (recorded).
- **Result (2026-12-14, branch `refactor/LUCK-179-query-runner`):** `src/MyPackages/core/queryRunner.py`, without Qt: `StatementResult` (ok, error, frame, truncated, seconds), `driverError`, `executeStatement`, `fetchResult` (all rows, or a limit plus one to know whether there are more) and `runStatement` (both steps; `KeyboardInterrupt` is not caught). `AsyncExecute.executionConsole`, `downloadFetchedResult` and `downloadResult` keep their names and results and call the runner (`errorText` calls `driverError`); `SilentRun.runStatements` keeps its loop, messages and exit codes and calls `runStatement`, fetching the rows only when they are saved. Each caller keeps its own loop (status table and signals in the window; console, CSV files and log in the silent mode): only the step that was written twice is shared. A non-pyodbc error while fetching in the window is now its text (before, the exception object). Sphinx page and wiki "Architecture" (EN/ES) updated.
  - **Tests:** `tests/unit/test_queryRunner.py` (13 tests with a fake cursor, without Qt or driver); the core still loads no PyQt6 (`test_coreWithoutQt.py`). Full suite: Windows 1854 passed, 14 skipped; Linux (WSL) 1857 passed, 11 skipped; `realdb` tests on the SQLite test DSN (temporary tables only): 9 passed.
  - **Manual check (scratchpad `check179.py`):** the block `SELECT 1 AS a; SELECT 'two' AS b; SELEC 3; SELECT 4 AS d;` on `dsn_impala`, in the real window and as a file in silent mode: both give Executed, Executed, Failed with the same message of Impala, and the fourth statement does not run (Waiting in the window; "The 1 following statements did not run" and exit code 1 in silent mode).

#### LUCK-180 — Widgets can only be built with a full `MainWindow`
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-18: closed by the developer after steps 1 to 8, each verified with the full suite on Windows and Linux: `AboutWidget`, `MySyntaxHighlighter`, `MySearchWidget`, `MyTitleBar`, `MyParamsManager`, `MyTreeView` and `MyResultTable` with its model, cell painter and cell window are built from `AppContext`; the editor continues in LUCK-215)
- **Registered (2026-12-13):** audit A3 §1 and §5; phase D, long term.
- **Problem:** 20 classes store `self.parent = parent` (which hides `QObject.parent()`), and widgets read 159 attributes of `MainWindow` in 17 files: `MyResultTable` (25), `MyTreeView` (21), `MyTitleBar` (18), `MyParamsManager` (17), `UnlinkedResultsWindow` (16). Some call `MainWindow` methods directly (`MyTreeView.py:346,355`; `MyParamsManager.py:204-231`). No widget can be built or tested without a full window or a fake of it, and every new feature adds to the coupling. The method injection itself is the established architecture (section 4, observation 1) and is not changed by this task.
- **Evidence:** the files above; `src/Luck.py:563` (`findMainWindow` by duck typing).
- **Recommended solution:** a small application context (settings, i18n, paths, style sheets) passed to widgets instead of the window, introduced one widget at a time, starting with the ones that only read settings and texts. Calls to window methods become signals. No rewrite; each widget is a separate change with its tests.
- **Dependencies:** depends on LUCK-179. Each step needs the developer's authorization (architectural change).
- **Completion criteria:** defined per widget when the first step is authorized; at least, the widget can be built in a test with the context and without `MainWindow`, and the full suite passes on Windows and Linux.
- **Step 1 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-app-context`):**
  - **Scope:** `AboutWidget`, chosen because it only read four things of the window (`i18nNes`, `paths`, `cfg_shortcut`, `version`) and had no tests.
  - **Implementation:** new `src/MyPackages/AppContext.py`: a frozen dataclass `AppContext` with those four fields (the objects are those of the window). `MainWindow` builds `appContext` right after loading the language. `AboutWidget(context, parent=None)` takes the context; it keeps its attributes `i18nNes`, `paths` and `cfg_shortcut`, which its title bar (`MyTitleBar`) reads. `showAbout` passes `self.appContext`. Sphinx page; wiki EN/ES Architecture (the context and how widgets move to it).
  - **Criteria of the step:** `AboutWidget` is built in a test from a context made by hand, without `MainWindow` (version shown, title, description, title bar); the context cannot be rebound; the window gives its services to the context; `showAbout` still opens it. New `tests/gui/test_aboutWidget.py` (4). Full suite: Windows 2366 passed, 19 skipped; Linux (WSL) 2369 passed, 16 skipped.
  - **Compatibility:** the constructor signature of `AboutWidget` changed (its only caller is `showAbout`).
  - **Next steps (each needs authorization):** `MySyntaxHighlighter` (reads `cfg_app`, `cfg_session`, `dict_profiles`), then `MySearchWidget`; the widgets that call window methods move later, with signals.
- **Step 2 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-highlighter-context`):**
  - **Scope:** `MySyntaxHighlighter`, which read the profile of the session (`cfg_session`), the color profiles (`dict_profiles`) and the limits of the coloring (`cfg_app`) from the window.
  - **Implementation:** `AppContext` gains `cfg_app`, `cfg_session` and `dict_profiles` (the objects of the window, never rebound after the start). `MySyntaxHighlighter(document, syntaxList, context)` keeps the context as `context`; its `parent` attribute, which hid `QObject.parent()` and had no other reader, is gone. The editor passes `self.parent.appContext`; the editor itself still takes the window. Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_syntaxHighlighter.py` builds the highlighter from an `AppContext` instead of a fake window (its tests unchanged and passing); `tests/gui/test_aboutWidget.py` became `tests/gui/test_appContext.py` (+2: the editors of the real window color with its context; a change of profile recolors through it; the window gives its settings and profiles to the context). Full suite: Windows 2368 passed, 19 skipped; Linux (WSL) 2371 passed, 16 skipped.
  - **Next steps (each needs authorization):** `MySearchWidget` (reads `paths` and works on its editor), then the widgets that call window methods, with signals.
- **Step 3 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-search-context`):**
  - **Scope:** `MySearchWidget`, which only read `paths` from the window (its searches already went through signals connected by `searchText`). It kept the window in `self.parent` while `searchText` made the editor its Qt parent, so `parent` and `parent()` named different objects.
  - **Implementation:** `MySearchWidget(context, textEditor)` takes the folders from the context and keeps it as `context`; the `parent` attribute is gone (no reader), so `parent()` is the editor. `searchText` passes `self.appContext`; its signal connections are unchanged. Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_appContext.py` (+4): the search window built from a context and a plain `QPlainTextEdit`, without `MainWindow` (searched word, the signals of its buttons, Replace, closing); in the real window, its context and its Qt parent (the editor). The existing tests of the search window pass unchanged. Full suite: Windows 2372 passed, 19 skipped; Linux (WSL) 2375 passed, 16 skipped.
  - **Next steps (each needs its own plan and authorization):** the widgets that call window methods (`MyTreeView`, `MyParamsManager`, `MyResultTable`, `MyTitleBar`), whose calls become signals.
- **Step 4 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-titlebar-context`):**
  - **Scope:** `MyTitleBar`, which read texts, shortcuts and folders from its window and called eight of its functions by name. Because of those calls, `AboutWidget`, `ResultCopyWindow` and `UnlinkedResultsWindow` had to keep attributes for the bar, and the second window had to offer functions with the names of the main window.
  - **Implementation:** `MyTitleBar(context, parent=None, menus=True, buttons=None)` takes the texts, shortcuts and folders from the context and acts only on its own window (`parentWindow`: move, minimize, maximize, close); its `parent` attribute is gone. The eight buttons of the main window emit signals (`downloadsRequested`, `baseSetterRequested`, `lighterRequested`, `darkerRequested`, `exportRequested`, `panelizeRequested`, `expandRequested`, `unlinkRequested`, with the checked state), which `MainWindow` connects to its functions and `UnlinkedResultsWindow` to its own (they keep relinking and syncing both windows). The three secondary windows pass the context of the main window. Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_appContext.py` (+5): the bar built in a plain `QMainWindow` from a context, without `MainWindow`; each button emits its signal with its checked state; the tooltips show the shortcuts of the context; maximize, restore and close act on its window; every signal of the bar of the real window has its receiver. The fakes of `test_titleBarActions.py` and `test_systemWindowMoves.py` give the bar its `parentWindow` instead of a `parent` (same assertions). The existing tests of the second window (its buttons) pass unchanged. Full suite: Windows 2376 passed, 19 skipped, Linux (WSL) 2379 passed, 16 skipped, each with one failure in the Sphinx build (a docstring of the bar); after fixing the docstring, the documentation tests and the tests of the step passed on both (Windows 80, Linux 128).
  - **Compatibility:** the constructor signature of `MyTitleBar` changed (its four callers are updated).
  - **Next steps (each needs its own plan and authorization):** `MyTreeView`, `MyParamsManager` and `MyResultTable`.
- **Step 5 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-params-context`):**
  - **Scope:** `MyParamsManager`, the parameter bar of a tab. It read its texts and the size of its memory from the window, called `openFileP` and `savingChangesP` by name, and, when parameters were pasted or cleared, wrote the state of the window itself (the current tab through `tabWidget`, its `tabInfo` entry, `current_paramsEtl`) and called `updatePManager`.
  - **Implementation:** `MyParamsManager(context, parent=None)` takes its texts and `max-param-memory` from the context; its `parent` attribute is gone. Signals: `openRequested`, `saveRequested(str)` ('save' or 'saveAs') and `paramsChanged(dict)`: paste emits the parameters of the bar with those of the clipboard; Delete all clears the memory of the bar and emits the same keys without values. The bar copies the parameters it shows (`params`), which `updatePManager` gives it each time it draws it. The window connects the signals when it builds the tab; the new window function `applyManagerParams` stores the parameters in the tab that owns the emitting bar (by identity, not the current tab), updates `current_paramsEtl` when that bar is the current one, and draws them again. Drag and drop of parameter files on the bar is unchanged (assigned by the window). Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_paramsManagerMenu.py` builds the bar from a context in a plain widget, without a window stand-in (pasting something that is not a JSON object emits nothing; pasting an object emits the merged parameters; Copy, Delete all, and the Open, Save and Save as signals). `tests/gui/test_appContext.py` (+4): in the real window, the bar has the context, its parameters and a receiver for each signal; pasting and Delete all change its tab, `current_paramsEtl` and its fields; Save as and Open reach the functions of the window. Full suite: Windows 2383 passed, 19 skipped; Linux (WSL) 2386 passed, 16 skipped.
  - **Compatibility:** the constructor signature of `MyParamsManager` changed (its only caller is `newScriptTab`). Paste and Delete all now replace the parameter dictionary of the tab instead of changing it in place (paste already replaced it); the fields are drawn again with the new dictionary.
  - **Next steps (each needs its own plan and authorization):** `MyTreeView`, then `MyResultTable` (in several steps).
- **Step 6 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-tree-context`):**
  - **Scope:** `MyTreeView`, the database tree of the ecosystem tab. It read texts, icons, the assistants and the fetch limit from the window, asked the metadata worker through `requestMetadata` and `verifyConn`, wrote the labels of the window (`tableDescribed`, `lbl_status`), and called `rememberCompletionColumns`, `actualSession.saveSessionTree`, `refreshCompletionWords` and `downloadTree`.
  - **Implementation:** `AppContext` gains `list_assist` (the assistants of the user, never rebound). `MyTreeView(context, requestMetadata, verifyConn, parent=None)` takes its texts, icons and assistants from the context, and the fetch limit of its assistants from `cfg_session['fetch-limit']` (the window keeps it equal to `fetch` when the user changes it); the two functions of the metadata worker, which return a value (request id, connection check), are given explicitly. Its `parent` attribute is gone. New signals: `describedTableChanged(str)`, `columnsDescribed(str, str, DataFrame)`, `statusMessage(str)`, `tablesUpdated(dict)` and `updateAllRequested`; `ecosystemTab` connects them to the labels, `rememberCompletionColumns`, the new window function `saveUpdatedTree` (saves the session tree and refreshes the autocompletion) and `downloadTree(force=True)`. The asynchronous flow (request ids, older answers ignored, two-step count by ingestion) is unchanged. Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_treeViewDatabases.py` (16) and `tests/gui/test_treeAssistants.py` (18) build the tree from a context and two mock functions instead of a mock window, and check its signals through a mock window (same assertions); the light tree of `tests/gui/test_asyncMetadata.py` likewise. `tests/gui/test_appContext.py` (+7): the tree built without a window; a description emits its title and its columns; updating a database emits the status texts and the tree to save; updating everything is asked to the window; the assistants follow the fetch limit of the session; in the real window, the context, the two functions and a receiver for each signal, and the signals reach the labels, the session tree, the autocompletion and the download. Full suite: Windows 2390 passed, 19 skipped; Linux (WSL) 2393 passed, 16 skipped.
  - **Compatibility:** the constructor signature of `MyTreeView` changed (its only caller is `ecosystemTab`), and so did that of `AppContext` (new required field). After a database is updated, the tree is drawn before it is saved (both at once in the interface thread).
  - **Next steps (each needs its own plan and authorization):** `MyResultTable`, in several steps.
- **Step 7 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-model-context`):**
  - **Scope:** the two helpers of the result table, which received the window from it: `PolarsModel` (read `i18nNes` and `cfg_app['truncate-after']`) and `CustomDelegate` (read `i18nNes`, `dict_profiles` and `cfg_session['baseSetter']`). Only reads; `MyResultTable` itself is the next step.
  - **Implementation:** `PolarsModel(df, context, parent=None)` and `CustomDelegate(context, parent=None)` take those services from the context and keep it as `context`; their `parent` attributes are gone. `MyResultTable` builds them with `self.parent.appContext` and itself as their Qt parent (it already owned them through `setParent`). The context needs no new field. The fake windows of `tests/helpers/fakes.py` (`makeFakeMain`, `makeFakeQtParent`) are their own `appContext`, so the tables built on them keep reading what a test sets on the fake. Wiki EN/ES Architecture.
  - **Criteria of the step:** `tests/gui/test_PolarsModel.py` (8) builds the model from a context instead of a fake window; `tests/integration/test_queryToResultModel.py` likewise; `tests/manual/performanceBaseline.py` adapted (compiles; not run, manual). `tests/gui/test_appContext.py` (+3): the model built from a context without a window (truncation text); the delegate paints with the profiles of the context and follows a change of profile; in the real window, the model and the delegate of the three result tables have its context and are owned by their table. Full suite: Windows 2392 passed, 19 skipped, 1 failed; Linux (WSL) 2395 passed, 16 skipped, 1 failed: on both `tests/gui/test_resultProfileWindow.py::testAFullResultIsNotNamedPartial`, a defect of that test unrelated to this step (the title of the window holds the time, and both runs were at 02:25; reproduced with the clock fixed at 10:25, registered as LUCK-214). Its file passes outside a minute :25 (Windows 4 passed; Linux 4 passed and the test 3 times).
  - **Compatibility:** the constructor signatures of `PolarsModel` and `CustomDelegate` changed (their only caller is `MyResultTable`; `df` of `PolarsModel` is now required).
  - **Next steps (each needs its own plan and authorization):** `MyResultTable` itself: its reads from the context, and its calls to the window (profile, compare, rows and columns, status menu) as signals.
- **Step 8 (2026-12-18, authorized by the developer, branch `refactor/LUCK-180-result-table-context`):**
  - **Scope:** `MyResultTable`. It read `i18nNes`, `cfg_app`, `cfg_session` (and wrote the column sizes of the status table and the result font size into it), `dict_profiles`, `dict_styledSheets` and `icon` from the window, showed the window of a cell over `tabWidget`, wrote the rows and columns in `bt_rowsCols` (with `current_fetched`) and emitted `rowsColsChanged`, and called `statusMenu`, `profileResults` and `compareResults`. Found during the step: the window of a cell (`MyTooltip`) reached the main window through its table (`parent.parent`: folders, current profile for the color of the SQL error pointer).
  - **Implementation:** `AppContext` gains `dict_styledSheets` (filled in place, never rebound). `MyResultTable(context, parent=None)` reads those services from the context; the message of an invalid number takes the icon of the window of the table (`self.window().windowIcon()`, the same icon in every window); its `parent` attribute is gone. New signals: `selectionCounted(rows, cols, cells)`, `statusMenuRequested(table, row, globalPos)`, `profileRequested(table)` and `compareRequested(table)` (the table travels in the signal, so no connection holds a reference to it). New window functions in `utils/results_table_methods.py`: `createResultTable` builds a table from the context, gives it `tooltipHost` (the tab widget, as before) and connects its signals; `showRowsCols` writes the rows and columns (or the selected cells) in the status bar and emits `rowsColsChanged`, also used by `tabChanged` instead of its own copy of that text; `showStatusMenu` asks `statusMenu` for the menu and shows it. The tab results, the two tables of the ecosystem tab and the copy of results are built with `createResultTable` (the copy keeps profile and compare, and has no status menu, as before). `MyTooltip` takes its folders and the style profile of the session from the context of its owner (`owner.context`), like the syntax highlighting, instead of the main window. Wiki EN/ES Architecture (also the closing sentence: other widgets, such as the editor, still receive the window).
  - **Criteria of the step:** `tests/gui/test_appContext.py` (+10): the table built from a context without a window; its selection emits the counts; Profile and Compare emit the table; a status table asks for its menu; without a host the window of a cell is a window of its own with the context of the table; in the real window, every table it creates has the context, the tab widget as host and a receiver for each signal; the rows and columns (with and without `>`, and the selected cells) reach the status bar and `rowsColsChanged`; the status menu is shown by the window; a copy of results profiles and compares through the window. Adapted with the same assertions: `test_ResultTableSelection.py` (the status text through `showRowsCols`), `test_ResultTableCellMenu.py` (the signals connected as `createResultTable` does), `test_statusTableSort.py`, `test_ResultTableNumFilters.py`, `test_MyTooltip.py` (the profile of the context). Full suite: Windows 2402 passed, 19 skipped; Linux (WSL) 2405 passed, 16 skipped.
  - **Compatibility:** the constructor signatures of `MyResultTable` (callers replaced by `createResultTable`) and `AppContext` (new required field) changed; `MyTooltip` needs an owner with `context`. Kept as it was: the window of a cell of a table in the unlinked or copy window is shown over the tabs of the main window.
  - **Status of the task:** the five widgets of the problem statement were `MyResultTable`, `MyTreeView`, `MyTitleBar`, `MyParamsManager` and `UnlinkedResultsWindow`; the first four no longer receive the window. `UnlinkedResultsWindow` (a second window that mirrors the main one), the editor `MyPlainTextEdit`, and the workers (`AsyncExecute`, `AsyncEditor`, `AsyncTree`, `AsyncConnectionManager`, `SessionHandler`, `Updater`) still receive it. Whether the task is closed here or continues with them is for the developer to decide.
- **Closed (2026-12-18):** the developer closed the task as VERIFIED with steps 1 to 8 and asked to register the editor as a new task (LUCK-215). Its completion criteria were met for each widget moved: it is built in a test from the context without `MainWindow`, and the full suite passed on Windows and Linux after every step (last: Windows 2402 passed, 19 skipped; Linux 2405 passed, 16 skipped). `UnlinkedResultsWindow` and the workers keep the window; they were not registered as a task.

### 3.2 Code quality and maintainability

#### LUCK-000 — Automated test infrastructure
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-09: Windows and Linux)
- **Problem:** the project had no working automated tests: no pytest configuration, no isolation of user data or databases, no coverage measurement, and the only test file was obsolete (see LUCK-007). Fixes could not be verified automatically.
- **Evidence:** no `pytest.ini`, `pyproject.toml`, `conftest.py` or `.coveragerc` in the repository; `tests/test_MainWindow.py` cannot pass with the current code (LUCK-007).
- **Recommended solution:** pytest + pytest-qt + coverage.py, without changing the source code:
  - `pytest.ini` (paths, strict markers, `xfail_strict`, `qt_api = pyqt6`) and `.coveragerc` (branch coverage of `src`).
  - `tests/conftest.py`: offscreen Qt; user data folders redirected to a temporary folder; `pyodbc.connect`, `pyodbc.dataSources`, `requests` and `os.startfile` blocked unless mocked; markers assigned from the folder (`unit`, `sql`, `export`, `gui`, `integration`); `windows_only` skipped on other platforms.
  - `tests/helpers/fakes.py`: fake `MainWindow` (`makeFakeMain`, `makeFakeQtParent`), fake configuration, fake pyodbc connection and cursor.
  - Representative tests per area and `tests/README.md` with instructions for Windows and Linux.
  - Known defects documented as strict `xfail` tests referencing their task.
- **Dependencies:** none. Enables LUCK-007 and the verification of most other tasks. Related to LUCK-044 (Linux validation).
- **Completion criteria:**
  - `pytest` runs on Windows with every test passing except the documented `xfail` tests. ✅ (2026-12-03)
  - The suite does not touch the real `LOCALAPPDATA` / `XDG_DATA_HOME` and does not connect to any database or network. ✅ (2026-12-03)
  - A coverage report is generated and its baseline recorded in the log. ✅ (2026-12-03)
  - `pytest` run on Linux with the same result. ✅ (2026-12-09, commit `508cb49`, JUnit reports of both runs compared test by test: Windows 760 passed, 1 skipped; Linux (WSL2 Ubuntu 24.04, the environment of LUCK-044) 759 passed, 2 skipped. The same 761 tests on both systems, no failure and no `xfail` left. The only differences are platform checks: `testGetFullUsernameRunsOnWindows` and `testWindowsBranchStillHasWintypes` (`windows_only`) are skipped on Linux, and `testTheReplacedFileKeepsItsPermissions` is skipped on Windows, which only keeps the read-only flag. On Linux the real user data folders (`~/.local/share/Luck`, `~/.config/Luck`) were identical before and after the run.)
- **Verification (2026-12-09, batch branch `feat/batch-LUCK-000-073-107-091-084`):** `tests/README.md` updated: the known limitations no longer say that Linux runs are not validated (LUCK-044 and this check) or that `MainWindow` imports `winreg` (fixed in LUCK-042); they now describe the platform-dependent skips.

#### LUCK-005 — Silenced exceptions without logging
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09, Windows; manual check of the new messages confirmed by the developer)
- **Problem:** several `except:` or `except Exception` blocks end in `return` or `None` without logging or warning, which hides failures.
- **Evidence:**
  - `execute_methods.toFile` (opening the exported file: `except Exception as exc: None`).
  - `results_table_methods.changeFetch` (`except: return`).
  - `execute_methods.runAssist` (`except Exception as exc: return None` in the `DESCRIBE` queries).
  - `plain_text_edit_methods.changeSpacePerTab` and `goToLineBlock` also use untyped `except:`.
  - Source: A1 §6 point 21 ("for example"; the list is not exhaustive).
- **Recommended solution:** catch specific exceptions and log with `logging` (and warn the user where applicable), without changing the normal flow.
- **Dependencies:** related to LUCK-031.
- **Observation (2026-12-05, LUCK-044):** on Linux without `xdg-utils`, the quick export (F5) writes the CSV correctly but the silenced `except` in `toFile` hides that the file could not be opened; the user gets no feedback.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-026-005-023-024-108`):** the inventory and the plan were approved by the developer before any change ("Apruebo el plan tal cual"). The inventory (25 blocks, found with an `ast` scan of `src`) is recorded in the log entry of this date.
  - The three blocks of the evidence: `runAssist` no longer has one (the `DESCRIBE` queries moved to the metadata worker, which logs, in LUCK-031); `toFile` and `changeFetch` are fixed below.
  - Log only (`logging.warning` with the reason, same flow): `AsynTree.downloadTree` (a database whose tables cannot be listed is left out of the tree), `create_menus.createPMenu` (`pyodbc.dataSources()` fails, for example without unixODBC), `tabs_methods.unsavedChanges` (the original file cannot be read), `window_methods.prepareFramework` (the Downloads folder cannot be used and the working folder is used), `plain_text_edit_methods.newScriptTab` (the parameters written in the script are not valid JSON).
  - Log and tell the user: `execute_methods.toFile` (quick export: the CSV is saved but cannot be opened; `open`/`xdg-open` ending with a non-zero code now also counts as a failure; new message `open-file.file-error` with the path) and `tabs_methods.savingChanges` with "Save as" (the write fails; the existing error message of the "Save" branch moved to the new `showSaveError` and is used by both branches).
  - Number inputs (`changeFetch`, `changeSpacePerTab`, `goToLineBlock`): `except ValueError` instead of a bare `except`; a cancelled dialog does nothing, an accepted value that is not a whole number (or not `line[, block]`) shows the new `warnInvalidNumber` with the typed value (new texts `status-bar.invalid-integer` and `status-bar.goto-invalid`, English and Spanish).
  - Justified and unchanged: `disconnect()` without a previous connection (`MyResultTable.headerMenuH`, `MyTreeView.showMenu` twice), a new file in `writeAtomically`, an unknown account in `getFullUsername`, `filterNumColumn` (already tells the user), `toFile_save` and `toFile_excelError` (`PermissionError`: saved in Downloads and the user is told), `MyParamsManager.actionPaste` (no JSON in the clipboard; reviewed in LUCK-024), `UploadDBWidget` three times (disabled feature, LUCK-019), the statistics block of `AsynTree.downloadTree` (the query is no longer run, nothing can fail), `runSilent` (prints the message of the command line). The bare `except` of `startUpdate` is left to LUCK-108.
  - New `tests/unit/test_silencedExceptions.py` (20 tests): every silent `except` block of `src` is in the inventory of justified blocks (a new one fails the test); the number inputs report only an accepted invalid value and keep the previous setting; a failed "Save as" is logged and shown; an unreadable original script is logged; a quick export that cannot be opened is logged and reported on Windows and Linux (opener failing, missing) and shows nothing when it opens; the Downloads fallback is logged; the new texts exist in both languages. `tests/sql/test_AsynTree.py`: a database whose tables cannot be listed is logged and left out. 20 of the new tests fail or error with the previous code.
- **Completion criteria:**
  - Inventory of the silent `except` blocks recorded in the log. ✅ (2026-12-09)
  - Each one logs the error or has a documented justification. ✅ (2026-12-09: the justifications are in the test `testEverySilentExceptBlockIsJustified`)
  - Tests of the main error cases (for example, a non-numeric value in `changeFetch`). ✅ (2026-12-09: `test_silencedExceptions.py` 20 passed; full suite Windows 816 passed, 1 skipped; Linux (WSL) 815 passed, 2 skipped)

#### LUCK-006 — Debug `print` calls in production code
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** debug `print` calls remain.
- **Evidence:** `src/MyPackages/MainWindow.py` approx. line 595 (`print(tab_data['params_manager'])` in session restore; **no longer present** as of 2026-12-03, removed before LUCK-020); `src/MyPackages/MyPlainTextEdit.py` → `mousePressEvent` (`print(1)` … `print(10)`). Source: A2 §2 points 1 and 10.
- **Recommended solution:** remove them or replace them with `logging.debug`.
- **Dependencies:** related to LUCK-020 (same `MainWindow` block).
- **Implementation (2026-12-07, branch `docs/LUCK-006-debug-prints`, merged into `integration/batch-058-027-010-074-006`):** authorized by the developer as part of a batch of five tasks. No code change was needed: the `print` calls are no longer in the code. The Git history shows that `print(1)` … `print(10)` of `MyPlainTextEdit.mousePressEvent` were never committed (they are not in `2c0e189`, version 1.1.0, nor in `136373d`, the first commit of the audit), so the audit saw them in the working copy of that time; `print(tab_data['params_manager'])` of `MainWindow` was already gone on 2026-12-03. The two `print` calls of `src/Luck.py` are the console output of the `--silent` mode and belong to LUCK-004. A new test keeps the package without `print` calls.
- **Completion criteria:**
  - `grep` finds no debug `print(` in `src/MyPackages`. ✅ (2026-12-07: new `tests/unit/test_noDebugPrints.py` reads the source of `src/MyPackages` with `ast` and finds no `print` call; a second test checks that the search finds one and ignores strings and comments. Full suite: Windows and Linux 555 passed, 2 skipped)
  - Multi-cursor (Ctrl+click) is confirmed to still work (manual check). ✅ (2026-12-07, Windows: confirmed by the developer in the batch review)

#### LUCK-007 — Outdated and non-isolated tests
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, batch review by the developer)
- **Problem:** `tests/test_MainWindow.py` cannot pass with the current code:
  - It calls `MainWindow()` without the arguments it now requires (`baseDir`, `UserDataDir`).
  - It expects an `onScreenChanged` method that does not exist.
  - It uses `Qt.LeftButton` (in PyQt6 it is `Qt.MouseButton.LeftButton`).
  - It adds the uppercase `'SRC'` path, which does not exist on Linux.
  - Building `MainWindow` would touch the user's real configuration and try to connect to the database.
- **Evidence:** `tests/test_MainWindow.py`. Source: A1 §5 (table, Tests row), §6 point 14 and §8 point 8.
- **Recommended solution:** rewrite the tests with `pytest-qt` (already in `requirements.txt`), isolating user data in a temporary folder and mocking `pyodbc`. Start with unit tests of pure functions (for example, the SQL preprocessing of LUCK-028).
- **Dependencies:** depends on LUCK-000 (test infrastructure, IMPLEMENTED). Related to LUCK-036 (injecting the data path makes isolation easier). **Note:** worth tackling early, because it enables verification of many other tasks.
- **Progress note (2026-12-03):** the general infrastructure (isolation, mocks, pytest-qt, coverage) was delivered by LUCK-000, and the obsolete `tests/test_MainWindow.py` was removed in that branch, as the developer decided. By the developer's decision this task stays open for the remaining scope: an isolated test of `MainWindow` itself (construction with a temporary `baseDir`/`UserDataDir`, mocked `pyodbc` and updater, Windows-only until LUCK-042).
- **Implementation (2026-12-07, branch `test/LUCK-007-mainwindow-isolated`, merged into `integration/batch-007-055-056-048-061`):** authorized by the developer as part of a batch of five tasks.
  - New `tests/gui/test_MainWindow.py`: the real `MainWindow` is built as the splash screen builds it, with the resources of `src` and a temporary user data folder holding a copy of `src/Settings` (as `prepareEnvironment` leaves it on a first start) and empty `Sessions` and `Logs` folders. The DSN of the session is set to a fake DSN; `pyodbc.dataSources` returns only that DSN and `pyodbc.connect` records the call and fails with a fake `pyodbc.Error`.
  - Five tests: the window starts with the given folders (language, ecosystem tab and one script tab); the DSN menu lists the mocked DSN; the connection attempt uses the DSN of the session through the mocked driver and leaves LUCK without a connection; closing stops the editor, metadata and connection threads and saves the session in the given folder; nothing is written in the user folders that conftest redirects.
  - No application code was changed. The test is not Windows-only: LUCK-042 is done.
- **Completion criteria:**
  - `pytest` runs without touching the real `LOCALAPPDATA` or `XDG_DATA_HOME` and without connecting to any database. ✅ (2026-12-07: full suite run after a time marker; no file of `%LOCALAPPDATA%\Luck` on Windows, nor of `~/.local/share/Luck` or `~/.config` on Linux (WSL2), was created or changed; `pyodbc.connect` and `pyodbc.dataSources` are blocked by conftest and mocked in the new tests)
  - Run result recorded in the log (Windows; Linux after LUCK-044). ✅ (2026-12-07: Windows 496 passed, 2 skipped, 3 xfailed; Linux 496 passed, 2 skipped, 3 xfailed)

#### LUCK-008 — Sphinx configuration probably broken
- **Type:** To verify (the build was not run) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, review by the developer in the batch of five tasks)
- **Problem:**
  - `docs/source/conf.py` adds `../../../src` to the path, which points outside the repository (`C:\src`), while the `.rst` files import `src.MyPackages.*`.
  - The stated version is `release = 'v1.0.0'`; the current one is 1.1.0.
  - On Linux, the `import winreg` would also break autodoc.
- **Evidence:** `docs/source/conf.py`, `docs/source/src.MyPackages.rst`. Source: A2 §2 point 7.
- **Recommended solution:** run the build first to confirm. Then fix the path (repository root and `src`), read the version from `src/Settings/version.yaml`, and consider `autodoc_mock_imports` for platform-specific modules.
- **Dependencies:** related to LUCK-042 (build on Linux).
- **Confirmed (2026-12-07):** `python -m sphinx -b html docs/source <folder>` on Windows ended with code 0 but with 83 warning lines: autodoc could not import any of the 27 modules (`ModuleNotFoundError: No module named 'src'`), so the API pages were empty; `html_static_path` pointed to a `_static` folder that does not exist, `modules.rst` was not in any table of contents, `src.rst` documented `src.Update` (removed in LUCK-034) and `src.MyPackages.rst` did not include `AsyncMetadata`. The `import winreg` no longer exists in the code, so no mock is needed.
- **Implementation (2026-12-07, branch `fix/LUCK-008-sphinx-config`, merged into `integration/batch-022-008-054-087-085`):** authorized by the developer as part of a batch of five tasks.
  - `docs/source/conf.py`: the repository root and `src` are added to the path from the location of `conf.py` (the build works from any folder); `QT_QPA_PLATFORM=offscreen` by default; `version`/`release` read from `src/Settings/version.yaml`; `html_static_path` empty; `napoleon_custom_sections = [('Methods', 'params_style')]` and `napoleon_use_ivar = True`, because the `Methods:` and `Attributes:` sections of the class docstrings were turned into object descriptions that autodoc already writes (232 `duplicate object description` warnings and 32 ambiguous `None` references once the modules were imported).
  - `docs/source/index.rst` includes `modules`; `docs/source/src.rst` no longer documents `src.Update`; `docs/source/src.MyPackages.rst` documents `AsyncMetadata`. The `utils` subpackage is still not documented, as before.
  - The remaining 49 warnings come from the text of the docstrings and were registered as LUCK-090.
  - Observation: importing `Luck.py` (autodoc does it) creates the user folders (`Settings`, `Sessions`, `Logs`) if they do not exist, as the application does at start; not changed.
- **Completion criteria:**
  - `sphinx-build` run without import errors on Windows, with its output recorded. ✅ (2026-12-07: from `C:\`, code 0, 0 import errors, 47 `Inline emphasis` warnings, 1 `Block quote` warning and 1 `Unexpected indentation` error, all from the docstrings (LUCK-090); 23 module source pages generated, none before)
  - On Linux. Not run: Sphinx is not installed in the Linux environment (`No module named sphinx`); installing it needs the developer's authorization.
  - Review of the generated pages by the developer. ✅ (2026-12-07, pages built again from the integration branch: code 0, no import errors, the same docstring warnings of LUCK-090; the developer confirmed the review)

#### LUCK-090 — Docstrings that break the reStructuredText of the Sphinx build
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Problem:** once the modules can be imported (LUCK-008), the Sphinx build on Windows still gives 47 warnings `Inline emphasis start-string without end-string`, 1 `Block quote ends without a blank line` and 1 `Unexpected indentation` error. They come from the text of the docstrings: for example `*args` written without escaping in the `Args:` sections, and the docstring that PyQt gives to the class signals (`finished`, `sizeChanged`, `returnKeyF`...). The affected parts of the generated pages may be shown wrongly.
- **Evidence:** `sphinx-build -b html docs/source <folder>` on 2026-12-07 (LUCK-008); for example `src.MyPackages.AsyncExecute.AsyncExecute` (indentation) and `src.MyPackages.MySyntaxHighlighter` (emphasis).
- **Recommended solution:** escape or quote the `*` of the docstrings (``` ``*args`` ```), fix the indentation of the `AsyncExecute` class docstring, and leave the PyQt signals without their inherited docstring in the documentation (for example with an `autodoc-process-docstring` handler in `conf.py`). Only the docstrings change, not the code.
- **Dependencies:** related to LUCK-008.
- **Implementation (2026-12-07, branch `docs/LUCK-090-docstrings`):** authorized by the developer, one task at a time with LUCK-097 and LUCK-001. Before the change the build on Windows gave 52 messages: 48 `Inline emphasis start-string without end-string`, 2 `Unexpected indentation` errors and 1 `Block quote ends without a blank line` (the extra ones came from docstrings added after the evidence, such as `conManError` of LUCK-076), plus one emphasis warning without a location.
  - `docs/source/conf.py`: two `autodoc-process-docstring` handlers. `removePyQtDocstring` (priority 400, before napoleon and `sphinx_autodoc_typehints`) removes the docstring of every object whose `__module__` is PyQt6: the signals of the classes, which inherit the docstring of `pyqtSignal`, and `pyqtSlot`/`pyqtSignal` where a module that imports them lists them as members. The warning without a location came from `pyqtSlot`: `sphinx_autodoc_typehints` parses the docstring before the later handlers run, which is why this handler runs first. `escapeDocstringStars` (priority 600, after napoleon converts the `Methods:` sections) escapes `*args`, `**kwargs` and any other `*name` that follows `, ` (for example `*keys` of `YamlHandler.getNested`); the ones napoleon already escaped and the other asterisks are left, so an intended emphasis is kept.
  - `AsyncConnectionManager` and `AsyncExecute`: the wrapped line of one entry of the `Signals:` section of the class docstring was joined to the line before it, as the other entries are written, because `Signals:` is plain text for napoleon and the indented continuation was read as a block quote.
  - Change from the recommended solution: the `*args` of the docstrings were not edited one by one in the source; the handler escapes them in the build, so the docstrings stay readable and new ones are covered too. Only two docstrings changed in the source; no code changed.
  - Seen and not changed: in the `Methods:` sections, a method written with a type annotation (for example `dsn_exists(self, dsn: str) -> bool`) is split at the first colon by napoleon. It gives no warning; it is shown as before.
- **Completion criteria:** the Sphinx build gives no docutils warnings or errors (output recorded). ✅ (2026-12-07, Windows, Sphinx 9.1.0: `python -m sphinx -q -E -b html docs/source <scratchpad folder>` ends with exit code 0 and no output, 0 warnings and 0 errors, against 52 before. In the HTML no escape is visible: for example `getNested (self, *keys)`, `cellMenu (self, pos, *args)`, `run (self, *args)`, and the signals are still listed. Full suite: Windows 669 passed, 3 skipped; Linux 670 passed, 2 skipped. The build was not run on Linux, where Sphinx is not installed; its installation is pending authorization.)


#### LUCK-009 — Language keys used in code that do not exist
- **Type:** Confirmed (code reading + comparison script) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, batch review by the developer)
- **Problem:** `i18nNes` returns `''` for nonexistent keys.
  - `update-app.title4` (used in `window_methods.startUpdate`): the MSIX dialog has no title.
  - `sql.query-file` (used in `AsyncExecute.__init__`): no place where the value is used was found.
- **Evidence:** `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml`. Source: A2 §2 point 14. Also checked: both languages have the same 282 keys and the 5 profiles have the same structure.
- **Recommended solution:** add the keys in both languages (or remove the use of `sql.query-file` if it is confirmed unused).
- **Dependencies:** related to LUCK-041.
- **Implementation (2026-12-07, branch `fix/LUCK-009-missing-i18n-keys`, merged into `integration/batch-076-039-009-018-016`):** authorized by the developer as part of a batch of five tasks.
  - `update-app.title4`: both language files had the key misspelled as `tile4`; it was renamed to `title4`, so the MSIX update dialog shows its title again. The texts did not change.
  - `sql.query-file`: confirmed unused (`AsyncExecute._queryFile` was assigned and never read); the assignment and its mention in the class docstring were removed instead of adding a key.
  - Both files keep the same 284 keys.
- **Completion criteria:** the comparison script reports no missing keys; `en-US` and `es-CO` still have the same keys. ✅ (2026-12-07: new `tests/unit/test_i18nKeys.py`, which reads every `i18nNes` call with literal keys from the source with `ast` and checks it in both languages, and compares the keys of both files; without the change it reports exactly `update-app.title4` and `sql.query-file`. Calls with a variable key are not checked. Full suite: Windows and Linux 515 passed, 2 skipped)

#### LUCK-010 — Hard-coded `'Clasico'` profile in `lightenFrame`
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `lightenFrame` applies the `'Clasico'` profile written in the code. If that profile is renamed or deleted, the application fails with `KeyError`.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `lightenFrame`; `src/Styles/profiles/Clasico.yaml`. Source: A2 §2 point 15.
- **Recommended solution:** take the name from a configuration key with a default value and check that it exists, with a safe fallback.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-010-lighten-frame-profile`, merged into `integration/batch-058-027-010-074-006`):** authorized by the developer as part of a batch of five tasks.
  - The name is the module constant `lightProfileName = 'Clasico'` in `window_methods.py`. When it is not among the loaded profiles, `lightenFrame` logs a warning and uses the profile of the session (`internal_profile`), which is always loaded, instead of raising `KeyError`.
  - Not done: a new configuration key for the name. The profiles are application resources (`src/Styles/profiles`, read-only in the packaged versions), so the user cannot add or rename one, and a new key would add a setting without a use; it can be added later if the profiles become editable.
- **Completion criteria:** with the profile missing, `lightenFrame` does not raise an exception (test recorded); with the profile present, the behavior does not change. ✅ automated (2026-12-07: new `tests/unit/test_lightenFrame.py`, 3 tests: the profile is distributed in `src/Styles/profiles`, it is applied when present, and without it the session profile is applied with a warning; without the change, the last one fails because `'Clasico'` is passed on, which `styler` turns into the `KeyError`. Full suite: Windows and Linux 548 passed, 2 skipped). Manual check of the light and dark buttons ✅ (2026-12-07, Windows: they work as before; confirmed by the developer in the batch review). The other damaged or missing profiles are tracked in LUCK-093.

#### LUCK-011 — Ctrl+PgUp shortcut = next tab (reversed convention)
- **Type:** Decision (not a bug) · **Priority:** 🔵 P3 · **Status:** ⬛ DISCARDED (2026-12-10: the shortcuts already follow the convention)
- **Problem:** A1 flagged it as a possible inversion; A2 corrected it: the configuration is consistent (`pt` = "Next tab" → Ctrl+PgUp; `nt` = "Previous tab" → Ctrl+PgDown). It is only contrary to the browser and VS Code convention.
- **Evidence:** `src/Settings/config_shortcut.yaml` (`go.pt`, `go.nt`); `src/MyPackages/utils/set_shortcuts.py`; `src/i18n/en-US.yaml`. Source: A1 §6 point 20 and correction in A2 §3.
- **Recommended solution:** the developer decides whether to keep the current convention or reverse it (changing only `config_shortcut.yaml`).
- **Dependencies:** related to LUCK-037 (a change in the default Settings would affect existing users).
- **Completion criteria:** decision recorded in the log; if changed, manual test of both shortcuts.
- **Decision of the developer (2026-12-10):** reverse it, as in browsers and editors: next tab with Ctrl+PgDown, previous tab with Ctrl+PgUp. Implemented on branch `feat/batch-LUCK-011-019-103-104` by swapping `go.pt` and `go.nt` in `config_shortcut.yaml` and by applying the new values to the users who update.
- **Correction (2026-12-10, found while integrating the branch with `dev_1.2.0`):** the premise was wrong. A2 read the keys only: `pt` has the text "Next tab" and the value Ctrl+PgUp. But `set_shortcuts.py` gives the shortcut of `pt` to `actionNextTab`, whose text is the one of `nt` ("Previous tab") and which calls `goPreviousTab`; `actionPreviousTab` takes the shortcut of `nt`, the text of `pt` and calls `goNextTab` (`create_menus.py`). The two crossings cancel out. Checked with the real window (offscreen, three tabs, the middle one current): with the values of `dev_1.2.0`, Ctrl+PgUp shows "Previous tab" and goes to the tab on the left, Ctrl+PgDown shows "Next tab" and goes to the right, as in browsers; with the values of the branch, the opposite. The wiki already described the right behavior.
- **Discarded (2026-12-10, explicit authorization of the developer: "Descartar el cambio"):** the behavior the developer asked for already exists. The commit of the branch was dropped in the rebase, so the shortcuts of the users do not change (no `applyChangedDefaults`). New `tests/gui/test_tabShortcuts.py`, 3 tests with the real window: Ctrl+PgUp goes to the previous tab and Ctrl+PgDown to the next one, and their menu texts say so; the three fail with the values of the dropped commit. The double crossing of the names is left as it is: untangling it changes no behavior, and was not asked for.

#### LUCK-056 — Malformed debug log call in `CssHandler`
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, batch review by the developer)
- **Problem:** `CssHandler.applyVariables` calls `logging.debug('Non defined variables:', ', '.join(missing_vars))`. The second argument is treated as a `%` formatting argument, but the message has no placeholder, so when the DEBUG level is active (`--debug` option of `src/Luck.py`) the logging module prints a "Logging error" traceback instead of the list of undefined variables. It does not crash the application.
- **Evidence:** `src/MyPackages/CssHandler.py` → `applyVariables`. Found during LUCK-000; reproduced by `tests/unit/test_CssHandler.py::testUndefinedVariablesAreLoggedAtDebugLevel` (xfail) and by a manual run with `logging.basicConfig(level=logging.DEBUG)`.
- **Recommended solution:** `logging.debug('Non defined variables: %s', ', '.join(sorted(missing_vars)))`.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-056-css-debug-message`, merged into `integration/batch-007-055-056-048-061`):** authorized by the developer as part of a batch of five tasks. The recommended call: `logging.debug('Non defined variables: %s', ', '.join(sorted(missing_vars)))`.
- **Completion criteria:** the xfail marker is removed and the test passes. ✅ (2026-12-07: the test checks the exact message `Non defined variables: --undefined-color` and fails without the change; the unused `pytest` import of the test file was removed. Full suite: Windows and Linux 501 passed, 2 skipped, no xfail left)

#### LUCK-076 — Connection errors never reach the recorded log
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Problem:** `AsyncConnectionManager.__init__` copies `parent.log_file` once, when LUCK starts and no log is being recorded (`None`). When a connection fails later, `run` checks that copy, so the error is never written to the recorded log; it only goes to the debug log. If the copy were a file, it would be written from the connection thread, while the interface thread writes the same file, and it could point to a file already closed by `recLog`.
- **Evidence:** `src/MyPackages/AsyncConnectionManager.py` → `__init__` (`self.log_file = parent.log_file`), `run` (`self.log_file.write(...)`); `src/MyPackages/utils/execute_methods.py` → `recLog`, `reportLog`. Found on 2026-12-06 while preparing LUCK-049.
- **Recommended solution:** do not write the log from the connection thread: report the error to the interface thread (for example with the existing `conManFinished` signal or a new signal carrying the message) and write it there with the other entries, only while the log is being recorded.
- **Dependencies:** related to LUCK-049 (log written only on the interface thread) and LUCK-030.
- **Implementation (2026-12-07, branch `fix/LUCK-076-connection-error-log`, merged into `integration/batch-076-039-009-018-016`):** authorized by the developer as part of a batch of five tasks.
  - `AsyncConnectionManager` has a new `conManError(str)` signal, emitted before `conManFinished(None)` when `pyodbc.connect` fails, with the entry `\n[DSN]: Error in connection: <error>` (the same shape as the other entries: a leading line break and no trailing one). The thread no longer keeps a copy of `log_file` and never writes it.
  - `MainWindow` connects `conManError` to the existing `reportLog`, which runs on the interface thread and writes only while the log is being recorded (LUCK-049).
  - Unchanged: the error still goes to the debug log, and an unknown DSN still ends without a log entry, as before.
- **Completion criteria:**
  - Test that a failed connection while recording adds a `[DSN]` error line to the recorded log, written on the interface thread, and that nothing is written when the log is not being recorded. ✅ (2026-12-07: `tests/sql/test_AsyncConnectionManager.py`, the old test of the direct write replaced by 4 tests, one of them with the real thread and the two recording states; the 4 fail without the change. Full suite: Windows and Linux 509 passed, 2 skipped)
  - Manual check with a DSN that is not available, on Windows and Linux. ✅ (2026-12-07, `dsn_impala` with the test VM not answering: on Windows and on Linux (WSL2, X11) the recorded log has the `[DSN]: Error in connection: ('HY000', ...)` entry before the closing block. In a first try on Windows the recording was ended before the driver gave up, and nothing was written, as expected when no log is being recorded)

#### LUCK-099 — Legacy `.sqlfluff` settings file that nothing uses
- **Type:** Confirmed (code review) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux, automated tests)
- **Registered (2026-12-07):** at the developer's request. During the manual review of LUCK-098 the developer deleted the file by hand ("No hace nada y es un archivo heredado"); it was restored so that LUCK-098 stays a pure reorganization, and its removal was registered here.
- **Problem:** the distributed settings folder holds a `.sqlfluff` file (configuration of the SQL linter sqlfluff: dialect `hive`, line length, two disabled rules) that nothing reads:
  - `sqlfluff` is commented out in `requirements.txt` and is not installed.
  - No code opens the file. The "analyze query" action of the AI menu (`actionFluffAnalize`) is created but not connected to any function; that action is already part of LUCK-003.
  - Its comments are in Spanish, against the language policy of the repository.
  - `prepareEnvironment` still copies it to the user folder of every user, where nothing reads it either.
- **Evidence:** `src/resources/settings/.sqlfluff` (before LUCK-098, `src/Settings/.sqlfluff`); `requirements.txt` (approx. line 47, `# sqlfluff>=3.2.0`); `src/MyPackages/utils/create_menus.py` (approx. lines 77 and 188); `src/Luck.py` (comment of `replacedSettingsFiles`, approx. line 164). Code review, 2026-12-07.
- **Recommended solution:** remove the file from the distributed settings and update the comment of `Luck.py` that cites it. The tests of `prepareEnvironment` build their own `.sqlfluff` as an example of a settings file that is not YAML; they can keep it or use another name. Decision (2026-12-07, by the developer): the copies already in the user folders are left there; they are neither removed nor modified.
- **Dependencies:** depends on LUCK-098 (the file is in the moved settings folder) ✅. Related to LUCK-003 (the unconnected "analyze query" action) and LUCK-053 (declared dependencies with no apparent use).
- **Implementation (2026-12-07, branch `refactor/LUCK-099-remove-sqlfluff`):** authorized by the developer.
  - `src/resources/settings/.sqlfluff` was removed with `git rm`.
  - The comment of `replacedSettingsFiles` in `Luck.py` no longer cites it. The rule it describes is unchanged: a distributed settings file that is not YAML cannot be merged and is replaced on a version change.
  - The tests of that rule in `test_prepareEnvironment.py` used a made-up `.sqlfluff` as their example of a file that is not YAML; they now use a neutral `example.ini` and check the same behavior.
  - The copies already in the user folders are not touched, as the developer decided: `prepareEnvironment` only goes through the distributed files, so a user file that is no longer distributed is neither removed nor changed (it is still copied with the rest when the user settings are backed up on a version change).
  - Not changed: the `# sqlfluff>=3.2.0` line of `requirements.txt`, which names the package, not the file (part of LUCK-053); the unconnected menu action (part of LUCK-003).
- **Completion criteria:**
  - The file is no longer distributed, and no code or comment refers to it. ✅ (2026-12-07: a code search finds it only in the new tests that check its absence and the kept user copy, and in the roadmap and the log)
  - Test that a new user folder is created complete without it. ✅ (2026-12-07: 4 new tests in `tests/unit/test_prepareEnvironment.py`: the distributed settings have no `.sqlfluff`; a new user folder built from the real distributed settings has exactly the distributed files; a user copy of `.sqlfluff` is kept byte for byte on a version change and on a start of the same version)
  - Full suite on Windows and Linux. ✅ (2026-12-07: Windows 702 passed, 1 skipped; Linux 701 passed, 2 skipped)

#### LUCK-146 — The test of debug `print` calls does not check the entry point `src/Luck.py`
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found while documenting in `CLAUDE.md` the conventions enforced by the tests; authorized by the developer.
- **Problem:** `tests/unit/test_noDebugPrints.py` (from LUCK-006) only reads `src/MyPackages`. `src/Luck.py`, the entry point of the application, follows the same rule (it has no `print` calls today; checked with `ast` on 2026-12-11), but a `print` added there would not be detected. The scripts outside `src/` (`packaging/build.py`, `tests/manual/wikiScreenshots.py`) print on purpose: they are command-line tools and stay out of the rule.
- **Evidence:** `tests/unit/test_noDebugPrints.py` → `printCalls` (`(srcPath / 'MyPackages').rglob('*.py')`).
- **Recommended solution:** make `printCalls` read every `.py` file of `src/`, keeping `SilentRun.say` as the only allowed call; adapt the test of the helper itself if needed. No change to the application code.
- **Dependencies:** none (related to LUCK-006).
- **Completion criteria:** a test that fails when a `print` call is added to `src/Luck.py` (checked by hand, then removed) and passes on the current code; full unit suite on Windows and Linux. ✅ (2026-12-11)
- **Implementation (2026-12-11, branch `test/LUCK-146-print-entry-point`):** started at the developer's request ("iniciemos con LUCK-146"). `printCalls` of `tests/unit/test_noDebugPrints.py` reads every `.py` file of `src/` (`Luck.py`, `__init__.py` and `MyPackages`), with `SilentRun.say` still the only allowed call; new test `testTheEntryPointIsChecked`, and `testThePackageHasNoPrintCalls` renamed `testTheApplicationHasNoPrintCalls` (it also checks that `Luck.py` exists). No change to the application code. Check by hand: a `print` appended to `src/Luck.py` made the test fail (`Luck.py:681`), and the file was restored from Git. Full suite: Windows 1612 passed, 5 skipped; Linux (WSL) 1615 passed, 2 skipped.

#### LUCK-168 — The test runs measure no coverage and have no protection against hangs
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-17: CI run 50187929423 (manual, `release/1.3.0_c` at `e37f725`) published the coverage report on Windows and Linux, 83 % each; the hang check and the suites were done on 2026-12-14)
- **Registered (2026-12-13):** audit A3 §5; phase B.
- **Problem:** `coverage` is in `requirements-dev.txt`, but the CI runs `python -m pytest -q` without it, there is no threshold, and the code run inside a started `QThread` is not measured (`tests/README.md`). Nobody can see which modules or branches the 872 test functions leave out. In addition, a test that waits for a stuck thread runs until the 30-minute timeout of the CI job.
- **Evidence:** `.github/workflows/ci.yml:59`; `requirements-dev.txt`; `pytest.ini` (no `faulthandler_timeout`).
- **Recommended solution:** run the suite under `coverage run` in CI with `concurrency = thread` (a `.coveragerc` or the `[coverage]` section of an existing file), publish the report as an artifact of the run, and record the starting value in the log (no threshold until it is known). Add `faulthandler_timeout` to `pytest.ini` (built into pytest, no new dependency) so that a hung test prints the stacks and fails.
- **Dependencies:** none. Related to LUCK-170 and LUCK-171.
- **Completion criteria:**
  - The CI run on Windows and Linux publishes the coverage report (run recorded).
  - A deliberately hung test (local check, not committed) fails after the timeout with the stacks printed.
  - The full suite passes on Windows and Linux.
- **Implementation (2026-12-14, branch `test/LUCK-168-coverage-hangs`):**
  - `.github/workflows/ci.yml`: the job `tests` runs `python -m coverage run -m pytest -q`, then `coverage report` (in the log of the run) and `coverage html`, and uploads `htmlcov` as the artifact `coverage-Windows` or `coverage-Linux`. `tests/unit/test_ciWorkflow.py` checks it.
  - Hangs: `faulthandler_timeout` only prints the stacks and lets the test go on (checked: a 20 s test with a limit of 3 s printed the stacks and passed). Instead, `pytest.ini` declares `hang_timeout = 120` and `tests/conftest.py` arms `faulthandler.dump_traceback_later(limit, exit=True)` around each test, writing to a copy of the real error output: the stacks of every thread are printed and the run ends with code 1. The slowest test step takes 12.4 s (setup of the Sphinx test). `-o hang_timeout=0` turns it off.
  - Starting value (no threshold yet): Windows 81 % (8533 statements, 1380 missed; 2336 branches, 277 partial); Linux 81 % (1383 missed, 279 partial). `sys.monitoring` (`core = sysmon`) was tried to measure the code run inside started `QThread`s: it cannot measure branches on Python 3.13, and over the full suite it reached only 1 line more (the tests call `run()` directly), so `.coveragerc` is unchanged.
  - Checks: a deliberately hung test (not committed) stopped after 3 s with its stack printed and exit code 1, on Windows and Linux. Full suite under coverage: Windows 1687 passed, 5 skipped; Linux (WSL) 1690 passed, 2 skipped.
  - Pending: the first CI run on GitHub with the coverage artifacts (needs a push of the release branch).

#### LUCK-169 — No test runs against a real ODBC database
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-17: the job **Real ODBC database** passed on GitHub, 14 passed, in CI run 50187929423 (manual, `release/1.3.0_c` at `e37f725`); it had also passed in the first run, 50183787671)
- **Registered (2026-12-13):** audit A3 §5; phase B.
- **Problem:** every SQL test uses a mocked pyodbc; the autouse fixture blocks `pyodbc.connect`. SQLite ODBC is only used by the smoke test of the Linux package, on tags and manual runs. The behavior of a real driver (column types, `fetchmany`, `cancel`, closing, errors with SQLSTATE) is never checked automatically.
- **Evidence:** `tests/conftest.py:68-89`; `.github/workflows/ci.yml:63,91-95`.
- **Recommended solution:** an opt-in marker (for example `realdb`) and a CI job on `ubuntu-24.04` with `libsqliteodbc` and a DSN created in the job, covering connect, execute, fetch with `fetch+1`, the types of `rowsToFrame`, cancel, close, a statement error, and a silent mode run. Skipped when the DSN does not exist, so local runs are unchanged.
- **Dependencies:** none. Related to LUCK-153, LUCK-154, LUCK-164 and LUCK-176.
- **Completion criteria:** the job runs and passes on GitHub (run recorded); the tests are skipped without the DSN; the full suite passes on Windows and Linux.
- **Implementation (2026-12-14, branch `test/LUCK-169-real-odbc`):**
  - `tests/realdb/test_realOdbc.py` (folder marker `realdb`, declared in `pytest.ini` and `tests/conftest.py`, whose blocking of pyodbc does not apply to it): 7 tests on the real driver: a query returns its rows and closes its cursor; the fetch limit (`fetch+1`) keeps the first rows and marks the result as cut; the column types of the driver reach the frame (integer, big integer, real, text, date, timestamp, boolean, and a row of NULLs); a statement error keeps the driver's message (`[HY000] ... no such table`) and stops the block; stopping a running query cancels it in the database (the slow query ends at once, the connection stays usable); the silent mode runs a script with a parameter and saves its rows; the silent mode reports a statement error (exit code 1).
  - Safety: they run only when `LUCK_REALDB_DSN` names a DSN of an **SQLite** database (checked with `SQL_DBMS_NAME`), and create only `TEMP` tables. `LUCK_REALDB_REQUIRED=1` turns a missing or wrong DSN into a failure, so the CI job cannot pass with every test skipped.
  - `.github/workflows/ci.yml`: new job `realdb` ("Real ODBC database", `ubuntu-24.04`, every run of the workflow) that installs `libsqliteodbc`, writes a DSN file for an empty database in `$RUNNER_TEMP` and runs `python -m pytest -q -m realdb`. `tests/unit/test_ciWorkflow.py` checks it. `tests/README.md` explains how to run them locally.
  - Checks: the driver probed first in WSL (types, error, `SQLCancel` interrupts after 0.5 s). Linux (WSL) with a temporary DSN: 7 passed; with `LUCK_REALDB_REQUIRED=1` and no DSN (Windows): 7 errors, as intended. Full suite without the DSN: Windows 1689 passed, 12 skipped; Linux 1692 passed, 9 skipped.
  - Done (2026-12-17): runs 50183787671 and 50187929423 on GitHub, both passed.

#### LUCK-170 — Missing direct tests: parameters, versions and dialect cases of the splitter
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §3 C11, §5; phase B.
- **Problem:** `AsyncExecute.applyParams`, `decomposeVersion` and `compareVersion` have no direct test. The splitter has no test for the cases it does not handle (backslash in standard strings, `$$` bodies, nested comments, `GO`), so a change of behavior would not be noticed. The parameter pattern `r'\{([^\n{}]*)\}'` is copied in five test files instead of being taken from `MainWindow.re_parameters`, so the copies can drift from the real pattern.
- **Evidence:** `tests/unit/test_executeMethods.py:17`, `tests/gui/test_abandonQuery.py:23`, `tests/gui/test_paramsManagerTabs.py:18`, `tests/gui/test_statusTableMenu.py:22`, `tests/gui/test_stopExecution.py:21`; `src/MyPackages/MainWindow.py:209`.
- **Recommended solution:** unit tests of `applyParams` (values with `;`, `--`, quotes, braces, a single pass), of the version functions (including pre-release tags, as they behave today), and of the splitter's documented limits (LUCK-166); the five tests import the pattern from one place.
- **Dependencies:** none. Related to LUCK-161 and LUCK-166.
- **Completion criteria:** the new tests pass on Windows and Linux; no copy of the pattern is left in the tests.
- **Result (2026-12-14, branch `test/LUCK-170-direct-tests`):** `tests/unit/test_applyParams.py` (every occurrence replaced; parameters without a value kept; values with `;`, `--`, quotes, braces and backslashes inserted as plain text; a single pass; a longer parameter that contains a shorter one; non-text values); `tests/unit/test_versionCompare.py` (with and without `v`; empty version; pre-release tags and other forms raise `ValueError`, as today; newer, equal and older versions, including `1.10.0` against `1.9.0`); `tests/unit/test_executeMethods.py` pins the splitter's limits (backslash before a quote, `$$` bodies, nested comments, `#`, `GO`, and separators inside the three kinds of quotes). The five tests that copied the parameter pattern now read `MainWindow.re_parameters`. Full suite: Windows 1729 passed, 12 skipped; Linux (WSL) 1732 passed, 9 skipped.

#### LUCK-208 — No test detects invalid escape sequences in the code
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: test and full suite on Windows and Linux)
- **Registered (2026-12-14):** found during LUCK-161 in the autonomous phase of 1.3.0.
- **Problem:** a backslash in a normal string or docstring (`"\d"`) gives `SyntaxWarning: invalid escape sequence` when Python compiles the module, and a future version of Python will make it an error. The suite only shows the warning in its summary when the module is compiled during the run (not when a cached `.pyc` exists), and does not fail, so one such docstring of the highlighter was merged unnoticed and fixed later.
- **Evidence:** commit `39a9295` (the docstring of `highlightNumberedBlocks`).
- **Recommended solution:** a unit test that compiles every `.py` of `src/` (and `tests/`) with `SyntaxWarning` turned into an error, without using the cached files.
- **Dependencies:** none. Related to LUCK-168.
- **Completion criteria:** the test fails with a module that contains `"\d"` in a normal string and passes on the repository; the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `test/LUCK-208-escape-sequences`):** `tests/unit/test_escapeSequences.py` compiles every `.py` of `src/` and `tests/` from its text with `SyntaxWarning` as an error. Its self-test finds the warning in a temporary module and not in raw strings or escaped backslashes; run on the highlighter of commit `e2e5a0a` it reports `MySyntaxHighlighter.py:313: invalid escape sequence '\d'`; the repository passes. Full suite: Windows 1824 passed, 14 skipped; Linux (WSL) 1827 passed, 11 skipped.

#### LUCK-209 — A CSV opened in Excel runs the texts that start with `=` as formulas
- **Type:** Recommendation · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-17: decision recorded, tests of the texts that change and of those that do not, full suite on Windows and Linux)
- **Registered (2026-12-14):** found during LUCK-178 in the autonomous phase of 1.3.0.
- **Problem:** the CSV files of LUCK keep each text as it comes from the database. When a CSV is opened in Excel (the quick export opens it with the default program), a text that starts with `=`, `+`, `-` or `@` is read as a formula, so a value such as `=HYPERLINK(...)` becomes active (CSV or formula injection). The Excel files no longer have this problem since LUCK-178.
- **Evidence:** `src/MyPackages/ResultExport.py` (`writeResult`, CSV branch: `write_csv`).
- **Recommended solution:** decide with the developer, since every option changes the data of the file: an option (off by default, or on for the quick export only) that writes such texts with a leading `'`; or a warning in the wiki. Numbers with a sign are numbers, not texts, and must not change.
- **Dependencies:** none. Related to LUCK-178.
- **Completion criteria:** the decision recorded; if an option is added, tests of the texts that change and of the numbers that do not; the full suite passes on Windows and Linux.
- **Decision (2026-12-17, developer):** only the quick export (**SQL** > **Query and save**, which opens its CSV at once) protects the texts; the files saved with **Query and save as**, the data-folder fallback and the silent mode keep the texts as they are; no setting.
- **Result (2026-12-17, branch `fix/LUCK-209-csv-formulas`):** `ResultExport.protectFormulas` puts `'` before each text that starts with `=`, `+`, `-`, `@`, a tab or a carriage return, unless the text is a number (`-5`, `+1.5e3`, `-0,5`); columns that are not texts are untouched. `exportResult` applies it only for the `quick` plan. Tests in `tests/unit/test_resultExport.py`: 12 texts (which change, which do not, a null), the quick export writes the protected CSV, and a saved CSV and Excel keep `=1+1` (2). Wiki Results EN/ES (Saving results) explains it. Full suite: Windows 2243 passed, 19 skipped; Linux (WSL) 2246 passed, 16 skipped.

#### LUCK-210 — Remove the deprecated aliases of the renamed names
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-14):** LUCK-183 kept the former names as deprecated aliases, to be removed in a later version.
- **Problem:** the aliases `MainWindow.showAcercaDe`, `MainWindow.firstConexionSignal`, the module `MyPackages/AsynTree.py` (class `AsynTree`) and the fallback of the former language keys (`window_methods.renamedLanguageKeys`) only exist for compatibility. Related names with the same typo were left as they were: `MainWindow.asynTree`, `endAsynTree` and the signal `AsyncTree.asynTreeFinished`.
- **Recommended solution:** in the version after 1.3.0, remove the aliases and their tests (`tests/unit/test_renamedNames.py`), and the Sphinx page `MyPackages.AsynTree.rst`; decide whether the fallback of the language keys stays (custom language files may still use them, see the wiki page on adding a language) and rename `asynTree`, `endAsynTree` and `asynTreeFinished` after a search, as LUCK-183 did.
- **Dependencies:** LUCK-183.
- **Completion criteria:** no former name left (search recorded), or the fallback kept on purpose (recorded); the full suite, the Sphinx build and `test_wiki.py` pass on Windows and Linux.

#### LUCK-211 — The schema tree of file data sources (Access, Excel)
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-18: fake catalog tests, scripted check with temporary Access and Excel files on Windows, full suite on Windows and Linux)
- **Registered (2026-12-14):** found while checking LUCK-164 with the Windows drivers.
- **Problem:** the drivers of file sources have no schemas, so the first level of the tree is the catalog, the full path of the file; **Copy table** then gives `path.table`, which is not valid SQL. The Excel driver reports every sheet as `SYSTEM TABLE`, which the tree leaves out, so its tree stays empty.
- **Evidence:** scripted checks of LUCK-164 (a temporary `.mdb` and `.xlsx`); `src/MyPackages/core/metadataCatalog.py` (`containerOf`, `listedTableTypes`); `src/MyPackages/MyTreeView.py` → `copyTableName`.
- **Recommended solution:** show the file name as the first level and copy only the table name (quoted when needed) for a catalog that is a path; list the `SYSTEM TABLE` entries of the Excel driver (names ending in `$`).
- **Dependencies:** LUCK-164.
- **Completion criteria:** tests with a fake catalog; scripted check with a temporary Access and Excel file on Windows; the full suite passes on Windows and Linux.
- **Result (2026-12-18, branch `feat/LUCK-211-file-source-tree`):**
  - **Finding while probing the drivers:** the catalog of both drivers is the full path of the file with its extension; the Excel driver reports a sheet without spaces as `SYSTEM TABLE` (`dogs$`) and a sheet with spaces as `TABLE` between single quotes (`'my owners$'`), and a query reads them as `[dogs$]` and `[my owners$]` (`dogs$` without brackets is a syntax error).
  - **Implementation:** `src/MyPackages/core/metadataCatalog.py`: `containerOf` gives the file name for a catalog that is the path of a data file (`isFilePath`, `isFileName`, `fileSuffixes`); `isListedTable` also lists the `SYSTEM TABLE` entries ending in `$` when the DBMS is Excel (not for other databases: Oracle names system tables with `$`); `catalogTree` takes the DBMS name; new `qualifiedName` (`container.table`, or for a file the table alone, without the single quotes of Excel, between brackets when it is not a plain name). `MyTreeView`: **Copy table** and the assistants of the tree use `qualifiedName`. Wiki EN/ES (tree paragraph).
  - **Tests:** `tests/unit/test_metadataCatalog.py` (+19; the first-level test now expects the file name), `tests/gui/test_treeViewDatabases.py` (+4, Copy table). Full suite: Windows 2361 passed, 19 skipped; Linux (WSL) 2364 passed, 16 skipped.
  - **Scripted check (Windows, temporary files, removed):** Access `.mdb` (two tables, one with a space, and a view) and Excel `.xlsx` (two sheets, one with a space): the first level is the file name, the sheets are listed, the columns are described, and the copied name of every table runs in a `SELECT`.

#### LUCK-212 — The test that the documentation build does not write to the user folder failed once
- **Type:** To verify · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-17: the assertion names the files; 20 builds under full load and every full run since 2026-12-14 passed)
- **Registered (2026-12-14):** found while running the full suite for LUCK-191.
- **Problem:** in one full run on Windows, `tests/unit/test_sphinxDocs.py::testTheBuildDoesNotTouchTheUserFolder` failed: something was written to the temporary `LOCALAPPDATA` folder given to the Sphinx build. The test passed alone right after, and the next full run passed (2081 passed, 17 skipped), so the cause is not known: a module imported by autodoc that writes to the user folder when imported, or another process of the same machine. The assertion does not say which file appeared.
- **Evidence:** full suite on commit e39105c (1 failed, 2080 passed, 17 skipped); `tests/unit/test_sphinxDocs.py` (`docsBuild`, which sets `LOCALAPPDATA` and `XDG_DATA_HOME` to an empty temporary folder).
- **Recommended solution:** make the assertion name the files found, and if it fails again, find the module that writes them at import time.
- **Dependencies:** none.
- **Completion criteria:** the assertion lists the files; the cause found and fixed, or the test stable over several full runs on Windows and Linux.
- **Result (2026-12-17, branch `test/LUCK-212-sphinx-user-folder`):** `testTheBuildDoesNotTouchTheUserFolder` now fails with the list of what appeared under the user folder (relative path, size or folder, and modification time), through the helper `userFolderContents`, which has its own test (`testTheContentsOfTheUserFolderNameEachFile`). Cause not found: `docs/source/conf.py` already moves `LOCALAPPDATA` and `XDG_DATA_HOME` to its own temporary folder before importing `Luck.py` (which creates the LUCK folders when imported), so the build process does not write there; the failure did not come back. Stability: 20 builds in a row on Windows, with one busy process per processor, wrote nothing (about 20 s each); since 2026-12-14 the test passed in every full run (at least 12 on Windows and 12 on Linux) and in the two CI runs of 2026-12-17. If it fails again, its message names the files. Full suite: Windows 2198 passed, 19 skipped; Linux (WSL) 2201 passed, 16 skipped.

#### LUCK-213 — Without pandas, Windows has no time zone data: dates with a time zone break the Excel export and the results table
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-17: CI run 50187929423 (manual, `release/1.3.0_c` at `e37f725`): Windows 2193 passed, 23 skipped; Linux 2196 passed, 20 skipped; real ODBC 14 passed; both packages built)
- **Registered (2026-12-17):** found by the first CI run of `release/1.3.0_c` on GitHub (manual run 50183787671): the Windows job failed in `tests/unit/test_resultExport.py::testATimeZoneIsRemovedFromTheDatesOfAnExcel` (1 failed, 2184 passed, 23 skipped); the Linux job and the real ODBC job passed.
- **Problem:** Windows has no IANA time zone database, so Python's `zoneinfo` needs the `tzdata` package. It came only as a dependency of pandas; since LUCK-178 removed pandas, a clean install has no `tzdata` (the development environment still has it, so the local runs passed). Without it, turning a value of a date column with a time zone into a Python object fails: `writeExcel` (`iter_rows`) raises a `PanicException` of polars, which derives from `BaseException`, so the `except Exception` of the export does not catch it; the results table (`self.ResultDF[row, column]`) raises `ZoneInfoNotFoundError` for each cell. CSV, Parquet and NDJSON are not affected. Linux uses the system database. Such columns are uncommon from ODBC (most drivers return dates without a time zone), but the Windows package of 1.3.0 would fail with them, and the CI of the version fails.
- **Evidence:** CI run 50183787671; reproduced locally with `tzdata` hidden from imports: the test fails, `writeResult(..., 'excel')` raises `PanicException` (its classes: `PanicException`, `BaseException`), `frame['stamp'][0]` raises `ZoneInfoNotFoundError`, `cast(pl.String)` works. `requirements.txt` and `constraints.txt` do not name `tzdata`; PyInstaller has hooks for `tzdata` and `zoneinfo` (`_pyinstaller_hooks_contrib`), so the package includes it once it is installed.
- **Recommended solution:** declare `tzdata==2026.2` (the tested version of the development environment) in `requirements.txt`, under the results and exports; add a test that a time zone can be loaded (`zoneinfo.ZoneInfo('UTC')`), so a missing package fails on every system with a clear message. Optional, to decide: catch `BaseException` subclasses of polars in the export, so that a panic becomes an export error instead of escaping the worker thread.
- **Dependencies:** none. Related to LUCK-178.
- **Completion criteria:** the test of the time zone and `test_resultExport.py` pass in an environment installed from the requirement files only; full suite on Windows and Linux; the CI run of the branch passes on Windows; a Windows package built from the requirements contains `tzdata`.
- **Result (2026-12-17, branch `fix/LUCK-213-tzdata`):** `requirements.txt` declares `tzdata==2026.2` (results and exports, with its reason); `test_requirements.py` lists it among the runtime dependencies that `src` does not import. `ResultExport.writeResult` turns a `PanicException` of polars into `ResultWriteError` (an `Exception`), so the export, the quick export and the silent mode report the failure instead of losing their thread. Tests in `tests/unit/test_resultExport.py`: the time zones `UTC`, `America/Bogota` and `Europe/Madrid` load (3 cases, with a message that names `tzdata`), a panic becomes `ResultWriteError` for the four formats (4) and an Excel export with a panic ends as `failed` (1). With `tzdata` hidden from imports, the new time zone tests fail with their message and the panic tests pass. Clean Windows environment (new venv, `pip install -r requirements-dev.txt`: `tzdata` 2026.2, no pandas): full suite 2193 passed, 23 skipped. Windows package built from that environment plus `requirements-build.txt`, in a temporary worktree (removed): 282.7 MiB, `_internal/tzdata/zoneinfo` holds the zones (`UTC`, `America/Bogota`), no pandas, pyarrow or numpy; not run (Smart App Control blocks unsigned builds). Full suite: Windows 2197 passed, 19 skipped; Linux (WSL, with `requirements-dev.txt` installed again) 2200 passed, 16 skipped. Pending for VERIFIED: the CI run on GitHub after the next push. Done: CI run 50187929423 (manual, `release/1.3.0_c` at `e37f725`) passed every job (the draft release only runs for tags).

#### LUCK-214 — A test of the profile window fails during any minute :25
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-18: Windows 2403 passed, 19 skipped; Linux 2406 passed, 16 skipped)
- **Registered (2026-12-18):** found by the full suites of LUCK-180 step 7: Windows and Linux (WSL) both failed in `tests/gui/test_resultProfileWindow.py::testAFullResultIsNotNamedPartial`, the two runs at 02:25.
- **Problem:** the test checks that the title of the profile window of a complete result does not name a partial result by asserting that `'25'` (the fetch limit of a partial result in the other test) is not in the title. The title of a `ResultCopyWindow` ends with the time it was opened (`HH:MM`), so the assertion fails whenever the test runs during a minute :25. It is a defect of the test, not of LUCK: the window shows the right title.
- **Evidence:** both full runs of step 7 (2026-12-18, 02:25); the test passes alone outside that minute (Windows 4 passed; Linux 4 passed and the test 3 times); with a temporary pytest plugin that fixes the time of `ResultCopyWindow` at 10:25 it fails with `assert '25' not in 'Profile of ... (1) (10:25)'`.
- **Recommended solution:** assert on the part of the title that names the result (the text before the time), or fix the time of the window in the test; keep the second assertion (the partial text is not in the title).
- **Dependencies:** none.
- **Completion criteria:** the test passes with the time of the window fixed at a minute :25 and at another minute; full suite on Windows and Linux.
- **Result (2026-12-18, authorized by the developer, branch `test/LUCK-214-profile-title-clock`):** only the test changed. `testAFullResultIsNotNamedPartial` runs with the clock of `ResultCopyWindow` fixed at 10:25 and at 10:26 (parametrized, `monkeypatch` of its `datetime`); it asserts that the title, without its time, is exactly the title of the profile and the name of the tab, that the time is the fixed one, and that the fixed start of the partial text (the text before `{}`) is not in the title, whatever the number of rows. The assertion `'25' not in` the title is gone. The test file passed (5); full suite: Windows 2403 passed, 19 skipped; Linux (WSL) 2406 passed, 16 skipped.

#### LUCK-215 — The SQL editor can only be built with a full `MainWindow`
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-18: Windows 2408 passed, 19 skipped; Linux 2411 passed, 16 skipped)
- **Registered (2026-12-18):** at the request of the developer when LUCK-180 was closed, which moved seven widgets to the application context (`AppContext`) but not the editor.
- **Problem:** `MyPlainTextEdit` (the SQL editor of a script tab, 1284 lines) still receives the main window and stores it in `self.parent` (which hides `QObject.parent()`). It reads `i18nNes`, `cfg_session` (3 places), `dict_profiles`, `tabInfo` and `appContext` from it, writes the status bar buttons `bt_totalLines` and `bt_lineBlock`, and calls `updateTabTooltips` and `updateTabIcons`. It cannot be built or tested without a full window or a fake of it.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` (constructor at line 120; `self.i18nNes = parent.i18nNes` at line 142); its only caller is `newScriptTab` (`utils/plain_text_edit_methods.py:75`).
- **Recommended solution:** as in LUCK-180: the editor takes the context (`MyPlainTextEdit(syntaxList, autoCompleteList, context, parent=None)`) for its reads, and its writes and calls to the window become signals that `newScriptTab` connects (for example the totals of lines and of the selected block, and the change of its text for the tooltips and icons of the tabs). The reading of `tabInfo` needs its own analysis. No rewrite; the existing tests of the editor keep their assertions.
- **Dependencies:** LUCK-180 (the application context).
- **Completion criteria:** the editor is built in a test from the context without `MainWindow`; the signals reach the window; the existing editor tests pass unchanged or with the same assertions; full suite on Windows and Linux.
- **Result (2026-12-18, authorized by the developer, branch `refactor/LUCK-215-editor-context`):** `MyPlainTextEdit(syntaxList, autoCompleteList, context, parent=None)` takes its texts, session settings (tab spaces, font, profile; it still writes the editor font size into them) and style profiles from the context, and gives the context to its syntax highlighting; its `parent` attribute is gone. New signals: `totalLinesText(str)` and `lineBlockText(str)` (the editor still builds the texts) and `textModified(editor)` (each change of text, not while `suppressTextChanged` is set). `newScriptTab` connects them to `bt_totalLines`, `bt_lineBlock` and the new window function `markEditorUnsaved`, which holds the logic that `onTextChanged` had (the tab that owns that editor, by identity, is marked as not saved; tooltips and icons are updated only when that changes). Every editor still writes the shared status bar, as before. The reading of `tabInfo` moved with that logic to the window, so no separate analysis was needed. Tests: `tests/gui/test_unsavedTabMark.py` (5) connects the fake editors as `newScriptTab` does and keeps its assertions (plus: a suppressed change emits nothing); `tests/gui/test_appContext.py` (+5): the editor built from a context with the bundled settings and the real texts, without a window; it emits its change and its lines; a suppressed change is not told; in the real window, a receiver for each signal; writing marks the tab, shows the total of lines and the line and column of the cursor. Wiki EN/ES Architecture. Full suite: Windows 2408 passed, 19 skipped; Linux (WSL) 2411 passed, 16 skipped.

#### LUCK-171 — No performance baseline before optimizing
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §5 and §6; phase B.
- **Problem:** the optimizations proposed by the audit (LUCK-160, LUCK-163, LUCK-173 to LUCK-177) are based on reading the code; nothing has been measured. Without a baseline, their gain cannot be shown and a regression would not be noticed.
- **Evidence:** no timing test in `tests/` (only `tests/unit/test_logRecording.py` uses `perf_counter`).
- **Recommended solution:** a script outside the suite (for example in `tests/manual/`) that measures, with `time.perf_counter` and `tracemalloc` and no new dependency: `rowsToFrame` with 10k, 100k and 1M rows × 20 mixed columns; `PolarsModel.data()` per role; a repaint and `resizeColumnsToContents` of 10k × 200; `rehighlight()` of a 20k-line file; CSV and Excel exports of 1M × 20. The results of Windows and Linux are recorded in the log as the baseline. Automated regression tests only for the clearest cases, with generous limits.
- **Dependencies:** none. The tasks LUCK-160, LUCK-163 and LUCK-173 to LUCK-177 use it.
- **Completion criteria:** the script runs on Windows and Linux and its results are recorded.
- **Result (2026-12-14, branch `test/LUCK-171-performance-baseline`):** `tests/manual/performanceBaseline.py` (described in `tests/README.md`) measures the paths above, plus a block of 200 small queries and the memory left after closing 20 tabs with results; `--quick`, `--only` and `--json` for later comparisons. Full runs on Windows 11 and Linux (WSL), both recorded in the log. Main figures (Windows / Linux): `rowsToFrame` 1M × 20 = 24.7 s / 21.5 s (timed under `tracemalloc`; 3.1 s alone on Windows, see LUCK-176); `PolarsModel.data()` ≈ 2.5 / 1.9 µs per call, the same for every role; loading 10k × 200 = 7.9 / 6.1 s, of which `resizeColumnsToContents` is 7.9 / 6.0 s (one repaint: 0.02 s); `rehighlight()` of 20k lines = 2.3 / 1.8 s; a pause while typing (parameters and parentheses) ≤ 0.04 s; 200 small queries ≈ 31 / 29 ms each; CSV 1M × 20 = 0.13 / 0.20 s; Excel 1M × 20 = 261 / 179 s with ≈ 2.6 GB of extra memory; 20 tabs of 100k × 20 opened and closed leave 191 / 231 MB and 3 result tables alive. The first figures point at `resizeColumnsToContents` (LUCK-173) and the Excel export (LUCK-160, LUCK-178) as the largest costs; the retained memory points at the model of each results table, whose QObject parent is the main window (followed in LUCK-158).

#### LUCK-172 — A metadata test may be flaky on slow machines
- **Type:** To verify · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §4 H4; phase B.
- **Problem:** the test waits 200 ms against an idle timeout of 0.4 s; on a slow CI runner the timer may fire too late or too early.
- **Evidence:** `tests/gui/test_asyncMetadata.py:155-158`.
- **Recommended solution:** run the test repeatedly under load; if it fails, wait for the condition with `qtbot.waitUntil` instead of a fixed time.
- **Dependencies:** none.
- **Completion criteria:** 200 repetitions under load without a failure (recorded), or the test changed and passing.
- **Result (2026-12-14):** not flaky under the load tried. A temporary test file (not committed) ran `testEveryUseRestartsTheIdleTime` and `testUnusedConnectionIsClosedAfterTheIdleTimeAndReopenedOnDemand` 200 times each, while one busy process per processor kept the CPU full: Windows (24 processors) 402 passed in 210.9 s; Linux (WSL) 402 passed in 208.0 s. The test is left as it is.

#### LUCK-181 — Five comments in Spanish in the source code
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: search recorded, full suite on Windows)
- **Registered (2026-12-13):** audit A3 §7; language.
- **Problem:** the source code must be documented in English (CLAUDE.md, section 1), and five comments are still in Spanish.
- **Evidence:** `src/Luck.py:41` ("Importación de paquetes propios"); `src/MyPackages/AsyncEditor.py:132` ("avanzar hasta línea correcta"); `src/MyPackages/MyResultTable.py:1623` ("Desconectar acciones previas para evitar múltiples conexiones") and `:1632` ("Conectar acciones con el logical_index actual"); `src/MyPackages/MyTitleBar.py:187` ("Mostrar el menú del sistema de Windows"); `src/MyPackages/MyParamsManager.py:161` ("context menú").
- **Recommended solution:** translate them ("Own packages", "move to the right line", "Disconnecting the previous actions to avoid multiple connections", "Connecting the actions with the current logical_index", "Showing the Windows system menu", "context menu").
- **Dependencies:** none.
- **Completion criteria:** no Spanish comment left in `src` (search recorded); the full suite passes.
- **Result (2026-12-14, branch `docs/LUCK-181-english-comments`):** a search of every comment token of `src` (accented letters and common Spanish words) found the 5 comments of the evidence (now at `Luck.py:35`, `MyResultTable.py:1641,1650`) and 4 more: `MainWindow.py:676` ("Conectar reconectar"), `plain_text_edit_methods.py:675` ("to de parameter bag") and `:728` ("(Iz,Ar,De,Ab)" → "(left, top, right, bottom)"), `polars_methods.py:4` ("dataframe de Polars"). All translated; the search now finds only the name of the author in `Luck.py:2`. No docstring of `src` contains Spanish text (search with `ast`). Full suite on Windows: 1854 passed, 14 skipped (comments only, nothing depends on the system).

#### LUCK-182 — Internal identifiers with typos: `manuTemplates`, `actionAnalize`, `actionFluffAnalize`
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: search recorded, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §7; language.
- **Problem:** three internal names have typos ("manu" for "menu", "Analize" for "Analyze").
- **Evidence:** `manuTemplates` (5 uses: `create_menus.py`, `window_methods.py:907`); `actionAnalize` and `actionFluffAnalize` (`create_menus.py:116-117,234-235`).
- **Decision of the developer (2026-12-13):** rename the low risk identifiers.
- **Recommended solution:** rename them to `menuTemplates`, `actionAnalyze` and `actionLintAnalyze` (or the name the AI menu needs in LUCK-203), after searching the repository (code, tests, wiki, Sphinx) as `.claude/rules/public-api-compatibility.md` requires. They are internal: no alias.
- **Dependencies:** none. Related to LUCK-203 (the AI menu).
- **Completion criteria:** no use of the old names left (search recorded); the full suite and `tests/unit/test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `refactor/LUCK-182-identifier-typos`):** a search of `src`, `tests`, the wiki, the Sphinx sources, `docs/DEVELOPMENT.md` and `README.md` (code, strings, styles, settings) found the three names only in `utils/create_menus.py` (8 uses) and `utils/window_methods.py` (1): no `getattr`, style sheet, setting, test or page used them. Renamed to `menuTemplates`, `actionAnalyze` and `actionLintAnalyze` (no alias, internal names); the search finds no old name outside the roadmap. The i18n keys `analize-query1/2` belong to LUCK-183. Full suite (includes `test_wiki.py`): Windows 1854 passed, 14 skipped; Linux (WSL) 1857 passed, 11 skipped.

#### LUCK-183 — Identifiers in Spanish or with typos used outside their module, renamed with compatibility aliases
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: alias and key tests, Sphinx build, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §7; language.
- **Problem:** some names used by several modules, tests, documentation or users' files are in Spanish or have typos: the injected method `showAcercaDe`, the signal `firstConexionSignal`, the module and class `AsynTree`, and the i18n keys `execution.status.wating`, `ai.analize-query1` and `ai.analize-query2`.
- **Evidence:** `MainWindow.py:836` and `create_menus.py:434` (`showAcercaDe`); `firstConexionSignal` (8 uses; `tests/gui/test_asyncMetadata.py:382`, `tests/sql/test_connectionLifecycle.py:41`); `AsynTree` (12 uses; `tests/sql/test_AsynTree.py`, `docs/source/reference/MyPackages.AsynTree.rst`, `docs/wiki/EN-Architecture.md`, `ES-Arquitectura.md`); `wating` (`AsyncExecute.py:151`, `tests/gui/test_statusTableMenu.py:25`, `tests/sql/test_statusRerun.py:17`); both language files.
- **Decision of the developer (2026-12-13):** rename the medium risk identifiers too, with compatibility aliases.
- **Recommended solution:**
  - `showAbout`, `firstConnectionSignal`, `AsyncTree`: the new names in the code, tests, Sphinx and wiki; the old ones kept as aliases (a method alias, a signal alias attribute, and an `AsynTree.py` module that re-exports `AsyncTree`) marked as deprecated in their docstrings, to be removed in a later version recorded in the roadmap.
  - i18n keys `waiting`, `analyze-query1`, `analyze-query2`: renamed in both language files; `i18nNes` falls back to the old key when a language file (for example a custom one, see the wiki page on adding a language) only has the old key. The `test_i18nKeys` checks adapted.
  - Search the repository first (`getattr`, signal connections, serialization, documentation), as the rule on public identifiers requires.
- **Dependencies:** none. Related to LUCK-182.
- **Completion criteria:** the new names used everywhere, the aliases tested (old name still works, deprecated); a language file with the old keys still shows its texts (test); the full suite, the Sphinx build and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `refactor/LUCK-183-renames-with-aliases`):**
  - **Search first:** the names appear in `src` (8 modules), the two language files and `config_shortcut.yaml` (empty shortcut keys `ai.analize-query1/2`, not read by `set_shortcuts`), 7 test files, the Sphinx reference and the wiki page "Architecture"; no `getattr`, serialization or style sheet uses them.
  - **Renamed:** `showAbout` (the injected method `showAcercaDe` stays as a deprecated alias of the same function); `firstConnectionSignal` (`firstConexionSignal` is the same signal object, a connection through either name receives both); module and class `AsyncTree` (`MyPackages/AsynTree.py` re-exports it as `AsynTree`, with a deprecated docstring; the package gives either class); i18n keys `execution.status.waiting`, `ai.analyze-query1`, `ai.analyze-query2` in both language files and in `config_shortcut.yaml`. `window_methods.adoptRenamedLanguageKeys` gives a renamed key the text of its former key when a language file only has the former one (custom files); `MainWindow` applies it when it loads the language and logs it. The test file `tests/sql/test_AsynTree.py` became `test_AsyncTree.py`. Not renamed (out of the scope of this task): `asynTree`, `endAsynTree` and the signal `asynTreeFinished`, listed in LUCK-210.
  - **Tests:** `tests/unit/test_renamedNames.py` (9 tests: the former module and class, the former method, the former signal, the bundled files use only the new keys, a file with the former keys still shows its texts through `YamlHandler.getNested` and is not rewritten, a new key is not replaced, files without the keys are left as they are). Full suite: Windows 1864 passed, 14 skipped; Linux (WSL) 1867 passed, 11 skipped (both include the Sphinx build and `test_wiki.py`).
  - **Aliases to remove:** LUCK-210.

### 3.3 Python and PyQt6

#### LUCK-012 — `AsyncEditor` modifies the `QTextDocument` from another thread
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05: automated tests on Windows and Linux; manual check on Windows)
- **Problem:** `AsyncEditor.processTextEditor` runs in `editorThread` and calls `block.setUserData(...)` and `doc.findBlockByNumber(...)` on the editor's document, which belongs to the interface thread. `QTextDocument` is not thread-safe: it can cause random crashes or visual corruption. The `working` flag is read across threads without synchronization (`findSpecialEntries` checks it to avoid resending text).
- **Evidence:** `src/MyPackages/AsyncEditor.py` → `processTextEditor`; `src/MyPackages/MainWindow.py` (creation of `editorThread`, `moveToThread`); `plain_text_edit_methods.findSpecialEntries`, `paintParentheses`. Source: A1 §6 point 5 and §8 point 4.
- **Recommended solution:** in the thread, compute only the results (plain Python structures) and emit them; apply `setUserData` and the repaint on the interface thread (in `paintParentheses`).
- **Dependencies:** related to LUCK-023. Blocks LUCK-069 and LUCK-070 (found while preparing this task).
- **Implementation (2026-12-05, branch `fix/LUCK-012-async-editor-thread`):**
  - `AsyncEditor.processTextEditor` only computes the results and emits `finished(textEditor, results)`. It no longer uses the editor or its document.
  - `paintParentheses` runs on the interface thread. It stores the results in the blocks (`ParenthesisBlockData`, reused when present) and then repaints the visible blocks, as before.
  - The connection in `MainWindow` is unchanged.
- **Completion criteria:**
  - No call to the `QTextDocument`/`QTextBlock` API from `editorThread`. ✅ (2026-12-05, `tests/gui/test_asyncEditorThread.py`: a real `QThread` and an editor that records the threads asking for its document)
  - Parenthesis coloring still works (manual test with large text, fast typing and unbalanced parentheses). ✅ (2026-12-05, Windows, confirmed by the developer with `tests/manual/LuckShowcase.sql`)
  - Unit test of the pair computation without the interface. ✅ (2026-12-05, `tests/gui/test_asyncEditorThread.py`)

#### LUCK-013 — `AsynTree` error path broken
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05: automated tests on Windows and Linux; manual check on Linux)
- **Problem:** if `SHOW DATABASES` fails, `AsynTree.run`:
  - uses `self.i18nNes`, which does not exist in the class (`AttributeError`);
  - touches `self.parent.lbl_status` from the worker thread;
  - emits `None` on `asynTreeFinished = pyqtSignal(dict)`.

  The thread raises an exception and the interface is never notified; `endAsynTree` already handles `not localTree`, but it is never reached.
- **Evidence:** `src/MyPackages/AsynTree.py` → `run`; `src/MyPackages/utils/ecosystem_methods.py` → `endAsynTree`. Source: A1 §6 point 6.
- **Recommended solution:** declare the signal as `pyqtSignal(object)` (or emit an empty `dict` or an error signal), do not touch widgets from the thread, and let `endAsynTree` display the status.
- **Dependencies:** related to LUCK-029 (it uses the shared connection).
- **Implementation (2026-12-05, branch `fix/LUCK-013-asyntree-error-path`):**
  - `asynTreeFinished` is now `pyqtSignal(object)`.
  - The cursor is created inside the `try`. On failure, the thread writes a warning to the debug log (the exception type and message, no connection data) and emits `None`.
  - The thread no longer touches widgets or language texts. `endAsynTree`, which runs on the interface thread, already showed `status-bar.update-error` for an empty result and is unchanged.
  - The normal path is unchanged.
- **Completion criteria:** with a failing (mocked) connection, the interface shows the error message and the thread ends without an exception; the normal path still works. ✅ automated (2026-12-05, `tests/sql/test_AsynTree.py`: failing `SHOW DATABASES`, failing cursor creation, normal path, a database whose tables fail, `endAsynTree` with `None`, and a real `QThread` delivering the failure to the interface thread); manual check ✅ (2026-12-05, Linux, `LUCK_TEST`: the status bar showed the error and LUCK kept working).

#### LUCK-014 — Incorrect thread shutdown in `closeEvent`
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `closeEvent` calls `quit()` on QThreads that override `run()` (`AsyncExecute`, `AsyncConnectionManager`), which does not stop them. If a query is running, Qt may abort with "QThread: Destroyed while thread is still running". In addition, `deleteLater` is written without parentheses in two places (`editorThread.deleteLater`, `asyncExecute.deleteLater`), so it does nothing.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `closeEvent`. Source: A1 §6 point 9.
- **Recommended solution:** on close, cancel the running query (`killProcess`), wait for the threads with `wait()` and a timeout, and fix the `deleteLater()` calls.
- **Dependencies:** related to LUCK-015 and LUCK-029.
- **Implementation (2026-12-06, branch `fix/LUCK-014-thread-shutdown-on-close`):** authorized by the developer. In `closeEvent` (`src/MyPackages/utils/window_methods.py`):
  - A running query is cancelled with `asyncExecute.killProcess()`; a failure to cancel is logged ("Unable to cancel the running query while closing LUCK") and the close goes on.
  - New `waitForThread(thread, name, timeout=None)` waits for a thread up to `threadStopTimeout` (10 000 ms) and logs a warning if it is still running. It is used for the query execution, the connection attempt (`asyncConnMan`), the tree (`asynTree`) and the editor thread (`quit()` first, because that one has an event loop).
  - `deleteLater()` is now called (with parentheses) only for the threads that stopped.
  - The shared connection (LUCK-030) is closed when the query thread has stopped, instead of when `cursorIsWorking` is false: `endAsyncExecute` is not run anymore while closing, so that flag could stay true. A query thread still running after the time limit keeps its connection.
  - Not changed: the `self.deleteLater` without parentheses in `AsyncExecute.closeCursor` (noted in LUCK-015).
- **First manual check and design change (2026-12-06):**
  - Windows, closing with a long `dsn_impala` query running: "Luck ended well" at 12:07:33; at 12:07:55 the queued `closeCursor` slot raised `pyodbc.ProgrammingError: The cursor's connection has been closed.` (the close had already closed the shared connection) and the message of LUCK-078 was shown. The process then stayed alive without windows (see LUCK-081) and was ended by hand with the developer's authorization. No thread time limit was reached.
  - The developer decided that LUCK must not choose for the user: whether a query can be cancelled depends on the engine and its driver. When a query is running, closing LUCK (or restarting it after a language change) now asks with `askCloseWithRunningQuery`:
    - **Keep working** (default and Escape): nothing is closed (`event.ignore()`; a language restart is not done, LUCK-072).
    - **Cancel the query and close:** the behavior described above.
    - **Close without waiting:** settings, session and recorded log are saved and "Luck ended well" is written; the tray icon is hidden and `exitWithoutWaiting` (flush of the debug log, then `os._exit(0)`) is connected to `aboutToQuit`, so the process ends when the event loop ends, before Python would destroy the still running QThread. The query is left to the server.
  - `AsyncExecute.closeCursor` tolerates a cursor whose connection is already closed (logged at DEBUG level).
  - New texts in `src/i18n/en-US.yaml` and `src/i18n/es-CO.yaml` (`close-app`).
- **Second manual check and adjustment (2026-12-06, Windows):**
  - Keep working: LUCK stayed open and the query went on (confirmed by the developer). Close without waiting: "Luck ended well" and "LUCK was closed without waiting for the running query" at 12:27:09, exit code 0, no Qt warning, no process left.
  - Cancel the query and close, with `select sleep(30000)` on `dsn_impala`: the close took the 30 s of the query, with the window frozen and no time limit warning. Cause: `cursor.cancel()` was called on the interface thread and the Impala driver did not return from it until the query ended, so the time limit never applied.
  - Adjustment authorized by the developer (10 s limit kept): the cancel request is sent from a helper thread (`cancelRunningQuery`); the query thread is waited for with the time limit and a wait cursor; the time the query took to stop is logged; if it did not stop within the limit, the close ends the process as with "close without waiting" (everything already saved), instead of letting Qt abort.
- **Completion criteria:**
  - Tests with real threads: a running query is cancelled, every thread is stopped and the connection is closed; a cancel error is logged; a thread that does not stop is logged and keeps its connection; a normal close saves the session and configuration; the three choices of the dialog (keep working, cancel and close, close without waiting) and its default; `closeCursor` with a closed connection; a cancel request that blocks does not freeze the close beyond the limit, and a query that does not stop ends the process cleanly. ✅ (2026-12-06, `tests/gui/test_closeThreads.py`, `tests/sql/test_AsyncExecute.py`, Windows and Linux)
  - Closing the application with a long query running does not produce the Qt warning or an abnormal exit, with each of the three choices (manual test recorded). Windows ✅ (2026-12-06): keep working, close without waiting, and cancel the query and close (`select sleep(30000)` on `dsn_impala`: the window closed after 10 s; the log has the time limit warning and "LUCK ends without waiting for the query that did not stop"; exit code 0, no process left). Linux (WSL2, launched with `setsid`) ✅ (2026-12-06): keep working (confirmed by the developer); close without waiting (12:37:58, chosen by mistake in the first attempt, closed at once); cancel the query and close (12:40:19, time limit warning at 12:40:29, closed after 10 s); no Qt warnings, no process left. On Linux the buttons are shown in the order "Cancel the query and close", "Close without waiting", "Keep working" (Qt places them by platform).

#### LUCK-015 — `AsyncExecute` hides the `QThread.finished` signal
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** `AsyncExecute` declares `finished = pyqtSignal(str)`, which hides the inherited `QThread.finished` signal. It is confusing and may interfere with Qt mechanisms that rely on the original signal.
- **Evidence:** `src/MyPackages/AsyncExecute.py` (signal declarations, `closeCursor`); connections in `MainWindow.__init__` (`self.asyncExecute.finished.connect(self.endAsyncExecute)`). Source: A1 §6 point 10.
- **Recommended solution:** rename the custom signal (for example, `executionFinished`) and update its connections, keeping the behavior.
- **Note (2026-12-06, found during LUCK-014):** `closeCursor` ends with `self.deleteLater` without parentheses, so it does nothing. Adding the parentheses would be wrong: the same `AsyncExecute` object is reused for every execution, so it would be destroyed after the first query. The line should be removed when this task is done.
- **Dependencies:** related to LUCK-014.
- **Implementation (2026-12-06, branch `fix/LUCK-015-execution-finished-signal`):** authorized by the developer together with the registration of LUCK-085.
  - `AsyncExecute.py`: the custom signal is now `executionFinished = pyqtSignal(str)` (declaration, docstrings, both emissions in `run` and the internal connection to `closeCursor`); `QThread.finished` is available again. The `self.deleteLater` line without parentheses was removed from `closeCursor`.
  - `MainWindow.py`: `self.asyncExecute.executionFinished.connect(self.endAsyncExecute)`.
  - The same problem in `AsyncEditor` and `AsyncMetadata` is registered as LUCK-085. A stop problem found while writing the tests is registered as LUCK-086.
- **Completion criteria:**
  - Tests: one query, several queries, an error and a stopped execution emit `executionFinished` with the status and close the cursor; the same executor runs several executions; `QThread.finished` is emitted without arguments when the thread ends, after `executionFinished`. ✅ (2026-12-06, `tests/sql/test_AsyncExecute.py`, Windows and Linux)
  - Manual check on Windows: one query, several queries, a query with an error and stop execution still update the interface (status bar, working animation, tray icon). ✅ (2026-12-06: the developer ran one query, several queries, a query with a syntax error and `select sleep(30000)` on `dsn_impala` with Stop execution, and confirmed that everything works correctly; the debug log has the stop request at 19:01:06 and "Luck ended well" at 19:01:39, with no errors; exit code 0.) Not run on Linux: the change only renames a signal, and the automated tests pass on Linux.

#### LUCK-016 — `MyLineNumberArea.sizeHint` uses a nonexistent attribute
- **Type:** Confirmed (code reading), latent · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `sizeHint` uses `self.editor`, which does not exist (the attribute is `codeEditor`). It is not invoked today because the geometry is set manually, but it would fail with `AttributeError` if Qt called it.
- **Evidence:** `src/MyPackages/MyLineNumberArea.py` → `sizeHint`. Source: A2 §2 point 8.
- **Recommended solution:** use `self.codeEditor`.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-016-line-number-size-hint`, merged into `integration/batch-076-039-009-018-016`):** authorized by the developer as part of a batch of five tasks. `sizeHint` uses `self.codeEditor`, the recommended one-line change. The geometry of the line number area is still set by `MyPlainTextEdit`, so nothing visible should change.
- **Completion criteria:**
  - Unit test that calls `sizeHint()` without an exception. ✅ (2026-12-07: new `tests/unit/test_MyLineNumberArea.py`; it fails with `AttributeError` without the change. Full suite: Windows and Linux 520 passed, 2 skipped)
  - Line numbers still look the same (manual check). ✅ (2026-12-07, Windows: confirmed by the developer in the batch review)

#### LUCK-017 — `MyTitleBar.nativeEvent` never runs (str vs bytes)
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Problem:** `nativeEvent` compares `eventType == 'windows_generic_MSG'`, but PyQt6 delivers `bytes`, so the branch never runs. If it were simply "fixed", `message.__int__()` returns an integer and `msg.message` would fail. It is marked `#PENDING`.
- **Evidence:** `src/MyPackages/MyTitleBar.py` → `nativeEvent` (and `event`, also `#PENDING`). Source: A1 §6 point 19.
- **Recommended solution:** decide whether to complete it (with `ctypes.wintypes.MSG.from_address`, guarded for Windows) or remove the dead code with authorization. Related to LUCK-045, because `startSystemMove` would cover dragging on all platforms.
- **Dependencies:** related to LUCK-045.
- **Finding (2026-12-10):** besides the `str`/`bytes` comparison, Qt only calls `nativeEvent` for widgets that have a native window handle, and the title bar is a child widget without one, so the method could not run even with the comparison fixed. Completing it would mean handling `WM_NCHITTEST` in the main window with `ctypes`, which can interfere with the bar buttons, the menus and the edge resizing. The actions it aimed at already work through Qt handlers: dragging (`mouseMoveEvent`), double-click (`mouseDoubleClickEvent`) and the system menu (`showSystemMenu`). The `event` override, also `#PENDING`, only called the base class in every case.
- **Decision (developer, 2026-12-10):** remove the dead code ("Borrar el código muerto").
- **Implementation (2026-12-10, batch branch `feat/batch-LUCK-046-045-017-025-071`):** `MyTitleBar.nativeEvent` and `MyTitleBar.event` removed, with their lines of the class docstring and the unused `QEvent` import. New `tests/gui/test_titleBarActions.py` (5 tests, fake bar): the two methods are gone; a left press prepares the drag; a right press shows the system menu; a double-click maximizes or restores.
- **Completion criteria:** decision recorded; if completed, manual test on Windows of dragging, double-click and system menu. ✅ (2026-12-10: decision recorded; the code was removed, not completed, so the manual test does not apply. Dragging, double-click and the system menu are also part of the manual checks of LUCK-045)

#### LUCK-018 — `MyResultTable.cellMenu` replaces the method of the same name
- **Type:** Confirmed (code reading), fragile · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `__init__` connects `customContextMenuRequested` to the `cellMenu` method and then assigns `self.cellMenu = QMenu(self)`, which replaces the method on the instance. It works because the connection already held the bound method, but it is fragile.
- **Evidence:** `src/MyPackages/MyResultTable.py` → `__init__` and the `cellMenu` method. Source: A2 §2 point 13.
- **Recommended solution:** give the menu and the method different names.
- **Dependencies:** related to LUCK-026.
- **Implementation (2026-12-07, branch `fix/LUCK-018-cell-menu-name`, merged into `integration/batch-076-039-009-018-016`):** authorized by the developer as part of a batch of five tasks. The menu is now the `cellContextMenu` attribute; the `cellMenu` method keeps its name and signature, is still connected to `customContextMenuRequested`, and shows `cellContextMenu`. The menu actions did not change. No other module used the attribute.
- **Completion criteria:** the cell context menu opens and its actions work (manual test or with `pytest-qt`). ✅ automated (2026-12-07: new `tests/gui/test_ResultTableCellMenu.py`, 4 tests with a real `MyResultTable` and the English texts: `cellMenu` stays a method, the menu has its four actions, a right-click shows it at the click position, and the copy table action copies the table; the 4 fail without the change. Full suite: Windows and Linux 519 passed, 2 skipped). Manual check on Windows ✅ (2026-12-07: the cell menu opens at the click position and its four copy actions work; confirmed by the developer in the batch review).

#### LUCK-019 — `UploadDBWidget` broken (feature disabled)
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Problem:**
  - It passes a `CssHandler` object to `setStyleSheet` (`TypeError` when opening the window).
  - It calls `self.quit()` on a `QMainWindow`, which has no such method.
  - `UploadDB` redirects `sys.stdout` globally from a thread and closes it inside the loop (breaks with several files).
  - It depends on `sparky_bc`, removed from `requirements.txt`.
  - The menu action (`actionFile_to_lz`) is disabled.
- **Evidence:** `src/MyPackages/UploadDBWidget.py`; `create_menus.createPMenu` (`actionFile_to_lz.setDisabled(True)`); `execute_methods.runFile_to_lz`. Source: A1 §2 and §6 point 18.
- **Recommended solution:** developer decision: repair it with a supported dependency or retire the feature (retiring requires explicit authorization).
- **Dependencies:** related to LUCK-051 (dependencies).
- **Decision of the developer (2026-12-10):** retire the feature (explicit authorization: "Retirar la función").
- **Implementation (2026-12-10, branch `feat/batch-LUCK-011-019-103-104`):**
  - Removed: `src/MyPackages/UploadDBWidget.py`, `src/resources/ui/UploadLZ.ui`, and the icons only it used (`eye.png`, `no-eye.png`, `upload.png`).
  - `MyPackages/__init__.py`, `execute_methods.py` (`runFile_to_lz` and its import), `MainWindow.py` (binding), `create_menus.py` (`actionFile_to_lz` in the SQL menu), `set_shortcuts.py`: the action and its shortcut removed.
  - `config_shortcut.yaml`: `sql.ufftlz` removed; `i18n` (en-US and es-CO): `sql.ufftlz` and the `upload-to-db` section removed; `requirements.txt`: the commented `sparky_bc` line removed.
  - The user's settings of an older version keep `sql.ufftlz` (the merge of LUCK-037 keeps the user's keys); no action uses it.
  - Tests: `test_requirements.py` (no disabled feature module left), `test_silencedExceptions.py` (the three entries of `UploadDBWidget` removed), `test_AppPaths.py` (at least 12 icons in the `.ui` files instead of 16).
  - Integration with `dev_1.2.0` (2026-12-10, rebase): the page `docs/source/reference/MyPackages.UploadDBWidget.rst` (LUCK-130) and its line in `reference/index.rst` removed; the limit of `tests/unit/test_docstrings.py` (LUCK-132) lowered from 260 to 244.
- **Completion criteria:**
  - Decision recorded. ✅ (2026-12-10)
  - Tests: the module, the `.ui` file, the menu action, its function, its texts and its shortcut are gone. ✅ (2026-12-10, new test in `tests/gui/test_placeholders.py`. Full suite: Windows 1034 passed, 1 skipped; Linux 1033 passed, 2 skipped)
  - Manual check on Windows and Linux: LUCK starts and the SQL menu no longer shows the upload option. ✅ (2026-12-10, after the rebase on `dev_1.2.0`: the developer checked LUCK started from the branch on Windows, "Todo funcionó en Windows", and on Linux, WSL with X11, "Todo funcionó en Linux". Full suite: Windows 1431 passed, 5 skipped; Linux 1434 passed, 2 skipped)

#### LUCK-055 — `PolarsModel` row/column counts ignore the parent index
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `PolarsModel.rowCount` and `columnCount` return the DataFrame size for any parent index. Qt requires table models to return 0 when the parent is valid; otherwise every cell reports children. `QTableView` does not ask for children, so no visible failure is known, but views or proxy models that walk the tree (and Qt's model tester) get an inconsistent model.
- **Evidence:** `src/MyPackages/MyResultTable.py` → `PolarsModel.rowCount`, `PolarsModel.columnCount`. Found during LUCK-000; reproduced by `tests/gui/test_PolarsModel.py::testModelPassesQtConsistencyChecks` and `::testCellsHaveNoChildren` (both xfail).
- **Recommended solution:** return 0 when `parent.isValid()`, keeping the current signatures.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-055-model-parent-index`, merged into `integration/batch-007-055-056-048-061`):** authorized by the developer as part of a batch of five tasks. `PolarsModel.rowCount` and `columnCount` return 0 when the parent index is valid and the DataFrame size otherwise; the signatures do not change. No caller passes a parent.
- **Completion criteria:**
  - Both xfail markers are removed and the tests pass. ✅ (2026-12-07: `testModelPassesQtConsistencyChecks` and `testCellsHaveNoChildren` pass without the marker and fail without the change; two new tests check the top-level counts and the Qt consistency checks with an empty result. Full suite: Windows and Linux 500 passed, 2 skipped, 1 xfailed)
  - The results table still displays, sorts and filters data (manual check). ✅ (2026-12-07, Windows: confirmed by the developer in the batch review)

#### LUCK-078 — An uncaught exception in a slot closes LUCK silently
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** PyQt6 ends the application when a Python exception escapes from a slot and no `sys.excepthook` handles it. LUCK does not install one, so any such error closes the application with no message, without `closeEvent` (session, recorded log and connections are not closed) and without a line in the debug log. Seen on 2026-12-06 with LUCK-077: the process ended and nothing explained why.
- **Evidence:** `src/Luck.py` (no `sys.excepthook`); `src/MyPackages/utils/execute_methods.py` → `processHistory` (example of an exception in a slot). During the check of LUCK-049 a diagnostic launcher with its own `sys.excepthook` kept LUCK running and recorded the exceptions.
- **Recommended solution:** install a `sys.excepthook` in `Luck.py` that writes the full traceback to the debug log and shows a short error message to the user, keeping LUCK running; keep the default behavior for `KeyboardInterrupt`.
- **Dependencies:** related to LUCK-077.
- **Implementation (2026-12-06, branch `fix/LUCK-078-uncaught-exception-handler`):** authorized by the developer.
  - `src/Luck.py`: new `handleUncaughtException`, installed as `sys.excepthook` in `main()` right after `setupLogging()`. It writes the full traceback to the debug log (CRITICAL, "Uncaught exception, LUCK keeps running") and calls `showUncaughtExceptionMessage`, which shows a short critical message in the language of the main window (found by `findMainWindow`; in English before it exists). The message is only shown from the interface thread (an exception in a worker thread is only logged) and never while it is already shown. `KeyboardInterrupt` keeps the default behavior.
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml`: new `msgs.msg4`; the title reuses `msgs.msg3`.
  - LUCK is not restored to a consistent state after the error (that belongs to the task of each error); the message advises saving the work and restarting if something does not respond.
- **Completion criteria:**
  - Test that an exception raised in a slot is written to the debug log and does not end the application. ✅ (2026-12-06, `tests/gui/test_uncaughtExceptions.py`, Windows and Linux; includes a real application run in a child process, with a control run that shows PyQt6 ending it without the handler)
  - Manual check. ✅ (2026-12-06, Windows: LUCK was run unchanged from a launcher outside the repository that raised a test error in a slot 20 seconds after start; the developer saw the message in Spanish and LUCK kept responding normally; `Luck-Debug.log` recorded the error with its traceback and, at the end, "Luck ended well"). Not run on Linux, by the developer's decision: the change does not touch code that behaves differently on Linux, and the automated tests there include a real application run.

#### LUCK-154 — The query thread may never report its end, and it writes the tab data of the interface
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-14, Windows)
- **Registered (2026-12-13):** audit A3 §3 C2; phase A.
- **Problem:** `AsyncExecute.run` only reaches `executionFinished` if nothing fails outside its inner `try` blocks. `self.conn.cursor()` is called outside any `try`: with a closed or broken connection it raises, the signal is not emitted, `cursorIsWorking` stays True and LUCK stays "working" until the user chooses Abandon. The worker also writes `self.parent.tabInfo[self.tab_name]['fetched']` from its thread; `closeTab` lets the user close the tab while its query runs, and then that line raises `KeyError` with the same effect. LUCK-086 fixed one path of this kind, not the general one.
- **Evidence:** `src/MyPackages/AsyncExecute.py:193-195` (`cursor()`), `:205` and `:446-450` (`tabInfo` written from the thread); `src/MyPackages/utils/tabs_methods.py` (`closeTab` does not check `cursorIsWorking`); `src/MyPackages/utils/execute_methods.py:1075` (`endAsyncExecute` only connected to `executionFinished`).
- **Recommended solution:** wrap the body of `run` in `try`/`finally` so that it always marks the pending tasks as failed when needed and emits `executionFinished`; send the `fetched` flag in the result signal and let the interface thread write it, skipping a tab that no longer exists.
- **Dependencies:** none. Related to LUCK-086 and LUCK-179.
- **Completion criteria:**
  - Tests: `cursor()` raising and a tab closed during a truncated query both end with `executionFinished` and `cursorIsWorking` False; no write to `tabInfo` from the worker. ✅ (2026-12-14)
  - The full suite passes on Windows and Linux. ✅ (2026-12-14: Windows; the change does not depend on the operating system, so Linux is left to the CI run of the pull request, as section 1.3 allows)
  - Manual check with `dsn_impala`: close a tab while its query runs, then run another query (recorded). ✅ (2026-12-14, scripted check of the real window, see below)
- **Implementation (2026-12-14, branch `fix/LUCK-154-query-thread-end`):** the recommended solution.
  - `src/MyPackages/AsyncExecute.py`: `run` calls the new `runQueue` (the former body) inside `try`/`except`/`finally`: an unexpected error is logged, the running and waiting tasks are shown as failed with its text (`failPendingTasks`, `errorText`), and `finally` always lowers `working`, emits the result, if any, and `executionFinished`. The new signal `fetchedState(str, bool)` reports whether the result is partial instead of writing `tabInfo` from the thread. `cursor` starts as None; `killProcess` and `closeCursor` accept an executor without a cursor.
  - `src/MyPackages/utils/execute_methods.py`: the slot `setTabFetched` writes the flag in the data of the tab, skipping a closed tab and an abandoned executor; `newAsyncExecute` connects it and `abandonQuery` disconnects it. `src/MyPackages/MainWindow.py`: the injected method.
  - Tests: `tests/sql/test_AsyncExecute.py`, 4 new tests (connection without cursor, unexpected error in the loop, flag reported for a closed tab, stop before the cursor exists); `tests/gui/test_queryThreadEnd.py`, 3 tests with the real thread and the execution methods of the window (broken connection then another query, tab closed during a partial query, the flag reaches the tab). The fakes of `test_abandonQuery.py` and `test_statusTableMenu.py` bind the new slot.
  - Results: execution tests 133 passed; full suite on Windows 1627 passed, 5 skipped.
  - Scripted check with `dsn_impala` (the real `MainWindow`, a temporary user folder, fetch limit 2): a query of 3 rows that sleeps 4 s runs in a second tab; the tab is closed while it runs; the execution ends 3.1 s later with LUCK no longer working, and `SELECT 41 + 1` then runs in the remaining tab and shows 42.

### 3.4 Graphical interface and user experience

#### LUCK-020 — Parameters restored in the wrong tab
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-03, Windows)
- **Problem:** when restoring the session, `MainWindow.__init__` calls `updatePManager((params_manager, dict))`. That function clears the panel of the correct tab, but `addParamToManager` adds the fields to `self.current_pManager`, which is the panel of the last tab created. Result: the fields of all tabs appear in the panel of the last one, and the others remain empty until the text is edited.
- **Evidence:** `src/MyPackages/MainWindow.py` (session restore, approx. lines 592-595); `src/MyPackages/utils/plain_text_edit_methods.py` → `updatePManager`, `addParamToManager`. Source: A2 §2 point 1.
- **Recommended solution:** make `addParamToManager` receive the target `params_manager` (keeping the current default value so other calls do not break) and have `updatePManager` pass it.
- **Dependencies:** related to LUCK-006 (the `print` on line 595) and LUCK-002.
- **Second cause found during implementation (2026-12-03):** after `setPlainText`, each restored editor later emits `textReady` → `findSpecialEntries` → `paramSearcher`, which compared and modified `current_paramsEtl` (the active tab) with the parameters of *another* editor's text, then redrew the active panel. In addition, each field wrote its value through `paramDefiner` into `current_paramsEtl`, so restoring a tab copied its values into the active tab's dictionary (and from there into the saved session).
- **Implementation (2026-12-03, branch `fix/LUCK-020-session-params`):** in `src/MyPackages/utils/plain_text_edit_methods.py`:
  - `addParamToManager(key, value, params_manager=None, params=None)` creates the field in the given manager and binds it to the given dictionary (defaults: active tab);
  - `updatePManager` passes its manager and dictionary;
  - `paramDefiner(value, sender=None, params=None)` writes into the dictionary of the field's tab;
  - `paramSearcher(text, tabData=None)` works on the tab that owns the text;
  - `findSpecialEntries` finds that tab with the new helper `findTabDataByEditor`.
  Calls without the new arguments keep the previous behavior. `MainWindow.py` is unchanged. The shallow copy of `tabInfoTemplate` (LUCK-001) was reviewed and is **not** a cause: `dict_paramsEtl` is always replaced by a new dictionary, so it was not changed.
- **Completion criteria:**
  - Automated test: a 3-tab session restored with the last tab active; each tab shows and keeps its own parameters; editing a field and the text of a background editor update their own tab. ✅ (2026-12-03, `tests/gui/test_paramsManagerTabs.py`; 4 of its 5 tests fail with the former code)
  - Manual check: with a session of 3 tabs with different parameters, each tab shows its own parameters at startup; editing parameters still works. ✅ (2026-12-03, developer)

#### LUCK-061 — Editing any editor marks the active tab as unsaved
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `MyPlainTextEdit.onTextChanged` marks `saved = False` on `tabWidget.currentWidget()`, not on the tab that owns the editor. A text change in a background editor (for example `setPlainText` during the session restore) marks the active tab as unsaved; the restore loop later overwrites `saved` with the session value, so the visible effect is limited.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` → `onTextChanged`. Found during LUCK-020.
- **Recommended solution:** mark the tab that owns the editor (for example with `findTabDataByEditor` from LUCK-020).
- **Dependencies:** related to LUCK-020.
- **Implementation (2026-12-07, branch `fix/LUCK-061-unsaved-owner-tab`, merged into `integration/batch-007-055-056-048-061`):** authorized by the developer as part of a batch of five tasks.
  - `MyPlainTextEdit.onTextChanged` finds the tab of the editor with `findTabDataByEditor` (LUCK-020) instead of using the active tab. The function is imported inside the method, because `plain_text_edit_methods` imports `MyPlainTextEdit` (a module-level import would be circular).
  - Checked orders: during the session restore, `text_editor` is loaded before `saved` (key order of `tabInfoTemplate`), so the session value still wins; when a file is opened, the text is set before the tab is registered in `tabInfo`, so nothing is marked, as before.
- **Completion criteria:**
  - Test that a change in a background editor marks only its own tab. ✅ (2026-12-07: new `tests/gui/test_unsavedTabMark.py`, 5 tests; 3 fail without the change. Full suite: Windows 514 passed, 2 skipped; Linux 513 passed, 3 skipped)
  - The unsaved icon still works in the active tab (manual check). ✅ (2026-12-07, Windows: confirmed by the developer in the batch review)

#### LUCK-021 — `MyTooltip` does not escape HTML
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** `setText` passes the text to `setHtml` without escaping it: values with `<`, `>` or `&` (XML, ODBC errors, comparisons) are shown incorrectly or disappear. The generated HTML is malformed (`<div pre-wrap;'>`). In addition, `clickPosition` is not initialized before `mouseMoveEvent_fm`.
- **Evidence:** `src/MyPackages/MyTooltip.py` → `setText`, `mousePressEvent`, `mouseMoveEvent_fm`. Source: A2 §2 point 3.
- **Recommended solution:** escape with `html.escape` before replacing line breaks, fix the style (`white-space: pre-wrap`) and initialize `clickPosition`. `toClipBoard` must keep copying the original text, not the HTML.
- **Dependencies:** none.
- **Confirmation (2026-12-06):** besides the escaping, `toClipBoard` copied the text with `<br>` instead of the line breaks, because `setText` stored the converted text.
- **Implementation (2026-12-06, branch `fix/LUCK-021-tooltip-escape-html`):** authorized by the developer. `MyTooltip.setText` keeps the original text in `self.text` (copied as it is) and shows `html.escape(text)` with the line breaks as `<br>`, inside `<div style='white-space: pre-wrap;'>`. `__init__` sets `clickPosition = None`. Visible change: consecutive spaces and tabs of the value are kept instead of being collapsed. `html` is part of the standard library.
- **Completion criteria:**
  - Tests: `<a & b>` is shown literally and copied intact; a value with several lines is shown and copied with real line breaks; consecutive spaces are kept; moving the mouse before a click does not fail. ✅ (2026-12-06, `tests/gui/test_MyTooltip.py`: 4 of them failed before the change; Windows and Linux)
  - Manual check on Windows: the tooltip of a cell with `<`, `>`, `&` and line breaks shows the value literally and Copy pastes the original text. ✅ (2026-12-06, LUCK run from the branch, `dsn_impala`: `select '<a & b>' as x, concat('linea 1', chr(10), 'linea 2 <tag>') as y`; the developer confirmed that `<a & b>` is shown complete, the second value is shown in two lines with `<tag>`, and Copy pastes two real lines. The tooltip of an Impala syntax error showed `<tag>` and Copy pasted the message with its spaces: in a monospaced editor the `^` is under the right word. Inside the tooltip the `^` is not aligned, because the tooltip uses the proportional system font; registered as LUCK-087. No errors in the debug log.) Not run on Linux: the change is plain Qt and Python, and the automated tests pass on Linux.

#### LUCK-022 — Hidden numeric filters (between, top 10, average)
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, review by the developer in the batch of five tasks)
- **Problem:** the `between`, `top_10`, `above_avg` and `below_avg` actions have no text in `filtersTexts`, so `headerMenuH` treats them as separators and they never appear. If they were shown, they would fail, because `filterNumColumn` runs `float(value)` before checking the filter type (`float(None)` or `float(tuple)`).
- **Evidence:** `src/MyPackages/MyResultTable.py` → `__init__` (`filtersTexts`, `numFilterActions`), `headerMenuH`, `showNumFilterInput`, `filterNumColumn`; `src/i18n/*.yaml` (`tab-result.filter-value-num`, `tab-result.between`). Source: A2 §2 point 6.
- **Recommended solution:** after LUCK-032, add the texts in both languages and reorder the value conversion according to the filter type.
- **Progress note (2026-12-03, LUCK-032):** `filterNumColumn` now converts the value only for the single-value filters, so `between`, `top_10` and the averages no longer fail on `float(value)`; they use a `Float64` cast. The texts and the menu entries are still missing, and these filters have no tests yet.
- **Dependencies:** depends on LUCK-032. Related to LUCK-009.
- **Implementation (2026-12-07, branch `feat/LUCK-022-numeric-filters`, merged into `integration/batch-022-008-054-087-085`):** authorized by the developer as part of a batch of five tasks.
  - `filtersTexts` has the texts of `between`, `top_10`, `above_avg` and `below_avg`; they already existed in both language files (`tab-result.filter-value-num`), so the four actions now appear in the numeric filter menu.
  - Two defects found while showing them were fixed: `between` asked for the limits with `QInputDialog.getDouble`, which allowed one decimal and values up to about 2*10**9, and compared them as `Float64`; it now asks for text, validates both limits like the other numeric filters (`parseFilterNumber`, `showInvalidNumber`) and compares them without losing precision (`numericFilterMask`, both limits included). `top_10` sorted in descending order with the nulls first, so they were part of the result; the nulls are now left out.
  - The averages are still computed and compared as `Float64` (the nulls are left out by polars).
- **Completion criteria:**
  - Tests: the four filters have a menu text in both languages (a real `MyResultTable` built with the language files); `between` includes both limits, keeps the precision of integers above 2**53, leaves the nulls out on decimals, warns about invalid limits without filtering, and asks for text limits; `top_10` leaves the nulls out and shows every value when there are fewer than ten; above and below average leave the nulls out; "Restore" loads the original table. ✅ (2026-12-07, `tests/gui/test_ResultTableNumFilters.py`: 9 of the new tests failed and 6 passed with the previous code; 19 passed after; Windows and Linux)
  - Manual check on Windows: the four filters appear and work with test data (including nulls); "Restore" returns to the original table. ✅ (2026-12-07, LUCK run from the integration branch, `dsn_impala`, test values 1, 5, null, 12.5 and 30; the developer confirmed that it works correctly)

#### LUCK-023 — Minor syntax highlighting defects
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09, Windows; manual test confirmed by the developer)
- **Problem:**
  1. In `getParenFormat`, the line `error_color = bold = self.otherColors['error'][0]` overwrites `bold` with a color, so parentheses are always bold.
  2. The words from `config_syntax_list.yaml` are not escaped when building the regular expression; a word with special characters would break the pattern.
  3. Multi-line `/* */` comments are only colored on their first line (block state is not used).
- **Evidence:** `src/MyPackages/MySyntaxHighlighter.py` → `getParenFormat`, `updateSettings`, `highlightBlock`. Source: A2 §2 point 9.
- **Recommended solution:** fix the assignment, use `QRegularExpression.escape` on the words, and use `setCurrentBlockState` for multi-line comments.
- **Dependencies:** related to LUCK-012.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-026-005-023-024-108`):**
  1. `getParenFormat` no longer overwrites `bold`: balanced parentheses follow the bold setting of `parenthesis` in the profile. All the bundled profiles set it to `false`, so they are no longer drawn in bold; unbalanced ones keep the `error` style.
  2. The new `wordPattern` escapes each word with `QRegularExpression.escape` and only requires a word boundary next to a letter, digit or underscore (there is no boundary between `)` and a space). The bundled list had `ROW_NUMBER()`, where `()` was an empty group of the pattern, so only `ROW_NUMBER` was colored; the entry is now `ROW_NUMBER`, which keeps that coloring (`ROW_NUMBER()`, `ROW_NUMBER ()`) and the color of its parentheses. `config_syntax_list.yaml` is replaced on a version change (LUCK-037), so the users receive it.
  3. The rule `Coment2I` (`/\*.*`, the rest of the line) is replaced by `Coment2`, applied in the same place of the rule order through the new `blockCommentRanges` and the block state: a comment colors every line up to its `*/`, the code after `*/` keeps its colors, and opening or closing a comment recolors the next lines. A `/*` inside quotes or after `--` opens nothing, as in the query preparation.
  - New `tests/gui/test_syntaxHighlighter.py` (19 tests, real `QTextDocument` with the bundled "Clasico" profile and list): bold of balanced and unbalanced parentheses, words with special characters, boundaries, `ROW_NUMBER`, valid patterns for the bundled list, multi-line comments, recoloring after an edit, comment marks in quotes or line comments, and the ranges of `blockCommentRanges`. 15 of them fail with the previous code.
- **Completion criteria:** manual test with profiles with and without bold, a word with special characters in the list, and a multi-line comment. ✅ (2026-12-09, Windows, LUCK run from the batch branch with an isolated user folder: with the bundled "Gris oscuro" profile (no bold) and with a temporary copy of `src` whose profile sets the parenthesis bold to `true`, balanced parentheses follow the setting and the unbalanced one keeps the error style; `A+B` and `C.*`, added to the syntax list of the isolated folder, are colored while `AAB` and `CXY` are not; a multi-line comment is colored on every line, the code after `*/` keeps its colors and removing or retyping `*/` recolors the next lines; `/*` in quotes or after `--` opens nothing. Confirmed by the developer)

#### LUCK-024 — Minor `MyParamsManager` defects
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09)
- **Problem:**
  1. `actionPaste`: if the clipboard contains JSON that is not an object (a list, for example), it raises `TypeError`.
  2. `createMenu`: the "Save" action (`actionSave`) is created and connected, but not added to the menu.
- **Evidence:** `src/MyPackages/MyParamsManager.py` → `actionPaste`, `createMenu`. Source: A2 §2 point 11.
- **Recommended solution:** validate that the JSON is a `dict`; decide whether "Save" is added to the menu.
- **Dependencies:** none.
- **Decision (developer, 2026-12-09):** show "Save" in the menu ("Mostrar \"Guardar\"").
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-026-005-023-024-108`):**
  1. `actionPaste` ignores JSON that is not an object (a list, a number, a text, `null`), as it already ignored text that is not JSON.
  2. `createMenu` adds "Save" before "Save as". "Save" writes to the parameter file of the tab and asks for a path when the tab has none (`savingChangesP`). Both actions had the same text ("Save parameters" / "Guardar parámetros"), so `tab-paramsManager.save-ass` is now "Save parameters as" / "Guardar parámetros como".
  - New `tests/gui/test_paramsManagerMenu.py` (10 tests; 8 fail with the previous code): pasting `[1, 2]`, `5`, `"text"`, `null`, `true` or text that is not JSON changes nothing; pasting an object adds its parameters; the menu shows the actions in order and "Save" and "Save as" call `savingChangesP` with `save` and `saveAs`; the two texts differ in both languages.
- **Completion criteria:** pasting `[1,2]` does not raise an exception; the menu shows the agreed actions. ✅ (2026-12-09: `test_paramsManagerMenu.py` 10 passed; full suite Windows 845 passed, 1 skipped; Linux (WSL) 844 passed, 2 skipped)

#### LUCK-025 — Minor `MyTreeView` defects
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Problem:**
  1. A database with no tables has no children, so `showMenu` treats it as a table and does not offer "Refresh".
  2. `updateTables` only adds tables; it never removes the ones deleted on the server.
  3. `saveState` stores indexes of the filtered model (`QModelIndex`) that become invalid when the filter changes.
- **Evidence:** `src/MyPackages/MyTreeView.py` → `showMenu`, `updateTables`, `saveState`, `restoreState`. Source: A2 §2 point 12.
- **Recommended solution:** distinguish database and table by tree level (not by having children), replace the table list of the refreshed database, and store the state by name (or with `QPersistentModelIndex` of the source model).
- **Dependencies:** related to LUCK-031 (`updateTables` runs SQL on the interface thread).
- **Found while implementing (2026-12-10):** clearing the search did not remove the filter: `filterTree('')` restored the expansion but never reset the filter of the proxy model, so the tree kept showing only the items that matched the last text (confirmed by a test that fails with the previous code). It is fixed here, since the completion criteria include a search that filters and restores.
- **Implementation (2026-12-10, batch branch `feat/batch-LUCK-046-045-017-025-071`):**
  1. New `isDatabaseItem(item)` (first level of the tree), used by `showMenu` and by Ctrl+C instead of `hasChildren()`: a database without tables opens the database menu, with "Refresh".
  2. `endUpdateTables` replaces the table list of the refreshed database with the tables of the server, so deleted tables disappear and a database whose tables were all deleted becomes empty. A failure (an error, or no answer) keeps the tables as they were.
  3. `saveState` stores the expansion by database name and `restoreState` applies it to the rows of the model after the filter is removed; `filterTree('')` now resets the filter first.
  - New `tests/gui/test_treeViewDatabases.py` (12 tests, real `MyTreeView`, fake MainWindow): an empty database is a database and offers "Refresh" (`SHOW TABLES IN empty;`); a table still opens the table menu; a refresh removes deleted tables, adds new ones and leaves the other databases; a database whose tables were all deleted becomes empty; three kinds of failed refresh keep the tables; a search filters and clearing it shows every database again; clearing it restores the expanded databases; the state is saved by name; a click outside the items opens no menu. 7 of them fail with the previous code.
- **Completion criteria:** tests with an empty database, a deleted table, and a search that filters and restores. ✅ (2026-12-10: `test_treeViewDatabases.py` 12 passed; full suite Windows 890 passed, 1 skipped; Linux (WSL) 889 passed, 2 skipped)

#### LUCK-026 — Copy as filter and non-rectangular selection
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09, Windows; manual check confirmed by the developer)
- **Problem:**
  1. `copyAsFilter` does not escape single quotes in values (`O'Brien` generates invalid SQL).
  2. `copySelected` uses the cross product of the selected rows and columns, so a non-rectangular selection copies unselected cells.
- **Evidence:** `src/MyPackages/MyResultTable.py` → `copyAsFilter`, `copySelected`. Source: A2 §2 point 13.
- **Recommended solution:** double the single quotes in values; for non-rectangular selections, define the behavior (for example, empty cells where nothing is selected).
- **Dependencies:** related to LUCK-018 and LUCK-050.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-026-005-023-024-108`):** authorized by the developer as part of a batch of five tasks ("Sí, empieza el lote en una rama propia"). The behavior for non-rectangular selections is the one proposed to the developer when the batch was chosen: the cells that were not selected stay empty.
  - `src/MyPackages/MyResultTable.py`: new `selectionBlocks` (the ranges of the selection, now shared with `selectionSummary`) and `selectedCellMask`, which returns, for a selection that is not a rectangle, which cells of the copied rectangle were selected; it returns `None` for a rectangle, so the usual case computes nothing more. `copySelected` is unchanged (it still returns the rectangle, as checked by the tests of LUCK-089).
  - `frameToClipboardText` takes an optional `mask`: the cells that were not selected are written empty. `copySelectedValue` and `copySelectedValueH` pass it.
  - `copyAsFilter` only uses the selected cells of each column, and writes text values with the new `sqlStringLiteral`, which doubles the single quotes (`'O''Brien'`), in `=` and in `IN`. The conditions are joined with `\nAND ` instead of building the text and stripping the last `AND` with `rstrip`.
  - Tests (`tests/gui/test_ResultTableSelection.py`, with a real Qt selection): for every selection scenario the copied text (with and without header) equals a reference built cell by cell from Qt's selected indexes; an L-shaped selection leaves the other cells empty; a rectangle needs no mask; `copyAsFilter` doubles the quotes in `=` and `IN`, and only uses the selected cells of an L-shaped selection. 12 of them fail with the previous code. The fake table of `tests/unit/test_clipboardCopy.py` now reports a rectangular selection.
- **Completion criteria:** tests with a value containing a quote and with an L-shaped selection. ✅ (2026-12-09: `test_ResultTableSelection.py` 85 passed; full suite Windows 795 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 794 passed, 2 skipped)

#### LUCK-027 — `replaceAll` does not group undo
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, batch review by the developer)
- **Problem:** each replacement is an independent undo step; Ctrl+Z reverts them one by one.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `replaceAll`. Source: A2 §2 point 16.
- **Recommended solution:** wrap the replacements in `beginEditBlock()` / `endEditBlock()`.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-027-replace-all-undo`, merged into `integration/batch-058-027-010-074-006`):** authorized by the developer as part of a batch of five tasks. `replaceAll` opens an edit block (`beginEditBlock`) on a cursor of the editor before the search loop and closes it in a `finally` (`endEditBlock`). The edit block belongs to the document, so it groups the insertions made with the cursors that `find` selects. The search and the replacement themselves did not change.
- **Completion criteria:** after "Replace all", a single Ctrl+Z restores the original text (test recorded). ✅ (2026-12-07: new `tests/gui/test_replaceAll.py`, 4 tests with a real `QPlainTextEdit`: every occurrence is replaced, one undo restores the original text and leaves nothing more to undo, one redo reapplies every replacement, and a text without matches is unchanged; the undo test fails without the change. Full suite: Windows and Linux 545 passed, 2 skipped)

#### LUCK-063 — Log closing line is appended to the last entry
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-05, Windows; automated tests also on Linux)
- **Problem:** when the log recording ends, the closing block (`=====` / "Log recording ended" / `=====`) starts on the same line as the last entry, for example `  [EXECUTION TIME]: 0 Sec=============`. Log entries are written with a leading line break and no trailing one (`AsyncExecute.toLog`, and the DSN change line in `execute_methods`), while the closing block in `recLog` assumes it starts on a new line.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `recLog` (closing write); `src/MyPackages/AsyncExecute.py` → `toLog`. Reported by the developer on 2026-12-05 from a real log file, during the manual check of LUCK-043. Note: "Confirmed (test)" here means reproduced by running the application; no xfail test exists yet.
- **Recommended solution:** start the closing block with a line break in `recLog`, keeping the entry format unchanged.
- **Dependencies:** none.
- **Implementation (2026-12-05, branch `fix/LUCK-063-log-closing-line`):** the closing write in `recLog` now starts with a line break. The entry format (`toLog`, DSN change line) is unchanged. A recording ended without entries now has one blank line before the closing block, like the one already present between the header and the first entry.
- **Completion criteria:**
  - Test that the closing block starts on its own line after an entry. ✅ (2026-12-05, `tests/unit/test_logRecording.py`)
  - Manual check of a recorded log on Windows. ✅ (2026-12-05, confirmed by the developer)

#### LUCK-069 — Parenthesis colors remain on a line after its parentheses are deleted
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Problem:** the parenthesis results only contain the lines that still have parentheses, and only those blocks get new data. A line whose parentheses were all deleted keeps its previous `ParenthesisBlockData`, so the highlighter keeps coloring the old columns, which may now hold other characters.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `paintParentheses` (since LUCK-012; before, `AsyncEditor.processTextEditor`); `src/MyPackages/MySyntaxHighlighter.py` → `highlightBlock`. Observed by the developer in daily use (reported on 2026-12-05); no automated test yet.
- **Recommended solution:** in `paintParentheses`, clear the parenthesis data of the blocks that are not in the results.
- **Dependencies:** LUCK-012 (VERIFIED; same code). Related to LUCK-023.
- **Implementation (2026-12-07, branch `fix/LUCK-069-clear-stale-parentheses`):** authorized by the developer. `paintParentheses` now walks every block of the document: the lines in the results get their data as before, and the lines that had parentheses and are not in the results get an empty list. Empty results (`{}`, every parenthesis deleted) clear every line; before, `if results:` skipped them. `None` still changes nothing. The cleared lines outside the visible area are rehighlighted too, or they would show the old colors when scrolled to; the visible lines are rehighlighted as before. The processing in the editor thread does not change.
  - The second problem seen in daily use, the text typed while the parentheses are computed, is LUCK-070 and was not changed.
- **Completion criteria:**
  - Tests: a line whose parentheses were deleted has no parenthesis data after the next update, also after typing over the lines and processing the new text; empty results clear every line; missing results (`None`) keep the data; a cleared line outside the view is rehighlighted, without rehighlighting the whole document. ✅ (2026-12-07, `tests/gui/test_asyncEditorThread.py`: the 5 new tests, 4 failed and 1 passed (`None`) with the previous code; all pass after; Windows and Linux)
  - Time of `paintParentheses` with 10,000 lines (Windows, median of 5 runs): 8.6 ms with parentheses on every line (before 9.7 ms) and 7.6 ms with parentheses on 1 line in 10 (before 1.3 ms). ✅ (2026-12-07)
  - Manual check on Windows and Linux. ✅ (2026-12-07, by the developer: deleting the parentheses of a line, deleting every parenthesis, a long script edited at the top, and replacing the whole text leave no old colors)

#### LUCK-070 — Text typed while the parentheses are being computed is not processed
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Problem:** `findSpecialEntries` does not send the text while `asyncEditor.working` is true, and nothing sends it again when the processing ends. The changes typed during the computation are not processed, so the parenthesis colors do not match the text until the next key press. The `working` flag is also read from the interface thread and written from the editor thread without synchronization.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `findSpecialEntries`; `src/MyPackages/AsyncEditor.py` → `processTextEditor`. Observed by the developer in daily use (reported on 2026-12-05); no automated test yet.
- **Recommended solution:** remember on the interface thread that a newer text is waiting, and send the latest text of that editor when the results arrive (`paintParentheses`); keep the state on the interface thread. Results computed for an older text should not be applied over a newer one.
- **Dependencies:** LUCK-012 (VERIFIED; same code).
- **Implementation (2026-12-07, branch `fix/LUCK-070-queue-parenthesis-text`):** authorized by the developer.
  - `MainWindow` keeps the text being processed (`parenthesisInFlight`, editor and text) and the latest waiting text of each editor (`pendingParentheses`), on the interface thread; the interface no longer reads `asyncEditor.working`.
  - `findSpecialEntries` sends the text if nothing is being processed (`sendParenthesisText`); otherwise it keeps it as the waiting text of its editor, replacing an older one. An empty text is processed too, so the colors of the deleted text are cleared.
  - `paintParentheses` applies the results (the previous body, now `applyParentheses`) only if the editor still has the text that was sent and still exists; then it sends the oldest waiting text (`sendPendingParenthesisText`), skipping the editors of closed tabs (`sip.isdeleted`).
  - `AsyncEditor.processTextEditor` computes the results in the new `findParentheses`; if it fails, the error is logged and `finished` is emitted with `None`, so the waiting texts are not blocked.
  - Also fixed by the same change: when several tabs sent their text at once (a restored session), only the first one was processed.
  - Test fakes: `makeFakeMain` has the two new attributes; the fixture of `tests/gui/test_paramsManagerTabs.py` marked the worker as busy with `asyncEditor.working` and now does it with `parenthesisInFlight`, with the same effect (no text is sent).
- **Completion criteria:**
  - Tests: a text sent while processing is sent when the results arrive and its colors are applied; results of an older text are not applied; only the latest text of an editor is sent; the texts of several editors are all processed; closed editors are skipped and their results ignored; missing results still send the next text; an empty text is processed and clears the colors; a failed processing still emits `finished`. ✅ (2026-12-07, `tests/gui/test_parenthesisQueue.py`: 10 failed with the previous code, 10 passed after; Windows and Linux)
  - Manual check with fast typing on Windows and Linux. ✅ (2026-12-07, by the developer: fast typing on a 2,000-line script, restored session with several tabs, closing a tab right after typing, emptying the editor. On Linux (WSL2) the restored tabs got their colors a few seconds after the window opened, on Windows almost at once; the computation of a 2,000-line text takes about 23 ms, so the delay comes from the slower start of LUCK under WSL2 (software rendering), not from the queue)

#### LUCK-071 — Table assistants are not available in the tree context menu
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Problem:** the table assistants (`config_assistant.yaml`) are only in the editor **Assistant** menu, and they take the table from the editor text (`identifyTable`). The context menu of a table in the tree only offers copy name, collapse and collapse all, so the developer has to write or select the table name in a script before using an assistant.
- **Evidence:** `src/MyPackages/utils/create_menus.py` (assistant menu built from `list_assist`, `triggered → runAssist`); `src/MyPackages/MyTreeView.py` (table context menu `menu2`); `src/Settings/config_assistant.yaml`. Requested by the developer on 2026-12-05 while checking LUCK-031.
- **Decisions of the developer (2026-12-05):**
  - Only the assistants whose results have few columns. Proposed list, to be confirmed before implementing: Count, Count by ingestion, Count by f_analisis, Copy columns, Describe, Show create table. Excluded: Select limit / Select all (every column of the table), Describe extended / formatted, Show partitions, Show table stats, Compute (incremental) stats (they change the table statistics), Count by {input}, Explain, and the database-level assistants (Show zones LZ, Show tables of zone).
  - The rows are limited to the fetch limit of the session (`fetch-limit`), like any query.
  - The results are shown in the active script tab, like the assistants of the editor.
  - If a query is already running in the active tab, the developer is warned and the assistant is not run (not queued).
- **Recommended solution:** add an assistants submenu to `menu2`, built from the allowed entries of `list_assist`, and run them for the table of the clicked tree item (database and table name) through the existing assistant flow (`runAssist` / `finishAssist`, metadata worker of LUCK-031 for the `DESCRIBE`), so that the query goes through `runQueries` and `AsyncExecute` (which already applies the fetch limit). No change to the editor assistants.
- **Dependencies:** depends on LUCK-031 (same assistant flow and metadata worker).
- **Decisions of the developer (2026-12-10):** the proposed list is confirmed ("Confirmo la lista").
- **Change of requirement (developer, 2026-12-10, during the manual check on Windows):** the results must be shown in the result table of the ecosystem tab, where the DESCRIBE of a clicked table is shown, not in the last active script tab ("deberia mostrarse en la tabla de resultados de ecosystem"). As a consequence the assistants run in the metadata worker (own connection), so the warning while a query is running is removed ("Quitar el aviso"), and the rows are cut to the fetch limit ("Recortar al límite"). This replaces the decisions of 2026-12-05 on the active tab and on the warning, and the first implementation of 2026-12-10 that followed them (assistant queries sent to `runQueries`, warning `tab-eco.tree.assist-busy`); that code was removed before the commit.
- **Implementation (2026-12-10, batch branch `feat/batch-LUCK-046-045-017-025-071`):**
  - `MyTreeView`: new `treeAssistants` (Count, Count by ingestion, Count by f_analisis, Copy columns, Describe, Show create table); the table menu (`menu2`) has an "Assistant" submenu (existing text `sql.assistant`), filled by the new `fillAssistMenu` for the clicked table (`database.table`) and hidden if the settings have none of them.
  - New `MyTreeView.runAssistOnTable` / `endAssistOnTable`: same flow as the DESCRIBE of a clicked table (running status, connection check, label of the ecosystem tab with the assistant and the table, `requestMetadata('describe', …)`, only the last request is shown) and the answer emitted with `describeReady` to the ecosystem result table, cut to the fetch limit (`fetch`). "Count by ingestion" first asks for the DESCRIBE and then for the count (a table without ingestion columns shows the new text `tab-eco.tree.no-ingestion`, English and Spanish); "Copy columns" copies the names, as in the editor, and shows the DESCRIBE.
  - New module function `MyTreeView.ingestionCountQuery`, the query of "Count by ingestion", now also used by `execute_methods.finishAssist` (same query as before). The editor assistants are otherwise unchanged.
  - New `tests/gui/test_treeAssistants.py` (20 tests, real `MyTreeView`, answers of the worker given by hand): the chosen list exists in the bundled settings; the submenu offers exactly those assistants, runs them for the clicked table, skips the ones missing from the settings, is hidden without any and is not repeated; the result goes to the ecosystem table cut to the fetch limit and nothing goes to the editor execution; a running query does not block them; "Count by ingestion" in two steps and without ingestion columns; "Copy columns"; a failure, an older answer and a missing connection; other assistants run nothing; `ingestionCountQuery` without ingestion columns; the new text in both languages.
- **Completion criteria:** tests that the submenu contains only the allowed assistants, that the query uses the table of the tree item and goes to the active tab, that the rows are limited to the fetch limit, and that a warning is shown and nothing is run while a query is running in the active tab; manual check with `dsn_impala` on Windows and Linux. The parts on the active tab and on the warning were replaced by the change of requirement above.
  - Automated part ✅ (2026-12-10: `test_treeAssistants.py` 20 passed; full suite Windows 910 passed, 1 skipped; Linux (WSL) 909 passed, 2 skipped). Manual check with `dsn_impala` ✅ (2026-12-10: on Windows, after the change of requirement, and on Linux (WSLg, Wayland) the submenu shows the six assistants and their results appear in the result table of the ecosystem tab, also while a query runs in the editor; confirmed by the developer).

#### LUCK-072 — Restarting LUCK after a language change skips the closing tasks
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `applySelectedLanguage` saves the language and calls `restartApp`, which starts a new process and ends the current one with `QApplication.exit(0)`. The window is not closed, so `closeEvent` does not run: the tab session is not saved (`saveSession`), a log being recorded is not saved (`recLog`), the threads are not stopped in order, the connections are not closed by LUCK (LUCK-030, LUCK-031) and "Luck ended well" is not written. Tabs changed since the last save of the session may not be restored after the restart.
- **Evidence:** `src/MyPackages/MainWindow.py` → `restartApp`; `src/MyPackages/utils/window_methods.py` → `applySelectedLanguage`, `closeEvent`. Observed on 2026-12-06 during the manual check of LUCK-037: after a language change, the debug log has a new start without the "Luck ended well" line of the previous session. On Linux (WSL2), the same restart also printed `QObject::killTimer: Timers cannot be stopped from another thread` and `QObject::~QObject: Timers cannot be stopped from another thread`: the metadata thread (LUCK-031) is not stopped, so its idle timer is destroyed from the main thread at exit.
- **Recommended solution:** run the closing tasks before the restart, for example by closing the main window (so that `closeEvent` runs) and starting the new process only when the close is accepted; keep the language saved before the restart.
- **Dependencies:** related to LUCK-030 and LUCK-031 (closing of the connections and of the metadata thread).
- **Implementation (2026-12-06, branch `fix/LUCK-072-restart-runs-closing-tasks`):** authorized by the developer. `restartApp` (`src/MyPackages/MainWindow.py`) first closes the window, so `closeEvent` runs its closing tasks (settings, session, recorded log, "Luck ended well", connections and threads), and only then starts the new process and ends the current one. If the close is refused, nothing is restarted. The new process now reads a session that was already saved. `applySelectedLanguage` is unchanged: the language is still saved before `restartApp`.
- **Completion criteria:**
  - Test that `restartApp` runs the closing tasks (session saved, log saved, connections closed) before starting the new process. ✅ (2026-12-06, `tests/gui/test_restartApp.py`, Windows and Linux)
  - Manual check on Windows and Linux: change the language with open tabs and a log being recorded, and check that the tabs are restored, the log is saved and "Luck ended well" is written. ✅ (2026-12-06)
    - Windows: es-CO → en-US. The developer confirmed the tabs and the recorded log; `Luck-Debug.log` has "Luck ended well" at 11:54:16 and the new start at 11:54:17; the session files were saved at 11:54.
    - Linux (WSL2): en-US → es-CO and es-CO → en-US. The closing tasks ran ("Luck ended well", session saved) and the `QObject::killTimer` warnings no longer appear. In the first run the new process did not start: WSL ends the child processes when the `wsl.exe` command that launched LUCK returns (checked with a `sleep` child: it survives only when started in its own session with `setsid`). This is a test environment effect, also present before the change. Launched with `setsid`, the developer confirmed the restart, the tabs and the recorded log; "Luck ended well" at 11:57:11 and the new start at 11:57:12, with no Qt warnings.

#### LUCK-080 — Restarting the packaged application passes its own path as an argument: LUCK does not reopen after a language change
- **Type:** Confirmed (test) (until 2026-12-09: To verify) · **Priority:** 🟠 P1 (raised from P2 on 2026-12-09: the packaged build is the main distribution channel, and a language change closes LUCK without any message) · **Status:** 🟩 VERIFIED (2026-12-09: Windows PyInstaller build, manual check; automated tests on Windows and Linux)
- **Problem:** `restartApp` starts the new process with `[sys.executable] + sys.argv`. From the source code this is `python Luck.py`, which is correct. In a PyInstaller build (the code of `Luck.py` handles its `_internal` folder), `sys.executable` is the executable and `sys.argv[0]` is the executable too, so the command would be `Luck.exe Luck.exe`. `parseArguments` would then reject the extra argument (`unrecognized arguments`) and the new process would end at once: after a language change LUCK would close and not open again. Not checked: no packaged build was available.
- **Evidence:** `src/MyPackages/MainWindow.py` → `restartApp`; `src/Luck.py` → `parseArguments`. Found on 2026-12-06 while analyzing LUCK-072.
- **Recommended solution:** first check it with a packaged build (Windows, MSIX and Linux if applicable). If confirmed, start the new process with `sys.argv[1:]` when `sys.frozen` is set (`[sys.executable] + sys.argv[1:]`), keeping the current command from the source code.
- **Dependencies:** related to LUCK-072 and LUCK-067 (checks with the packaged build).
- **Note (2026-12-09):** the PyInstaller build of LUCK-100 (`packaging/build.py`), started in Windows Sandbox and in WSL, is enough for the check; it does not need the MSIX.
- **Confirmed (2026-12-09, Windows PyInstaller build):**
  - The restart command, simulated: `Luck.exe` started with its own path as argument (what `[sys.executable] + sys.argv` gives in the build) ends at once with exit code 2, `Luck.exe: error: unrecognized arguments: C:\Luck\dist\Luck\Luck.exe`, before writing its debug log; started without arguments, it keeps running.
  - Manual check by the developer, with an isolated user folder: after a language change LUCK closed and did not open again. The debug log ends with "Luck ended well" (the orderly close of LUCK-072 ran) and shows no second start; no `Luck.exe` process was left. The user sees no message.
- **Implementation (2026-12-09, branch `fix/LUCK-080-frozen-restart`):** authorized by the developer.
  - New module function `restartCommand()` in `MainWindow.py`: from the source code it returns `[sys.executable] + sys.argv` (unchanged, `python Luck.py ...`); when `sys.frozen` is set it returns `[sys.executable] + sys.argv[1:]`, so the executable is not passed to itself and the arguments LUCK received (such as `--debug`) are kept. `restartApp` starts `restartCommand()`; the order of LUCK-072 (close the window and its tasks first, then the new process, then the exit) is unchanged.
  - Tests in `tests/gui/test_restartApp.py` (5 new): the command from the source code; the command in the build, with and without arguments; that `parseArguments` of `Luck.py` accepts the command of the build; that `restartApp` starts the command of `restartCommand`.
  - Windows build rebuilt with `packaging/build.py --smoke-test`: complete, and it starts.
- **Completion criteria:**
  - With a packaged build, changing the language restarts LUCK in the new language (manual check recorded). ✅ (2026-12-09: Windows build with the fix, isolated user folder; the developer changed the language and LUCK reopened in the new language. Debug log: "Luck ended well" at 03:50:36, then a second start at 03:50:38 with the same user folder; the new `Luck.exe` process kept running)
  - Test of the restart command for the source and frozen cases. ✅ (2026-12-09: `tests/gui/test_restartApp.py`, 8 passed; full suite Windows 732 passed, 1 skipped; Linux 731 passed, 2 skipped)

#### LUCK-077 — LUCK closes when a query runs after a language change (history columns)
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** `processHistory` builds the query history with column names translated to the current language (`tab-eco.history.*`) and stacks the new row on the saved history (`session_history.pkl`). After a language change, the saved history has the column names of the other language, so `vstack` raises `polars.exceptions.ShapeError: unable to vstack, column names don't match: "Tipo" and "Type"`. The exception is raised in a Qt slot (`asyncExecute.inProcess`) and is not caught: LUCK closes without a message at the first query (see LUCK-078), every time, until the language is changed back or the history file is removed. The type values (`type-u`, `type-b`) are stored translated too.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `processHistory`; `src/MyPackages/SessionHandler.py` (history saved with pickle). Reproduced on 2026-12-06 during the manual check of LUCK-049 on Windows: with a diagnostic launcher that catches uncaught exceptions, 25 `ShapeError` were recorded, one per query of the block; without it, LUCK closed at the first query and the recorded log only had its header.
- **Recommended solution:** store the history with fixed internal column names (and type values) and translate them only when the history is shown; when loading a history saved with translated names, rename its columns to the internal names (both languages are known), and if it cannot be read, start a new history instead of failing.
- **Dependencies:** related to LUCK-078 (silent closing), LUCK-072 (language change) and LUCK-035 (pickle sessions).
- **Implementation (2026-12-06, branch `fix/LUCK-077-language-independent-history`):** option A, authorized by the developer.
  - `execute_methods.py`: the history is stored with internal columns (`type`, `time`, `query`, `params`) and type values (`single`, `block`). New `normalizeHistory` converts a saved history to that format: the columns are renamed by position (their order never changed) and the type values of every language in `i18n` are mapped back; a history with another shape is replaced by an empty one and logged. New `historyForDisplay` returns a copy with the headers and type values of the current language. `processHistory` uses both.
  - `ecosystem_methods.py`: the history loaded at startup is normalized and shown translated.
  - `MainWindow.py`: method bindings.
  - Existing histories are converted the first time they are loaded or extended; no row is lost.
- **Completion criteria:**
  - Tests that a history saved in one language is extended after changing to the other language without error, and that an unreadable history does not stop the execution. ✅ (2026-12-06, `tests/unit/test_queryHistory.py`, Windows and Linux)
  - Manual check: run queries, change the language, run queries again. ✅ (2026-12-06, Windows: the developer confirmed that LUCK does not close and the whole history is shown in the new language). Not run on Linux, by the developer's decision: the change does not touch code that behaves differently on Linux, and the automated tests pass there.

#### LUCK-092 — A query run in a new tab executes the text of the previous tab
- **Type:** Confirmed (test) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** `newScriptTab` activates the new tab with `setCurrentIndex` before registering it in `tabInfo`. The `tabChanged` slot runs at that moment, `bindCurrentTab` finds no data for the tab and returns, so `current_etlEditor`, `current_result`, `current_pManager` and `current_tabName` keep pointing to the previous tab. Running a query in the new tab therefore executes the text of the previous tab's editor (`identifyQuery`, `runLongTask` and the other entry points read `current_etlEditor`) and shows its results and status in that tab; the new tab shows nothing. Any SQL of the previous tab, including statements that change data, can run without the user seeing it. Switching to another tab and back rebinds the references. Same cause: the parameters of a `.sqlp` companion file are read but not shown when a file is opened.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `newScriptTab` (end of the function); `src/MyPackages/MainWindow.py` → `bindCurrentTab`, `tabChanged`; `src/MyPackages/utils/execute_methods.py` → `identifyQuery`, `runShortTask`, `runQueries`. Reported by the developer on 2026-12-07 and reproduced with the real `MainWindow`: after `newScriptTab()`, `current_etlEditor` is still the editor of the previous tab; after opening a file with a companion `.sqlp`, the parameters panel is empty. Version 1.1.0 called `self.tabChanged()`, `findSpecialEntries` and `updatePManager()` at the end of `newScriptTab`; commit `136373d` (2026-12-03, only in `dev_1.2.0`) left the three calls commented out with the note `#PENDING: Drop if no errors`. The published 1.1.0 is not affected.
- **Recommended solution:** call the three functions again at the end of `newScriptTab`, once the tab is registered.
- **Dependencies:** none. Related to LUCK-002 and LUCK-020 (tab references).
- **Implementation (2026-12-07, branch `fix/LUCK-092-new-tab-binding`):** authorized by the developer, who chose the priority P0.
  - `newScriptTab` calls again, after registering the tab in `tabInfo`: `self.tabChanged()` (binds the references and updates the status bar), `self.findSpecialEntries(textEditor, textEditor.toPlainText())` (the parameters of the text, for the editor of the new tab instead of `current_etlEditor`) and `self.updatePManager()` (shows the parameters of the companion file). The `#PENDING` note and the commented code were removed.
  - Session restore: `tabChanged` runs once per restored tab, as in 1.1.0; the restore loop still sets the session values and calls `bindCurrentTab` at the end.
- **Completion criteria:**
  - Tests that a new tab is bound as the current tab, that a query run in it uses its own text (and nothing when it is empty), and that an opened file shows the parameters of its companion file. ✅ (2026-12-07: new `tests/gui/test_newScriptTab.py`, 4 tests with the real `MainWindow`; the 4 fail without the change. Full suite: Windows and Linux 524 passed, 2 skipped)
  - Manual check on Windows: run a query in a new tab (results and status in that tab), open a file with parameters, and restore a session with several tabs. ✅ (2026-12-07: confirmed by the developer; LUCK closed with exit code 0 and restarted without errors)

#### LUCK-109 — The export and unlink buttons of the title bar have no feature
- **Type:** Incomplete feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10: both buttons have their feature, through LUCK-111 and LUCK-112, both verified)
- **Registered (2026-12-10):** by the developer's decision in LUCK-003 ("Ocultar + tarea").
- **Problem:** the title bar of the main window has two buttons, export (`bt_export`) and unlink (`bt_unlink`), planned for 1.2.0, that were only connected to `print`. Since LUCK-003 they are hidden and not connected; their icons, tooltips (`tooltips.tb11`, `tooltips.tb12`) and shortcuts (`buttons.export`, `buttons.unlink`) are kept.
- **Evidence:** `src/MyPackages/MyTitleBar.py` → `creatingBottons`; `src/MyPackages/utils/set_shortcuts.py`.
- **Recommended solution:** define with the developer what each button does, implement it, connect the button and show it again. Until then they stay hidden.
- **Dependencies:** depends on LUCK-003.
- **Completion criteria:** the behavior of each button decided with the developer; tests of each feature; the buttons shown and connected; manual check on Windows and Linux.
- **Note (2026-12-10):** the export button got its feature in LUCK-111 (copy of the results in an independent window); it is shown and connected. The unlink button is still pending.
- **Note (2026-12-10):** the unlink button got its feature in LUCK-112 (results in a second window); it is shown and connected. Both buttons now have a feature: this task can be closed when LUCK-112 is verified.
- **Closed (2026-12-10):** the completion criteria were met by LUCK-111 (export) and LUCK-112 (unlink): the behavior of each button was decided with the developer, each one has its tests, both are shown and connected, and both were checked by the developer.

#### LUCK-111 — Copy the results of a tab to an independent window with a note
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Registered (2026-12-10):** at the developer's request ("registremos una terea e implementemoslas ... Usa uno de los botones ahora ocultos, el que se llama exportar").
- **Problem:** the results of a tab are replaced by the next query run in it. To keep them, the user has to export them to a file or open a new tab and run the query again.
- **Decisions of the developer:** a window with the LUCK style (frameless, LUCK title bar, moved and resized by hand); it copies what the tab shows (with its filters and order), and a status table or a tab without results opens nothing and shows a message; a one-line note at the top, also used as the window title; the table works like the one of the tabs (sort, filter, copy, cell content). It uses the hidden export button (`bt_export`, LUCK-109).
- **Implementation (2026-12-10, branch `dev_1.2.0`, not committed):**
  - New `src/MyPackages/ResultCopyWindow.py`: `ResultCopyWindow(QMainWindow)`, frameless and destroyed when it closes (`WA_DeleteOnClose`). It holds `MyTitleBar(self, menus=False)` (file menu hidden, maximize enabled), the note (`QLineEdit`, placeholder `tab-result.copy-window.note`, its text is the window title; empty, a default title with the tab name and the time) and a `MyResultTable` loaded with a clone of the shown DataFrame. Its `mouseReleaseEvent` does not save the geometry of the main window in the session.
  - `MainWindow.py`: `resultCopyWindows`; the resize functions of `window_methods` bound to `ResultCopyWindow` (here, because `window_methods` imports it); `copyResultsToWindow` bound.
  - `window_methods.py`: `copyResultsToWindow` (checks the current tab, opens the copy with the current theme, keeps it in `resultCopyWindows` until it is destroyed); `forgetResultCopyWindow`; `closeEvent` closes the copies when LUCK closes.
  - `MyTitleBar.py`: `bt_export` shown and connected to `copyResultsToWindow`. `bt_unlink` stays hidden (LUCK-109).
  - `i18n` (en-US and es-CO): new `tab-result.copy-window` (`title`, `note`, `no-results`); `tooltips.tb11` says what the button does now.
- **Known limitations:** the copies keep the theme of the moment they open; selecting cells in a copy updates the rows and columns label of the main window, and the window with the content of a cell of a copy opens over the main window, because the table of the copy uses the main window as its parent, as the tables of the tabs do.
- **Dependencies:** none. Gives the export button of LUCK-109 its feature.
- **Completion criteria:**
  - Tests: the button is shown and connected; the copy holds the shown data (filtered) and keeps it after another query in the tab; the note is the window title; a status table, an empty tab and the ecosystem tab open nothing and show the message; a closed copy is destroyed; releasing the mouse does not change the saved geometry; closing LUCK closes the copies. ✅ (2026-12-10, new `tests/gui/test_resultCopyWindow.py`, 7 tests; `tests/gui/test_placeholders.py` updated. Full suite: Windows 988 passed, 1 skipped; Linux 987 passed, 2 skipped)
  - Manual check on Windows and Linux: copy the results of a query, write a note, run another query in the tab, move, resize and maximize the copy, sort and filter in it, and close LUCK with copies open. ✅ (2026-12-10, Windows (local run) and Linux (WSLg, Ubuntu 24.04, the change applied as a git patch to the clone and removed afterwards), isolated user folders, test data only (`dsn_impala`): confirmed by the developer; LUCK ended with exit code 0 and no error in the log on both systems)

#### LUCK-112 — Unlink the results: code in the main window, results in a second window
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request, for the unlink button of LUCK-109 ("Al presionar el boton se abre una ventana similar a la principal solo que en esta aparecera los resultados expandidos, mientras la principal mostrara solo el codigo").
- **Problem:** the code and the results of a tab share the main window; to see both large, the user has to move the splitter or expand the results and lose the code.
- **Decisions of the developer:** the second window has a copy of the tab bar, and choosing a tab in either window chooses it in both (new, closed, renamed and moved tabs are followed); the ecosystem tab stays in the main window and the second window shows a message for it; while unlinked, the main window shows the expand button and the second window the collapse button, and either of them, the close button of the second window and closing LUCK link the results again and bring back the original presentation; the second window has the LUCK style (frameless, LUCK title bar, moved, resized and maximized by hand) and shows the rows and columns of the results.
- **Implementation (2026-12-10, branch `dev_1.2.0`, not committed):**
  - New `src/MyPackages/UnlinkedResultsWindow.py`: `UnlinkedResultsWindow(QMainWindow)`, a child of the central widget of the main window with the `Window` and `FramelessWindowHint` flags, destroyed when it closes. The theme of the main window applies to it, and the functions that go through the result tables of the central widget (fonts, profiles, light and dark) still find the tables it holds. It has `MyTitleBar(self, menus=False)` with the collapse button (`bt_collapse`), a `QTabBar` copied from the main window (`syncTabs`, `chooseTab`), a `QStackedWidget` with the result tables and the message page, and a label with the rows and columns. Closing it links the results again.
  - `window_methods.py`: `unlinkResults` moves the result table of every tab to the second window, keeping the splitter it leaves; `syncUnlinkedWindow` moves the tables of new tabs, gives back those of closed tabs and syncs the tab bar (called from `updateTabIcons`, which runs on every change of the current tab, name or state, and on `tabCloseRequested` and `tabMoved` while unlinked); `relinkResults` puts every table back in its splitter, restores the splitter sizes and buttons with `panelizeFrame` and closes the second window. `panelizeFrame` and `expandFrame` link the results again while they are unlinked. `closeEvent` links them again before closing.
  - The result tables are moved, not copied: queries, filters, the session and the copy window of LUCK-111 keep working on them.
  - `MainWindow.py`: `unlinkedWindow`, `unlinkedResults`, signal `rowsColsChanged` (emitted with the text of the rows and columns of the status bar), method bindings and the resize functions bound to `UnlinkedResultsWindow`.
  - `MyResultTable.py`: `onSelectionChanged` also emits `rowsColsChanged`.
  - `MyTitleBar.py`: `bt_unlink` shown and connected to `unlinkResults`.
  - `i18n` (en-US and es-CO): new `tab-result.unlinked` (`title`, `no-results`); `tooltips.tb12` says what the button does.
- **Known limitations:** the second window belongs to the main window: on Windows it stays above it, minimizes with it and has no taskbar button of its own; on Linux it is a transient window of the main one. The status bar of the second window shows only the rows and columns.
- **Dependencies:** none. Gives the unlink button of LUCK-109 its feature.
- **Completion criteria:**
  - Tests: the button is shown and connected and moves the results to the second window (the main window keeps only the code and shows the expand button); both windows show the same tabs and choosing one in either window chooses it in both, also for a tab created while unlinked; the ecosystem tab shows the message; queries still show their results and the rows and columns; a closed tab gives its result back; the expand, collapse and close buttons link the results again; closing LUCK links them and closes the second window. ✅ (2026-12-10, new `tests/gui/test_unlinkedResults.py`, 8 tests; `tests/gui/test_placeholders.py` updated. Full suite: Windows 996 passed, 1 skipped; Linux 995 passed, 2 skipped)
  - Manual check on Windows and Linux: unlink, run queries in several tabs, choose tabs in both windows, create, rename, move and close tabs, choose the ecosystem tab, move, resize and maximize the second window, link again with each button, and close LUCK while unlinked. ✅ (2026-12-10, by the developer: the unlinked results were used through the checks of the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 on another computer, and the developer confirmed it: "Sí, márcalas"). The first check found LUCK-116 (the split after linking again), fixed and verified in that batch

#### LUCK-113 — Parameters listed by the length of their name, then alphabetically
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request ("Los parametros se muestren o se listen en la seccion de parametros en orden: a. tamaño del parametro y siguiente en alfabetico").
- **Problem:** the parameters panel of a tab lists the parameters only in alphabetical order (`sorted(params)`).
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `updatePManager`.
- **Decision of the developer (2026-12-10):** the size is the length of the name, and the shortest names go first ("Sí, el largo del nombre, los más cortos primero").
- **Recommended solution:** sort by the length of the parameter name and then alphabetically: `sorted(params, key=lambda key: (len(key), key))`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** new `parameterOrder` in `plain_text_edit_methods.py` (length of the name, then the name); `updatePManager` sorts with it. The names include their braces, the same for every parameter.
- **Dependencies:** none.
- **Completion criteria:**
  - Tests of the order (length, then alphabetical, and parameters of the same length). ✅ (2026-12-10, new `tests/gui/test_parameterOrder.py`, 2 tests that fail without the change. Full suite: Windows 1010 passed, 1 skipped; Linux 1009 passed, 2 skipped)
  - Manual check on Windows and Linux. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-114 — The copy and unlinked results windows do not take the style of the main window correctly
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** reported by the developer ("las ventanas de extraccion y ventana de desvinculacion no estan cargandose o heredando correctamente el estilo de la ventana original").
- **Problem:** the copy window of LUCK-111 and the unlinked results window of LUCK-112 do not look like the main window: their title bar and their frames do not have the background colors they should have (developer, 2026-12-10).
- **Evidence:** `src/MyPackages/ResultCopyWindow.py` (the theme stylesheet is applied by `window_methods.copyResultsToWindow`); `src/MyPackages/UnlinkedResultsWindow.py` (it inherits the stylesheet of the main window as a child of its central widget). To inspect: which pieces of the main window take their style from object names, properties or stylesheets set on each widget (title bar, tab bar, status bar) that the new windows do not reproduce.
- **Recommended solution:** find the differences with the developer, then give the new windows the same object names, properties and stylesheets as the main window, reusing the code of the main window.
- **Cause (2026-12-10, with the colors painted by Qt):** the theme styles the main window by the names of its frames: a bordered `centralFrame` holds the title bar `fm_title`, the work area `fm_principal` and the status bar `fm_bar`, as siblings. The new windows had the title bar inside `fm_principal`, and the rule `#fm_principal QFrame` (more specific than `#fm_title`) gave it the background of the work area (`#252526` instead of `#4b4b4b` with the dark theme); they had no `centralFrame` (border) nor `fm_bar`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** new `src/MyPackages/utils/window_frames.py` with `buildWindowFrames`, which builds the frames of the main window (`centralFrame` with `fm_title`, `fm_principal` and optionally `fm_bar`, with the margins and the height of `MainWindow.ui`) and returns the layouts of the work area and the status bar. `ResultCopyWindow` uses it without status bar; `UnlinkedResultsWindow` with it, and the rows and columns go in `fm_bar`. `MainWindow.py` binds `mouseMoveEvent_fmBarra` to `UnlinkedResultsWindow`.
- **Dependencies:** none. Related to LUCK-111 and LUCK-112.
- **Completion criteria:**
  - The differences listed with the developer. ✅ (2026-12-10: the title bar and the frames do not have their background colors)
  - Tests of the object names and stylesheets of the new windows. ✅ (2026-12-10, new `tests/gui/test_secondaryWindowStyle.py`, 4 tests: the frames of both windows, and the colors painted by Qt for the title bar, the work area and the status bar compared with those of the main window; the 4 fail without the change. Full suite: Windows 1006 passed, 1 skipped; Linux 1005 passed, 2 skipped)
  - Manual check of both windows with each theme on Windows and Linux. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien") (LUCK has one theme, `dark.css`)

#### LUCK-115 — Pin button in the copy window: on top of LUCK while LUCK is active
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request ("a la ventana de extraccion le pondremos un boton de pinado para que siempre se muestre encima sin importar el foco. Dentro de luck. Si sale a otra ventana que no sea luck, que respete la jerarquia natural").
- **Problem:** a copy window of LUCK-111 goes behind the main window when the main window takes the focus.
- **Decision of the developer (2026-12-10):** the button goes on the line of the note, at its right end; it keeps the window always above LUCK. Changed after the first manual check: the button goes in the title bar ("Es mejor que quede en la barra de titulos").
- **Recommended solution:** a pin button on the line of the note, at its right end. While it is pinned, the window stays above the windows of LUCK, but not above the windows of other applications: not `WindowStaysOnTopHint`, which puts it above every application. To evaluate: making the pinned window owned by the main window (its transient parent) and raising it when LUCK is activated. Unpinned, it behaves as now.
- **Evidence:** `src/MyPackages/ResultCopyWindow.py`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):**
  - `ResultCopyWindow.py`: checkable button `bt_pinCopy` (icon `pin.png`) at the right end of the line of the note. `pinOverLuck` makes the window of the main window the transient parent (owner) of the copy while it is pinned, and removes it when it is unpinned: the system keeps an owned window above its owner and lets the windows of other applications cover both. `WindowStaysOnTopHint` is not used.
  - `dark.css`: style of the button, with the background of the status bar when it is pinned or under the mouse.
- **Manual check, first version (2026-12-10, developer, on another computer):** ❌ the pin button did nothing.
  - **Cause:** confirmed on Windows with `GetWindow(GW_OWNER)`. Qt applies the transient parent of a window on Windows only when the window is shown, so changing it on the shown copy left the native window without owner.
- **Correction (2026-12-10, same branch):**
  - `ResultCopyWindow.pinOverLuck`: pinned, the copy becomes a window child of the main window (`setParent` with the `Window` and `FramelessWindowHint` flags), which creates the native window again with the main window as owner; unpinned, it becomes a window without parent again. The geometry is kept and the window is shown again.
  - The button is now a `TitleWindowButton` in the title bar, before the window buttons (decision of the developer); `dark.css` gives it the background of the status bar while it is pinned.
  - With the probe on Windows, the owner of the native window is the main window when it is pinned and none when it is unpinned.
- **Manual check of the correction (2026-12-10, developer):** ✅ with the results linked the pinned copy stays above LUCK. Request: with the results unlinked (LUCK-112) the copy must stay above the window of the results, where the values are compared.
- **Owner with the results unlinked (2026-12-10, same branch):**
  - `ResultCopyWindow.py`: `pinOwner` is the window of the unlinked results when it exists, otherwise the main window; `followPinOwner` makes a pinned copy a window child of its owner (or a window without parent when it is not pinned), keeping its geometry, and does nothing when the owner is already the parent. `pinOverLuck` uses it.
  - `window_methods.py`: new `followPinOwners`; `unlinkResults` calls it after showing the window of the results, and `relinkResults` before closing it, so that the pinned copies are not destroyed with it.
  - While a copy is pinned to the window of the results, its table is inside the central widget of the main window: the changes of font, profile, light and dark reach it, as they reach the unlinked tables.
  - Probe with the real MainWindow on Windows (not in the repository): owner of the pinned copy is the main window when linked, the window of the results when unlinked, the main window again after closing it (the copy still shown), and none when it is unpinned.
  - `i18n` (en-US and es-CO): `tab-result.copy-window.pin` and `unpin` (tooltips).
- **Dependencies:** none. Related to LUCK-111 and LUCK-114 (the style of the copy window).
- **Completion criteria:**
  - Tests of the pin state and of the window ownership. ✅ (2026-12-10, 2 tests in `tests/gui/test_resultCopyWindow.py`, updated with the correction: the button in the title bar; pinned, the copy is a window child of the main window, which is the transient parent of its native window, without `WindowStaysOnTopHint` and with the same geometry; unpinned, without parent and owner; a pinned copy closes with LUCK. 2 more tests for the unlinked results: pinned copies move to the window of the results and back to the main window, alive, when it closes; closing LUCK while unlinked closes them. Full suite: Windows 1012 passed, 1 skipped; Linux 1011 passed, 2 skipped)
  - Manual check on Windows and Linux: a pinned copy stays above the main window when the main window is clicked, and goes behind another application; with the results unlinked, above the window of the results. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien") (first version failed; the correction works with the results linked (developer); the unlinked case is pending. How a window manager keeps an owned window above its owner cannot be checked on the `offscreen` platform)

#### LUCK-116 — Closing the unlinked results window does not bring back the split of the main window
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** reported by the developer in the manual check of LUCK-112 ("Cuando la ventana de desvinculacion se cierra, la ventana principal no vuelve a su formato original de division de secciones").
- **Problem:** after the unlinked results window closes, the main window does not show the code and the results side by side as before unlinking.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `relinkResults` (puts each result table back in its splitter with `addWidget` and calls `panelizeFrame`, which sets the sizes from `splitter_geo`); `UnlinkedResultsWindow.closeEvent`. To inspect: the sizes of the splitters after the tables come back (the tables of tabs that are not shown, and the close from the close button of the window), which the automated tests do not check.
- **Cause (2026-12-10, reproduced with the real MainWindow):** the `QStackedWidget` of the second window hides the tables it does not show, and `removeWidget` and `QSplitter.addWidget` keep them hidden. A hidden widget takes no space in a splitter: after the expand, collapse and close buttons, the splitter of every tab was `[1243, 0]` (all for the code), also after choosing each tab.
- **Recommended solution:** reproduce it with a test that checks the splitter sizes after each way of linking again, then fix `relinkResults`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** new `returnResultToSplitter` in `window_methods.py` gives the table back to its splitter and shows it; `relinkResults` and `syncUnlinkedWindow` (results of closed tabs) use it. `panelizeFrame` then sets the sizes from `splitter_geo`, as before.
- **Dependencies:** none. Found in the manual check of LUCK-112, which stays IMPLEMENTED until it is fixed.
- **Completion criteria:**
  - Tests of the splitter sizes of every tab after the expand, collapse and close buttons. ✅ (2026-12-10, `tests/gui/test_unlinkedResults.py::testLinkingAgainBringsBackTheSplitOfEveryTab`: it fails without the change. Full suite: Windows 997 passed, 1 skipped; Linux 996 passed, 2 skipped)
  - Manual check on Windows and Linux. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-117 — The unlinked results window has the buttons of the main window, without its menus
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request ("La ventana de resultados, cuando se desvincula debe tener tambien todos los botones que tiene la ventana principal. todos. Lo que no debe tener son los menus").
- **Problem:** the title bar of the unlinked results window of LUCK-112 has only the collapse button and the window buttons; the buttons of the main window (downloads folder, base setter, light and dark, export, collapse and expand) are not there.
- **Evidence:** `src/MyPackages/UnlinkedResultsWindow.py` (`MyTitleBar(self, menus=False)`); `src/MyPackages/MyTitleBar.py` → `creatingBottons` (the buttons are created only with `menus=True`, together with the menus, and are connected to the functions of their window).
- **Recommended solution:** let `MyTitleBar` create the buttons without the menus, and connect them in the unlinked window to the functions of the main window, so that each button does the same as in the main window and both windows show the same state (for example light and dark, or the base setter). To decide with the developer: what the unlink, collapse and expand buttons do in the second window.
- **Decisions of the developer (2026-12-10):** added to the batch of LUCK-116, after it. In the second window the collapse, expand and unlink buttons are shown and the three link the results again; the other buttons do the same as in the main window and show the same state.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):**
  - `MyTitleBar.py`: new `buttons` argument (defaults to `menus`, so the existing title bars do not change): the buttons of the main window are created when it is true, the menus only with `menus`.
  - `UnlinkedResultsWindow.py`: `MyTitleBar(self, menus=False, buttons=True)`; the window functions of the buttons (`openDownloadsFolder`, `baseSetter`, `lightenFrame`, `darkenFrame`, `copyResultsToWindow`) call those of the main window, and `panelizeFrame`, `expandFrame` and `unlinkResults` link the results again; `syncTitleButtons` copies from the main window whether each button is shown, its icon, its tooltip and the base setter state, after a click in either window (the buttons of the main window are connected to it). The buttons have the shortcuts of the main window, for when the second window is active. The collapse button is now the `bt_panelize` of the title bar (`bt_collapse` points to it).
- **Dependencies:** none. Related to LUCK-112, LUCK-114 (style of the window) and LUCK-116.
- **Completion criteria:**
  - Tests that the second window has every button of the main window and no menu, and that each button calls the function of the main window. ✅ (2026-12-10, 5 new tests in `tests/gui/test_unlinkedResults.py`: buttons, menus and shortcuts; light and dark and the base setter from either window; downloads and export; expand and unlink link again. Full suite: Windows 1002 passed, 1 skipped; Linux 1001 passed, 2 skipped)
  - Manual check on Windows and Linux. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-118 — The copies of results follow the changes of font, profile and light and dark
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request, while checking LUCK-115: a copy pinned to the window of the unlinked results got the changes of font, profile and light and dark, and the developer answered "El efecto colateral, de hecho es el efecto esperado en todo estado". Added to the batch of LUCK-116.
- **Problem:** the changes of font, profile and light and dark go through the result tables of the central widget of the main window (`centralWidget().findChildren(MyResultTable)`). The copies of results (LUCK-111) are separate windows: they kept the font and profile of the moment they opened, except while pinned to the window of the unlinked results.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `applyProfileFormat`, `darkenFrame`, `lightenFrame`; `src/MyPackages/utils/plain_text_edit_methods.py` → `applyFontSize`; `src/MyPackages/utils/results_table_methods.py` → `applyFontResult`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** new `resultTables` in `window_methods.py` (bound to `MainWindow`): the tables of the central widget and those of the open copies, without repeating one. The six loops above use it. `results_table_methods.py` no longer imports `MyResultTable`.
- **Dependencies:** none. Related to LUCK-111 and LUCK-115.
- **Completion criteria:**
  - Tests: pinned or not, with the results linked or unlinked, the copies get the font and light and dark (and with them the profile); a closed copy is no longer reached. ✅ (2026-12-10, 2 new tests in `tests/gui/test_resultCopyWindow.py` that fail without the change; `tests/unit/test_lightenFrame.py` updated. Full suite: Windows 1014 passed, 1 skipped; Linux 1013 passed, 2 skipped)
  - Manual check on Windows and Linux: change the font, the profile and light and dark with copies open, pinned and not, with the results linked and unlinked. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-119 — The LUCK icon of the title bar is not at the center of the window
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** reported by the developer ("corrijamos tambien el icono de luck en la barra de titulos de todas las ventanas. este debe estar siempre centrado a la ventana. ahora mismo se centra desde otro punto"). Added to the batch of LUCK-116.
- **Problem:** the LUCK icon of the title bar was in the layout between two equal spacers, so it was centered between the last menu and the first button, which have different widths on each side. Measured with the real windows: 16 to 17 px from the center in the main window, 72 px in the copy window and 197 px in the unlinked results window.
- **Evidence:** `src/MyPackages/MyTitleBar.py` → `creatingBottons`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** `MyTitleBar`: the icon (`lbl_title`, 30 × 30) is no longer in the layout; new `centerTitleIcon` places it at the center of the bar, which is the center of the window, from `resizeEvent`, and hides it while it would cover a button of the bar (a very narrow window). The spacers stay. `event` is not overridden (`tests/gui/test_titleBarActions.py`).
- **Dependencies:** none.
- **Completion criteria:**
  - Tests: the icon at the center of the main window at several widths, and of the copy and unlinked results windows; hidden only when it would cover a button. ✅ (2026-12-10, new `tests/gui/test_titleIconCentered.py`, 6 tests; the 5 of the center fail without the change. Full suite: Windows 1020 passed, 1 skipped; Linux 1019 passed, 2 skipped)
  - Manual check on Windows and Linux: the icon at the center of the three windows, also when maximized and resized. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-120 — The copy of results fits its size to small results
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer)
- **Registered (2026-12-10):** at the developer's request ("Hagamos que se ajuste al tamaño de los resultados si la ventana inicial es mas grande que los resultados. si los resultados son mas grandes, no se ajusta"). Added to the batch of LUCK-116.
- **Problem:** the copy window of LUCK-111 always opens with two thirds of the size of the main window (at least 600 × 400), also for a few rows and columns.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-116-114-115-113`):** new `ResultCopyWindow.fitToResults`, called by `copyResultsToWindow` once the copy is shown. Each dimension on its own is reduced to what the table needs (headers, columns or rows, frame) plus the title bar, the note and the margins; a dimension where the results need more space keeps the initial size, and its scroll bar is counted in the other dimension. The window is never smaller than its minimum size (the buttons of the title bar).
- **Dependencies:** none. Related to LUCK-111.
- **Completion criteria:**
  - Tests: small results make the copy smaller in both dimensions with everything visible (no scroll bar); large results keep the initial size; few columns and many rows make it narrower only, many columns and few rows lower only. ✅ (2026-12-10, 3 new tests in `tests/gui/test_resultCopyWindow.py`; the two that reduce the size fail without the change. Full suite: Windows 1023 passed, 1 skipped; Linux 1022 passed, 2 skipped. Probe on Windows (not in the repository), main window 1400 × 900: small results 168 × 194 without scroll bars; many rows 168 × 600; many columns 933 × 146; large results 933 × 600)
  - Manual check on Windows and Linux. ✅ (2026-12-10, by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien")

#### LUCK-121 — Context menu of the status table: go to the query, stop, abandon and run rows again
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer on Windows and Linux)
- **Registered (2026-12-10):** at the developer's request: while a block runs and its status table is shown, the context menu of the table offers "stop the execution", "abandon the execution", "run the previous ones again", "run this one again" and "run this one and the following ones", using the queries and parameters the table already keeps, and "go to query", which puts the editor cursor at the start of the query of the row.
- **Problem:** the status table only had the copy actions; to run a query of a block again, the user had to find it in the editor, and the place of each query in the editor was not kept.
- **Developer decisions (2026-12-10):**
  - Rows run again in the same status table, in place: they go back to waiting and the other rows keep their result.
  - A status table of one row shows the data of its query, as any single query; a table of several rows stays a status table.
  - The status table does not have the copy actions: the menu with the copy actions is only for tables of results (clarification of the developer, after the first version kept them under the new actions).
  - Instead of visible identification columns, each row keeps an internal identifier of a cursor of its editor (proposed by Claude, accepted with the implementation).
- **Implementation (2026-12-10, branch `feat/LUCK-121-status-table-menu`):**
  - `AsyncExecute`: the executor runs a queue of rows (`queue`) instead of counting from the first one, guarded by a lock (`lock`) because the window changes it while the executor runs. `prepareTask` queues the rows of a block or adds them to the running one. New `requeueTasks(rows, tasks)`: puts rows back to waiting and queues them, skipping the rows already queued or running. A failure or a stop leaves the queued rows waiting and empties the queue. The data of a query is shown when the status table has one row (it was when the block had one query, the same case for a new block).
  - `execute_methods.py`: new `statementStarts(text)`, the place where each statement starts (first character that is not a space or a comment), one per statement that runs. `runQueries` gets the optional `origin` argument (editor, text, offset), passed by run query, run all, run selected, run above and run below; each row of the status table gets the internal `anchor` column, the identifier of a `QTextCursor` of the editor at the start of its query, which Qt moves when the text before it is edited. The anchors are kept in `MainWindow.queryAnchors`; the ones no table uses, or of closed editors, are removed when a new block starts (`pruneQueryAnchors`). Runs that do not come from an editor (assistants, templates, files) have no anchor. New `startAsyncExecute` (the start of `runQueries`, shared with the rerun; it marks the executor as working before its thread starts, so a query sent in that moment is queued instead of replacing the block), `resultTabName`, `statusTasks`, `runnableStatusRows`, `rerunStatusRows`, `queryAnchor`, `goToQuery` and `statusMenu`.
  - Rerun: the rows run with the query and the parameters kept in the table. With nothing running, the executor takes the status table of the tab and runs only those rows; while the block of the same tab runs, they are added to its queue; while a block of another tab runs, or a stop is pending, the rerun actions are disabled. Only rows of queries sent from LUCK (`console` or `file`) can run again.
  - Go to query: shows the tab of the editor, puts its cursor at the start of the query, centers it and gives it the focus; it also brings the main window forward when the table is in the unlinked results window (LUCK-112). Disabled when the row has no anchor or its editor was closed.
  - `MyResultTable.cellMenu`: a status table of a tab shows only the new menu; a status table that is not of a tab (a copy of results) has no menu; tables of results keep the cell menu with the copy actions. Stop and abandon call the existing `stopExcWorker` and `abandonQuery`, enabled only while a query runs.
  - Texts `tab-result.status-menu` in `en-US` and `es-CO`.
  - Tests: new `tests/unit/test_statementStarts.py` (15), `tests/sql/test_statusRerun.py` (8) and `tests/gui/test_statusTableMenu.py` (15); 3 new tests in `tests/gui/test_ResultTableCellMenu.py` (status table: only its menu; status table not of a tab: no menu; table of results: the copy menu); `test_abandonQuery.py` and `test_executeMethods.py` bind the new window methods.
- **Dependencies:** none. Related to LUCK-082 (abandon), LUCK-083 (stop), LUCK-112 (unlinked results) and LUCK-122 (sorting a status table changes the order of its rows: its fix must keep the link between the rows shown and the rows of the table).
- **Completion criteria:**
  - Tests of the place of each query, of the queue of the executor and of the menu. ✅ (2026-12-10)
  - Full suite on Windows and Linux. ✅ (2026-12-10: Windows 1064 passed, 1 skipped; Linux 1063 passed, 2 skipped)
  - Manual check on Windows and Linux: run a block with a failing query, use each action of the menu, edit the text above a query and go to it, and use the menu from the unlinked results window. ✅ (2026-12-10, by the developer: Windows, LUCK started from the task branch, "Todo funcionó en Windows"; Linux (WSL), the changes applied to the WSL clone and LUCK started there, "Todo funcionó en Linux")

#### LUCK-122 — Sorting a status table by a column raises an error
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer on Windows and Linux)
- **Registered (2026-12-10):** found while implementing LUCK-121.
- **Problem:** "Sort ascending" or "Sort descending" in the column menu of a status table calls `loadData` with the frame shown, whose columns already have the translated names (`Status`, `Query`...); `loadData` selects the internal names of `status_frame` (`status`, `query`...) and raises `ColumnNotFoundError`. The table is not sorted, and the error reaches the exception handler of LUCK (LUCK-078). The filters of the column menu may have the same problem (to be verified).
- **Evidence:** probe of 2026-12-10 with a real `MyResultTable` and the real `config_session.yaml`: `sortByColumn(1, AscendingOrder)` on a status table → `polars.exceptions.ColumnNotFoundError: unable to find column "status"; valid columns: ["Status", "Query", "Parameters", "Time", "Error"]`. `MyResultTable.sortByColumn` and `loadData`.
- **Recommended solution:** to be decided with the developer: sort and filter the frame shown without loading it again as a status table, keeping the link of each row shown with its row of the status table (LUCK-121 reads the rows by position), or disable sorting and filters on status tables.
- **Dependencies:** related to LUCK-121.
- **Completion criteria:** a test that sorts a status table without error, and the actions of LUCK-121 acting on the right row after sorting (or the sort disabled, by decision of the developer).
- **Verification of the filters (2026-12-10, code reading):** the text filters, the number filters and "Restore" load the frame shown again in the same way (`loadData` with the type of the table), so on a status table they failed as the sort did.
- **Developer decisions (2026-12-10):**
  - Status tables are not sorted nor filtered: their column menu does not offer sorting, "Restore" or filters (recommended option, chosen over making them work: each change of status loads the table again and would undo a sort or a filter, and the order of the rows is the order of execution that the menu of LUCK-121 uses).
  - The copy actions of the header menus stay on status tables: "Copy column" in the column menu and "Copy row" and "Copy row with header" in the row menu.
  - LUCK-121 committed first (`1e3c639`, branch `feat/LUCK-121-status-table-menu`) and this task done in a new branch from it.
- **Implementation (2026-12-10, branch `feat/LUCK-122-status-table-sort`):** `MyResultTable.sortsAndFilters()` (False for a status table). `headerMenuH` shows only "Copy column" for a status table. `sortByColumn`, `filterNumColumn`, `filterTextColumn` and `restoreTable` do nothing on a status table, as a guard. Tables of results are unchanged. New `tests/gui/test_statusTableSort.py` (7 tests): the column menu of a status table only copies the column, the one of a table of results keeps sorting and filters, sorting, the text and number filters and "Restore" leave a status table as it is (the sort raised `ColumnNotFoundError` before the change), and a table of results is still sorted, filtered and restored.
- **Completion criteria status:** the sort disabled by decision of the developer, with tests ✅ (2026-12-10). Full suite: ✅ (2026-12-10: Windows 1071 passed, 1 skipped; Linux 1070 passed, 2 skipped). Manual check on Windows and Linux (the column menu of a status table only offers "Copy column"; the row menu keeps its copy actions; tables of results keep sorting and filters): ✅ (2026-12-10, by the developer: Windows, LUCK started from the task branch, "Todo funcionó en Windows"; Linux (WSL), the changes applied to the WSL clone and LUCK started there, "Todo funcionó en Linux").

#### LUCK-127 — "Open in block" writes the heading of each file in Spanish
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer on Windows and Linux)
- **Registered (2026-12-10):** found while writing the user guide (LUCK-124).
- **Problem:** "Open in block" joins the files in one script and writes before each one the heading `--#- Bloque <number>: <file name>`, with the Spanish word "Bloque" in every language of LUCK.
- **Evidence:** `openBlockFiles` in `src/MyPackages/utils/window_methods.py` builds the heading with the literal `'--#- Bloque {}: {}'`.
- **Recommended solution:** take the word from the language file, keeping the `--#-` prefix that "Previous block" and "Next block" look for.
- **Dependencies:** none.
- **Completion criteria:** a test that the heading follows the language of LUCK; the block navigation still finds it.
- **Implementation (2026-12-10, branch `feat/LUCK-127-block-heading`):** new key `open-file.block-heading` (`Block {}: {}` in `en-US.yaml`, `Bloque {}: {}` in `es-CO.yaml`); `openBlockFiles` writes `'--#- ' + heading.format(number, file name)`, so the `--#- ` prefix that "Previous block" and "Next block" look for stays in the code and no translation can break the navigation. Scripts saved before keep working: the navigation only looks at the prefix. New `tests/unit/test_openBlockFiles.py` (4 tests): with the real language files, the headings of two joined files are `--#- Block 1: sales.sql` and `--#- Block 2: stock.sql` in English and `--#- Bloque ...` in Spanish, and each file has one heading with the `--#- ` prefix. Without the change, the English case fails.
- **Completion criteria status:** test of the language and of the prefix ✅ (2026-12-10). Full suite: ✅ (2026-12-10: Windows 1339 passed, 1 skipped; Linux 1338 passed, 2 skipped). Manual check ("Open in block" in English and Spanish, and the block navigation): ✅ (2026-12-10, by the developer: Windows, LUCK started from the task branch, "Todo funcionó en Windows"; Linux (WSL), the changes applied to the WSL clone and LUCK started there, "Todo funcionó en Linux").

#### LUCK-128 — "Go to line, block" calls the column a block
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, manual check by the developer on Windows; Linux suite only, by decision of the developer)
- **Registered (2026-12-10):** found while writing the user guide (LUCK-124).
- **Problem:** the dialog "Go to line, block" (`Ctrl+G`) takes `line` or `line,block`, and its status bar label is "[Line, Block]", but the second number is the column (the character of the line), not a block. "Block" also names the parts of a script marked with `--#-` ("Previous block", "Next block") and the execution of several queries, so the label misleads.
- **Evidence:** `goToLineBlock` in `src/MyPackages/utils/plain_text_edit_methods.py` uses the second number as the column of the line; the texts `go.goto`, `status-bar.line-block`, `goto-msg` and `goto-invalid` of the language files.
- **Recommended solution:** to be decided with the developer: call it column in both languages.
- **Dependencies:** none.
- **Completion criteria:** the texts changed in both languages; the user guide (LUCK-124) follows them.
- **Evidence (2026-12-10):** the status bar label also shows the column under that name: `MainWindow` and `MyPlainTextEdit` write `textCursor().columnNumber()+1` after the second label of `status-bar.line-block`.
- **Developer decisions (2026-12-10):** the full word in the menu and the dialog ("Go to line, column" / "Ir a línea, columna") and the short form in the status bar ("Ln: 2, Col: 1" / "Lín: 2, Col: 1"); the screenshots of the wiki generated again in this task.
- **Implementation (2026-12-10, branch `feat/LUCK-128-column-label`):** only the texts changed, the keys and the code did not: `go.goto`, `tooltips.sb7`, `status-bar.line-block` (`[Ln, Col]` / `[Lín, Col]`), `status-bar.goto-msg` and `status-bar.goto-invalid` in `en-US.yaml` and `es-CO.yaml`; in Spanish, the menu text now starts with a capital letter and `goto-msg` writes "línea" with its accent. `EN-/ES-Editor-and-queries` of the wiki follow the new texts; the six captures that show the status bar were generated again with `tests/manual/wikiScreenshots.py` (WSL, `LUCK_TEST`, fictitious data) and reviewed. New `tests/unit/test_columnLabels.py` (12 tests): none of the five texts says block or bloque in either language and each one names the column; `line-block` keeps two labels, as the code unpacks them. Without the change, all of them fail.
- **Completion criteria status:** texts in both languages and the user guide ✅ (2026-12-10). Full suite: ✅ (2026-12-10: Windows 1351 passed, 1 skipped; Linux 1350 passed, 2 skipped). Manual check on Windows (status bar, menu, tooltip and the dialog of `Ctrl+G` in English and Spanish): ✅ (2026-12-10, by the developer, LUCK started from the task branch: "Todo funcionó en Windows"). Manual check on Linux: not done, by decision of the developer ("los cambios no son estructurales": only texts changed); the Linux suite passed.

#### LUCK-148 — The `^` that points to the position of an SQL error is not highlighted in the cell window
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, Windows and Linux)
- **Registered (2026-12-11):** requested by the developer; the default colors were chosen by the developer among the proposed options.
- **Problem:** the error message of a failed query often has a line made of spaces and a `^` under the position of the error. The window that shows the content of a cell (`MyTooltip`) writes it in the same color as the rest of the text, so the pointer is hard to find.
- **Evidence:** `src/MyPackages/MyTooltip.py` → `setText` already builds HTML (the text is escaped and shown in a monospaced family so that the `^` keeps its column). The background of that text is `result-background-color` of the style profile (`styles/widgets/MyTooltip.css`): white in `Clasico`, `#464646` in the other four profiles.
- **Recommended solution:**
  - In `setText`, paint in bold, with a color of the profile, the `^` of the pointer lines only: lines made only of spaces, tabs and `^`. A `^` inside a value or a query text (for example the XOR operator) is not changed. The copied text (`toClipBoard`) stays as it is.
  - New optional key of the style profiles, for example `result-error-pointer`. It must not be added to `requiredProfileKeys`: a profile without it would be skipped as invalid. Without the key, a default color is used.
  - Colors chosen by the developer: pastel red `#FF8A80` in the profiles with a dark result background (`Clasico duende verde`, `Gris duende verde`, `Gris oscuro`, `Monokai`) and a stronger red `#D32F2F` in `Clasico`, whose white background makes a pastel red hard to read.
  - The user changes the color by editing the key in the profile file (`resources/styles/profiles`). Decision of the developer: a user who edits it is assumed to have the permissions to do it, or meets the restrictions of the operating system (the installation folder is read-only in some packaged builds); LUCK adds no handling of its own for it.
- **Dependencies:** none (related to LUCK-093, the validation of the profiles).
- **Completion criteria:** tests: the `^` of a pointer line is painted with the color of the profile, a `^` in other text is not, a profile without the key uses the default color and is still valid, and the copied text has no HTML. Manual check on Windows and Linux with a failed query in a light and a dark profile.
- **Implementation (2026-12-11, branch `feat/LUCK-148-error-pointer-color`):** authorized by the developer ("implementemos LUCK-148").
  - `MyTooltip.py`: new module function `textToHtml`, used by `setText`, which escapes the text line by line and, in the lines made only of spaces, tabs and `^`, wraps the `^` in a bold span of the pointer color. New method `errorPointerColor`: the value of `result-error-pointer` in the current profile of the main window (`mainWindow.profile`, the one `styler` applies, so the light mode of the results gives the color of its own profile), or `#FF8A80` when the key is missing or is not a valid color name. The copied text is the original one.
  - `window_methods.py`: new `optionalProfileKeys` with `result-error-pointer`; `requiredProfileKeys` and `isValidProfile` unchanged, so a profile without the key stays valid.
  - The five distributed profiles have the key: `#D32F2F` in `Clasico`, `#FF8A80` in the other four.
  - Tests: 5 new in `tests/gui/test_MyTooltip.py` (pointer color and bold, default for a missing, invalid or empty value, a `^` outside a pointer line not changed, several pointers and tabs, copy unchanged) and 1 in `tests/unit/test_styleProfiles.py` (the optional keys are not required); the test of the distributed profile keys now accepts the optional keys. Without the change, the 6 new or adapted tests fail (checked).
  - Full suite: Windows 1493 passed, 5 skipped; Linux 1496 passed, 2 skipped.
  - Limitation: a cell window already open keeps its colors when the profile changes; the next one opened uses the new profile.
  - **Manual check on Windows (2026-12-11):** done by the developer: the pointer of an Impala syntax error is shown in bold `#D32F2F` with `Clasico` and `#FF8A80` with a dark profile, the copied error is plain text, and a `^` inside a value is not colored.
  - **Verified (2026-12-11):** the same checks done by the developer on Linux (WSL, xcb) passed.

#### LUCK-150 — No menu to convert permanently the keywords the editor shows in uppercase
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** requested by the developer; the scope (selection or whole editor) was chosen by the developer among the proposed options.
- **Problem:** the editor shows the keywords of some groups of the syntax list in uppercase (the third value, `true`, of `command_format` and `operator_format` in `other_colors` of the profile), but only as a display format: the text keeps the case typed by the user, so a saved or copied script does not have the uppercase keywords shown.
- **Evidence:** `src/MyPackages/MySyntaxHighlighter.py` → `myFormat` (`QFont.Capitalization.AllUppercase`) and `updateSettings` (the rules: strings, parameters and comments are applied after the keywords, so their words are not shown in uppercase).
- **Recommended solution:**
  - A new action in the Edit menu, for example "Convert keywords to uppercase". With a selection it converts only the selection; without one, the whole editor. All in one undo step (Ctrl+Z restores the previous text), keeping the cursor and the selection.
  - What is converted is exactly what the editor shows in uppercase: the ranges of each block with the uppercase format applied by the highlighter (`QTextBlock.layout().formats()`), so strings, comments and parameters are never changed and the result follows the profile in use. With a profile without uppercase keywords, nothing changes.
  - Texts of the action in `en-US` and `es-CO`; the wiki pages (English and Spanish) that list the Edit menu updated (checked by `test_wiki.py`). A shortcut only if the developer asks for one.
- **Dependencies:** none.
- **Completion criteria:** tests with the real editor: keywords converted in the whole text and only in a selection; strings, comments and parameters unchanged; one undo step restores the text. Manual check on Windows and Linux.
- **Implementation (2026-12-11, branch `feat/LUCK-150-uppercase-keywords`):** started at the developer's request ("iniciemos luck-150"), following the recommended solution.
  - **Edit** > **Convert keywords to uppercase** (`plain_text_edit_methods.convertKeywordsToUppercase`, no shortcut): the blocks of the selection, or of the whole text, are highlighted again and the ranges whose format has `AllUppercase` are written in uppercase, in one edit block (one undo step); the cursor and the selection are restored. Only ranges that change are written, so a text already in uppercase leaves no undo step. A character whose uppercase has another length (such as `ß`) is kept, so the positions do not move. A partial selection converts only the selected characters of a keyword.
  - Texts in `en-US` and `es-CO`; the Edit tables and a paragraph in the wiki pages of the editor (English and Spanish).
  - Tests: new `tests/gui/test_uppercaseKeywords.py` (10 tests with the real editor: the whole text, a selection kept selected, one undo, the tab marked as changed, nothing changed in uppercase text or with a profile without uppercase, the length kept, the action in the menu); they fail without the change (checked). Full suite: Windows 1611 passed, 5 skipped; Linux (WSL) 1614 passed, 2 skipped.
  - Manual check on Windows (2026-12-11): done by the developer, passed (whole text, partial selection, one undo, strings, comments and parameters unchanged). Manual check on Linux (WSL, X11, 2026-12-11): done by the developer, all passed, after first deciding not to repeat it and then asking for it.

#### LUCK-151 — The resize cursors of the window edges stay on after the pointer leaves the edge
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** reported by the developer, who asked for a thorough review and authorized a full refactor of the window edge handling if needed.
- **Problem (reported):** when the pointer gets near an edge of the window, the resize arrows appear, but they stay on after the pointer leaves the edge.
- **Cause (code reading):**
  - The cursor is set on the whole window (`self.setCursor`) by `window_methods.mouseMoveEvent_fmBarra` and `mouseMoveEvent_fmPrincipal`, which only receive the mouse moves made over the frames `fm_bar` and `fm_principal` themselves. When the pointer goes from the 5-pixel edge zone into a child widget (a button, a tab bar, a splitter, the status bar), the frame receives no more moves, so the cursor is never set back; every child without a cursor of its own shows the resize arrows. It is only reset when the pointer leaves the window (`leaveEvent`) or the window loses the focus (`focusOutEvent`).
  - The cursor is not reset either when a resize ends (`mouseReleaseEvent`).
  - The same functions are bound to the copies of results (`ResultCopyWindow`) and the window of the unlinked results (`UnlinkedResultsWindow`), which have the same problem.
  - Other weaknesses of the same code: only the bottom right corner resizes (the other three return no edge); `changeSizeWindow` moves edges without a minimum size; the system resize (`startSystemResize`) is only used on Wayland.
- **Recommended solution (refactor):**
  - One component for the edges of the frameless windows (for example a class in its own module), used by the main window and the two secondary windows, instead of the functions bound to each frame: an event filter that sees the mouse moves of every widget of the window, computes the edge or corner from the global position, sets the resize cursor on the window only while the pointer is in the edge zone and removes it (`unsetCursor`) as soon as it leaves it, when the pointer leaves the window, when the window is deactivated or maximized, and after a resize.
  - A press in the edge zone asks the system to resize (`QWindow.startSystemResize`, available on Windows, X11 and Wayland), with the current manual resize as the fallback when the system refuses; the four corners enabled; a minimum size respected.
  - Remove the functions that the component replaces (`mouseMoveEvent_fmBarra`, `mouseMoveEvent_fmPrincipal`, `getResizingEdge`, `changeSizeWindow` and the cursor parts of `leaveEvent`, `focusOutEvent` and `mousePressEvent`), keeping the window move by dragging and the save of the geometry (`mouseReleaseEvent`).
  - This changes how the windows are built (a component instead of bound functions): the design is presented to the developer before it is implemented.
- **Design review (2026-12-11):** before implementing, the code also showed that `focusOutEvent` of `window_methods` was never bound (only `leaveEvent` reset the cursor), that the top edge could not resize because the title bar takes the press to drag the window, and that `draggable`, `dragPosition` and `clickPosition` of the windows were set but never read. The design was approved by the developer ("si").
- **Implementation (2026-12-11, branch `fix/LUCK-151-window-edges`):**
  - New module `src/MyPackages/WindowEdges.py`: `WindowEdges` filters the events of the native window (`QWindow`) of a frameless window, which receives every mouse event before its widgets. The resize cursor is set only while the pointer is in the edge zone (5 px; 10 px along each edge for the corners) and removed when it leaves it, leaves the window, and when the window is maximized, hidden or deactivated or a resize ends. A left press in the zone is not given to the widgets (so the top edge works under the title bar) and asks `QWindow.startSystemResize` on every platform; when the system refuses, LUCK resizes the window while the button is held, never below its minimum size (that of the window or its layout, or 400×300). A system resize that ends without a release (Windows) ends at the next move without buttons. The four corners resize.
  - The main window, the copies of results and the window of the unlinked results create a `WindowEdges`; the main window passes `rememberGeometry` (taken out of `mouseReleaseEvent`, which still calls it after a move by the title bar) to keep its geometry after a resize. `window_frames.buildWindowFrames` no longer binds the frames.
  - Removed: `mousePressEvent`, `getResizingEdge`, `changeSizeWindow`, `focusOutEvent`, `leaveEvent`, `mouseMoveEvent_fmBarra`, `mouseMoveEvent_fmPrincipal` and `systemResizeEdges` of `window_methods` and their bindings; the unused state of the windows; the `mouseReleaseEvent` of the two secondary windows; `MyTitleBar.startSystemResize`, used only by the removed code.
  - Tests: new `tests/gui/test_windowEdges.py` (73 tests: the edges under each position, the geometry of a resize, and on the three real windows the cursor of each edge and corner and its removal over a widget, on leaving and when maximized, the system resize asked from each edge and its end, the top edge not dragging the title bar, the resize by LUCK and its minimum, and the geometry kept only by the main window); adapted `tests/gui/test_systemWindowMoves.py` and `tests/gui/test_resultCopyWindow.py`; Sphinx page of the new module. Full suite: Windows 1601 passed, 5 skipped; Linux (WSL) 1604 passed, 2 skipped.
  - Manual check (2026-12-11): done by the developer on Windows and on Linux (WSL, X11), all passed, on the main window, a copy of results and the window of the unlinked results: the resize cursor on each edge and corner and back to normal over a widget, the resize from the four edges (the top one included) and the four corners with the cursor back to normal after it, the title bar still moving and maximizing the window, no edges when maximized, and the size of the main window kept after a restart.
- **Dependencies:** none (related to LUCK-045, the system moves and resizes on Wayland, and LUCK-111 and LUCK-112, the secondary windows).
- **Completion criteria:** tests with the real windows: the cursor shows the right arrows on each edge and corner and goes back to normal when the pointer moves from the edge to a child widget, leaves the window or a resize ends; a press on each edge starts a resize. Manual check on Windows and Linux (X11 and Wayland when available) on the main window and the two secondary windows.

#### LUCK-155 — A tab whose title starts with "Log" cannot be closed and is not saved in the session
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14, Windows)
- **Registered (2026-12-13):** audit A3 §3 C3; phase A.
- **Problem:** the close action and the session save skip any tab whose visible text starts with `'Log'`, a rule left from a Log tab that no longer exists. A script opened from a file such as `Logistics.sql`, or a tab renamed that way, cannot be closed with its button and is left out of `session.json`, so it is lost at the next start.
- **Evidence:** `src/MyPackages/utils/tabs_methods.py:26-29`; `src/MyPackages/SessionHandler.py:467-470`; tabs are only created by `plain_text_edit_methods.py:125` and `ecosystem_methods.py:193`.
- **Recommended solution:** identify the special tab by its object (the Ecosystem tab's widget or `objectName`, or its absence from `tabInfo`), not by its text; remove the `'Log'` rule.
- **Dependencies:** none.
- **Completion criteria:** tests: a tab titled `Logistics.sql` closes and is saved and restored; the Ecosystem tab still cannot be closed and is not saved. The full suite passes on Windows and Linux. ✅ (2026-12-14: Windows; the change does not depend on the operating system, Linux is left to the CI run of the pull request, section 1.3)
- **Implementation (2026-12-14, branch `fix/LUCK-155-log-tab-rule`):** the recommended solution. `closeTab` (`src/MyPackages/utils/tabs_methods.py`) and `SessionHandler.saveSession` recognize the special tab by its absence from `tabInfo` (the Ecosystem tab is the only tab without data there), not by its title; the `'Log'` rule and the comparison with the translated title of the Ecosystem tab are removed. Tests: `tests/unit/test_SessionHandler.py` (scripts titled `Logistics.sql` and `Log` are saved) and `tests/gui/test_closeTab.py` (the real window: a script titled `Logistics.sql` is saved, read back and closed; the Ecosystem tab is neither closed nor saved); 2 of the 3 tests fail before the change. Full suite on Windows: 1630 passed, 5 skipped.

#### LUCK-184 — The style profile names are shown in Spanish in every language
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: menu tests in both languages, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §7; language.
- **Problem:** the profiles `Clasico`, `Clasico duende verde`, `Gris duende verde` and `Gris oscuro` are shown by their file names, so a user of the English interface sees Spanish names. The names are also file names and the value saved in `internal_profile`, so renaming the files would break the users' settings.
- **Evidence:** `src/resources/styles/profiles/*.yaml`; `src/resources/settings/config_session.yaml:3`; `docs/wiki/EN-Settings.md:13`.
- **Recommended solution:** keep the files and the saved values; show a translated name through `i18nNes` (keys in both language files, for example "Classic", "Classic green goblin", "Gray green goblin", "Dark gray"), with the file name as the fallback for profiles without a key (custom ones). Update the wiki pages in both languages.
- **Dependencies:** none.
- **Completion criteria:** the menu shows the translated names in each language and still applies and saves the same profile (tests); `test_i18nKeys` and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-184-profile-names`):** the files and the saved value are unchanged. `window_methods.profileDisplayName` gives the name of the section `profiles` of the language file (key: the file name), or the file name when there is none (custom profiles). Each action of **View** > **Style profile** shows that name and carries the file name as its data: `captureProfileFormat` saves the data, and the checked action is found by its data. Names: Classic, Classic green goblin, Gray green goblin, Dark gray, Monokai; Clásico, Clásico duende verde, Gris duende verde, Gris oscuro, Monokai. Wiki "Settings" and "Adding a language or a style profile" updated in both languages. Tests: `tests/gui/test_profileNames.py` (8: the fallback, a name for every bundled profile in each language, the menu of the real window in each language with the session profile checked, choosing a translated name saves the file name in each language, a custom profile shown and saved by its file name). `test_i18nKeys` and `test_wiki.py` pass. Full suite: Windows 1872 passed, 14 skipped; Linux (WSL) 1875 passed, 11 skipped.

### 3.5 Databases and SQL execution

#### LUCK-028 — `cleanQ` and `split(';')` alter SQL
- **Type:** Confirmed (code reading) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-03, Windows)
- **Problem:** query preparation can run SQL different from what was written, without warning:
  - `re.sub(r'\s+', ' ', ...)` collapses whitespace inside quoted strings (`'a  b'` → `'a b'`).
  - `re.sub(r'\s*\-\-.*', '', ...)` deletes everything after a `--` inside a quoted string.
  - `queries.split(';')` cuts queries that contain `;` inside a quoted string.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `cleanQ`, `runQueries`; also used by `runShortTask`, `runLongTask`, `runLongTaskSelected`, `runLongTaskAbove`, `runLongTaskBelow`, `saveResult`, `saveResultAs`. Source: A1 §6 point 2 and §8 point 2.
- **Recommended solution:** replace the cleanup and the splitting with a character-by-character scan that recognizes single- and double-quoted strings (with doubled or escaped quotes) and `--` and `/* */` comments. Keep the signatures of `cleanQ` and `runQueries`.
- **Dependencies:** none. Related to LUCK-004 and LUCK-007.
- **Developer decisions (2026-12-03):**
  - Whitespace is no longer collapsed: the user's spacing and line breaks reach the database unchanged; only comments are removed. Collapsing gave no operational benefit and made database error positions meaningless.
  - Backticks (`` ` ``) are treated as identifier quotes (Hive, Impala, Spark, MySQL).
  - LUCK-057 (selection line breaks) is solved within this task.
  - An unclosed `/*` is left in the SQL (not treated as a comment), so the database reports the syntax error instead of the text being silently ignored (option 2, decided after the developer's manual test).
  - LUCK-060 (crash when there is nothing to execute), exposed by that manual test, is solved in the same branch.
- **Implementation (2026-12-03):** helpers `normalizeLineBreaks`, `findQuotedEnd`, `iterSqlSegments`, `sqlSeparatorPositions` and `splitSqlStatements` in `execute_methods.py`, used by `cleanQ`, `runQueries`, `identifyQuery` (query under the cursor, used by Ctrl+Enter, run above/below and save result), `runLongTaskSelected` (confirmation for several queries) and `processHistory` (single/block type). Signatures unchanged. Recognized: `'...'` and `"..."` with doubled or backslash-escaped quotes, `` `...` `` with doubled backticks, `--` and closed `/* */` comments (an unclosed `/*` stays as SQL).
- **Completion criteria:**
  - Unit tests run with at least: double spaces inside quotes, `--` inside quotes, `;` inside quotes, real line and block comments, escaped quotes, and several queries. ✅ (2026-12-03)
  - ~~The current cases without quotes produce the same result as before.~~ Replaced by the developer's decision to preserve whitespace: the current cases without quotes produce **equivalent** SQL (same tokens; spacing and line breaks as written by the user). ✅ (2026-12-03)
  - Results recorded in the log. ✅ (2026-12-03)
  - Manual check in the application (added because preserving line breaks changes how queries appear in the status table and the history): run a multi-line query with Ctrl+Enter, a selection with comments, a query with `;` inside quotes, and "Run all" on a text that starts with an unclosed `/*` (it must show the database error, not close the application). First attempt (2026-12-03): the developer's "Run all" test with an unclosed `/*` closed the application (LUCK-060). Second attempt (2026-12-03): the developer confirmed that everything works correctly. ✅

#### LUCK-029 — pyodbc connection shared across threads
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05: automated tests on Windows and Linux; manual check on Windows)
- **Problem:** the same `self.conn` is used at the same time by `AsyncExecute` (thread), `AsynTree` (thread) and the interface thread (`describeOfTree`, `runAssist`, `updateTables`). pyodbc declares `threadsafety = 1`: connections must not be shared across threads.
- **Evidence:** `src/MyPackages/AsyncExecute.py` → `run`; `src/MyPackages/AsynTree.py` → `run`; `src/MyPackages/MyTreeView.py` → `describeOfTree`, `updateTables`; `src/MyPackages/utils/execute_methods.py` → `runAssist`. Source: A1 §6 point 3 and §8 point 3.
- **Recommended solution:** a single owner of the connection and one connection (or serialized access) per worker thread. The concrete design will be proposed before implementing, because it affects several modules; do not change the architecture without authorization.
- **Dependencies:** related to LUCK-030, LUCK-031, LUCK-013 and LUCK-014.
- **Code review (2026-12-05), uses of the shared `self.conn`:**

  | Use | Thread | Can it overlap another use? |
  |---|---|---|
  | `AsyncExecute.run` / `downloadResult` (query execution) | Second thread | — |
  | `MyTreeView.describeOfTree` (`DESCRIBE`), `MyTreeView.updateTables` (`SHOW TABLES`), `runAssist` (`DESCRIBE`) | Interface | No: all three return when `cursorIsWorking` is true. `runQueries` sets the flag in the same call that starts `AsyncExecute`, and `endAsyncExecute` clears it; both run on the interface thread. |
  | `AsynTree.run` (`SHOW DATABASES`, `SHOW TABLES IN`) | Second thread | Yes, before this task: it did not check anything and starts right after connecting. It overlapped the query execution and the interface queries. |

- **Design (authorized on 2026-12-05):** `AsynTree` opens its own short-lived connection to the DSN of the session in its thread and closes it when it ends, even on failure. The shared `self.conn` keeps two users that take turns through `cursorIsWorking`. A lock was not used: the tree would have waited for long queries, and the interface thread could have blocked.
- **Implementation (2026-12-05, branch `fix/LUCK-029-tree-own-connection`):**
  - `AsynTree.run` opens the connection with `pyodbc.connect(f'DSN={dsn}', autocommit=True)`, the same form as `AsyncConnectionManager`, and closes it in `finally`.
  - The retrieval moved to `AsynTree.downloadTree(cursor)`.
  - A connection failure follows the LUCK-013 path: it is logged and `None` is emitted.
  - A comment at `MainWindow.conn` documents who may use the shared connection.
- **Completion criteria:**
  - No connection used simultaneously by two threads (code review recorded). ✅ (2026-12-05, table above; `tests/sql/test_AsynTree.py` fails if the tree touches `parent.conn`)
  - Manual test: a long query running while the tree is refreshed and a table is described, without errors or freezes. ✅ (2026-12-05, Windows, `dsn_impala`, confirmed by the developer)

#### LUCK-030 — Reconnection and DSN change do not close the previous connection
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `reconnectDsn` (every 1795 s) and `applySelectedDSN` start a new connection, and `connectedDSN` replaces `self.conn` without closing the previous one, so open connections accumulate on the server. `applySelectedDSN` assigns `self.conn = None` without closing.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `applySelectedDSN`, `connectedDSN`, `reconnectDsn`; `MainWindow.__init__` (`timerDsn`). Source: A1 §6 point 3.
- **Recommended solution:** safely close the previous connection (when it is not in use) before replacing it.
- **Dependencies:** related to LUCK-029 (worth designing together, but it can be implemented on its own).
- **Implementation (2026-12-06, branch `fix/LUCK-030-close-replaced-connection`):**
  - New `retireConnection` in `execute_methods.py`: closes a replaced shared connection. While a query is running, `AsyncExecute` may still use it, so it waits in `MainWindow.retiredConnections` and `endAsyncExecute` closes it (`closeRetiredConnections`).
  - `applySelectedDSN` retires the current connection before requesting the new one; `connectedDSN` retires the previous connection when a different one arrives (periodic reconnection, connect button, DSN change). A failed connection attempt keeps the current one, as before.
  - `closeEvent` closes the shared connection and the retired ones, unless a query is still running.
  - A failure to close is only logged (`closeConnection`).
  - Unchanged: the reconnection interval and the own connections of `AsynTree` (LUCK-029) and `AsyncMetadata` (LUCK-031).
- **Completion criteria:**
  - After several reconnections and DSN changes, the number of open connections does not grow (mocked `pyodbc` that counts opens and closes). ✅ (2026-12-06, `tests/sql/test_connectionLifecycle.py`, Windows and Linux)
  - The connection of a running query is closed only when the query ends; closing LUCK closes the connections. ✅ (same file)
  - Manual check with `dsn_impala` on Windows and Linux (reconnection, DSN change, closing LUCK; the open sessions do not grow). ✅ (2026-12-06, Windows and Linux, confirmed by the developer).

#### LUCK-031 — SQL queries run on the interface thread
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05, Windows; automated tests also on Linux)
- **Problem:** `describeOfTree` (`DESCRIBE` when clicking a table), `runAssist` (`DESCRIBE` for "Count by ingestion" and "Copy columns") and `MyTreeView.updateTables` (`SHOW TABLES`) run SQL on the main thread: the interface freezes while the server responds.
- **Evidence:** `src/MyPackages/MyTreeView.py` → `describeOfTree`, `updateTables`; `src/MyPackages/utils/execute_methods.py` → `runAssist`. Source: A1 §6 point 4.
- **Recommended solution:** move those queries to a worker thread (reusing the existing signal mechanism), following the connection design of LUCK-029.
- **Dependencies:** depends on LUCK-029 (VERIFIED).
- **Decisions of the developer (2026-12-05):**
  1. One reused metadata connection. It is opened when LUCK starts (when the DSN of the session connects), closed after 5 minutes without use, and reopened when it is needed again.
  2. These queries are allowed while a query is running. Before, they were blocked; this is a visible behavior change.
- **Implementation (2026-12-05, branch `fix/LUCK-031-metadata-worker`):**
  - New `src/MyPackages/AsyncMetadata.py`: a `QObject` moved to its own `QThread` (`MainWindow.metadataThread`), with its own connection (`DSN=`, `autocommit=True`).
    - It runs `describe` requests (with `pl.read_database`) and `tables` requests (`SHOW TABLES`), and emits `finished(requestId, kind, payload, result, error)`.
    - Its connection is opened on the first `connectedDSN` and when the DSN changes, but not on the periodic reconnection to the same DSN.
    - An idle `QTimer` (300 s, created in the worker thread, restarted on every use) closes the connection. The connection is reopened by the next request, when the DSN changes, or after a failed request. `closeEvent` closes it in the worker thread before stopping the thread.
  - `MainWindow.requestMetadata(kind, query, callback)` and `endMetadataRequest` (in `execute_methods.py`) match each answer with its callback on the interface thread.
  - `MyTreeView`:
    - `describeOfTree` sends the request; `endDescribe` shows the answer, and only for the last request.
    - `updateTables` sends the request; `endUpdateTables` adds the tables.
    - The wait cursor of the old blocking `DESCRIBE` was removed; the panel still shows the running status.
  - `runAssist` no longer returns while a query is running.
    - "Count by ingestion" and "Copy columns" continue in the new `finishAssist` when the `DESCRIBE` arrives.
    - The other assistants are queued by `runQueries`, as a query run with F9 during another query.
  - `self.conn` is now used only by `AsyncExecute`; the comment in `MainWindow` says so.
- **Completion criteria:** with a slow server (or a mocked query with a delay), the interface keeps responding during `DESCRIBE` and `SHOW TABLES` (test recorded). ✅ automated (2026-12-05, `tests/gui/test_asyncMetadata.py`: a 0.6 s mocked `DESCRIBE` on a real `QThread` while an interface timer keeps running; the shared connection raises if it is used); manual check ✅ (2026-12-05, Windows with `dsn_impala`, confirmed by the developer: tree `DESCRIBE` and database update during a long query, the assistants, and closing LUCK).

#### LUCK-032 — Numeric filters with `Float32` and unvalidated input
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-03, Windows)
- **Problem:** `filterNumColumn` casts the column with `.cast(pl.Float32)`, exact only up to about 7 digits: an "equal to 123456789" filter on an ID can return incorrect rows or none. If the user types something that is not a number, `float(value)` raises an uncaught `ValueError`. `Decimal` types are not in the list of numeric types in `headerMenuH`.
- **Evidence:** `src/MyPackages/MyResultTable.py` → `filterNumColumn`, `showNumFilterInput`, `headerMenuH`. Source: A2 §2 point 2.
- **Recommended solution:** compare in the column's original type (or `Float64`/`Int64` as appropriate) and validate the input with a message to the user.
- **Dependencies:** related to LUCK-022.
- **Developer decisions (2026-12-03):** non-numeric input shows a warning and cancels the filter (recommended option, applied because the questions were left open when the developer asked to continue); `Decimal` columns are included.
- **Implementation (2026-12-03, branch `fix/LUCK-032-numeric-filters`):** in `src/MyPackages/MyResultTable.py`:
  - new plain functions `parseFilterNumber` (exact `Decimal`; rejects `abc`, `1,5`, empty, NaN and infinities) and `numericFilterMask`;
  - float columns are compared in their own type;
  - integer and `Decimal(p, s)` columns are compared with an exact threshold on their grid (`floor`/`ceil` according to the operator, e.g. `x > 10.5` ⇔ `x > 10`), computed in a 200-digit decimal context; values outside the type's range are resolved without a comparison, because Polars raises `OverflowError` or panics with them;
  - `filterNumColumn` validates the input before creating the backup and calls the new `showInvalidNumber` (warning with the typed value);
  - `headerMenuH` uses `dtype.is_numeric()`, so `Decimal`, `Int128` and `UInt128` columns get the numeric filters;
  - new key `tab-result.filter-value-num.invalid` in `en-US.yaml` and `es-CO.yaml` (283 keys in both);
  - the hidden filters of LUCK-022 cast to `Float64` instead of `Float32` and no longer go through `float(value)`; they are still not shown in the menu.
- **Completion criteria:**
  - Tests with integers of more than 8 digits, decimals and non-numeric input; results recorded. ✅ (2026-12-03, `tests/unit/test_numericFilters.py`, `tests/gui/test_ResultTableNumFilters.py`)
  - Manual check: on a results table with large IDs and a DECIMAL column, "Equals" and "Greater than" return the right rows, and typing `abc` shows the warning without closing LUCK. ✅ (2026-12-03, confirmed by the developer on Windows)

#### LUCK-033 — Text filters interpret the input as regex
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux, automated tests)
- **Problem:** "Contains" and "Does not contain" use `str.contains(value)` in regular-expression mode: input with `(`, `[` or `*` raises an error or filters incorrectly.
- **Evidence:** `src/MyPackages/MyResultTable.py` → `filterTextColumn`. Source: A2 §2 point 4.
- **Recommended solution:** use `str.contains(value, literal=True)`.
- **Dependencies:** none.
- **Confirmation (2026-12-06):** with polars on made-up data, `contains('S.A.')` also matched `'SXAX'`, and `(`, `[` and `*` raised `ComputeError` (now caught by LUCK-078, but shown as a generic unexpected error).
- **Implementation (2026-12-06, branch `fix/LUCK-033-literal-text-filters`):** authorized by the developer. `filterTextColumn` (`src/MyPackages/MyResultTable.py`) uses `str.contains(value, literal=True)` for "Contains" and "Does not contain". The other text filters already compared literally; the comparison is still case-insensitive and rows with null values are still left out. No regular expression option was visible to the user, so no feature is lost. By the developer's decision no manual check is needed: the change does not involve Qt.
- **Completion criteria:** tests with `(`, `[`, `*` and `.` as the searched text. ✅ (2026-12-06, `tests/unit/test_textFilters.py`, Windows and Linux)

#### LUCK-057 — A `--` comment in a selection deletes the rest of the selection
- **Type:** Confirmed (test) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-03, Windows; solved within LUCK-028)
- **Problem:** `runLongTaskSelected` reads the selection with `QTextCursor.selectedText()`, which returns line breaks as U+2029 (paragraph separator) instead of `\n`. In the former `cleanQ`, the regex `\s*\-\-.*` matched U+2029 with `.`, so a line comment removed everything after it in the selection: `SELECT a -- c⏎FROM t⏎WHERE x = 1` became `SELECT a`. The former whitespace collapse also hid the fact that U+2029 must be converted before reaching the database.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `runLongTaskSelected`, `cleanQ`. Found while analyzing LUCK-028; reproduced with a script and with `tests/unit/test_executeMethods.py::testCleanQHandlesSelectionLineBreaks` and `::testCleanQHandlesRealEditorSelection` (both fail with the former code).
- **Recommended solution:** convert U+2029, U+2028 and `\r\n` into `\n` before removing comments (done in `normalizeLineBreaks`).
- **Dependencies:** solved together with LUCK-028 (developer's authorization).
- **Completion criteria:** both tests pass ✅ (2026-12-03); manual check of a multi-line selection with comments ✅ (2026-12-03, developer, shared with LUCK-028).

#### LUCK-058 — Previous/next query navigation ignores quotes
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** "Previous query" / "Next query" and "Select up to previous/next query" move to the next `;` with `QPlainTextEdit.find`, including a `;` inside quotes or comments. After LUCK-028, execution already ignores those, so navigation and execution boundaries can differ.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `specialFind`, `selectUpToPreviousQuery`, `selectUpToNextQuery`; `src/MyPackages/utils/create_menus.py` (`actionPrevQuery`, `actionNextQuery`). Found during LUCK-028.
- **Recommended solution:** move the cursor to the next/previous position returned by `sqlSeparatorPositions` (LUCK-028 helper) instead of a plain text search.
- **Dependencies:** depends on LUCK-028.
- **Implementation (2026-12-07, branch `fix/LUCK-058-query-navigation-quotes`, merged into `integration/batch-058-027-010-074-006`):** authorized by the developer as part of a batch of five tasks.
  - New function `findQuerySeparator(textEditor, forward)` in `plain_text_edit_methods.py`: it takes the separators from `sqlSeparatorPositions` (the LUCK-028 helper used by the execution) and selects the next or previous one, moving the cursor as `QPlainTextEdit.find` did (the `;` is selected; a forward search starts after the selection and wraps to the first separator; a backward search without a separator goes to the start of the text).
  - `specialFind` uses it for `;`; the block markers (`--#-`) keep the text search. `selectUpToPreviousQuery` and `selectUpToNextQuery` call `specialFind`, so they follow the same separators without changes.
  - Known limit, shared with `identifyQuery`: the positions are Python string indexes, which differ from the positions of Qt after a character outside the Basic Multilingual Plane (for example an emoji) in the text.
- **Completion criteria:**
  - Tests with a `;` inside quotes and inside a comment. ✅ (2026-12-07: new `tests/gui/test_queryNavigation.py`, 17 tests with a real `QPlainTextEdit`: quotes, double quotes, `--` and `/* */` comments, both directions, the wrap, the block markers, and the two "select up to" functions; for texts without quotes or comments, the cursor is compared with the old search from every position and in two consecutive searches. 7 fail without the change. Full suite: Windows and Linux 541 passed, 2 skipped)
  - The navigation shortcuts keep working (manual check). ✅ (2026-12-07, Windows: with `select 'a;b' as x; select 2;` the navigation and the "select up to" actions skip the `;` inside the quotes; confirmed by the developer in the batch review)

#### LUCK-059 — "Run below" drops the last character of the text
- **Type:** Confirmed (test) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-03, Windows)
- **Problem:** `runLongTaskBelow` takes the remaining text with `etl_text[right_index:-1]`, which excludes the last character of the editor. If the text does not end with `;` or a line break, the last query is changed without warning: `SELECT 1; SELECT 2; SELECT 30` (cursor on the first query) runs `SELECT 3`. It also prepends an empty statement (`query + ";" + text_right`, where `text_right` already starts with `;`), which is harmless because empty statements are discarded.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `runLongTaskBelow`. Found during LUCK-028; reproduced with a script on 2026-12-03 (offscreen `QPlainTextEdit`, mocked confirmation): `runQueries` received `'SELECT 1;; SELECT 2; SELECT 3'`.
- **Recommended solution (implemented 2026-12-03, branch `fix/LUCK-059-run-below-last-char`):** use `etl_text[right_index:]`. The leading empty statement (`;;`) is left as is: `splitSqlStatements` discards it.
- **Dependencies:** none (independent of LUCK-028).
- **Completion criteria:**
  - Test of `runLongTaskBelow` with text that does not end in `;`, checking the exact text passed to `runQueries`. ✅ (2026-12-03)
  - Manual check: "Run below" with the cursor on the first query of `SELECT 1; SELECT 2; SELECT 30` runs `SELECT 30` as the last query. ✅ (2026-12-03, developer, with a text that also had `;` inside a comment and `--` inside quotes)

#### LUCK-060 — Running with nothing to execute closes the application
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-03, Windows)
- **Problem:** "Run all" (`runLongTask`) did not check whether the cleaned text was empty, and `runQueries` started `AsyncExecute` even with no statements. `AsyncExecute.run` then skipped its loop and raised `UnboundLocalError` on `data`; as an unhandled exception in the worker thread, it closed the whole application. It happened with an empty editor, only spaces, only comments or only `;` (pre-existing, reproduced with the former `cleanQ`), and, during LUCK-028, with a text starting with an unclosed `/*`.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `runLongTask`, `runQueries`; `src/MyPackages/AsyncExecute.py` → `run`. Reported by the developer on 2026-12-03 (traceback: `UnboundLocalError: cannot access local variable 'data'` at `AsyncExecute.run`) and reproduced with a script.
- **Recommended solution (implemented):** `runQueries` returns before verifying the connection when `splitSqlStatements` finds no statement; `runLongTask` returns before the confirmation dialog when the cleaned text is empty, like the other run functions; `AsyncExecute.run` finishes normally (emits `finished` with the "executed" status) when it has no tasks.
- **Dependencies:** none. Fixed in the LUCK-028 branch with the developer's authorization.
- **Completion criteria:**
  - Tests for `runQueries` (empty text, spaces, `;`), `runLongTask` (empty, only comments) and `AsyncExecute` with zero tasks. ✅ (2026-12-03; the 8 tests fail when the three guards are removed)
  - Manual check: "Run all" on an empty editor and on a text with only comments does nothing and does not close the application. ✅ (2026-12-03, developer)

#### LUCK-066 — "Save as" CSV filters write a different separator than their label
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05, Windows; automated tests also on Linux)
- **Problem:** in `toFile` (results "Save as"), the dictionary `dic_clss` maps each filter label to a separator, but every label has the wrong separator:
  - "CSV files pipe-delimited" (`toFile3`, the first and default filter) writes `,`;
  - "CSV files comma-delimited" (`toFile1`) writes `;`;
  - "CSV files semicolon-delimited" (`toFile2`) writes `|`.

  A user who picks a delimiter gets another one, so the file is read incorrectly by the program that opens it. This is independent of the platform.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `toFile` (`dic_clss`); `src/i18n/en-US.yaml` / `es-CO.yaml` → `save-files.toFile1`–`toFile3`. Reproduced on 2026-12-05 in WSL2 during LUCK-044: "Save as" with the default filter (labelled pipe-delimited) wrote `~/Downloads/prueba.csv` with commas. Note: "Confirmed (test)" here means reproduced by running the application; no xfail test exists yet.
- **Recommended solution:** map each label to its own separator (`toFile1` → `,`, `toFile2` → `;`, `toFile3` → `|`). Decide with the developer which filter should be the default (today the first one is the pipe-delimited label).
- **Dependencies:** none. Related to LUCK-065 (same dialog).
- **Implementation (2026-12-05, branch `fix/LUCK-066-csv-separators`):**
  - `dic_clss` in `toFile` now maps `toFile1` (comma) → `,`, `toFile2` (semicolon) → `;` and `toFile3` (pipe) → `|`.
  - The separators keep their order, so the first (default) filter is now "comma-delimited" and still writes commas. A user who saves without changing the filter gets the same file as before, and the label now matches it.
  - No i18n text was changed.
- **Completion criteria:**
  - Test that each filter writes the separator named in its label. ✅ (2026-12-05, `tests/export/test_exportFiles.py`: one test per filter, the default filter order, and the en-US/es-CO label texts)
  - Manual check on Windows and Linux. ✅ (2026-12-05, Windows: the developer saved with the comma, semicolon and pipe filters and each file used its separator; Linux covered by the automated tests)

#### LUCK-153 — Changing the DSN while a connection is being opened can leave the queries on the previous database
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-13)
- **Registered (2026-12-13):** audit A3 §3 C1; phase A. Not reproduced.
- **Problem:** `applySelectedDSN` saves the new DSN B in `prede_dsn` and calls `asyncConnMan.start()`. While a connection attempt to A is still running, `QThread.start()` does nothing, and `run` read the DSN A once at its start. When it ends, `connectedDSN` reads `prede_dsn` again: the status bar says "connected to B" and the metadata connection is opened on B, but `self.conn` is the connection to A. The user's SQL, destructive statements included, runs on a database other than the one shown. The window is wide, because `pyodbc.connect` has no login timeout and some sources (Impala) connect slowly.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:182-189` (`applySelectedDSN`), `:221-237` (`connectedDSN`); `src/MyPackages/AsyncConnectionManager.py:66` (DSN read once), `:76` (`pyodbc.connect` without timeout).
- **Recommended solution:** the connection thread emits the DSN with the connection (`conManFinished(object, str)`); `connectedDSN` closes and discards a connection whose DSN is not the current one, and starts the connection again when the thread was busy (or queues the restart when `isRunning()` is true). Optionally, a login timeout.
- **Dependencies:** none. Related to LUCK-030 and LUCK-194.
- **Completion criteria:**
  - Test with a fake slow connection: choosing B during the connection to A ends connected to B, with the connection to A closed, and the status bar, `self.conn` and the metadata connection on B. ✅ (2026-12-13)
  - The full suite passes on Windows and Linux. ✅ (2026-12-13)
  - Manual check on Windows and Linux with two DSNs (recorded). ✅ (2026-12-13, LUCK run from the task branch, accepted by the developer: "las pruebas pasaron satisfactoriamente, marca como verificado").
    - Windows: three runs with `dsn_impala_1`, `dsn_impala_2` and `dsn_impala`, the last one with the Impala VM off (the attempt failed after about 21 s). The developer reported the results as satisfactory. The debug log shows no discarded result in these runs: the DSN was chosen when no attempt was in progress, so the race itself was not reproduced by hand on Windows; it is covered there by the automated test with the real thread.
    - Linux (WSL, X11): with the Impala VM off, `LUCK_TEST` chosen while connecting to `dsn_impala`; the attempt failed after about 67 s and the debug log recorded "The DSN changed while connecting: the connection to the previous DSN is discarded". LUCK was closed meanwhile: the pending connection did not start during the close, and LUCK ended in about 2.5 s.
- **Confirmed by test (2026-12-13):** `testDsnChosenDuringASlowConnectionWithTheRealThread` runs the real connection thread with a slow connection to DSN_A and chooses DSN_B meanwhile: before the change, LUCK ended with the queries on DSN_A while the metadata connection and the status bar were on DSN_B.
- **Implementation (2026-12-13, branch `fix/LUCK-153-dsn-change-race`):** the recommended solution, authorized by the developer ("Autorizo implementar Luck-153"). The login timeout is a separate task (LUCK-206), at the developer's request.
  - `src/MyPackages/AsyncConnectionManager.py`: `conManFinished(object, object)` carries the DSN tried with the connection (or None).
  - `src/MyPackages/utils/execute_methods.py`: `applySelectedDSN` leaves the connection pending (`pendingDsnConnection`) and shows the DSN chosen when the thread is busy; new `startPendingConnection`, the slot of `asyncConnMan.finished`, starts it; `connectedDSN(conn, dsn=None)` closes and discards the result of a DSN that is no longer the chosen one, without changing the status bar, the shared connection or the metadata connection (without a DSN it behaves as before).
  - `src/MyPackages/MainWindow.py`: `pendingDsnConnection`, the `finished` connection and the injected `startPendingConnection`. `src/MyPackages/utils/window_methods.py`: closing LUCK clears the pending connection before waiting for the thread, so that none starts during the close.
  - Tests: `tests/sql/test_connectionLifecycle.py`, 5 new tests (DSN chosen while connecting, failed attempt to the previous DSN, end of the thread without a pending DSN, result without DSN, real thread with a slow connection); 4 of them fail before the change. The fakes of the existing tests now say whether the thread is running; `tests/sql/test_AsyncConnectionManager.py` receives the DSN with the result.
  - Results: connection tests 59 passed; full suite: Windows 1619 passed, 5 skipped, with one failure of `test_sphinxDocs.py` (two wrapped docstring lines of `AsyncConnectionManager`), fixed and passing (66 passed with the docstring and connection tests); Linux (WSL) 1623 passed, 2 skipped, after the fix.
  - Manual checks on Windows and Linux: see the completion criteria.
- **Verified (2026-12-13):** automated tests on Windows and Linux, and the manual checks accepted by the developer. Observation: when the DSN is changed during an attempt that never answers, the new DSN waits until the driver gives up (about 20 s on Windows and 67 s on Linux with the Impala VM off), and closing LUCK meanwhile waits up to 10 s for the connection thread; the login timeout of LUCK-206 shortens both.

#### LUCK-156 — Optimizer hints written as comments are removed before the query runs
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14, Windows)
- **Registered (2026-12-13):** audit A3 §3 C4; phase A.
- **Problem:** `cleanQ` removes every line and block comment before execution. Impala, Hive and Spark read optimizer hints from comments (`/* +SHUFFLE */`, `/*+ BROADCAST(t) */`, `-- +NOSHUFFLE`), so the query runs with another plan, without any warning.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:620-643` (`cleanQ`); `iterSqlSegments`. Neither a test nor a roadmap task mentions hints.
- **Recommended solution:** keep the comments whose text starts with `+` (`/*+`, `/* +`, `--+`, `-- +`) as they are; keep removing the others. The splitter is not changed. Document it in the wiki page on the editor and queries (both languages).
- **Dependencies:** none. Related to LUCK-028 and LUCK-166.
- **Completion criteria:** tests of `cleanQ` with each form of hint and with ordinary comments; the full suite passes on Windows and Linux; manual check on `dsn_impala` that a query with a hint runs (recorded). ✅ (2026-12-14: Windows; no dependency on the operating system, Linux is left to the CI run of the pull request, section 1.3)
- **Implementation (2026-12-14, branch `fix/LUCK-156-optimizer-hints`):** `src/MyPackages/utils/execute_methods.py`: the new `isHintComment` recognizes a comment whose text starts with `+` after optional spaces or tabs; `cleanQ` keeps those comments as they are and keeps removing the others; `statementStarts` counts a hint as the start of a statement, so that the anchors of the status table still match the statements of `cleanQ` one by one. The splitter is not changed, and a `;` inside a hint does not split the statement. Documented in `docs/wiki/EN-Editor-and-queries.md` and `ES-Editor-y-consultas.md`. Tests: `tests/unit/test_executeMethods.py`, 13 new cases (block and line hints, ordinary comments with a `+` that are still removed, a `;` inside a hint, the statement starts). Full suite on Windows: 1646 passed, 5 skipped.
  - Scripted check of the real window with `dsn_impala`: `SELECT /* +STRAIGHT_JOIN */ … JOIN /* +BROADCAST */ …` runs and returns its row; `EXPLAIN` of the same join gives `HASH JOIN [INNER JOIN, BROADCAST]` without a hint and `HASH JOIN [INNER JOIN, PARTITIONED]` with `-- +SHUFFLE`, so the hint reaches the planner.

#### LUCK-159 — The silent mode runs statements with parameters that have no value
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14, Windows)
- **Registered (2026-12-13):** audit A3 §3 C8; phase A.
- **Problem:** in the window, a query with a `{name}` parameter without a value does not run (`verifyFilterParams`). The silent mode only logs a warning and runs the statement with `{name}` left in the text, so the same script gives an error or a different result depending on how it is run.
- **Evidence:** `src/MyPackages/SilentRun.py:92` (`missingParams`), `:164-168`; `docs/wiki/EN-Silent-mode.md`, `ES-Modo-silencioso.md` (documented behavior).
- **Decision of the developer (2026-12-13):** the silent mode must refuse to run, following the rules of the window.
- **Recommended solution:** when parameters are missing, the silent mode runs nothing, prints and logs the missing names, and ends with `exitInvalid` (2). Update the wiki pages (both languages) and the tests of the silent mode.
- **Dependencies:** none. LUCK-196 depends on it.
- **Completion criteria:** tests: missing parameters end with code 2 and no statement is run; the full suite and `test_wiki.py` pass on Windows and Linux. ✅ (2026-12-14: Windows; no dependency on the operating system, Linux is left to the CI run of the pull request, section 1.3)
- **Implementation (2026-12-14, branch `fix/LUCK-159-silent-missing-params`):** `src/MyPackages/SilentRun.py`: `missingParams` also counts the parameters given empty (`""` or `null`), as the window counts an empty field; when any is missing, `runSilent` raises `SilentRunError` before connecting: the message "Parameters without a value: {year}; nothing was run" is printed and logged, and the exit code is `exitInvalid` (2). Wiki: `EN-Silent-mode.md` and `ES-Modo-silencioso.md`. Tests: `tests/unit/test_silentRun.py` (no parameters, an empty value, another parameter: code 2, no connection, nothing run; empty values listed). Full suite on Windows: 1657 passed, 5 skipped. A run of `src/Luck.py --silent` on `dsn_impala` with a temporary `LOCALAPPDATA` ended with code 2 and the message; the same run with `--params` reached the database and revealed LUCK-207 (a UTF-8 BOM sent to the database).

#### LUCK-206 — Opening a connection has no time limit, and an administrator cannot set one
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟨 IMPLEMENTED (2026-12-14: tests and full suite on Windows and Linux; the manual check with a policy file is left to the developer)
- **Registered (2026-12-13):** at the developer's request, while LUCK-153 was being planned ("apruebo agregar un tiempo límite de login, que sea parte de la politica del administrador. Por defecto ilimitado como esta ahora"); phase A.
- **Problem:** every connection is opened with `pyodbc.connect` and no login timeout, so an unreachable source keeps the attempt waiting as long as the driver decides. Nobody can set a limit, neither the user nor an administrator for a team.
- **Observed (2026-12-13, manual checks of LUCK-153, Impala VM off):** an attempt that never answers waited about 21 s on Windows and 67 s on Linux before failing; a DSN chosen meanwhile waits for it, and closing LUCK during it waits 10 s for the connection thread.
- **Evidence:** `src/MyPackages/AsyncConnectionManager.py` (`run`), `src/MyPackages/AsyncMetadata.py:119`, `src/MyPackages/AsynTree.py:70`, `src/MyPackages/SilentRun.py` (`runSilent`, `connect`).
- **Recommended solution (decided by the developer):**
  - A setting of `config_app.yaml`, for example `login-timeout`: seconds, `0` = no limit (the default, as today), a whole number from 0 to 3600. Resolved with `AdminPolicy.resolveInt` like `log-max-mb`, so that an administrator can lock it or set its default in `policy.yaml`.
  - Applied to the four places that open a connection, through `pyodbc.connect(..., timeout=seconds)` only when it is not 0 (pyodbc sets the login timeout of the driver). A timeout is a connection failure, shown and logged as today.
  - The value in effect and its source logged once at start, as the limits of the debug log.
  - Documented in `docs/DEVELOPMENT.md` (settings and administrator policy).
- **Dependencies:** none. Related to LUCK-088 (administrator policy) and LUCK-153.
- **Completion criteria:**
  - Tests: the default (no `timeout` argument), a user value, an administrator value locked and as default, invalid values; the four places pass the value.
  - The full suite passes on Windows and Linux (tiers of `CLAUDE.md`, section 12).
  - Manual check: with a policy that sets a short limit and an unreachable source, the attempt ends after about that time (Windows and Linux, recorded). Partly: done with the user setting instead of a policy file (see below); the policy file needs administrator rights (`%ProgramData%\Luck`, `/etc/luck`) and is left to the developer.
- **Implementation (2026-12-14, branch `feat/LUCK-206-login-timeout`):**
  - Found first: the Cloudera ODBC driver for Impala ignores the login timeout of ODBC. With `pyodbc.connect(..., timeout=5)` and an unreachable host, the attempt still failed after 21.1 s on Windows, the same as without it. The recommended `timeout` argument alone would not have limited anything with the main driver of the project, so LUCK also waits for the attempt itself (decision taken within the task, to meet its objective).
  - `src/MyPackages/ConnectionOptions.py` (new, without Qt): `login-timeout` (`loginTimeoutRange` 0–3600, default 0) resolved with `AdminPolicy.resolveInt` (`resolveLoginTimeout`); `describeLoginTimeout` for the log; `connectArgs` adds `timeout` only when the limit is not 0, so that without a limit the call is the one of before; `openConnection` calls the driver directly without a limit, and with one runs the attempt in a daemon helper thread, waits at most the limit and raises `LoginTimeoutError` (a `pyodbc.OperationalError`, SQLSTATE `HYT00`), closing a connection that answers late.
  - The four places use `openConnection`: `AsyncConnectionManager.run`, `AsynTree.run`, `AsyncMetadata.ensureConnection` (its `loginTimeout` set by the window) and `SilentRun.runSilent` (new argument `policy`, and `readAppSettings` for the user's `config_app.yaml`). `MainWindow` resolves the value once after reading `config_app.yaml`, logs its problems and the value with its source.
  - `src/resources/settings/config_app.yaml`: `login-timeout: 0`. Documented in `docs/DEVELOPMENT.md` and the settings pages of the wiki (both languages); `docs/source/reference/MyPackages.ConnectionOptions.rst` added to the Sphinx reference.
  - Tests: `tests/unit/test_loginTimeout.py` (default without `timeout`, user value, administrator locked and default, invalid values, the distributed value, the four places, LUCK's own wait: an attempt that does not answer ends after the limit and its late connection is closed, an attempt within the limit, no limit calls the driver directly); `tests/gui/test_loginTimeoutWindow.py` (the real window: the user value reaches the connection, the metadata worker and the log); `test_silencedExceptions.py` lists the missing settings file of the silent mode. Full suite: Windows 1685 passed, 5 skipped; Linux (WSL) 1688 passed, 2 skipped.
  - Checks with the real driver: Windows, `openConnection` with the Impala driver and an unreachable host (`10.255.255.1`) and a limit of 5 s ended after 5.0 s with `HYT00`; `dsn_impala` connected normally with the same limit. Linux (WSL), `src/Luck.py --silent` with a temporary `odbc.ini` (`ODBCINI`) whose DSN points to the unreachable host and a temporary user folder: `login-timeout: 5` ended after 5.8 s with exit code 3 and the `HYT00` message; `login-timeout: 0` after 33.7 s, as before; the debug log recorded "Login timeout of the connections: 5 s (user)".

#### LUCK-207 — A script saved with a UTF-8 BOM sends the BOM to the database
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14, Windows and Linux)
- **Registered (2026-12-14):** found during the check of LUCK-159 in the autonomous phase of 1.3.0; phase A.
- **Problem:** scripts are read with the `utf-8` codec, which keeps the byte order mark that many Windows editors (and PowerShell 5.1) write at the start of a UTF-8 file. The mark becomes an invisible U+FEFF at the start of the text, and `cleanQ` sends it to the database with the first statement. Impala refuses it: `ParseException: Syntax error in line 1: ï»¿SELECT 2026 AS y … Unexpected character`. It happens in the silent mode and in the window (the editor shows nothing), and the text kept in the session keeps the character.
- **Evidence:** `src/MyPackages/SilentRun.py` (`readStatements`, `read_text(encoding='utf-8')`); `src/MyPackages/utils/plain_text_edit_methods.py` (`newScriptTab`), `src/MyPackages/utils/tabs_methods.py` (`unsavedChanges`), `src/MyPackages/utils/window_methods.py` (open in block, reload the script) read with `encoding='utf-8'`. Reproduced on 2026-12-14 with `src/Luck.py --silent` on `dsn_impala` and a file written by `Set-Content -Encoding utf8`.
- **Recommended solution:** read the scripts with `utf-8-sig` through one helper without Qt, in the four places of the window and in the silent mode; `cleanQ` also removes U+FEFF outside quotes, for texts already kept in sessions or pasted. A script opened with a BOM is saved without it.
- **Dependencies:** none. Related to LUCK-028 and LUCK-157.
- **Completion criteria:** tests: a script with a BOM opens without the character, compares as unchanged with its file, and runs (window and silent mode); `cleanQ` removes U+FEFF outside quotes and keeps it inside; the full suite passes on Windows and Linux; a silent run on `dsn_impala` of a file with a BOM succeeds (recorded). ✅ (2026-12-14)
- **Implementation (2026-12-14, branch `fix/LUCK-207-utf8-bom`):** the recommended solution, authorized within the autonomous phase (section 4 of its request: new defects found may be registered and fixed).
  - `src/MyPackages/utils/file_methods.py`: `readScript` (and `scriptEncoding = 'utf-8-sig'`), without Qt. Used by `newScriptTab`, `unsavedChanges`, "open in block" and the reload of the script (`window_methods.py`), and by `SilentRun.readStatements`.
  - `src/MyPackages/utils/execute_methods.py`: `cleanQ` removes U+FEFF from the code outside quotes (`byteOrderMark`), and `statementStarts` skips it, so the anchors still match.
  - Also found: before the change, a script opened with a BOM showed as changed at once (the editor text and the file text differed), a test shows it.
  - Tests: `tests/unit/test_byteOrderMark.py` (8 tests: reading with and without a BOM, `cleanQ` outside and inside quotes, statement starts, silent run of a file with a BOM) and a test of the real window in `tests/gui/test_closeTab.py` (opens without the character and unchanged; fails before the change). `tests/unit/test_silencedExceptions.py` makes `readScript` fail instead of `open`. Full suite: Windows 1665 passed, 5 skipped; Linux (WSL) 1668 passed, 2 skipped.
  - Real silent run (`src/Luck.py --silent`, temporary `LOCALAPPDATA`) of a file written by `Set-Content -Encoding utf8` (first bytes 239,187,191) on `dsn_impala`: "[1/1] Executed", exit code 0 (before: syntax error, exit code 1).

### 3.6 Security and privacy

#### LUCK-034 — Updater without integrity verification and with unsafe extraction
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Linux; on Windows the opening of the page could not be checked, see LUCK-073)
- **Problem:**
  - `Updater.downloadUpdate` takes `assets[0]` from the latest release without verifying a signature or checksum (`checksum:` is empty in `version.yaml`).
  - `Update.py` downloads it and extracts it with `zipfile.extractall` into the working folder, without protection against malicious paths in the zip.
  - The final installation step is pending (`# PENDING` in `decompressing`).
  - `getLatestRelease` calls `requests.get` without a timeout.
- **Evidence:** `src/MyPackages/Updater.py` → `checkForUpdate`, `downloadUpdate`, `getLatestRelease`; `src/Update.py` → `download`, `decompressing`; `src/Settings/version.yaml`; `window_methods.startUpdate`. Source: A1 §6 point 8 and §8 point 6.
- **Recommended solution:** verify the SHA-256 published with the release before using the file, validate every path in the zip before extracting, download to a temporary user folder (never the installation folder), and set timeouts on requests. As a minimal alternative, have the updater only open the release page.
- **Dependencies:** related to LUCK-040 and LUCK-041.
- **Decision of the developer (2026-12-06):** the minimal alternative (option A): LUCK no longer downloads or extracts updates; it only checks the latest version and opens the release page. `src/Update.py` is deleted. The removal of the download was explicitly authorized.
- **Implementation (2026-12-06, branch `fix/LUCK-034-updater-release-page`):**
  - `Updater`: `downloadUpdate` and `UpdateAndExit` removed (no more `cmd /k python Update.py` nor `sys.exit()`); new `releasePageUrl`, which returns the `html_url` of the latest release only if it is a page of this repository on github.com, and otherwise the page of its latest release; `getLatestRelease` uses a 10 s timeout.
  - `startUpdate`: when the user accepts the update, the release page is opened with `QDesktopServices.openUrl`. The MSIX branch is unchanged.
  - `src/Update.py` deleted.
  - i18n `update-app.outdated` (en-US, es-CO): the question now asks to open the download page.
- **Completion criteria (adapted to the decision):**
  - No file is downloaded, extracted or run by the update flow; accepting the update opens the release page; the latest release is requested with a timeout; an unexpected release URL is not opened. ✅ (2026-12-06, `tests/unit/test_Updater.py`, Windows and Linux)
  - The checksum and zip criteria no longer apply: nothing is downloaded or extracted.
  - Manual check on Windows and Linux: "Check for updates" reports the version or opens the release page. ✅ Linux (2026-12-06, WSL2, simulated version `1.0.0`: the dialog offered `v1.0.1`, "No" did nothing, "Yes" sent the release page `https://github.com/jlondohi/Luck/releases/tag/v1.0.1` to the browser, with no download and LUCK kept running). Windows: only the error path was reached, because the antivirus of the test machine blocks the request (LUCK-073); verified with this reservation, by decision of the developer.

#### LUCK-081 — The process stays alive after an error message shown once the main window is closed
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** `showUncaughtExceptionMessage` (LUCK-078) uses the main window as the parent of the message, also when that window is already closed. A dialog with a parent is not a primary window for Qt, so closing it does not end the application: the process stays alive without any visible window (and with the debug log open) until it is ended by hand.
- **Evidence:** `src/Luck.py` → `showUncaughtExceptionMessage`, `findMainWindow`. Seen on 2026-12-06 during the first manual check of LUCK-014 on Windows: an error raised after the close (12:07:55) showed the message; after it, two `python.exe` processes of LUCK stayed alive without windows and had to be ended with `Stop-Process`.
- **Recommended solution:** use the main window as the parent only while it is visible; otherwise show the message without a parent, so that closing it ends the application as the last window.
- **Dependencies:** related to LUCK-078 and LUCK-014.
- **Implementation (2026-12-06, branch `fix/LUCK-081-message-after-close`):** authorized by the developer. `showUncaughtExceptionMessage` (`src/Luck.py`) uses the main window as the parent of the message only while it is visible; otherwise the message has no parent, so closing it ends the application as the last window. The texts and the style still come from the main window. LUCK does not hide the main window in the tray, and a minimized window is still visible for Qt, so only a closed window is affected.
- **Completion criteria:**
  - Test that the message has no parent when the main window is hidden. ✅ (2026-12-06, `tests/gui/test_uncaughtExceptions.py`, Windows and Linux; includes a real application in a child process where an error is raised while the main window closes: the message is shown and, once accepted, the process ends. With the previous code the same run printed "message shown" and stayed alive until a safety timer ended it.)
  - Manual check that an error after closing the window does not leave the process alive. ✅ (2026-12-06, Windows: LUCK run unchanged from a launcher outside the repository that raised a test error from `lastWindowClosed`; the developer saw the message and LUCK ended when it was accepted; exit code 0, no process left. The close of the message logged a `SystemError`, registered as LUCK-084.)

#### LUCK-082 — Abandon a running query and keep working with a new connection
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Problem:** when a query does not respond to a cancellation (it depends on the engine and its driver), the user can only wait or close LUCK. The developer prefers that the user can keep working, even if leaving a query on the server is not a good practice.
- **Evidence:** proposed by the developer on 2026-12-06 while designing the close choices of LUCK-014. `src/MyPackages/utils/execute_methods.py` → `retireConnection`, `closeRetiredConnections` (LUCK-030 already keeps a replaced connection until the query that uses it ends).
- **Recommended solution:** an "Abandon query" action, available while a query is running, with a warning that the query may keep running on the server. It retires the current shared connection (closed when the abandoned query thread ends), opens a new connection and lets the user run new queries. The abandoned thread must not update the interface or the results when it ends.
- **Dependencies:** depends on LUCK-014 (handling of a running query at close). Related to LUCK-030, LUCK-015 and LUCK-031.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):** decisions of the developer: the action is in the SQL menu and in the tray menu, and a confirmation is asked first.
  - `execute_methods.py`:
    - `newAsyncExecute` creates the executor and connects its signals (used at start and after an abandon).
    - `abandonQuery` asks for confirmation (No by default) and then detaches the running executor: its signals to the window are disconnected, it is marked `abandoned` and its remaining tasks are not started. Its connection and the connections retired while it was running are kept in `abandonedExecutions`; its running and waiting tasks are shown as failed ("Abandoned by the user; it may keep running on the server"). A new executor takes its place, the window is no longer working, the status bar says so and a new connection is requested.
    - `endAbandonedQueries` (connected to `QThread.finished` of the abandoned executor) closes those connections and releases the executor.
    - `endAsyncExecute` and `reportData` ignore signals of an abandoned executor that were already queued (`isAbandonedSender`).
    - `setAbandonEnabled` enables the actions while a query runs (`runQueries`) and disables them when it ends or is abandoned.
  - `AsyncExecute.py`: `abandoned` flag; an abandoned executor does not mark the tab as cut to the fetch limit.
  - `MainWindow.py`: `abandonedExecutions`, the executor created with `newAsyncExecute`, the "Abandon query" action of the tray menu (`trayAbandonAction`) and the bindings. `create_menus.py`: `actionAbandonRun` in the SQL menu, after "Stop execution", without a shortcut.
  - `window_methods.closeEvent`: the connections of the abandoned queries that ended are closed; when one is still running, LUCK ends without waiting for it (`exitWithoutWaiting`, as in LUCK-014).
  - i18n: `sql.abandon-run`, `execution.msgs.msg14`, `execution.msgs.msg15`, `status-bar.abandoned`.
  - Test fakes updated for the new window attributes: `tests/sql/test_connectionLifecycle.py`, `tests/gui/test_closeThreads.py`, `tests/gui/test_restartApp.py`; the tray now has three actions (`test_systemTray.py`); the `disconnect()` of `abandonQuery` is a justified silent block (`test_silencedExceptions.py`).
- **Completion criteria:**
  - Tests: abandoning a running query opens a new connection, lets a new query run, and closes the old connection when the abandoned thread ends without changing the interface; the confirmation can be declined; the actions are enabled only while a query runs; the close does not wait for an abandoned query and closes the connection of an ended one. ✅ (2026-12-10, `tests/gui/test_abandonQuery.py` with the real `AsyncExecute` and a query that blocks, and `tests/gui/test_closeThreads.py`, Windows and Linux)
  - Manual check with a long query on Windows and Linux. ✅ (2026-12-10, `select sleep(30000)` on `dsn_impala`, cases 1 and 2 of the batch: the action is enabled only while a query runs; "No" keeps the query; after "Yes" the task is shown as abandoned, a new connection is opened and `select 1` runs; the end of the abandoned query does not change the window and its connection is closed ("An abandoned query ended; its connection was closed"); closing LUCK with an abandoned query running ends without waiting, exit code 0. Confirmed by the developer, "El caso 1 funcionó", "El caso 2 funcionó")
  - Memory, at the developer's request: 50 abandons in a row with a diagnostic script (not in the repository) on Windows. The executors, threads, handles and connections are released; the memory kept by each abandon came from the cell windows, LUCK-110. After LUCK-110, about 0.15 MB per cycle, as with normal queries.

#### LUCK-083 — Stop execution freezes the interface and a new query undoes the stop
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** "Stop execution" (`stopExcWorker`, from the menu, the tray and the working button) calls `asyncExecute.killProcess()` on the interface thread:
  1. `killProcess` calls `cursor.cancel()`, and some drivers do not return from it until the query ends (Impala, seen in LUCK-014 with `select sleep(30000)`): LUCK froze until the query ended.
  2. A cancel error (a driver without cancel support) escaped from the slot and showed the generic message of LUCK-078 instead of a clear one.
  3. Nothing showed that a stop had been requested.
  4. `killProcess` marks the executor as not working. A query run while the stopped one is still running is passed to `prepareTask`, which replaces the task list and clears the stop flag while the thread still walks the old list: the stop is undone and queries are skipped.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `stopExcWorker`, `runQueries`; `src/MyPackages/AsyncExecute.py` → `killProcess`, `prepareTask`, `run`. Problem 1 seen during the manual checks of LUCK-014 (the same call on the close). Problem 4 reproduced on 2026-12-06 with a diagnostic script (not in the repository) that ran the real `AsyncExecute` with a query that ignores the cancel: after Stop and a new block `SELECT 2; SELECT 3`, the executor ran `SELECT 3` and skipped `SELECT 2`, and the original task list was lost.
- **Recommended solution:** send the cancel from a helper thread; show that the query is being stopped and ignore repeated stops; report a cancel error with a clear message; do not accept new queries in the queue while a stop is pending.
- **Dependencies:** related to LUCK-014 (same cancel on the close) and LUCK-082 (abandoning a query that the engine does not cancel).
- **Implementation (2026-12-06, branch `fix/LUCK-083-stop-execution`):** authorized by the developer together with the registration of the task.
  - `execute_methods.py`: `stopExcWorker` does nothing without a running query or while a stop is pending; otherwise it sets `stoppingQuery`, shows "Stopping the query ..." in the status bar, logs the request and starts `requestQueryCancel` in a helper (daemon) thread. `requestQueryCancel` calls `killProcess`; a failure is logged and sent through the new `queryCancelFailed` signal to `showQueryCancelFailed`, which explains that the query may keep running until it ends (with the driver error as details). `runQueries` refuses new queries while `stoppingQuery` is set, with a message. `endAsyncExecute` clears `stoppingQuery`.
  - `MainWindow.py`: `queryCancelFailed` signal and its connection, `stoppingQuery` flag, binding of `showQueryCancelFailed`.
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml`: `status-bar.stopping`, `execution.msgs.msg12`, `execution.msgs.msg13`.
  - No time limit is needed: the interface is never blocked. If the engine does not cancel, the query ends by itself; abandoning it is LUCK-082.
- **Completion criteria:**
  - Tests: a cancel that blocks does not freeze the interface; a second stop is ignored while one is pending; a cancel error is logged and reported; a new query is not queued while a stop is pending, and is queued otherwise; the end of the execution clears the pending stop. ✅ (2026-12-06, `tests/gui/test_stopExecution.py`, Windows and Linux)
  - Manual check on Windows and Linux with `select sleep(30000)` on `dsn_impala`: press Stop, check that the interface responds and shows that the query is being stopped, that a new query in the same tab shows the message, and that LUCK works normally when the query ends. Windows ✅ (2026-12-06: the developer confirmed that LUCK kept responding with "Stopping the query ..." in the status bar, that a new query showed the message, and that queries ran normally after the `sleep` ended; the debug log has the stop request at 12:59:21 and "Luck ended well" at 13:00:06; exit code 0, no process left). Not run on Linux, by the developer's decision: the change (a helper thread and a Qt signal) behaves the same on both systems, and the automated tests with real threads pass on Linux.

#### LUCK-084 — The uncaught exception message raises `SystemError` when the error comes from a signal emitted during the close
- **Type:** To verify · **Priority:** 🔵 P3 · **Status:** ⬛ DISCARDED (2026-12-09, authorized by the developer)
- **Reason for discarding (2026-12-09):** the investigation showed that LUCK cannot take this path and that the user sees no wrong behavior, while the proposed fix breaks LUCK-081. The developer chose to discard it with a regression test ("Descartar con prueba").
- **Problem:** during the manual check of LUCK-081, a test error was raised from a slot of `QApplication.lastWindowClosed`, a signal that Qt emits while it processes the close. The message of LUCK-078 was shown, but when it was accepted `msg.exec()` raised `SystemError: <built-in method exec of QMessageBox object> returned a result with an exception set`. It was caught and logged ("Unable to show the message of an uncaught exception") and LUCK ended normally. The probable cause is that PyQt calls `sys.excepthook` with the original exception still set in that context, and a nested event loop inside the hook then fails. It did not happen with errors from a timer (manual check of LUCK-078) or from a queued slot during the close (first manual check of LUCK-014). It is not known whether a real error of LUCK can take this path.
- **Evidence:** `src/Luck.py` → `handleUncaughtException`, `showUncaughtExceptionMessage`; `Luck-Debug.log` of 2026-12-06 at 13:10:51 (the error) and 13:10:56 (the `SystemError`). The launcher is not in the repository.
- **Recommended solution:** first find out in which contexts PyQt calls the hook with the exception still set. A probable solution is to show the message after the hook returns (for example with `QTimer.singleShot(0, ...)`) instead of inside it; this changes LUCK-078 (for example, an error during the close might end without a message), so it needs the developer's decision.
- **Dependencies:** related to LUCK-078 and LUCK-081.
- **Investigation (2026-12-09, batch branch `feat/batch-LUCK-000-073-107-091-084`):** child processes with LUCK's hook and the `offscreen` platform, an error raised in different contexts and the message accepted by a timer.
  - Reproduced every time only with a slot connected directly to `QApplication.lastWindowClosed`, whether `close()` is called from Python or by Qt: the message is shown, then `accept` and `exec` raise `SystemError: … returned a result with an exception set`, "Unable to show the message of an uncaught exception" is logged, and the application ends normally.
  - Not reproduced with: a Python signal emitted in a slot; a timer; `QLineEdit.textChanged` emitted by a C++ call, from Python or from Qt; a failing `closeEvent` or `hideEvent` reimplementation; `aboutToQuit`; `lastWindowClosed` with a queued connection.
  - LUCK does not connect anything to `lastWindowClosed` (only `aboutToQuit`, which works); the error of the LUCK-081 check came from the test launcher of that day, which connected to it.
  - The proposed fix (showing the message with `QTimer.singleShot(0, …)`) was tried and reverted: two tests of LUCK-078 and LUCK-081 failed, an error while closing ended without a message, and with `lastWindowClosed` the process stayed alive without windows (the problem fixed in LUCK-081).
  - Regression tests added to `tests/gui/test_uncaughtExceptions.py`: `testAnErrorFromLastWindowClosedShowsTheMessageAndEnds` (child process: the message is shown and the process ends; it fails with the deferred message) and `testLuckDoesNotConnectToLastWindowClosed` (the reason for discarding). Full suite: Windows 773 passed, 1 skipped; Linux 772 passed, 2 skipped.
- **Completion criteria:** a test that reproduces the `SystemError` with an error raised from a signal emitted by Qt during the close, and the same test passing after the change; the tests of LUCK-078 and LUCK-081 still pass. Not applicable: the task was discarded; the behavior is covered by the regression tests above.

#### LUCK-085 — `AsyncEditor` and `AsyncMetadata` hide the `QThread.finished` signal
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** ⬛ DISCARDED (2026-12-07, authorized by the developer)
- **Reason for discarding (2026-12-07):** the problem does not exist. `AsyncEditor` and `AsyncMetadata` inherit from `QObject`, not from `QThread`: they are workers moved to a `QThread` (`editorThread`, `metadataThread` in `MainWindow.__init__`), and the Git history shows that they never inherited from `QThread`. `QObject` has no `finished` signal, so their custom `finished` signals hide nothing, and the `finished` signal of the two threads is intact. The only class that does hide `QThread.finished` is `UploadDB` (`src/MyPackages/UploadDBWidget.py`), which stays in LUCK-019. Renaming the signals only for readability was offered as an option and not chosen. Found while starting the task in the batch of five tasks; no code was changed.
- **Problem:** as in LUCK-015, `AsyncEditor` declares `finished = pyqtSignal(object, object)` and `AsyncMetadata` declares `finished = pyqtSignal(int, str, object, object, str)`. Both hide the inherited `QThread.finished` signal, which is confusing and blocks Qt mechanisms that rely on it. `UploadDBWidget` does the same (`finished = pyqtSignal()`), but that feature is disabled (LUCK-019).
- **Evidence:** `src/MyPackages/AsyncEditor.py`, `src/MyPackages/AsyncMetadata.py`, `src/MyPackages/UploadDBWidget.py` (signal declarations); connections in `MainWindow.__init__` (`asyncEditor.finished` → `paintParentheses`, `asyncMetadata.finished` → `endMetadataRequest`) and in `tests/gui/test_asyncEditorThread.py` and `tests/gui/test_asyncMetadata.py`. Found on 2026-12-06 while preparing LUCK-015.
- **Recommended solution:** rename the custom signals (for example, `parenthesesComputed` and `metadataReady`) and update their connections and tests, keeping the behavior. Leave `UploadDBWidget` to LUCK-019.
- **Dependencies:** related to LUCK-015 and LUCK-019.
- **Completion criteria:** the tests of both threads pass with the new names and check that `QThread.finished` is emitted when the thread ends; manual check that the parentheses colors and the metadata (tooltips, autocompletion) still work.

#### LUCK-086 — Stopping a block of queries whose current query is not cancelled ends the execution with an error and leaves LUCK unable to run queries
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Windows)
- **Problem:** when the stop is requested during a block of several queries and the current query ends normally (the engine does not cancel it, as Impala, or it ends before the cancel), `AsyncExecute.run` reaches the stop branch of the next task, which uses `status = self._stop` (the boolean `True`) as the status text. Writing it into the task list raises `polars.exceptions.SchemaError: type Boolean is incompatible with expected type String`. The exception escapes from the thread (message of LUCK-078), `executionFinished` is never emitted, so `endAsyncExecute` never runs: the cursor stays open, `cursorIsWorking` and `stoppingQuery` stay set, and every new query is refused with the message of LUCK-083 until LUCK is restarted.
- **Evidence:** `src/MyPackages/AsyncExecute.py` → `run` (stop branch: `status = self._stop`, `error = self._msg5`). Reproduced on 2026-12-06 while writing the tests of LUCK-015: a fake cursor that calls `killProcess` during the first of two queries and then returns normally raises the `SchemaError` in `run`. The branch is older than LUCK-083; LUCK-083 only adds the refusal of new queries while the stop is pending.
- **Recommended solution:** in the stop branch, use a status text (for example the failed status or a new "stopped" text) instead of the boolean, so that the execution ends and emits `executionFinished`. Check that the stop flag is cleared in every path.
- **Dependencies:** related to LUCK-015 and LUCK-083.
- **Implementation (2026-12-06, branch `fix/LUCK-086-stop-block-status`):** authorized by the developer. In the stop branch of `AsyncExecute.run`, the status is the failed status text (`self._failed`) instead of the stop flag; the error column keeps the "Process interrupted by user" message. It is the same status shown when the engine cancels the query, so the traffic light and the tray icon need no change. The stop flag was already cleared in that branch, and `endAsyncExecute` clears `stoppingQuery`.
- **Completion criteria:**
  - Test: a block of two queries stopped while the first one ends normally: the second query is not run, its row shows the failed status and the stop message, `executionFinished` is emitted with the failed status, the cursor is closed and the stop flag is cleared. ✅ (2026-12-06, `tests/sql/test_AsyncExecute.py`: failed before the change with the `SchemaError`, passes after it; Windows and Linux)
  - Manual check on Windows with `select sleep(30000); select 1` on `dsn_impala`. ✅ (2026-12-06: the developer pressed Stop execution during the `sleep` and confirmed that everything works correctly: no unexpected error message, `select 1` was not run and its row showed the failed status with the stop message, the traffic light and the tray icon turned red, and LUCK accepted a new query; the debug log has the stop request at 19:08:46 and "Luck ended well" at 19:09:48, with no errors; exit code 0.) Not run on Linux: the change is plain Python logic, and the automated tests pass on Linux.

#### LUCK-087 — The cell tooltip uses a proportional font, so aligned text (the `^` of SQL errors) is not aligned
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, review by the developer in the batch of five tasks)
- **Problem:** `MyTooltip` does not set a font (neither `Tooltip.ui` nor the style sheets), so it uses the proportional system font (Segoe UI on Windows). Since LUCK-021 the spaces of the value are kept, but in a proportional font a space is narrower than a letter: text aligned with spaces, such as the `^` that Impala puts under the wrong word of a syntax error, or fixed-width data, is shown out of place. The copied text is correct.
- **Evidence:** `src/MyPackages/MyTooltip.py`, `src/Guis/Tooltip.ui`. Seen on 2026-12-06 during the manual check of LUCK-021: in the tooltip of an Impala `ParseException`, the `^` was under `'linea 1'` instead of under `char`; pasted in a monospaced editor it was under `char`.
- **Recommended solution:** use a monospaced font in the tooltip text, consistent with the profile and cross-platform (for example `QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)` or the editor font of the profile). It changes the look of every tooltip, so the choice is the developer's. Related to LUCK-047 (Windows-only default fonts).
- **Dependencies:** related to LUCK-021 and LUCK-047.
- **Implementation (2026-12-07, branch `fix/LUCK-087-tooltip-monospace`, merged into `integration/batch-022-008-054-087-085`):** authorized by the developer as part of a batch of five tasks ("the cell tooltip will use a monospaced font").
  - Correction of the problem statement: the style sheet does set the font. `src/Styles/widgets/MyTooltip.css` gives the `QTextEdit` `font: var(--1st-font)` (9pt Segoe UI by default), so `setFont` on the widget would be overridden by it.
  - `MyTooltip.__init__` stores `fixedFamily`, the monospaced family of the system (`QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)`, Courier New on Windows; the fontconfig monospace font on Linux), without quotes so that it can be used in the HTML.
  - `MyTooltip.setText` sets that family in the HTML of the text (`font-family: '<family>', monospace`), which wins over the style sheet; the size of the profile (`1st-font`) is kept. The window size is computed with the same font.
  - The copied text, the escaping of LUCK-021 and the other tooltips (buttons) do not change.
  - Decision on the font: the system monospaced font, not the editor font of the profile, because the profile default (`Consolas`) does not exist on Linux (LUCK-047).
- **Completion criteria:**
  - Decision on the font recorded. ✅ (2026-12-07, system monospaced font, see above)
  - A test that the tooltip text uses a fixed-pitch font. ✅ (2026-12-07, five tests in `tests/gui/test_MyTooltip.py`: the family of the text is the system one, it wins over a style sheet with `13pt 'Segoe UI'` and keeps its size, the font has a fixed pitch, the text before the `^` is as wide as the spaces that align it, and the family has no quotes. They fail without the change. The two width tests are skipped with the offscreen plugin on Windows, which has no font database; they ran with the native Windows plugin (13 passed) and on Linux (offscreen with fontconfig).)
  - Manual check on Windows and Linux that the `^` of a SQL error is under the right word. ✅ on Windows (2026-12-07, LUCK run from the integration branch, `dsn_impala`; the developer confirmed that it works correctly). Linux: the developer decided that the manual check is not needed, because the change does not depend on the operating system; the automated tests, including the width measurements, pass on Linux.

#### LUCK-088 — Size limit and number of copies of the debug log configurable by the user and by an administrator
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟨 IMPLEMENTED (2026-12-10)
- **Problem:** since LUCK-038 the debug log is rotated with fixed values in the code: `logMaxBytes` (5 MB per file) and `logBackupCount` (3 older files), about 20 MB in total. A user cannot change them, and an administrator cannot set them for a team or an office (for example, a smaller limit on shared or small disks, or more copies where the logs are collected for support).
- **Evidence:** `src/Luck.py` → `logMaxBytes`, `logBackupCount`, `createLogHandler`, `setupLogging`. Requested by the developer on 2026-12-06, after LUCK-038.
- **Recommended solution (to be decided with the developer before implementing):**
  - Two settings, for example `log-max-mb` and `log-backup-count`, with the current values as defaults and valid ranges (for example 1–100 MB and 0–20 copies). Invalid or missing values fall back to the defaults with a warning in the log; LUCK must never fail to start because of them.
  - User level: in the user settings (`config_app.yaml` of the user folder, merged on version changes as in LUCK-037).
  - Administrator level: a machine-wide source that the user cannot write and that is read before the user one, taking precedence and optionally locking the value. Options to evaluate: a read-only file in a system folder (`%ProgramData%\Luck` on Windows, `/etc/luck` on Linux) or, on Windows, a policy key (`HKLM\Software\Policies\LUCK`), which can be deployed with Group Policy or Intune. It must work with the MSIX package (the installation folder is read-only and cannot be changed by the administrator after the installation).
  - Order of the start: `setupLogging` runs before `prepareEnvironment`, which copies the settings on the first start. The settings must be read without requiring that copy (defaults when the user file does not exist yet), and the values in effect should be written to the log at start.
  - Optional: show the values in the settings window, read-only when the administrator locked them.
  - The same administrator mechanism is needed by the option that LUCK-075 describes for the automatic update check; it should be designed once and reused.
- **Dependencies:** depends on LUCK-038 (done). Related to LUCK-037 (settings merge on version changes) and LUCK-075 (setting that an administrator can lock).
- **Decisions of the developer (2026-12-10):**
  - Administrator mechanism: a read-only YAML file in a system folder, `%ProgramData%\Luck\policy.yaml` on Windows and `/etc/luck/policy.yaml` on Linux (not the Windows policy key). It is reused by LUCK-075.
  - Settings `log-max-mb` (5 by default) and `log-backup-count` (3 by default), with the ranges proposed. Change during the implementation: `log-backup-count` starts at 1, not 0, because `RotatingFileHandler` never rotates without older files and the log would grow without limit again (LUCK-038).
  - Only in the settings file: not shown in the settings window.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):**
  - `src/MyPackages/AdminPolicy.py` (new): `policyFilePath` and `AdminPolicy`. The file has two optional sections with the keys of `config_app.yaml`: `locked` (always used) and `defaults` (used when the user has no value). A value is taken from `locked`, the user's settings, `defaults` and the built-in value, in this order; an invalid value is skipped with a warning and the next source is used. A missing file is no policy; a damaged file or section is ignored with a warning. The problems are collected, not logged, because the log is configured with these values.
  - `src/Luck.py`: `readUserAppSettings` reads `config_app.yaml` of the user without requiring the copy of `prepareEnvironment` (built-in values on the first start or with a damaged file); `readLogLimits` resolves both settings; `setupLogging` creates the handler with them, then logs the problems and the values in effect with their sources ("Debug log limits: 5 MB per file (default), 3 older files (default)"). `createLogHandler` takes the limits as optional arguments.
  - `src/resources/settings/config_app.yaml`: `log-max-mb: 5` and `log-backup-count: 3`, added to the user's settings by the merge of LUCK-037.
  - `docs/DEVELOPMENT.md`: the two settings and the policy file.
- **Completion criteria:**
  - Decision on the administrator mechanism recorded. ✅ (2026-12-10)
  - Tests for defaults, user values, administrator values taking precedence, locked values, and invalid values falling back to the defaults. ✅ (2026-12-10, `tests/unit/test_adminPolicy.py`, Windows and Linux)
  - Manual check on Windows (local run and MSIX) and Linux that the configured limits are applied and logged at start:
    - Windows, local run ✅ (2026-12-10, case 3 of the batch, test policy in `%ProgramData%\Luck\policy.yaml`, written with a UTF-8 BOM and removed afterwards): "Debug log limits: 1 MB per file (user), 4 older files (administrator (locked))"; without the policy, "5 MB per file (default), 3 older files (default)".
    - Linux ✅ (2026-12-10, case 5 of the batch, test policy in `/etc/luck/policy.yaml` created and removed by the developer): the same line.
    - MSIX: pending. It depends on a signed package, on hold with LUCK-105. The task stays IMPLEMENTED until then.

#### LUCK-089 — Copying a large selection is slowed down by the Qt selection queries
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07)
- **Problem:** before copying, `MyResultTable` asks Qt which rows and columns are selected: `selectedColumns()` and `selectedRows()` to choose the kind of copy, and `copySelected` uses `selectedIndexes()`, which creates one object per selected cell, to find the rows and columns. With 10,000 rows × 20 columns selected with Ctrl+A these queries took 0.62 s (`selectedColumns` + `selectedRows`) and 0.41 s (`selectedIndexes` with the sets of rows and columns) on Windows, more than building the text after LUCK-050 (about 0.05 s). The interface is blocked meanwhile.
- **Evidence:** `src/MyPackages/MyResultTable.py` → the method that chooses the kind of copy (`selection.selectedColumns()`, `selection.selectedRows()`) and `copySelected` (`selectedIndexes()`). Measured on 2026-12-06 during LUCK-050 with a script outside the repository (`QTableView` with a minimal model of 10,000 × 20 cells, `selectAll()`).
- **Recommended solution:** read the selection by ranges (`selectionModel().selection()`, a list of `QItemSelectionRange` with top, bottom, left and right) instead of by cells: it gives the rows and columns of rectangular selections without creating one object per cell, and it also tells whether the selection is rectangular (related to LUCK-026). Keep the current choice of the kind of copy.
- **Dependencies:** related to LUCK-050 and LUCK-026.
- **Scope decision (2026-12-07):** the developer included the cell count of the status bar (`onSelectionChanged`, `len(selectedIndexes())`), which ran on every selection change with the same cost.
- **Implementation (2026-12-07, branch `perf/LUCK-089-selection-ranges`):** authorized by the developer. New module code in `src/MyPackages/MyResultTable.py`: `SelectionSummary` (a `NamedTuple` with the merged row and column intervals, the cell count and the number of complete rows and columns), `mergeSpans`, `sweepSpans` and `summarizeSelection`. They work on the (top, bottom, left, right) blocks of the selection: the axis is split into bands crossed by the same blocks, so overlapping blocks, blocks selected with Ctrl+click and rows or columns made complete by several blocks are counted like Qt does. The new method `MyResultTable.selectionSummary` reads the blocks from `selectionModel().selection()`; `controlC`, `copySelected` and `onSelectionChanged` use it instead of `selectedColumns()`/`selectedRows()` and `selectedIndexes()`. The choice of the kind of copy and the cells copied (the cross of the selected rows and columns, also for non-rectangular selections, see LUCK-026) do not change.
- **Completion criteria:**
  - Tests: for 15 selections (nothing, one cell, a block, select all, whole row and column, separate columns and cells, overlapping blocks, rows and columns joined from two blocks, the whole table from columns or rows, all but one cell, rows and a column) the kind of copy, the selected data and the status bar text are the same as with the Qt per-cell queries, and the summary matches `selectedIndexes()`, `selectedRows()` and `selectedColumns()`; a 1×1 table is copied as a value; the selection is not read cell by cell. ✅ (2026-12-07, `tests/gui/test_ResultTableSelection.py`: 46 passed and 16 failed (the summary does not exist, cell-by-cell reads) with the previous code; 62 passed after; Windows and Linux)
  - Time with 10,000 rows × 20 columns selected with Ctrl+A (Windows, median of 5 runs, copy text excluded): before `controlC` 0.672 s, `copySelected` 0.588 s, `onSelectionChanged` 0.437 s; after 0.000 s, 0.001 s and 0.000 s. With a 10,000 × 10 block: before 0.370 s, 0.291 s and 0.213 s; after 0.000 s, 0.001 s and 0.000 s. ✅ (2026-12-07)
  - Manual check on Windows. ✅ (2026-12-07, by the developer: Ctrl+A, whole table, whole column and row, partial block, separate cells with Ctrl+click and the status bar count correct)

#### LUCK-079 — `saveSessionHistory(object)` fails with a DataFrame
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-06, together with LUCK-035, Windows and Linux)
- **Problem:** `SessionHandler.saveSessionHistory` decides what to save with `if object==None`. With a polars DataFrame the comparison is done cell by cell, so the condition raises; the error is logged and `sessionHistoryExists` becomes `False`. LUCK only calls it without arguments today, so the problem is latent.
- **Evidence:** `src/MyPackages/SessionHandler.py` → `saveSessionHistory` (also `object==None` pattern to check in the other save methods). Found on 2026-12-06 while writing the tests of LUCK-077.
- **Recommended solution:** use `if object is None`.
- **Dependencies:** related to LUCK-035 and LUCK-077.
- **Implementation (2026-12-06, branch `feat/LUCK-035-session-json-arrow`):** included in LUCK-035 with the developer's authorization, because that task rewrites `saveSessionHistory`. It uses `self.history if object is None else object`, and writes nothing when there is no history.
- **Completion criteria:** test that `saveSessionHistory(dataFrame)` saves the given history. ✅ (2026-12-06, `tests/unit/test_SessionHandler.py`, Windows and Linux; it failed with the previous code)

#### LUCK-035 — Sessions serialized with `pickle`
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `pickle.load(open(...))` and `pickle.dump(..., open(...))` do not close the files explicitly. `pickle` executes code if the file were tampered with (low risk, because the file is local to the user) and is fragile across library versions (the history stores a Polars `DataFrame`). `loadSession` catches the exception without logging it.
- **Evidence:** `src/MyPackages/SessionHandler.py` → `loadSession`, `loadSessionTree`, `loadSessionHistory`, `saveSession`, `saveSessionTree`, `saveSessionHistory`. Source: A1 §6 point 11.
- **Recommended solution:** in the short term, use `with open(...)` and log errors. In the medium term (with authorization, because it changes the format): migrate session data to JSON/YAML, reading old `.pkl` files so existing sessions are not lost.
- **Dependencies:** related to LUCK-036.
- **Decision (2026-12-06):** the developer chose the medium-term solution directly, and decided that the previous `.pkl` sessions do not need to be read or preserved at this point. Implemented together with LUCK-079, with the developer's authorization.
- **Implementation (2026-12-06, branch `feat/LUCK-035-session-json-arrow`):** only `src/MyPackages/SessionHandler.py` changes; its interface (`session` with the tabs under the keys 0, 1, ..., `tree` as a dictionary, `history` as a DataFrame, and the method names) is the same, so `MainWindow`, `MyTreeView` and the utils modules do not change.
  - Files in the `Sessions` folder: `session.json` (format number, version and tabs without their results), `session_tree.json` and `session_history.arrow`; the result of each tab is an Arrow IPC file in `Sessions/results/` with a new random name on every save, named by `session.json`. Neither JSON nor Arrow runs code when it is read; Arrow keeps the column types (dates, decimals, nulls) and is written by polars without new dependencies.
  - Every file is written to a temporary file of the same folder and replaces the previous one with `os.replace`; if the write fails, the previous file is kept and the temporary file is removed. The result files no longer named are removed after `session.json` is written. Arrow files are read into memory (not memory-mapped), so they can be replaced on Windows.
  - Load errors (corrupt or unreadable files, a missing result) are logged and the data is ignored; a tab whose result is missing is restored without it. A result that cannot be written (for example a column of type `Object`) is left out with a warning. Dates in the parameters are saved as ISO texts; other values that JSON cannot store, as texts.
  - The localized log messages are created before the files are loaded: before, a load error of the tree or the history raised `AttributeError` (`_errorL` did not exist yet) and stopped the creation of the main window.
  - The previous `.pkl` files are not read and not removed.
  - Test adjusted: `tests/unit/test_queryHistory.py` saved a list as the history to check that an unexpected history is restarted; the history file only holds DataFrames now, so a value of another type is put directly in the session in memory. The check is the same.
- **Completion criteria:**
  - Tests: round trip of the session (texts, parameters, results with dates, decimals and nulls, the ecosystem and log tabs left out), the tree and the history; a new save removes the previous results; dates in parameters; a result that cannot be saved; a failed write keeps the previous file and leaves no temporary file; a file can be replaced after it was read; corrupt files are logged and ignored; a missing result; an incompatible version; `.pkl` files are not read; `pickle` is not used. ✅ (2026-12-06, `tests/unit/test_SessionHandler.py`: 15 of the 27 tests failed with the previous code; Windows and Linux)
  - Manual check on Windows and Linux: LUCK starts without the previous session (expected); tabs with SQL, parameters and results, the history and the tree are restored after closing and opening LUCK again. ✅ (2026-12-06, the developer confirmed on both systems that everything was restored correctly. Windows: first close at 19:57 wrote `session.json` with 3 tabs and parameters, 2 result files with the types kept (`Datetime`, `Decimal(38,2)`, `Int64`, null), the history and the tree; the second close at 19:59 replaced `session.json` and wrote the results with new names, removing the previous ones; no temporary files, no errors in the debug log, exit code 0. Linux (WSL2): the same checks between 19:59 and 20:01, no errors; on Linux the new files have mode `0600` (only the user can read them), because they are created through `tempfile`; the `.pkl` files had `0644`.)

#### LUCK-073 — The update check fails when HTTPS is inspected by an antivirus or a proxy
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-09: Windows with AVG HTTPS inspection active, and Linux)
- **Problem:** `Updater.getLatestRelease` uses `requests`, which validates certificates only against its own bundle (`certifi`), not against the certificate store of the operating system. When an antivirus or a corporate proxy inspects HTTPS, it presents a certificate signed by its own root, which it installs in the system store: the request fails with `CERTIFICATE_VERIFY_FAILED` and LUCK shows "Error connecting to Luck repository". The reason of the failure is not written to the debug log (`checkForUpdate` returns an `error: …` text and `startUpdate` only shows the generic message).
- **Evidence:** `src/MyPackages/Updater.py` → `getLatestRelease`, `checkForUpdate`; `src/MyPackages/utils/window_methods.py` → `startUpdate`. Reproduced manually on 2026-12-06 during the check of LUCK-034, on Windows with AVG Web/Mail Shield (issuer of the certificate received for `api.github.com`: `CN=AVG Web/Mail Shield Root`); the same request from WSL2 succeeds. It also happened before LUCK-034 (same request).
- **Recommended solution (chosen by the developer on 2026-12-06, option B):** use the certificate store of the operating system with the `truststore` package (a new dependency, to be authorized before the implementation and added to `requirements.txt`), applied only to the request of the update check (an `ssl.SSLContext` from `truststore`), not to the whole process; write the reason of a failed check to the debug log. Discarded alternative (option A): `QNetworkAccessManager`, which would also make the request asynchronous but needs a larger rewrite.
- **Dependencies:** related to LUCK-034 (same code). The packaged distributions (MSIX) must include the new dependency.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-000-073-107-091-084`):** the developer authorized `truststore==0.10.5` ("Sí, autorizo 0.10.5").
  - `src/MyPackages/Updater.py`: new `SystemTrustAdapter` (an `HTTPAdapter` of requests with a `truststore.SSLContext`, also used for requests sent through a proxy) and `systemTrustSession()`; `getLatestRelease` uses that session, so only the update check uses the certificate store of the operating system (truststore is not injected into `ssl`). `checkForUpdate` writes the reason of a failed check to the debug log ("Unable to check for updates: <exception>: <message>"); the user still sees the same connection message.
  - `requirements.txt`: `truststore==0.10.5` (pure Python, no dependencies), installed in `.venv` on Windows and Linux.
  - `tests/unit/test_Updater.py`: the fake GitHub API now replaces `requests.Session.get`; 4 new tests: the update request uses `SystemTrustAdapter` with a `truststore.SSLContext` in its pool manager; a proxy manager uses the same context; a plain session of requests keeps its default adapter; a failed check (`SSLError`) is logged with its reason.
  - Diagnosis before the change (Windows, AVG active): `requests.get` to the GitHub API raised `SSLCertVerificationError`; the same request with a truststore context returned 200.
  - Observed: `Updater.checkForUpdate_render` (a request to `server_url`) is not called anywhere; it was left unchanged.
- **Completion criteria:** test that the update request uses a `truststore` context and that a failed check is logged with its reason; manual check on Windows with HTTPS inspection active (AVG) and on Linux: "Check for updates" reaches GitHub. ✅ (2026-12-09)
  - Tests: `tests/unit/test_Updater.py` 15 passed; full suite Windows 764 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 763 passed, 2 skipped.
  - Real request with the new code (`Updater.checkForUpdate()`): Windows with AVG active and Linux returned `v1.0.1` and its release page.
  - Manual, by the developer, from the source with an isolated user folder: Windows with AVG active and Linux (WSL2, WSLg X11): "Check for updates" showed that the latest version is in use, instead of "Error connecting to Luck repository" on Windows; no warning in the debug logs; both closed with "Luck ended well".
  - Build: the Windows build of the branch packs `truststore` and its modules (`truststore._windows`, `truststore._openssl` and others, PyInstaller cross-reference). Its smoke test was blocked by Smart App Control (LUCK-105).

#### LUCK-108 — The update check shows a connection error when the repository has no release
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09)
- **Registered (2026-12-09):** at the developer's request ("Si"), found while implementing LUCK-073.
- **Problem:** when the GitHub API returns an empty list of releases, `Updater.checkForUpdate` sets `self.latest = None` but never assigns `version`; its `else` clause (`self.version = version`) then raises `UnboundLocalError` outside the `try` block. `startUpdate` catches it with a bare `except:` and shows "Error connecting to Luck repository", which is not true, and nothing is written to the debug log (the logging of LUCK-073 is inside the `except` of `checkForUpdate`). It does not happen today because the repository has releases (`v1.0.1`).
- **Evidence:** `src/MyPackages/Updater.py` → `checkForUpdate`; `src/MyPackages/utils/window_methods.py` → `startUpdate` (bare `except:` around `updater.checkForUpdate()`).
- **Recommended solution:** handle "no release" explicitly in `checkForUpdate` (for example, return a value that `startUpdate` shows as "no published version" or treats as "up to date", to be decided with the developer) and log it; replace the bare `except:` of `startUpdate` with `except Exception` that logs the reason.
- **Dependencies:** related to LUCK-073 and LUCK-034.
- **Decision (developer, 2026-12-09):** without a published release, the user is told that they use the latest version ("Versión más reciente"), and the reason is logged.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-026-005-023-024-108`):**
  - `Updater.checkForUpdate` returns `None` when the list of releases is empty and logs at INFO level "The repository has no published release: the current version is the latest". It has a docstring with its three results.
  - `startUpdate`: the bare `except:` is now `except Exception` and logs "Unable to check for updates: <type>: <message>" before the connection message; `None` is not an error and is never outdated, so the usual "you use the latest version" message is shown (nothing with a silent check). Its entry in the inventory of LUCK-005 (`test_silencedExceptions.py`) is removed, since the block is no longer silent.
  - `tests/unit/test_Updater.py`, 4 new tests: an empty list returns `None`, clears `latest` and is logged; `startUpdate` then shows `update-app.update` and not the connection error, and opens nothing; a silent check shows nothing; an unexpected error of the check is logged and shows the connection message. With the previous code they fail with `UnboundLocalError`, the connection message, a dialog in the silent check and no log line.
- **Completion criteria:** a test with an empty list of releases that fails today (`UnboundLocalError`, connection message) and passes after the change; the existing updater tests still pass. ✅ (2026-12-09: `test_Updater.py` 18 passed; full suite Windows 849 passed, 1 skipped; Linux (WSL) 848 passed, 2 skipped)

#### LUCK-074 — No message when the release page cannot be opened
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Problem:** after LUCK-034, accepting an update opens the release page with `QDesktopServices.openUrl`. When no browser is available (for example in WSL2 without `xdg-open`), Qt only prints "Unable to detect a web browser to launch …" to the console: the user sees nothing and does not get the address of the release.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `startUpdate`. Observed on 2026-12-06 during the Linux check of LUCK-034 (WSL2 Ubuntu 24.04).
- **Recommended solution:** check the value returned by `QDesktopServices.openUrl` and, when it is `False`, show a message with the URL of the release (selectable, so that it can be copied), also in the MSIX branch.
- **Dependencies:** related to LUCK-034 and LUCK-064.
- **Implementation (2026-12-07, branch `fix/LUCK-074-release-page-message`, merged into `integration/batch-058-027-010-074-006`):** authorized by the developer as part of a batch of five tasks.
  - New function `openReleasePage(self, url)` in `window_methods.py`: it opens the address with `QDesktopServices.openUrl` and, when that returns `False`, logs a warning and shows a warning message (application style, title `msgs.msg3`) with the new text `update-app.browser-error` and the address as informative text, selectable with the mouse so that it can be copied. Same pattern as LUCK-064.
  - `startUpdate` uses it for the GitHub release page and for the MSIX store page.
  - New i18n key `update-app.browser-error` in `en-US.yaml` and `es-CO.yaml` (285 keys in both).
- **Completion criteria:**
  - Test that a failed `openUrl` shows a message with the release URL. ✅ (2026-12-07: new `tests/unit/test_openReleasePage.py`, 5 tests: the page opens without a message, a failed opener shows the warning with the selectable address, the MSIX branch does the same, and the text exists in both languages; the 5 fail without the change. The `startUpdate` tests of LUCK-034 still pass. Full suite: Windows and Linux 553 passed, 2 skipped)
  - Manual check on Linux without a browser and on Windows. ✅ (2026-12-07, with a script that calls `openReleasePage` with a real `QApplication`, because the local version is not older than the published one: on Linux (WSL2, X11, without `xdg-open`) Qt reported "Unable to detect a web browser", the warning was logged and the message showed the selectable address; on Windows the release page opened in the browser without a message. Confirmed by the developer)

#### LUCK-075 — Optional automatic update check, disabled by default
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Problem:** LUCK only checks for updates when the user asks for it (Help → Update). `startUpdate` already has a `silent` mode (no message when the version is the latest), but nothing calls it. Some users may want to be told about new versions without checking by hand. In corporate environments, connections that the user did not request must not happen by default and must be controllable by the administrator.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `startUpdate(silent)`; `src/MyPackages/utils/create_menus.py` (only caller, through `actionUpdate`). Requested by the developer on 2026-12-06.
- **Recommended solution:**
  - A new setting in `config_app.yaml` (for example `update-check-days`, `null` or `0` = disabled), **disabled by default**, merged into existing user settings by LUCK-037.
  - When enabled, check at startup at most once every N days (date of the last check stored in the user's settings), with `startUpdate(silent=True)`: only a message when a newer version exists, which offers the release page; never download anything (LUCK-034).
  - The check must not freeze the interface at startup (run the request outside the interface thread) and must fail silently (logged only).
  - Not in the MSIX version, which is updated by the Microsoft Store.
  - Optional, later: a setting that an administrator can lock (for example through a policy), for managed corporate environments.
- **Dependencies:** depends on LUCK-073 (certificate store, otherwise the check fails behind HTTPS inspection). Related to LUCK-034, LUCK-041 (MSIX detection) and LUCK-074.
- **Decision of the developer (2026-12-10):** the administrator can set or lock the setting in this task, with the policy file of LUCK-088.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):**
  - `src/resources/settings/config_app.yaml`: `update-check-days: 0` (0 = disabled, up to 365), added to the user's settings by the merge of LUCK-037.
  - `window_methods.py`:
    - `startAutomaticUpdateCheck` (called by `MySplashScreen` once the main window is shown) does nothing in the MSIX version (same detection as `startUpdate`, LUCK-041). It resolves `update-check-days` with `AdminPolicy` (locked, user, administrator default, 0) and logs invalid values.
    - When `isUpdateCheckDue`, it stores the date in `last-update-check` of the session settings, before the request, so a failing check is not repeated at every start. It then runs `runAutomaticUpdateCheck` in a helper (daemon) thread, which sends the answer through the new `MainWindow.updateCheckFinished` signal.
    - `endAutomaticUpdateCheck` only tells the user when a newer version exists. A failure or the latest version is only logged.
    - `askOpenReleasePage` (new) holds the "newer version" message of `startUpdate`, now shared by both.
  - The existing `startUpdate(silent=True)` was not used: it sends the request on the interface thread and shows a message when the check fails.
  - `docs/DEVELOPMENT.md`: the setting.
- **Completion criteria:**
  - Tests: nothing is requested when the setting is disabled (default) or in the MSIX version; the check runs at most once every N days when enabled; the administrator can lock it off or enable it by default; a failure is only logged; the interface is not blocked; a newer version is offered. ✅ (2026-12-10, `tests/unit/test_automaticUpdateCheck.py`, Windows and Linux)
  - Manual check on Windows and Linux. ✅ (2026-12-10, cases 3 and 5 of the batch, `update-check-days: 1` in the user's settings and a test policy: the first start checks GitHub ("Automatic update check (every 1 days, user)", "found no newer version (latest: v1.0.1)", no message) and stores the date; a second start on the same day does not check; with `update-check-days: 0` locked by the policy and no stored date, nothing is checked; Help → Update works as before. The message of a newer version was not shown manually, because the latest release (v1.0.1) is older than 1.1.0; it is covered by the tests)

#### LUCK-091 — The privacy policy only mentions the Windows Registry for the DSNs
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09: wording approved by the developer)
- **Problem:** `PRIVACY-POLICY.md` says that LUCK "accesses the Windows Registry to identify and utilize existing Data Source Names (DSN)" and that credential security is governed by "the user's local Windows DSN settings". LUCK also runs on Linux, where the DSNs are read by unixODBC from `odbc.ini` files (`~/.odbc.ini`, `/etc/odbc.ini`). On both systems LUCK only asks the ODBC driver manager for the DSN list (`pyodbc.dataSources()`); it does not read the Registry or the files itself.
- **Evidence:** `PRIVACY-POLICY.md` (ODBC connectivity and DSN credentials points); `docs/ODBC_REQUIREMENTS.md`; `src/MyPackages/utils/create_menus.py` and `src/MyPackages/AsyncConnectionManager.py` (`pyodbc.dataSources()`). Found on 2026-12-07 while writing LUCK-054.
- **Recommended solution:** the developer decides the wording, since it is the published privacy policy: for example, "reads the DSNs through the operating system's ODBC driver manager (the Windows Registry on Windows, `odbc.ini` files on Linux)".
- **Dependencies:** related to LUCK-054.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-000-073-107-091-084`):** wording proposed by Claude and approved by the developer ("Autorizo propuestas de redaccion").
  - `PRIVACY-POLICY.md`, section 2: LUCK reads the DSN list through the ODBC driver manager of the operating system (the ODBC Data Source Administrator and the Windows Registry on Windows; unixODBC and `odbc.ini` files on Linux) and uses it to connect.
  - Section 3: credential security is governed by the local DSN settings of either system (no longer "Windows DSN settings" only); "utilizes" became "uses", as in the approved wording.
  - Section 4 (found during this task and approved with it): the GitHub version checks the latest version and, if the user accepts, opens the release page in the browser; it no longer says that LUCK downloads updates, which it has not done since LUCK-034.
  - "Last Updated" set to December 2026.
  - New `tests/unit/test_privacyPolicy.py` (3 tests): the DSN access is described for Windows and Linux; the credentials are not tied to Windows settings only; the policy does not claim that LUCK downloads updates. They fail with the previous text.
- **Completion criteria:** wording approved by the developer and the policy updated. ✅ (2026-12-09: wording approved; policy updated. Tests: `test_privacyPolicy.py` 3 passed (3 failed with the previous policy); full suite Windows 771 passed, 1 skipped; Linux 770 passed, 2 skipped)

#### LUCK-161 — The update check can pick the wrong release and fails on pre-release tags
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests and full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §3 C11; phase C.
- **Problem:** `getLatestRelease` reads `/releases` and the check takes `releases[0]`. That list includes pre-releases and is ordered by date, not by version, so a hotfix of an older version published after a newer one hides it, and a pre-release would be announced. `decomposeVersion` raises `ValueError` on a tag such as `v1.3.0-rc1`, and in the manual check `compareVersion` runs outside the `try`.
- **Evidence:** `src/MyPackages/Updater.py:84-91`, `:133`; `src/MyPackages/utils/window_methods.py:1750` (`decomposeVersion`), `:1875`.
- **Recommended solution:** skip `prerelease` (and `draft`) entries and choose the highest version, or use `/releases/latest`; parse versions defensively (a tag that cannot be parsed is ignored with a warning in the log).
- **Dependencies:** none. Related to LUCK-073, LUCK-108, LUCK-152 and LUCK-170.
- **Completion criteria:** tests with lists of releases (pre-release, hotfix after a newer version, unparsable tag); the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `fix/LUCK-161-update-release-choice`):** `Updater.py` gains `releaseVersion` (a tag of three numbers, with or without `v`, else None) and `pickLatestRelease`, which skips drafts, pre-releases and tags that are not versions (with a warning in the log) and chooses the highest version; `checkForUpdate` uses it, so the manual and automatic checks only compare valid versions. `/releases/latest` was not used because it answers 404 when the repository has no release, a case LUCK already handles. Eight new tests in `tests/unit/test_Updater.py` (a fix of 1.2 published after 1.3.0, pre-releases and drafts, unparsable tags, only pre-releases, the tag parser, the manual check with a pre-release tag and the automatic check); they fail with the previous code and pass now. Full suite: Windows 1816 passed, 14 skipped; Linux (WSL) 1819 passed, 11 skipped.

### 3.7 File and path management

#### LUCK-036 — `SessionHandler` depends on `LOCALAPPDATA`
- **Type:** Confirmed (code reading) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-05, Windows)
- **Problem:** `SessionHandler.__init__` builds `Path(os.getenv('LOCALAPPDATA')) / 'Luck' / 'Sessions'`. On Linux the variable does not exist: `Path(None)` raises `TypeError` and the application does not start. In addition, on Windows it duplicates the path logic instead of using `UserDataDir`, which `src/Luck.py` already computes (LOCALAPPDATA / XDG_DATA_HOME).
- **Evidence:** `src/MyPackages/SessionHandler.py` → `__init__` (approx. line 48); `src/Luck.py` (computation of `UserDataDir` and `sessionsDir`); `MainWindow.__init__` (`self.UserDataDir`). Source: A1 summary, §5 and §8 point 1.
- **Recommended solution:** have `SessionHandler` use `parent.UserDataDir / 'Sessions'`. On Windows the resulting path is the same as today (`%LOCALAPPDATA%\Luck\Sessions`), so no sessions are lost.
- **Dependencies:** none. Blocks LUCK-044.
- **Implementation (2026-12-05, branch `fix/LUCK-036-session-path`):** `SessionHandler.__init__` now builds `Path(parent.UserDataDir) / 'Sessions'`, the folder that `src/Luck.py` already computes and creates for each OS. The public interface (`SessionHandler(parent)`) does not change. On Linux the sessions go to `$XDG_DATA_HOME/Luck/Sessions` (default `~/.local/share/Luck/Sessions`).
- **Completion criteria:**
  - On Windows, the sessions path is identical to the current one (✅ 2026-12-05, `testWindowsSessionsPathIsUnchanged`) and an existing session is restored (✅ 2026-12-05, confirmed by the developer on Windows).
  - Unit test with a temporary `UserDataDir` and with `LOCALAPPDATA` undefined. ✅ (2026-12-05, `testUsesTheUserDataDirOfTheApplication`, `testWorksWithoutLocalAppData`; the former xfail marker was removed)

#### LUCK-037 — All user Settings are overwritten when the version changes
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `prepareEnvironment` copies **all** files from `src/Settings` over the user's files when the version changes. The chosen DSN, theme, fonts, language, shortcuts, templates and custom autocomplete are lost (`config_session.yaml`, `config_shortcut.yaml`, `config_templates.yaml`…).
- **Evidence:** `src/Luck.py` → `prepareEnvironment` (approx. lines 166-179). Source: A1 §6 point 7 and §8 point 5.
- **Recommended solution:** merge the YAML files: add the new keys from the distributed version and keep the user's values. Only overwrite `version.yaml`. Optionally, save a backup before modifying.
- **Dependencies:** related to LUCK-011.
- **Decisions of the developer (2026-12-06):** `config_syntax_list.yaml` belongs to the application and is replaced, like `version.yaml`; keys removed from the distribution are kept in the user's files; the comments of a rewritten file are lost (as when LUCK saves a file), with no new dependency.
- **Implementation (2026-12-06, branch `fix/LUCK-037-merge-user-settings`):** in `src/Luck.py`:
  - New `mergeSettings`: dictionaries are merged key by key, keeping the user's values and adding the distributed keys; lists and other values keep the user's value, unless the distributed value is a dictionary and the user's is not (changed structure).
  - New `mergeSettingsFile`: merges one file and rewrites it only when something was added, so a file without new keys keeps its comments. A file that cannot be read is kept as it is and the error is logged.
  - New `backupSettings`: copies the user's settings files to `Settings/backup-<previous version>` before the update.
  - `prepareEnvironment`: on a version change, backs up, replaces `version.yaml`, `config_syntax_list.yaml` (`replacedSettingsFiles`) and the files that are not YAML, such as `.sqlfluff` (`isReplacedSettingsFile`), and merges the other files. Missing files are copied as before.
- **Completion criteria:**
  - Tests with a temporary user folder (custom values plus an old version): after startup the custom values are kept, the new keys appear and `version.yaml` is updated. ✅ (2026-12-06, `tests/unit/test_prepareEnvironment.py`, Windows and Linux)
  - Manual check on Windows and Linux with an older version in the user's `version.yaml`. ✅ (2026-12-06, Windows and Linux, confirmed by the developer).

#### LUCK-038 — `Luck-Debug.log` grows without limit
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `setupLogging` uses `logging.basicConfig(filemode='a')` without rotation; `RotatingFileHandler` is imported in `MainWindow.py` but not used.
- **Evidence:** `src/Luck.py` → `setupLogging`; `src/MyPackages/MainWindow.py` (import of `RotatingFileHandler`). Source: A1 §6 point 12 and §8 point 10.
- **Recommended solution:** configure a `RotatingFileHandler` (maximum size and number of backups) in `setupLogging`, keeping the location and format.
- **Dependencies:** none.
- **Implementation (2026-12-06, branch `fix/LUCK-038-log-rotation`):** authorized by the developer.
  - `src/Luck.py`: new constants `logMaxBytes` (5 MB) and `logBackupCount` (3) and new function `createLogHandler(logPath)`, which returns a `RotatingFileHandler` (append mode, UTF-8). `setupLogging` passes it to `logging.basicConfig(handlers=[...])` with the same level, format, folder and file name. The logs use at most about 20 MB (`Luck-Debug.log` and `.1` to `.3`). Standard library only.
  - `src/MyPackages/MainWindow.py`: the unused `RotatingFileHandler` import was removed.
  - Known limitation (Windows): with two LUCK instances open, the one that reaches the limit cannot rename the file the other one holds open; `logging` reports the error on the console (not visible in the packaged application), keeps writing to the same file and LUCK keeps running. The rotation happens when only one instance is open. On Linux the rename works with the file open.
- **Completion criteria:**
  - Tests: writing beyond the limit rotates the file and keeps only `logBackupCount` backups; the handler appends to an existing log with the same line format; `setupLogging` installs the rotating handler on the isolated logs folder (child process). ✅ (2026-12-06, `tests/unit/test_logRotation.py`: all failed before the change; Windows and Linux)
  - Manual check on Windows and Linux: LUCK starts and closes, and the debug log is still written in the same file with the same format. ✅ (2026-12-06: the developer ran a query, stopped a query and closed LUCK on both systems and confirmed that it works correctly. Windows: lines from 19:32:42 to "Luck ended well" at 19:33:50 appended to `%LOCALAPPDATA%\Luck\Logs\Luck-Debug.log`, empty console output, exit code 0; an older LUCK instance open at the same time wrote to the same file without errors. Linux (WSL2): lines from 19:34:55 to "Luck ended well" at 19:35:52 appended to `~/.local/share/Luck/Logs/Luck-Debug.log`; the console only shows the usual graphics and tray messages of WSL, no logging error.)

#### LUCK-039 — `disguiseFrame` writes to a temporary folder that does not exist
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows)
- **Problem:** the hidden message (3 right-clicks with Alt on the title icon) writes to `tempfile.gettempdir()/Luck/<rnd>.sql`. Nobody creates that folder, so on a fresh system `open()` fails with `FileNotFoundError`. Note: it decrypts with an AES key written in the code; **it is not a secret**, it only hides the message (observation, not a vulnerability).
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `disguiseFrame`, `labelTitleClicked`. Source: A1 §6 point 17.
- **Recommended solution:** load the text directly into a new tab without a temporary file, or create the folder with `mkdir(parents=True, exist_ok=True)` and use `tempfile` safely.
- **Dependencies:** none.
- **Implementation (2026-12-07, branch `fix/LUCK-039-disguise-temp-folder`, merged into `integration/batch-076-039-009-018-016`):** authorized by the developer as part of a batch of five tasks.
  - `disguiseFrame` writes the message into a new temporary folder of its own (`tempfile.TemporaryDirectory(prefix='Luck-')`), which always exists, and opens it with `newScriptTab` as before. The folder and the file are removed when the tab is loaded, also if loading fails (before, a failure left the file).
  - Not chosen: loading the text into a tab without a file, because `newScriptTab` takes a file path and changing it would touch the file opening flow.
- **Completion criteria:** the message opens on a system without the `%TEMP%/Luck` folder (test recorded on Windows; on Linux after LUCK-044). ✅ automated (2026-12-07: new `tests/unit/test_disguiseFrame.py`, 2 tests with an empty temporary folder; both fail without the change. Full suite: Windows and Linux 511 passed, 2 skipped). Manual check on Windows ✅ (2026-12-07: without a `%TEMP%\Luck` folder, the hidden message opened in a new tab; confirmed by the developer in the batch review).

#### LUCK-093 — Damaged or missing style profiles prevent LUCK from starting
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Problem:** `MainWindow.__init__` loads every file of `Styles/profiles` with `YamlHandler` and then reads the profile of the session (`internal_profile` of `config_session.yaml`) without checking it. When that profile is missing (or the session names one that does not exist), when its file is not valid YAML, is empty, or lacks a key, or when no profile or no `profiles` folder is left, building the main window raises an exception. The window is built from the timer of the splash screen, so the handler of LUCK-078 logs the error and shows its message, but the main window is never created and the user is left in front of the splash screen. The profile files are application resources: read-only in the MSIX version, but editable when LUCK runs from the source code or on Linux; the session file is in the user folder and can always be edited. A damaged profile that is not the session profile only fails when it is chosen in the menu.
- **Evidence:** `src/MyPackages/MainWindow.py` → `__init__` (profile loop, approx. line 310; `self.profile = self.dict_profiles[self.internalProfile]`, approx. line 438); `src/MyPackages/utils/window_methods.py` → `styler`; `src/MyPackages/YamlHandler.py` → `load` (an invalid file leaves `{}`, an empty one `None`); `src/MyPackages/MySplashScreen.py` → `showMainWindow`. Reproduced on 2026-12-07 with the real `MainWindow` and a temporary copy of `src`, one process per case: session profile missing → `KeyError` (MainWindow, approx. line 438); invalid YAML or missing key → `KeyError: 'editor-color_text'` (`styler`); empty file → `TypeError: 'NoneType' object is not subscriptable` (`styler`); no profile → `KeyError`; no `profiles` folder → `FileNotFoundError` (approx. line 310). Only `Clasico` missing is handled, by LUCK-010. Found while reviewing LUCK-010, at the developer's question. In the same check, the class-level `dict_profiles` kept the profiles of an earlier window of the same process (see LUCK-001).
- **Recommended solution:**
  1. Load each profile separately: skip, with a warning in the debug log, a file that cannot be read, is empty, or lacks a required key (the keys of the distributed `Clasico` profile); a missing folder gives an empty list instead of an exception.
  2. When the session profile is not among the valid ones, use `Clasico` (or the first valid profile) and correct the session.
  3. When no valid profile is left, show a clear message (the installation is damaged and must be reinstalled) and close LUCK in an orderly way instead of leaving the splash screen. Alternative, not preferred: a minimal profile written in the code, which would duplicate the styles.
- **Dependencies:** related to LUCK-010 (light profile), LUCK-078 (uncaught exceptions) and LUCK-001 (class-level state).
- **Implementation (2026-12-07, branch `fix/LUCK-093-damaged-profiles`):** authorized by the developer (option a: registered first, implemented after the review of the previous batch).
  - `window_methods.py`: `requiredProfileKeys` (the 19 keys the code reads) and `requiredOtherColors` (the 11 editor colors); `isValidProfile` (a dictionary with every required key, `other_colors` with its colors, and a `result-trafficlight` of three colors); `loadProfiles(profilesDir)`, which skips with a warning a file that cannot be read or decoded, is not valid YAML, is empty or is incomplete, and returns no profiles for a missing folder; `chooseProfile`, which keeps the session profile when it is valid and otherwise takes `defaultProfileName` (`Clasico`) or the first valid profile by name; and `NoValidProfileError`, with the title and text for the user.
  - `MainWindow.__init__`: the profiles are loaded with `loadProfiles` into a dictionary of the window (no longer the class-level one, see LUCK-001). Right after the language, the session profile is checked with `chooseProfile`: when it was replaced, a warning is logged and `internal_profile` is corrected and saved, so every widget that reads it gets a valid profile; when no profile is valid, a critical line is logged and `NoValidProfileError` is raised with the texts of the session language, before any thread or connection starts.
  - `MySplashScreen.showMainWindow`: on `NoValidProfileError` it closes the splash screen, shows a critical message ("the installation may be damaged; please reinstall LUCK") and ends the application with exit code 1.
  - New i18n key `msgs.no-profiles` in `en-US.yaml` and `es-CO.yaml`.
  - Not done: a minimal profile written in the code, which would duplicate the styles.
- **Completion criteria:**
  - Tests with the real `MainWindow` for each case above (session profile missing or unknown, invalid YAML, empty file, missing key, no profile, no folder). ✅ (2026-12-07: new `tests/gui/test_damagedProfiles.py`, 10 tests over a temporary copy of `src`: a missing, invalid, empty or incomplete session profile, or an unknown name, is replaced by `Clasico` and the session is corrected; a valid one is kept; with no profile, no folder or every profile damaged the window is not built, `NoValidProfileError` carries the texts and no connection is attempted; the splash screen shows the message and exits with code 1. New `tests/unit/test_styleProfiles.py`, 16 tests: the distributed profiles are valid and have exactly the required keys, the damaged ones are rejected, `loadProfiles` skips them with a warning, and `chooseProfile`. The failures before the change were reproduced when the task was registered. Full suite: Windows and Linux 581 passed, 2 skipped)
  - Manual check on Windows and Linux with a damaged profile in a copy of the application. ✅ (2026-12-07, copies of the branch in the session scratchpad and in `~/luck-test/app093`, with a temporary user folder (`LOCALAPPDATA` or `XDG_DATA_HOME`), so the real settings were not touched. Windows and Linux (WSL2, X11), empty `Gris oscuro` (the session profile of the distributed settings): LUCK started with `Clasico`, the debug log has the two warnings, the session was corrected, `Gris oscuro` was not in the profile menu and changing the profile worked; exit code 0. Windows, no profile at all: the message was shown, LUCK closed with exit code 1, the debug log has the critical line and no connection was attempted. Confirmed by the developer)

#### LUCK-094 — A damaged settings file prevents LUCK from starting or silently disables features
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED
- **Problem:** `prepareEnvironment` only restores a settings file of the user folder (`Settings/config_*.yaml`, `version.yaml`) when it is missing. A file that exists but is damaged is kept as it is: `mergeSettingsFile` keeps the user's file when it cannot be read (LUCK-037), and `YamlHandler.load` leaves `index` empty (`{}`, invalid YAML) or `None` (empty file). The main window then reads keys of those files without a check. For `config_app.yaml`, `config_session.yaml` and `config_autocomplete_list.yaml`, any damage stops the start: the main window is not created and the user is left in front of the splash screen with the message of LUCK-078; the only way out is to delete the file by hand. For `config_assistant.yaml`, `config_syntax_list.yaml` and `config_templates.yaml`, invalid YAML starts LUCK without that feature (assistant, syntax highlighting, templates) and without telling the user, and an empty file stops the start. For `config_shortcut.yaml`, LUCK starts without the shortcuts. A realistic cause is LUCK-095: a save that is interrupted (forced close, power loss, full disk) leaves the file empty or truncated, and `config_session.yaml` is saved often (DSN, profile, language, settings changes).
- **Evidence:** `src/Luck.py` → `prepareEnvironment` (approx. line 245: a file is copied only when `not destFile.exists()` or on a version change) and `mergeSettingsFile` (approx. line 194: "the user's file is kept"); `src/MyPackages/YamlHandler.py` → `load` (approx. line 35). Reproduced on 2026-12-07 with the real LUCK, offscreen, 24 starts in a temporary `LOCALAPPDATA` with a copy of `src/Settings` and a fake DSN, each of the 8 files damaged as invalid YAML, empty or missing:

  | File | Invalid YAML | Empty | Missing |
  |---|---|---|---|
  | `config_app.yaml` | does not start | does not start | restored |
  | `config_session.yaml` | does not start | does not start | restored |
  | `config_autocomplete_list.yaml` | does not start | does not start | restored |
  | `config_assistant.yaml` | starts without the feature | does not start | restored |
  | `config_syntax_list.yaml` | starts without the feature | does not start | restored |
  | `config_templates.yaml` | starts without the feature | does not start | restored |
  | `config_shortcut.yaml` | starts without the feature | starts without the feature | restored |
  | `version.yaml` | replaced | replaced | restored |

  "Does not start" is an uncaught `TypeError`, `AttributeError` or `KeyError` while the main window is built. Found at the developer's question after LUCK-093 (which covers the style profiles only).
- **Recommended solution:**
  1. In `prepareEnvironment`, check that every settings file of the user folder loads as a dictionary.
  2. A file that cannot be read, is empty or is not a dictionary is copied as `<file>.damaged-<date>` in the same folder, the distributed file is restored in its place, and both steps are logged.
  3. Missing keys are still filled by the existing merge, keeping the user's values.
  4. After the main window opens, the user is told which files were restored and where the damaged copies are.
- **Dependencies:** related to LUCK-037 (settings merge), LUCK-078 (uncaught exceptions), LUCK-093 (style profiles) and LUCK-095 (cause).
- **Implementation (2026-12-07, branch `fix/LUCK-094-damaged-settings`):** authorized by the developer ("start LUCK-094 in a branch of its own").
  - `Luck.py`: `readSettingsFile` returns the content of a user YAML file, or None (with the reason logged) when it cannot be read or decoded, is not valid YAML, is empty or is not a dictionary. `restoreSettingsFile` copies the damaged file to `Settings/damaged/<name>.<YYYYMMDD-HHMMSS>.yaml` and then copies the distributed file over it; if the copy of the damaged file fails, the file is kept and not restored. `repairSettingsFiles` checks every YAML file that the distribution also has: a damaged one is restored, and a readable one that lacks top-level keys of the distributed file (a truncated file) gets them through `mergeSettingsFile`, keeping the user's values. The files whose keys are items of the user (`collectionSettingsFiles`: `config_assistant.yaml`, `config_templates.yaml`) are not completed, so a removed template or assistant action stays removed.
  - `prepareEnvironment` calls `repairSettingsFiles` after the version comparison, so a damaged `version.yaml` still counts as a version change; on a version change the keys are not completed there, because the merge of LUCK-037 adds them after the backup. It now returns the list of restored files.
  - `main` passes that list to `MySplashScreen`, which, after showing the main window, calls the new `window_methods.reportRestoredSettings`: a warning with the new i18n key `msgs.settings-restored` and, selectable, the name and the copy of each restored file.
  - Change from the recommended solution: the damaged copies go to the `damaged` subfolder instead of `<file>.damaged-<date>` next to the file, because `prepareEnvironment` detects missing files by counting the files of the folder, and a copy next to them would hide a missing file (a test covers it). Subfolders are not counted, like `backup-<version>`.
- **Completion criteria:**
  - Tests for each damage of each settings file: the file is backed up and restored, the user's values of a readable file are kept, and LUCK starts. ✅ (2026-12-07: `tests/unit/test_prepareEnvironment.py`, 26 new tests: invalid YAML, empty, not a dictionary and not UTF-8 are copied and restored; nothing is reported without damage; a damaged `version.yaml` still counts as a version change; the `damaged` folder does not hide a missing file; a truncated file gets the missing keys and keeps the user's values; a collection file is not completed; a file whose copy fails is kept; and each of the 8 real distributed files, invalid or empty, is restored. New `tests/gui/test_restoredSettings.py`, 19 tests: the real `MainWindow` is built after each of the 8 files, invalid or empty, is restored; the splash screen reports only when files were restored; the message lists each file and its copy. All of them fail without the change. Full suite: Windows and Linux 626 passed, 2 skipped.)
  - The 24 starts above repeated with the change. ✅ (2026-12-07, Windows, offscreen: the main window opened in the 24 cases.)
  - Manual check on Windows and Linux with a damaged file in an isolated user folder. ✅ (2026-12-07, LUCK started from the branch with a temporary user folder (`LOCALAPPDATA` in the session scratchpad on Windows, `XDG_DATA_HOME` in `~/luck-test` on Linux), so the real settings were not touched; confirmed by the developer. Case 1, Windows, empty `config_session.yaml`: the warning listed the file and its copy in `Settings/damaged`, and LUCK worked with the distributed session. Case 2, Windows, invalid `config_assistant.yaml`: the warning was shown and the assistant had its actions. Case 3, Windows, `config_app.yaml` truncated after `max-width-tabs` with a custom `300px`: no warning, the 5 missing keys were added, `300px` was kept, and LUCK worked (the comments of the file are lost when it is rewritten, as with the merge of LUCK-037). Case 4, Linux (WSL2, X11), empty `config_session.yaml`: same result as case 1. Every run ended with exit code 0 and without uncaught exceptions.)

#### LUCK-095 — Settings files are not saved atomically
- **Type:** Confirmed (code review) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Problem:** `YamlHandler.save` opens the file with `'w'`, which empties it, and then writes the data. If LUCK is closed by force, the power fails or the disk fills up between both steps, the file is left empty or truncated, and the previous content is lost. With LUCK-094 still open, a damaged settings file can then stop LUCK from starting. `YamlHandler` saves every settings file of the user folder, among them `config_session.yaml`, which is saved often. The session files already avoid this: `SessionHandler.writeAtomically` (LUCK-035) writes a temporary file of the same folder and then replaces the previous file with `os.replace`.
- **Evidence:** `src/MyPackages/YamlHandler.py` → `save` (approx. line 57: `open(self.yaml_path, 'w', ...)` followed by `yaml.dump`); `src/MyPackages/SessionHandler.py` → `writeAtomically` (the pattern already used by LUCK). Not reproduced with a real interruption; the risk follows from the code.
- **Recommended solution:** `YamlHandler.save` serializes the data first, writes it to a temporary file of the same folder, and replaces the file with `os.replace`; when the write fails, the previous file is kept and the temporary file is removed. Keep the `True`/`False` result of `save` and its signature. Consider sharing the helper with `SessionHandler.writeAtomically` instead of duplicating it.
- **Dependencies:** related to LUCK-094 (recovery of a damaged file) and LUCK-035 (atomic session writes).
- **Implementation (2026-12-07, branch `fix/LUCK-095-atomic-settings-save`):** authorized by the developer ("start LUCK-095 in a branch of its own").
  - New `src/MyPackages/utils/file_methods.py` with `writeAtomically(path, writer)`, moved from `SessionHandler.writeAtomically`: the content is written to a temporary file of the same folder, flushed to the disk (`os.fsync`, so a power failure cannot leave an empty file after the replacement), given the permissions of the file it replaces (on Linux the temporary file is created with `0600`), and moved over the file with `os.replace`; on any failure the temporary file is removed, the previous file is kept and the exception is raised again. It does not create the folder.
  - `SessionHandler.writeAtomically` keeps its signature: it creates the folder, as before, and calls the shared function. The session files now get the `fsync` and the permissions too.
  - `YamlHandler.save` converts the data with `yaml.dump` first and writes it with `writeAtomically`. The lines end with `os.linesep`, as the previous text-mode write did, so the bytes are the same as before. The signature and the `True`/`False` result are kept; a missing folder still gives `False`.
  - Not done: retrying `os.replace` when another program holds the file open on Windows; the save fails and is logged, as a failed `open` did before.
- **Completion criteria:**
  - Tests: a save writes the same content as before; a failure while writing keeps the previous file intact and leaves no temporary file. ✅ (2026-12-07: new `tests/unit/test_fileMethods.py`, 7 tests: the content is written without leftovers, a failed writer or a failed replacement keeps the previous file and removes the temporary file, `fsync` runs before the replacement, the permissions are kept (Linux only), and a missing folder is not created. `tests/unit/test_YamlHandler.py`, 8 new tests: the bytes of 5 real settings files are the same as with the previous text-mode save; a failure in `fsync` (a full disk) or in `yaml.dump` keeps the previous file and returns `False`; a missing folder still gives `False`. Against the previous `save`, the two failure tests fail, because the file was emptied first. The `SessionHandler` tests pass unchanged.)
  - The suite passes on Windows and Linux. ✅ (2026-12-07: Windows 640 passed, 3 skipped; Linux 641 passed, 2 skipped; the extra skip on Windows is the permissions test.)
  - Manual check of the normal saves on Windows and Linux. ✅ (2026-12-07, LUCK started from the branch with a temporary user folder, so the real settings were not touched; confirmed by the developer. Windows: the language, the style profile, the editor font and the text of a tab were changed, LUCK was closed and opened again, and every change was kept. Linux (WSL2, X11), with `config_session.yaml` set to `0640` first: the same changes were kept and the file was still `0640` after the saves. In both, no `.tmp` file was left in `Settings` or `Sessions`, every settings file was valid YAML, and the debug logs had no error.)

#### LUCK-096 — `JsonHandler` saves non-atomically and is not used by the application
- **Type:** Confirmed (code review) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Problem:** `JsonHandler.save` has the same problem as LUCK-095: it opens the file with `'w'` and then writes, so an interrupted save leaves it empty or truncated. `load` and `save` also open the file without `encoding='utf-8'`, so the text encoding depends on the system (on Windows, the ANSI code page). No module of the application uses `JsonHandler`: only `tests/unit/test_JsonHandler.py` imports it. The session files, the only JSON files that LUCK writes, are handled by `SessionHandler`, which already writes atomically (LUCK-035) and catches the read errors.
- **Evidence:** `src/MyPackages/JsonHandler.py` → `load` (approx. line 42) and `save` (approx. line 57); a search of `src` on 2026-12-07 found no use of `JsonHandler` outside its own file. In the same check, 15 starts of the real LUCK with a damaged `session.json`, `session_tree.json` or `session_history.arrow` (invalid or empty) all started and logged the error.
- **Recommended solution:** decide between two options, with the developer's authorization: (a) remove `JsonHandler` and its test, since it is not used; or (b) keep it and apply the atomic write of LUCK-095 and `encoding='utf-8'`. Option (a) is preferred if no future use is planned.
- **Dependencies:** LUCK-095 (for option b, the same atomic write).
- **Implementation (2026-12-07, branch `refactor/LUCK-096-remove-jsonhandler`):** option (a), chosen by the developer ("remove JsonHandler and its test, because nothing in the application uses it"). Removed `src/MyPackages/JsonHandler.py`, `tests/unit/test_JsonHandler.py` (3 tests) and the `automodule` entry of `docs/source/src.MyPackages.rst`, which would fail once the module is gone. `MyPackages/__init__.py` never imported it. The earlier log entries and the audits keep their mentions, as history.
- **Completion criteria:** option (a): no reference to `JsonHandler` is left and the suite passes on Windows and Linux; option (b): the tests of LUCK-095 repeated for `JsonHandler`, plus a file with non-ASCII text saved and read on Windows and Linux. ✅ (2026-12-07: `git grep JsonHandler` finds no reference in `src`, `tests` or `docs/source`; full suite: Windows 637 passed, 3 skipped; Linux 638 passed, 2 skipped, 3 tests fewer than before, the ones of `JsonHandler`; 8 starts of the real LUCK, offscreen, in a temporary `LOCALAPPDATA`, all opened the main window. There is no manual criterion: the module was not used by the application.)

#### LUCK-097 — A session tree file with an unexpected shape prevents LUCK from starting
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Problem:** `SessionHandler.loadSessionTree` only checks that `Sessions/session_tree.json` is valid JSON. When it is valid JSON but not an object with a `tree` object (for example `[]`, `null`, `{}`, or a `tree` that is a list), `ecosystemTab` passes it to `MyTreeView.loadData`, which calls `.get('tree')` and `.items()` on it; the main window is not created and the user is left in front of the splash screen with the message of LUCK-078. An invalid or empty file is already handled (the error is logged and the tree is treated as missing). The file is written atomically (LUCK-035), so an interrupted save cannot leave it in that shape; it can happen when the file is edited by hand or through a programming error. Likely related, not reproduced: with a `date` that is missing or not `YYYY-MM-DD`, `downloadTree` would fail in `datetime.strptime` on the first connection.
- **Evidence:** `src/MyPackages/SessionHandler.py` → `loadSessionTree`; `src/MyPackages/utils/ecosystem_methods.py` → `ecosystemTab` (approx. line 89) and `downloadTree` (approx. line 29: `self.actualSession.tree.get('date')` and `datetime.strptime`); `src/MyPackages/MyTreeView.py` → `loadData` (approx. line 185). Reproduced on 2026-12-07 with the real LUCK, offscreen, in a temporary `LOCALAPPDATA` with a fake DSN: `[]` and `null` → `AttributeError: ... has no attribute 'get'`; `{}` and `{"tree": [1, 2]}` → `AttributeError: ... has no attribute 'items'`. A `date` of `"not-a-date"` started LUCK, but the fake DSN never connected, so `downloadTree` was not reached.
- **Recommended solution:** in `loadSessionTree`, accept the tree only when it is an object whose `tree` is an object and whose `date` is a valid `YYYY-MM-DD` text; otherwise log the error and treat it as missing (`sessionTreeExists = False`, `None`), as is already done for an unreadable file. The tree is downloaded again on the next connection.
- **Dependencies:** related to LUCK-035 (session files), LUCK-078 (uncaught exceptions) and LUCK-094 (damaged settings files).
- **Implementation (2026-12-07, branch `fix/LUCK-097-session-tree-shape`):** authorized by the developer, one task at a time with LUCK-001 and LUCK-090.
  - New `SessionHandler.checkSessionTree(tree)`: raises `ValueError` unless the tree is an object with a `date` text in the form `YYYY-MM-DD` (checked with `datetime.strptime`, as `downloadTree` reads it) and a `tree` object whose value for each database is an object of tables, the shape written by `AsynTree` and read by `MyTreeView.loadData`. The values of the tables (rows and size) are not checked, because nothing reads them.
  - `loadSessionTree` calls it inside its `try`, as `loadSession` does with the tabs: a tree of another shape is logged with the load error and treated as missing (`sessionTreeExists = False`, `None`), so the tree is downloaded again on the next connection.
- **Completion criteria:**
  - Tests of `loadSessionTree` with each shape above and with a missing or invalid `date`: the tree is treated as missing and the error is logged; a valid tree loads as before; LUCK starts with each of those files (repeat of the starts above); the suite passes on Windows and Linux. ✅ (2026-12-07: `tests/unit/test_SessionHandler.py`, 13 new tests: 11 files of another shape (`[]`, `null`, a text, `{}`, no `date`, a numeric date, `not-a-date`, `06/12/2026`, no `tree`, a `tree` list, a database with a list of tables) are logged and treated as missing, and 2 valid trees (empty, and with databases with and without tables) load as before. New `tests/gui/test_sessionTreeShape.py`, 6 tests: the real `MainWindow` starts with an empty tree for 5 of those files, and shows a valid tree. Against the previous `SessionHandler`, the 11 unit tests fail and the GUI test fails with the `AttributeError` of the evidence. Full suite: Windows 656 passed, 3 skipped; Linux 657 passed, 2 skipped. The 15 starts of the real LUCK with a damaged session file, repeated: all of them opened the main window, the 4 that did not start included.)
  - Manual check on Windows and Linux, including the download of the tree after a file with an invalid date. ✅ (2026-12-07, LUCK started from the branch with a temporary user folder and the test DSN `dsn_impala`; confirmed by the developer. Windows, `{"date": "not-a-date", "tree": {}}`: the load error was logged, LUCK started with an empty tree, and on the connection it downloaded the tree again (database `default` with `luck_dogs`, `luck_owners`, `luck_visits`) and rewrote the file with a valid shape and date. Linux (WSL2, X11), `[]`: the error `the tree is list` was logged and the result was the same. Both runs ended with exit code 0 and without uncaught exceptions. This also confirms the likely failure of the evidence: with the previous code an invalid date would reach `downloadTree`.)

#### LUCK-149 — No backup copy of the editor session in a folder chosen by the user
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** requested by the developer; how the folder works (a backup copy) and what is copied (only the text of the tabs) were chosen by the developer among the proposed options.
- **Problem:** the session (text of the tabs, results, query history and database tree) is only saved in the user data folder (`Sessions`, under `LOCALAPPDATA` on Windows or the data folder of the user on Linux). A user who wants to keep the text of the editor in a backed up folder, for example a cloud folder, to lose as little as possible cannot do it.
- **Evidence:** `src/MyPackages/SessionHandler.py` (`self.path = UserDataDir / 'Sessions'`, `saveSession` and its atomic writes); the autosave of LUCK-142.
- **Recommended solution:**
  - A backup copy, not a move: LUCK keeps working with its local session, and every save also writes a copy of `session.json` (text of the tabs, their files and parameters) to the folder chosen by the user. The results, the query history and the database tree stay in the local folder only: they may hold company data and must not leave it.
  - File menu actions: choose the backup folder, stop the backup, and restore the session from the backup (with a confirmation, and the current session saved before).
  - The chosen folder is kept in `config_app.yaml` (a new key, for example `session-backup-folder`; empty means no backup). No administrator policy (decision of the developer: the user may not have such permissions).
  - When the folder is chosen, LUCK checks that it can write there (it exists, is a folder, and a test file can be written and removed) and refuses it with a message otherwise. Keeping the chosen folder safe is the user's responsibility.
  - Failures, since the folder is close to the user and may disappear (cloud drive disconnected, removable drive, renamed or deleted folder, permissions, files locked by the sync client): the local save never depends on the copy; a failed copy is logged, the user is told once per session without blocking, and it is tried again at the next save; the copy is written atomically; a copy that cannot be read or is not valid is not restored; results referred by a restored copy that do not exist locally are left out. Writing to a slow network or cloud folder must not freeze the interface.
- **Implementation (2026-12-11, branch `feat/LUCK-149-session-backup`):** authorized by the developer ("si, apruebo el plan planteado").
  - `SessionHandler`: after each successful save, the text of `session.json` is copied to `luck_session_backup.json` in the folder of `session-backup-folder`, by a helper thread (`SessionBackupWriter`) that writes atomically, keeps only the newest copy waiting, skips a copy equal to the last one, never creates the folder, and reports a failure through the `sessionBackupFailed` signal of the main window. `checkBackupFolder` checks a chosen folder (an existing folder where a test file can be written and removed). `readBackup` refuses a copy that is not JSON, has no list of tabs or has an incompatible version. A restore is left in `Sessions/session_restore.json` and applied at the next start, keeping the replaced session as `session_previous.json`.
  - Menu **File** > **Session backup** with **Choose backup folder...**, **Stop backup** and **Restore session from backup...** (enabled only with a folder, and with a copy, when the File menu opens). The folder is saved by reading `config_app.yaml` again and changing only that key. The restore shows the time of the copy, asks for confirmation (No by default) and restarts LUCK; a refused close cancels it, and no copy is written while a restore waits, so the close before the restart keeps the copy being restored. A chosen folder that already has a copy is never overwritten without asking: the user restores it, replaces it, or cancels (the default). A failed copy is shown once per session in the status bar. The close waits up to 3 seconds for the copy.
  - `config_app.yaml` distributed with the empty key; texts in both languages; wiki (EN and ES) pages of sessions, settings and privacy, and `PRIVACY-POLICY.md`, which said that sessions are stored only on the local machine.
  - Tests: 21 new tests in `tests/unit/test_SessionHandler.py`, 16 in the new `tests/gui/test_sessionBackup.py`, 2 in `tests/gui/test_MainWindow.py` (real window). Full suite: Windows 1534 passed, 5 skipped; Linux (WSL) 1537 passed, 2 skipped.
  - Manual check (2026-12-11): done by the developer on Windows and on Linux (WSL, xcb), all passed: choosing a local folder (copy written at once and at each save), a folder that disappears while LUCK runs (local session saved, one notice, folder not created again), the restore with its confirmation and restart (`session_previous.json` kept), a folder that already has a copy (restore, replace or cancel), stopping the backup, and refusing a folder without write permission.
- **Dependencies:** none (related to LUCK-035 and LUCK-095, the atomic writes and the damaged session files, and LUCK-142, the autosave).
- **Completion criteria:** tests: a folder where LUCK cannot write is refused when it is chosen; the copy is written at each save with only the text of the session; a missing, read-only or locked folder does not stop the local save and is reported once; a restore from a valid copy and the refusal of a damaged one; the choice kept in `config_app.yaml`. Manual check on Windows and Linux with a local folder and a folder that is removed while LUCK runs.

#### LUCK-157 — Saving a script writes over the file directly
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14, Windows and Linux)
- **Registered (2026-12-13):** audit A3 §3 C5; phase A.
- **Problem:** "Save" and the save before closing open the user's `.sql` with `'w'` and write it in place. If the write fails partway (full disk, network share, removed drive), the original script is lost. The settings and session files are already written atomically.
- **Evidence:** `src/MyPackages/utils/tabs_methods.py:170`, `:196` (`savingChanges`); `src/MyPackages/utils/file_methods.py` (`writeAtomically`).
- **Recommended solution:** save the scripts (and the `.sqlp` parameter files, if they are written the same way) with `writeAtomically`, which keeps the file's permissions; the messages for permission errors stay as they are.
- **Dependencies:** none. Related to LUCK-095.
- **Completion criteria:** tests: a failed write leaves the original file intact; save and save-as still work. The full suite passes on Windows and Linux. ✅ (2026-12-14)
- **Implementation (2026-12-14, branch `fix/LUCK-157-atomic-script-save`):** `src/MyPackages/utils/tabs_methods.py`: the new `writeScript` writes the text with `writeAtomically`, in UTF-8 and with the line endings of the system, as the file opened in text mode did; "Save" and "Save as" use it, and their error messages are unchanged. The `.sqlp` parameter files were already written atomically (`YamlHandler.save`). Tests: `tests/unit/test_scriptSave.py` (a failed `fsync` keeps the original script and leaves no temporary file; save and save-as); the failed write test fails before the change. Full suite: Windows 1633 passed, 5 skipped; Linux (WSL) 1636 passed, 2 skipped.

#### LUCK-162 — A session file with a malformed version stops LUCK at start
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests, a real start and full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §3 C12; phase C.
- **Problem:** `checkVersion` splits the version of the session into three numbers and is called outside the `try` of `loadSession`. A session file whose version was edited by hand or damaged raises an error at start, instead of being treated as an incompatible session.
- **Evidence:** `src/MyPackages/SessionHandler.py:363`, `:742-743`.
- **Recommended solution:** call `checkVersion` inside the `try`, or treat a version that cannot be parsed as incompatible, with a warning in the log, as the other damaged session files are handled.
- **Dependencies:** none. Related to LUCK-097.
- **Completion criteria:** test: a session with the version `abc` or `1.2` opens LUCK with an empty session and a warning; the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `fix/LUCK-162-session-version`):** `checkVersion` treats a version that is not three numbers (or not a string) as incompatible, with a warning in the log; `loadSession` then logs that the session was not restored, and the check of a backup copy refuses it as incompatible. New test `testASessionWithAMalformedVersionIsNotRestored` (`abc`, `1.2`, `1.2.0.1`, `1.x.0`, a number and a list): the 6 cases failed before (`ValueError`, `AttributeError` in the constructor of `SessionHandler`) and pass now. Real start of the window (offscreen, temporary user folder) with a `session.json` of version `abc`: before, `ValueError` and no window; after, the window opens with one empty tab and both messages in the log. Full suite: Windows 1822 passed, 14 skipped; Linux (WSL) 1825 passed, 11 skipped.

### 3.8 Windows compatibility

#### LUCK-040 — Updater depends on `cmd` and on `python` being on the PATH
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-09: closed by verification, no code change; Windows from the source, Windows PyInstaller build in Windows Sandbox, Linux from the source)
- **Problem:** `Updater.UpdateAndExit` runs `cmd /k python Update.py ...` using `os.getcwd()`. In the packaged version (PyInstaller/Nuitka) there is no `python`, and not necessarily an `Update.py` in the working folder; on Linux `cmd` does not exist. It then calls `sys.exit()` without closing the application in an orderly way.
- **Evidence:** `src/MyPackages/Updater.py` → `downloadUpdate`, `UpdateAndExit`; `src/Update.py`. Source: A1 §5 (table, Updater row).
- **Recommended solution:** after LUCK-034, perform the download from within the application itself (in a thread) or just open the release page in the browser with `QDesktopServices`, in a portable way.
- **Note (2026-12-06):** LUCK-034 (option A) removed `UpdateAndExit`, `downloadUpdate` and `Update.py`, so the cause of this task no longer exists in the code. Its status is kept until the developer decides how to close it; its completion criteria (update flow checked in local execution, packaged execution and on Linux) are still pending.
- **Dependencies:** depends on LUCK-034. Related to LUCK-041 and LUCK-044.
- **Decision (2026-12-09):** the developer chose to close the task by verification, without code changes ("Si"): the flow chosen in LUCK-034 (check the latest release with `requests`, open its page with `QDesktopServices`, show the URL when no browser is available as in LUCK-074; no download, no external process, no exit) already removes the cause.
- **Completion criteria:** the update flow works (or reports correctly) in local execution, packaged execution and on Linux (tests recorded per environment). ✅ (2026-12-09, manual checks by the developer of "Check for updates", each with an isolated user folder; LUCK kept running after the message and closed normally ("Luck ended well")):
  - Automated: `tests/**/test_Updater.py` and `test_openReleasePage.py`, 15 passed (Windows); the Windows build of the batch branch includes `_internal/certifi/cacert.pem`, the certificate bundle that `requests` needs.
  - Windows, local execution from the source (`.venv`): the message "Error connecting to Luck repository" appeared, the expected report while AVG inspects HTTPS on the developer's machine (LUCK-073).
  - Windows, packaged execution: build of the batch branch (`packaging/build.py`) started in Windows Sandbox with networking enabled and Smart App Control turned off only inside the sandbox (on the developer's machine Smart App Control blocked the new unsigned build twice, see LUCK-105); the message that the latest version is in use appeared.
  - Linux (WSL2 Ubuntu 24.04, WSLg X11), from the source with the batch changes applied: the message that the latest version is in use appeared.
  - Not covered: the case with a newer release on GitHub (none exists), already checked in LUCK-034 and LUCK-074; the packaged Linux build.

#### LUCK-041 — MSIX detection through `APPX_PACKAGE_FAMILY_NAME`
- **Type:** To verify · **Priority:** 🟡 P2 · **Status:** ⬜ PENDING
- **Problem:** `startUpdate` decides that it is running as MSIX if the `APPX_PACKAGE_FAMILY_NAME` environment variable exists. It must be confirmed that this variable actually exists inside the MSIX package; otherwise, the Store version would try to update through GitHub.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `startUpdate`. Source: A1 §5 (table, MSIX detection row).
- **Recommended solution:** verify on a real MSIX installation. If it is not reliable, use the Windows API `GetCurrentPackageFullName` (through `ctypes`, guarded for Windows).
- **Dependencies:** related to LUCK-034, LUCK-040 and LUCK-009 (dialog title).
- **Completion criteria:** result of the verification on a real MSIX recorded; if the detection is changed, tests on MSIX and in local execution.

#### LUCK-067 — Saving results to Excel closes LUCK on Windows (native crash loading pyarrow)
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-09: Windows and Linux from the source code; Windows PyInstaller build)
- **Problem:** "Save as" with the Excel filter closes LUCK on Windows without any message. `toFile_save` converts the results with `data.to_pandas()`, which imports `pyarrow` (and pandas) for the first time inside the running application. The native code of pyarrow then raises an access violation (`Windows fatal exception: access violation` in `pyarrow/__init__.py` → `import pyarrow.lib`, and later in `pandas/core/arrays/string_arrow.py`), and the process ends with a segmentation fault (exit code 139). No Python traceback is produced, and `Luck-Debug.log` only shows that "Luck ended well" is missing. CSV exports do not use pyarrow and are not affected. The same flow works on Linux (WSL2).
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `toFile_save` (`data.to_pandas()`); `src/Luck.py` (import order). Reproduced on 2026-12-05 on Windows 11 during the manual check of LUCK-066: two crashes at 12:42 and 12:44 (`Luck-Debug.log` without "Luck ended well") and a third run with `python -X faulthandler`, which recorded the stack above.
- **Diagnosis so far (2026-12-05):**
  - Not caused by the data: an isolated script converted and saved integers, large integers, `Decimal`, dates, datetimes, booleans and nulls without errors, also with a `QApplication` created first.
  - Not caused by the PyQt6 C++ runtime: PyQt6 loads `Qt6/bin/MSVCP140.dll` v14.26, but pyarrow 24.0.0 links its own renamed copy (`pyarrow.libs/msvcp140-f22b….dll`, v14.44).
  - Not caused by PyQt6 + the Impala ODBC driver alone, or by opening the native save dialog alone: pyarrow imported correctly in those scripts.
  - `arrow.dll` also loads shared system DLLs (`dbghelp.dll`, `webservices.dll`, `winhttp.dll`, `wininet.dll`, …). A conflict with a version already loaded by the running application is the working hypothesis; the exact DLL was not identified.
  - Experiment: LUCK started unchanged from a launcher that imports `pyarrow` and `pandas` before `Luck.py` runs. The developer saved the same results to Excel without a crash: `d.xlsx`, 11 rows × 13 columns of Impala types (tinyint … boolean), values correct.
- **Recommended solution:** import `pyarrow` (and pandas, as in the experiment) at the start of `src/Luck.py`, before PyQt6, with a comment explaining why. Optionally also catch errors other than `PermissionError` in `toFile_save` (Python-level errors only; a native crash cannot be caught). The packaged builds (MSIX) must be checked as well, because the DLL search order may differ.
- **Dependencies:** none. Found during LUCK-066. Related to LUCK-005.
- **Implementation (2026-12-05, branch `fix/LUCK-067-excel-pyarrow-crash`):** `src/Luck.py` imports `pyarrow` and `pandas` before PyQt6, with a comment explaining why. No other module was changed. `tests/unit/test_startupImports.py` reads `Luck.py` with `ast`, without running it, and fails if PyQt6 is imported before them.
- **Completion criteria:**
  - "Save as" Excel works on Windows from the source code. ✅ (2026-12-05: `dsn_impala` results saved as `d2.xlsx`, 11 rows × 13 columns, values correct; LUCK closed normally, exit code 0, nothing recorded by `faulthandler`)
  - Packaged build. ✅ (2026-12-09: Windows PyInstaller build of LUCK-100, `dist\Luck\Luck.exe`, started with an isolated user folder; the developer connected to `dsn_impala`, ran a query and saved the results with "Save as" Excel; LUCK did not close, and the saved `e1.xlsx` read with pandas: 24 rows × 6 columns, values correct. The MSIX was not needed: the PyInstaller build is the build of the main channel, LUCK-106)
  - Startup time. ✅ (2026-12-05: loading `pyarrow` + `pandas` costs about 0.5 s on the development machine, pyarrow 0.14 s and pandas 0.37 s, average of 3 runs; it now happens before the splash screen instead of during the first Excel save)
  - Linux unchanged. ✅ (2026-12-05: automated tests and startup; Excel save on WSL2 X11 by the developer, `d.xlsx` valid Excel 2007+, 5 rows × 3 columns, LUCK closed normally)

### 3.9 Linux compatibility

#### LUCK-042 — Unconditional `import winreg` prevents startup on Linux
- **Type:** Confirmed (code reading) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-05, Windows)
- **Problem:** `window_methods.py` imports `winreg` unconditionally; on Linux this raises `ModuleNotFoundError` when importing `MainWindow`, so the application does not start. No use of `winreg` was found in the module.
- **Evidence:** `src/MyPackages/utils/window_methods.py` approx. line 3. Source: A1 summary, §5 and §8 point 1.
- **Recommended solution:** remove the import if `grep` confirms it is not used, or import it only on Windows.
- **Dependencies:** none. Blocks LUCK-044.
- **Implementation (2026-12-05, branch `fix/LUCK-042-winreg-import`):** `winreg` was removed from the import line of `src/MyPackages/utils/window_methods.py`; `grep -rn winreg src` finds no other reference.
- **Completion criteria:**
  - `grep` confirms there are no uses. ✅ (2026-12-05)
  - The module and `MainWindow` load without `winreg`. ✅ (2026-12-05, `tests/unit/test_windowMethods.py`; manual import of `MyPackages.MainWindow` with `sys.modules['winreg'] = None`)
  - The application still starts on Windows. ✅ (2026-12-05, confirmed by the developer)

#### LUCK-043 — `import ctypes.wintypes` on Linux
- **Type:** To verify · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-05, Windows and Linux)
- **Problem:** `execute_methods.py` imports `ctypes.wintypes` unconditionally. That module defines `VARIANT_BOOL` with `_type_ = "v"`, which historically failed to import outside Windows. It has not been checked with Python 3.13.12 on Linux. It is only used in `getFullUsername` (Windows branch).
- **Evidence:** `src/MyPackages/utils/execute_methods.py` (imports, `getFullUsername`); Python 3.13's `ctypes/wintypes.py` (`VARIANT_BOOL` class). Source: A1 §5 and §9.
- **Recommended solution:** verify on Linux with `python -c "import ctypes.wintypes"`. Whether or not there is an error, moving the import inside the Windows branch is a safe improvement.
- **Dependencies:** none. Blocks LUCK-044.
- **Linux verification (2026-12-05, WSL2 Ubuntu 24.04, Python 3.13.12):** `python -c "import ctypes.wintypes"` imports without error, so the import did not block startup. The guard is applied anyway, as recommended.
- **Implementation (2026-12-05, branch `fix/LUCK-043-wintypes-import`):** `ctypes.wintypes` was removed from the general import line of `src/MyPackages/utils/execute_methods.py` and is imported in the existing platform block (`else` branch of `if sys.platform != 'win32'`, next to `pwd`). `getFullUsername` is unchanged.
- **Completion criteria:**
  - Result of the verification on Linux recorded. ✅ (2026-12-05)
  - Import guarded. ✅ (2026-12-05, `tests/unit/test_executeMethodsPlatform.py`: the module loads with `ctypes.wintypes` blocked and `sys.platform = 'linux'`)
  - `getFullUsername` behaves as before on Windows. ✅ (2026-12-05: on the development machine it returns `None` with both the original and the new code, because `GetUserNameExW(NameDisplay)` fails with error 1332 on a local account without a display name; this is not a regression)
  - Manual check: LUCK starts on Windows and starting the log recording writes the user line. ✅ (2026-12-05, confirmed by the developer: `[USER]: (Js-TorreLocal) None`)

#### LUCK-044 — Validate full startup on Linux
- **Type:** To verify (requires a Linux environment) · **Priority:** 🔴 P0 · **Status:** 🟩 VERIFIED (2026-12-05, WSL2 Ubuntu 24.04, X11 and Wayland)
- **Problem:** LUCK was never run on Linux during the audit. Once the known blockers are resolved, it must be checked that it starts and that the basic flow works, and any new failure must be recorded as a task.
- **Evidence:** A1 §5 and §9 ("No tests on Linux").
- **Recommended solution:** run on Linux (Wayland and X11 if possible): startup, new tab, open and save `.sql`, configuration in `XDG_DATA_HOME`, export CSV, close and reopen with the session. With a test unixODBC DSN if available.
- **Dependencies:** depends on LUCK-036, LUCK-042 and LUCK-043. Blocks LUCK-045 and LUCK-046.
- **Result (2026-12-05, branch `test/LUCK-044-linux-startup`):**
  - LUCK starts and works on Linux under X11 and Wayland (WSLg): clean start with a custom `XDG_DATA_HOME`, editor and parameters, open and save `.sql`, queries on `LUCK_TEST` (SQLite) and `dsn_impala` (Impala), filters and sorting, CSV and Excel export, session restore, and closing from the window and from the menu.
  - Every run ended with exit code 0 and no errors in `Luck-Debug.log`. Details are in the log entry of 2026-12-05.
  - New tasks: LUCK-062, LUCK-064 (found while preparing and running the checks; both VERIFIED), LUCK-065 and LUCK-066.
  - Evidence added to LUCK-005, LUCK-045 and LUCK-046.
  - Limitation: WSLg has no full desktop environment and no system tray; LUCK-045 and LUCK-046 still need a Linux desktop (for example an Ubuntu Desktop virtual machine).
- **Completion criteria:**
  - Checklist run on Linux with real results in the log. ✅ (2026-12-05)
  - New failures recorded as new tasks. ✅ (LUCK-062, LUCK-064, LUCK-065, LUCK-066)

#### LUCK-045 — Moving and resizing the frameless window on Wayland
- **Type:** To verify · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-10, Windows, Linux Wayland and Linux X11 on WSLg)
- **Problem:** dragging and resizing the frameless window use manual `move()` and `setGeometry()`, which Wayland does not allow applications to do. The system menu uses `windll` (guarded; on Linux it does nothing). Note: `MySearchWidget` does **not** have this problem (it is a child widget of the editor; correction in A2 §3).
- **Evidence:** `src/MyPackages/MyTitleBar.py` → `mousePressEvent`, `mouseMoveEvent`, `showSystemMenu`; `src/MyPackages/utils/window_methods.py` → `changeSizeWindow`, `mouseMoveEvent_fmBarra`, `mouseMoveEvent_fmPrincipal`; `src/MyPackages/MyTooltip.py` → `mouseMoveEvent_fm`. Source: A1 §5 and §8 point 9; A2 §3.
- **Recommended solution:** use `windowHandle().startSystemMove()` and `startSystemResize(edges)` when available, keeping the current behavior as a fallback.
- **Dependencies:** depends on LUCK-044 (VERIFIED). Related to LUCK-017.
- **Observation (2026-12-05, LUCK-044):** on WSLg Wayland the developer could resize the window but not move it, as described above. Moving was not checked on X11. WSLg is not a full desktop, so the final check still needs GNOME or KDE.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-046-045-017-025-071`):** on Wayland the windows are moved and resized by the compositor; on Windows and X11 LUCK keeps moving and resizing them itself, as before.
  - New module-level functions in `MyTitleBar.py`: `usesSystemWindowMoves()` (the Qt platform name starts with `wayland`), `startSystemMove(widget)` and `startSystemResize(widget, edges)`, which call `QWindow.startSystemMove()` / `startSystemResize()` on Wayland and return `False` when LUCK must do it (other platforms, no window handle, or the system refuses).
  - `MyTitleBar.mouseMoveEvent` (main window, About and the disabled upload window): dragging asks the system first. `window_methods.mousePressEvent` (edges of the main window): pressing an edge or corner asks the system to resize from it (new table `systemResizeEdges`, corners as two edges). `MyTooltip.mouseMoveEvent_fm` (cell tooltip window): dragging asks the system first.
  - Not changed: `MySearchWidget` (a child widget, see the problem); the position saved on release is meaningless on Wayland, where an application does not know where its window is.
  - Observation (2026-12-09): on WSLg the default Qt platform is already `wayland` (`WAYLAND_DISPLAY` is set); X11 is used with `QT_QPA_PLATFORM=xcb` (XWayland).
  - New `tests/gui/test_systemWindowMoves.py` (21 tests, platform and window handle mocked): only Wayland asks the system; a refusal or a missing handle lets LUCK move the window; dragging the title bar or the tooltip and pressing each edge use the system on Wayland and the previous code otherwise; every edge and corner has its system edges.
- **Completion criteria:** moving and resizing verified on Windows, Linux X11 and Linux Wayland (results per environment in the log). ✅ (2026-12-10, LUCK run from the batch branch with an isolated user folder; confirmed by the developer:
  - Windows: moving, resizing from the edges and the corner, double-click, restoring by dragging a maximized window, the system menu and the cell content window work as before.
  - Linux Wayland (WSLg, default platform): the window and the cell content window can now be moved, and resized from every edge and the corner.
  - Linux X11 (WSLg with `QT_QPA_PLATFORM=xcb`): moving and resizing work as before.
  - A full GNOME or KDE desktop was not available; WSLg is the Linux environment checked.)

#### LUCK-046 — System tray not available on some desktops
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Problem:** `MainWindow.__init__` creates and shows `QSystemTrayIcon` without checking `QSystemTrayIcon.isSystemTrayAvailable()`. On desktops without a tray (GNOME without an extension) the icon and its menu (stop execution, close) do not appear; the execution status is also reflected in the window icon.
- **Evidence:** `src/MyPackages/MainWindow.py` ("system tray icon" block); `window_methods.updateTrayIcon`. Source: A1 §5 and §8 point 10.
- **Recommended solution:** check availability and create the tray only if it exists, without affecting anything else.
- **Dependencies:** depends on LUCK-044 (VERIFIED).
- **Observation (2026-12-05, LUCK-044):** on WSLg (no tray), Qt prints `QDBusTrayIcon encountered a D-Bus error ... org.kde.StatusNotifierWatcher was not provided`; LUCK keeps working and closes normally, but the tray icon and its menu are not available.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-046-045-017-025-071`):** `MainWindow.__init__` creates the tray icon and its menu as before, but only shows it when `QSystemTrayIcon.isSystemTrayAvailable()` is true; otherwise it logs at INFO level "The desktop has no system tray: the tray icon and its menu are not shown". The icon object is kept, so `updateTrayIcon` and the close (`trayIcon.hide()`) work the same way, and the execution status is still shown in the window icon.
  - Probe before the change (2026-12-09): `isSystemTrayAvailable()` is `True` on Windows and `False` on WSLg (whose Qt platform is `wayland` by default); on WSLg the D-Bus error only appears when the icon is shown, not when it is created or its image changes.
  - New `tests/gui/test_systemTray.py` (3 tests, real `MainWindow`, availability patched): with a tray the icon and its two actions are shown; without one the icon is not shown and that is logged; without one the execution status still changes the window icon. 2 of them fail with the previous code.
- **Completion criteria:** test on a Linux desktop without a tray (no errors) and on Windows (tray as before).
  - Linux ✅ (2026-12-09, WSLg Ubuntu 24.04, LUCK run for 15 s from the WSL clone with the change: no `QDBusTrayIcon` error in the output; the debug log has the INFO line. The remaining output are WSLg graphics driver warnings (`libEGL`, `MESA`), unrelated).
  - Windows ✅ (2026-12-10: the tray icon and its menu are shown as before; no "no system tray" line in the debug log; confirmed by the developer).

#### LUCK-047 — Default fonts depend on the operating system: bundle the fonts with LUCK
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-07, Windows and Linux)
- **Scope widened (2026-12-07):** by the developer. The goal is no longer only to avoid Windows fonts on Linux: the first start of LUCK must look the same on every operating system. The original title was "Windows-only default fonts".
- **Problem:**
  - The defaults are Windows fonts: Segoe UI for the interface (`1st-font`, `2nd-font`, the `.ui` files) and the results (`result-font`), and Consolas for the editor and the parameters (`editor-font`). On Linux, Qt substitutes whatever fonts the distribution has, so the first start looks different on each system and on each distribution.
  - Confirmed on 2026-12-07 in WSL Ubuntu 24.04, which has only the DejaVu and Ubuntu families. `fc-match` gives DejaVu Sans for Segoe UI and DejaVu Sans Mono for Consolas and Courier New. For Cascadia Code, Fira Code and Roboto Mono it gives DejaVu Sans, which is **proportional**: choosing one of them in the font menu makes the SQL editor proportional and breaks the alignment of the text.
  - The font menu offers every font of `list_fonts`, installed or not.
  - LUCK bundles no font and never calls `QFontDatabase.addApplicationFont`.
- **Evidence:** `src/Settings/config_app.yaml` (`1st-font`, `2nd-font`, `list_fonts`); `src/Settings/config_session.yaml` (`prede_font`); `src/Guis/MainWindow.ui` (approx. lines 31 and 180); `src/Guis/UploadLZ.ui` (approx. 276 and 377); `plain_text_edit_methods.addParamToManager` (default value `'Segoe UI'`); `create_menus.py` (`list_fonts`, approx. line 217); the CSS uses `var(--1st-font)` and `var(--2nd-font)`. Source: A1 §5; A2 §4; `fc-match` in WSL (2026-12-07).
- **Previous recommended solution (replaced on 2026-12-07):** define fallbacks (for example, `'Segoe UI', 'Noto Sans', sans-serif` in CSS) or choose defaults by platform. It was not kept because each system would still show different fonts.
- **Solution agreed with the developer (2026-12-07):**
  - Bundle the fonts with LUCK, with their license text (all under the SIL Open Font License 1.1). Register them at startup with `QFontDatabase.addApplicationFont`, before the splash screen. A font that cannot be loaded is logged, and LUCK continues with the system fonts.
  - Three pairs (interface and results / editor and parameters):
    1. **Noto Sans / Cascadia Mono** — the default pair. Noto Sans is humanist like Segoe UI; Cascadia Mono is the successor of Consolas.
    2. **Inter / JetBrains Mono NL.**
    3. **IBM Plex Sans / IBM Plex Mono** — one family designed as a set.
  - The editor fonts have no programming ligatures (Cascadia Mono, JetBrains Mono NL and IBM Plex Mono are the variants without them), so `>=`, `<>`, `!=` and `--` show as typed.
  - New defaults in `config_app.yaml`, `config_session.yaml`, the `.ui` files and `addParamToManager`. Existing users keep their values through the merge of LUCK-037; the new defaults apply to new installations and to restored settings files (LUCK-094).
  - Font menu: it shows only the installed fonts (`QFontDatabase.families()`, which includes the bundled ones), with the bundled fonts first. A font of `list_fonts` that is not installed is hidden, not removed from the file.
  - The font files go to the fonts folder defined by LUCK-098. The packaged builds (MSIX and Linux) must include it.
  - Downloading the font files from their official repositories needs the developer's authorization when the task is implemented. The total size is to be confirmed (estimated at a few MB).
- **Known limit:** the font, the width of each character and the layout of the text will be the same on every system, but not pixel-identical: Windows draws text with DirectWrite and Linux with FreeType, and the real size depends on the DPI and the scaling of each screen.
- **Dependencies:** depends on LUCK-098 (location of the fonts folder) ✅. Related to LUCK-037 (merge of the settings), LUCK-087 (monospaced tooltip) and LUCK-094 (restored settings files).
- **Implementation (2026-12-07, branch `feat/LUCK-047-bundled-fonts`):** authorized by the developer, with the download of the fonts.
  - Fonts: the latest official releases, Regular and Bold only (LUCK uses no italic), unmodified, in `src/resources/fonts/<family>/` with their `OFL.txt` (4.25 MB in total): Noto Sans 2.015 (hinted, which looks better at 9–10 pt on Windows), Cascadia Mono 2407.24, Inter 4.1, JetBrains Mono NL 2.304, IBM Plex Sans 1.3.6 and IBM Plex Mono 2.5.0. The size of each archive matched the release; the two IBM Plex archives also matched their published SHA-256 (the others publish none). The Cascadia archive has no license file, so its OFL was taken from the repository at the same tag. All six licenses are the SIL OFL 1.1; Cascadia Code and Plex are Reserved Font Names, which only matter for modified fonts. `THIRD_PARTY_NOTICES.md` lists the folders, versions, sources and reserved names.
  - New `src/MyPackages/utils/font_methods.py`: `loadBundledFonts(fontsDir)` registers every `.ttf` once per folder and returns the families (a file that cannot be loaded, or an empty or missing folder, is logged and LUCK goes on with the system fonts); `fontMenuFamilies(listFonts, bundledFamilies)` returns the bundled families and the installed fonts of `list_fonts` (not bundled, without repeated names, compared without case).
  - `MainWindow` loads the fonts right after `AppPaths`, before the `.ui` and the styles use them (`self.bundledFonts`). This replaces "before the splash screen": the splash screen shows only an image, and loading in the window also covers the tests that build the real window. `AppPaths` has `fontsDir`.
  - Font menus (`create_menus`): the bundled fonts first, a separator, then the installed fonts of `list_fonts` with the existing separator every four fonts (new helper `addFontActions`). The bundled fonts are always offered, so existing users, whose `list_fonts` is kept by the merge of LUCK-037, also get them. `list_fonts` was not changed.
  - Defaults: `1st-font` and `2nd-font` `9pt 'Noto Sans'`; `editor-font` `Cascadia Mono`; `result-font` `Noto Sans`; the four `<family>` of `MainWindow.ui` and `UploadLZ.ui` `Noto Sans`; the fallback of `addParamToManager` `Cascadia Mono` (the parameters use the editor font).
  - `.gitignore`: the pattern `*NS-*` was removed, authorized by the developer ("pretendía ignorar unos archivos que ya no están en uso"). Git on Windows ignores without case, so it hid `IBMPlexSans-*.ttf`, `NotoSans-*.ttf` and the whole `jetbrains-mono-nl` folder; the Linux suite found it (only five font folders arrived). After the change only those seven files became visible.
  - Not changed: `MyTooltip` keeps the system monospaced font of LUCK-087.
- **Completion criteria:**
  - Tests: the bundled fonts load (offscreen); the defaults name bundled fonts; the menu shows only installed fonts, bundled first; a missing or damaged font file is logged and does not stop the start. ✅ (2026-12-07: new `tests/unit/test_fontMethods.py`, 10 tests, and `tests/gui/test_bundledFonts.py`, 4 tests with the real window. With the offscreen platform on Windows Qt sees no system font at all, so there the menu test expects only the bundled fonts; on Linux it also finds an installed system font after the separator. Two tests of `test_MyTooltip` that were skipped on Windows in the full suite now run and pass, because Qt keeps the fonts registered by earlier tests; run alone they are still skipped.)
  - First start with an empty user folder on Windows and on Linux (WSL), with screenshots of the main window: same fonts on both systems, and a monospaced editor on Linux. ✅ (2026-12-07, manual review by the developer, who checked the windows directly instead of screenshots: case 1 on Windows and case 3 on Linux (WSL2, X11), each with an empty user folder. The log showed the six bundled fonts loaded and no errors or warnings; the new settings named Noto Sans and Cascadia Mono. On Linux the editor stayed monospaced; the developer chose IBM Plex Mono from the menu and it was saved.)
  - A user folder with the old values (Segoe UI, Consolas) keeps them. ✅ (2026-12-07, case 2 on Windows: the user folder of case 1 with `9pt 'Segoe UI'`, Consolas and Segoe UI. LUCK started with them; the interface fonts were kept on close, and the editor and result fonts changed only because the developer chose Cascadia Mono and Noto Sans in the menu.)
  - Full suite on Windows and Linux. ✅ (2026-12-07: Windows 698 passed, 1 skipped; Linux 697 passed, 2 skipped; Sphinx with no warnings)

#### LUCK-048 — Dragging `file:///` text loses the leading `/` on Linux
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** ⬛ DISCARDED (2026-12-07, authorized by the developer)
- **Reason for discarding (2026-12-07):** the code path cannot be reached from the application. In the manual check the developer dragged the text `file:///C:/Users/.../q2.sql` (an existing file) from Notepad onto LUCK: the cursor showed the "not allowed" sign and nothing was opened. `dragEnterEvent` (`src/MyPackages/utils/window_methods.py`), used by the tab widget, the editors and the parameters panel, accepts a drag only when it carries URLs (`mimeData().hasUrls()`); a text drag is refused when it enters, so the text branch of `prepareUrlsDrop` never runs. File explorers on Windows and Linux send URLs, which already work. The developer chose not to support text drags (option "discard the text"); accepting them in `dragEnterEvent` was offered and not chosen. The change of `prepareUrlsDrop` and its test file were reverted, so the code is the same as before the task.
- **Problem:** when the dragged data has no URLs, `prepareUrlsDrop` splits the text by `'file:///'`; on Linux, `file:///home/u/a.sql` becomes `home/u/a.sql` (relative) and `os.path.exists` fails.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `prepareUrlsDrop`. Source: A1 §5.
- **Recommended solution:** convert each line with `QUrl(line).toLocalFile()`.
- **Dependencies:** none (full verification on Linux after LUCK-044).
- **Implementation (2026-12-07, branch `fix/LUCK-048-file-url-drop`, merged into `integration/batch-007-055-056-048-061`):** authorized by the developer as part of a batch of five tasks.
  - When the dragged data has no URLs, `prepareUrlsDrop` reads its text line by line (any line break, spaces trimmed, empty lines skipped). A line that starts with `file:` is converted with `QUrl(line).toLocalFile()`; any other line is used as a plain path, as before. The path is accepted if it has one of the extensions and exists.
  - Besides the leading `/` of the Linux paths, this decodes the `%20` of the spaces and accepts Windows line breaks, which made the old code reject the file. The URLs of the file explorer keep their priority and do not change.
  - Not kept: several `file:///` URLs glued on one line without a separator, which no known source produces.
- **Completion criteria:** unit test with `file:///C:/...` and `file:///home/...` texts. ✅ (2026-12-07: new `tests/unit/test_prepareUrlsDrop.py`, 8 tests with a real `QMimeData`; 5 fail without the change. The `file:///C:/...` test is Windows-only, because on Linux Qt gives `/C:/...` for that URL, which is correct there. Full suite: Windows 509 passed, 2 skipped; Linux 508 passed, 3 skipped). The test file was removed with the revert when the task was discarded.

#### LUCK-062 — `getFullUsername` raises `OSError` on Linux without a terminal
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05, Windows and Linux)
- **Problem:** the Linux branch of `getFullUsername` calls `os.getlogin()`, which raises `OSError` when the process has no controlling terminal (for example, LUCK started from a desktop launcher or from WSLg). Only `KeyError` is caught. `recLog` calls `getFullUsername` when the log recording starts, after the log file has been created; the exception leaves that slot unhandled, and PyQt6 ends the application on unhandled exceptions in slots. In addition, an empty GECOS field (`',,,'`, the Ubuntu default) returns an empty string instead of a name.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `getFullUsername` (Linux branch), `recLog`. Found during LUCK-043: in WSL2 Ubuntu 24.04 without a terminal, `os.getlogin()` raised `OSError: [Errno -25]` and `getFullUsername` propagated it; the GECOS field of the test user is `',,,'`. The crash of the whole application was not reproduced (code reading).
- **Recommended solution:** use `pwd.getpwuid(os.getuid())` instead of `os.getlogin()`, catch `OSError` as well, and fall back to the login name (or `None`) when the GECOS name is empty.
- **Dependencies:** none. Related to LUCK-043 and LUCK-044.
- **Implementation (2026-12-05, branch `fix/LUCK-062-full-username-linux`):** the Linux/macOS branch of `getFullUsername` reads the account of the current process with `pwd.getpwuid(os.getuid())` instead of `os.getlogin()` + `pwd.getpwnam()`, and returns `None` when the GECOS name is empty (the same value Windows returns for a local account without a display name; the login name is already written next to it by `recLog`). An unknown account still returns `None`. The Windows branch is unchanged.
- **Completion criteria:**
  - Tests for the Linux branch without a terminal and with an empty GECOS field. ✅ (2026-12-05, `tests/unit/test_executeMethodsPlatform.py`; on WSL2 without a terminal the function now returns `None` instead of raising `OSError`)
  - Windows behavior unchanged. ✅ (2026-12-05, the `windows_only` tests and the full suite pass; the Windows branch was not modified)
  - Starting the log recording on Linux does not close LUCK. ✅ (2026-12-05, WSL2 without a terminal: the developer recorded a log with 6 queries on `dsn_impala`; the log contains `[USER]: (js-torrelocal) None`, and LUCK closed normally with exit code 0)

#### LUCK-064 — Opening the downloads folder closes LUCK when the opener fails
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-05, Windows and Linux)
- **Problem:** `openDownloadsFolder` (downloads button of the title bar) runs `subprocess.run(['xdg-open', path])` on Linux and `os.startfile(path)` on Windows without handling errors. When `xdg-open` is not installed (`xdg-utils` is missing, as in a minimal WSL2 Ubuntu), `FileNotFoundError` leaves the slot unhandled and PyQt6 aborts the application; on Windows, `os.startfile` on a missing `dataPath` folder would fail the same way (not reproduced). The export flow (`execute_methods`, after writing a CSV) uses the same openers but catches every exception silently.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `openDownloadsFolder`; `src/MyPackages/MyTitleBar.py` (`bt_downloads`); `src/MyPackages/utils/execute_methods.py` (opener after the CSV export). Reproduced on 2026-12-05 in WSL2 Ubuntu 24.04 during the manual check of LUCK-062: clicking the downloads button ended LUCK with `FileNotFoundError: 'xdg-open'` and `Aborted (core dumped)`, exit code 134. Note: "Confirmed (test)" here means reproduced by running the application; no xfail test exists yet.
- **Recommended solution:** open the folder with `QDesktopServices.openUrl(QUrl.fromLocalFile(path))`, which is portable and reports failure with a return value instead of an exception, and show a warning when it returns `False` (also when the folder does not exist). Review the export opener for the same approach instead of the silent `except`.
- **Dependencies:** none. Related to LUCK-044.
- **Implementation (2026-12-05, branch `fix/LUCK-064-open-downloads-folder`):**
  - `openDownloadsFolder` opens the folder with `QDesktopServices.openUrl(QUrl.fromLocalFile(path))` on every platform.
  - When the folder does not exist or the opener returns `False`, it logs a warning and shows a `QMessageBox` warning (application style) with the path.
  - New i18n key `open-file.folder-error` in `en-US.yaml` and `es-CO.yaml` (284 keys in both).
  - The export opener in `execute_methods` was not changed: it does not close the application, and its silent `except` is covered by LUCK-005.
  - The `subprocess` import of `window_methods.py` is now unused; it was kept to avoid unrelated changes.
- **Completion criteria:**
  - Test that a failing opener shows a warning and does not raise. ✅ (2026-12-05, `tests/gui/test_openDownloadsFolder.py`)
  - Manual check on Linux without `xdg-utils` (LUCK stays open). ✅ (2026-12-05, WSL2: the warning was logged and LUCK closed normally with exit code 0)
  - Manual check on Windows (the folder opens as before). ✅ (2026-12-05, confirmed by the developer)

#### LUCK-065 — Save dialogs do not add the file extension on Linux
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (automated tests and manual checks passed on Windows and Linux; the overwrite without warning found on Linux is tracked in LUCK-068)
- **Problem:** the save dialogs use the static `QFileDialog.getSaveFileName` with a filter such as `SQL files (*.sql)`, and the returned name is used as is. The native Windows dialog appends the extension of the selected filter; on Linux the dialog does not, so a name typed without an extension is saved without it (for example `a` instead of `a.sql`). The file is written, but the open dialogs filter by extension (`*.sql`), so it does not appear and looks lost to the user. The results export (`*.csv`, `*.xlsx`) and the log recording (`*.log`) use the same pattern. In the results export the file type is decided only by the selected filter, not by the typed extension: on 2026-12-05 (WSL2), "Save as" with the name `prueba.xlsx` and a CSV filter selected wrote a CSV text file named `prueba.xlsx`, which Excel and pandas cannot open.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `saveFileAs`, `saveFilePAs`; `src/MyPackages/utils/execute_methods.py` → `toFile` (save as), `recLog`. Reproduced on 2026-12-05 in WSL2 Ubuntu 24.04 (X11) during LUCK-044: "Save as" with the name `a` wrote `~/luck-test/a` (the SQL text, no extension), and the file did not appear in the open dialog. Note: "Confirmed (test)" here means reproduced by running the application; no xfail test exists yet.
- **Recommended solution:** append the extension of the selected filter when the chosen name has none (one small shared helper used by every save dialog), keeping the Windows behavior unchanged. Alternative: a `QFileDialog` instance with `setDefaultSuffix`.
- **Dependencies:** none. Found during LUCK-044.
- **Implementation (2026-12-05, branch `fix/LUCK-065-save-dialog-extensions`):**
  - New plain function `ensureFileExtension(fileName, selectedFilter)` in `src/MyPackages/utils/window_methods.py`: when the name has no extension, it appends the one of the selected filter (`Label (*.ext)`); a name that already has an extension is returned unchanged. On Windows the native dialog already appends it, so nothing changes there.
  - Used by `saveFileAs` (`*.sql`), `saveFilePAs` (`*.sqlp`), `recLog` (`*.log`) and the results "Save as" in `toFile` (`execute_methods.py` imports the function).
  - Results "Save as" (option A, chosen by the developer): a typed extension of an offered type decides the file type. `name.xlsx` with a CSV filter saves Excel; `name.csv` with the Excel filter saves CSV with a comma; any other extension (for example `.txt`) follows the selected filter, as before.
- **Completion criteria:** tests for names with and without an extension and for each filter (SQL, SQL parameters, CSV, Excel, log), including a typed extension that does not match the selected filter; manual check on Linux (the saved file appears in the open dialog) and on Windows (unchanged).

#### LUCK-068 — A name completed with the filter extension overwrites an existing file without warning
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (automated tests and manual checks passed on Windows and Linux)
- **Problem:** since LUCK-065, a name typed without an extension is completed with the extension of the selected filter after the dialog closes. The Qt dialog used on Linux only asks for confirmation when the typed name exists, so the completed name is not checked: typing `r1` when `r1.csv` exists overwrites `r1.csv` without any warning, and the previous file is lost. Typing the full name (`prueba.xlsx`) still shows the usual warning. On Windows the native dialog appends the extension itself and checks the completed name, so it is not affected.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `ensureFileExtension` and its callers (`saveFileAs`, `saveFilePAs`; `execute_methods.py` → `toFile`, `recLog`). Reproduced on 2026-12-05 in WSL2 Ubuntu 24.04 (Wayland) during the manual check of LUCK-065: `~/Downloads/r1.csv` (93 bytes, `;` separator, 13:21) was replaced by a different comma-separated file (95 bytes, 13:28) after "Save as" with the name `r1`, and no warning was shown.
- **Recommended solution:** let the dialog complete the name before its own overwrite check, using a `QFileDialog` instance with `setDefaultSuffix` (updated when the selected filter changes), keeping the static native dialog on Windows if needed. Alternative: when the completed name differs from the returned one and already exists, ask for confirmation with a `QMessageBox` before writing.
- **Dependencies:** LUCK-065 (VERIFIED). Found during its manual check.
- **Implementation (2026-12-05, branch `fix/LUCK-068-overwrite-completed-name`):**
  - New plain function `askSaveFileName(self, caption, directory, fileFilter)` in `src/MyPackages/utils/window_methods.py`, used by the four save dialogs (`saveFileAs`, `saveFilePAs`, `toFile`, `recLog`) instead of calling `QFileDialog.getSaveFileName` directly. It completes the name with `ensureFileExtension` and returns `(name, selected filter)`, or `('', '')` when the dialog is cancelled.
  - When the completed name differs from the returned one and already exists, `confirmFileReplace` asks with a `QMessageBox` (Yes/No, default No, LUCK styling). Yes keeps the name; No reopens the dialog with the completed name and the same filter, as the native dialogs do.
  - The alternative with a `QFileDialog` instance and `setDefaultSuffix` was not used: it replaces the static dialog, needs the suffix to follow the filter changes and may behave differently on Windows.
  - New language key `save-files.overwrite` (en-US, es-CO), with a `{}` placeholder for the file name.
- **Completion criteria:** tests showing that a completed name that already exists is not written without confirmation (confirm → overwritten; cancel → unchanged, nothing written), for every save dialog (SQL, SQL parameters, CSV, Excel, log); manual check on Linux (the warning appears for `r1` when `r1.csv` exists) and on Windows (unchanged).

### 3.10 Performance and optimization

#### LUCK-049 — `time.sleep(0.5)` on the interface thread (`reportLog`)
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-06, Windows and Linux)
- **Problem:** `reportLog` (slot of `recInLog`, run on the interface thread) does `time.sleep(0.5)` for each query while the log is being recorded, which freezes the interface for half a second per query.
- **Evidence:** `src/MyPackages/utils/execute_methods.py` → `reportLog`. Source: A1 §6 point 4.
- **Recommended solution:** remove the wait (the file is already opened with `buffering=1`); if there was an ordering reason, solve it without blocking.
- **Dependencies:** none.
- **Implementation (2026-12-06, branch `fix/LUCK-049-log-without-sleep`):** the `time.sleep(0.5)` of `reportLog` was removed, and so was the `time` import of `execute_methods.py`, no longer used. No ordering reason was found: the entries arrive through the queued `recInLog` signal of `AsyncExecute`, which keeps their order, and the file is line-buffered. The three test files that replaced the wait with a mock no longer need it (`test_logRecording.py`, `test_saveDialogExtensions.py`, `test_saveOverwriteConfirmation.py`).
- **Completion criteria:**
  - While recording the log, running a block of several queries does not freeze the interface and the log contains all entries in order (test recorded). ✅ (2026-12-06, `tests/unit/test_logRecording.py`: 10 entries reported in less than 0.5 s; 20 entries emitted from a second thread written in order in less than 2 s; Windows and Linux)
  - Manual check on Windows and Linux: record the log while a block of queries runs. ✅ (2026-12-06, Windows and Linux, confirmed by the developer: all entries in order, interface more fluid).

#### LUCK-050 — Cell-by-cell clipboard copy
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07)
- **Problem:** `copyWholeTable`, `copySelectedValue`, `copySelectedValueH`, `copySelectedRow` and `copyWholeColumn` iterate over the cells one by one in Python (`df[i, j]`); with 10,000 rows or more the interface freezes.
- **Evidence:** `src/MyPackages/MyResultTable.py` (methods cited). Source: A2 §2 point 5.
- **Recommended solution:** generate the text with vectorized Polars operations (for example, in-memory `write_csv(separator='\t')`) keeping the current format (tab separator, `None` for nulls if that is expected).
- **Dependencies:** related to LUCK-026.
- **Implementation (2026-12-06, branch `perf/LUCK-050-fast-clipboard-copy`):** authorized by the developer. New module function `frameToClipboardText(frame, withHeader=False)` in `src/MyPackages/MyResultTable.py`: it builds the text from `DataFrame.rows()` (converted by polars at once) with `str()` of every value, tabs between values and new lines between rows, and the column names first if requested. `copyWholeTable`, `copySelectedValue`, `copySelectedValueH`, `copySelectedRow` and `copySelectedRowWithHeader` use it (the two row copies through `ResultDF.slice(row, 1)`); `copyWholeColumn` already used `to_list()` and does not change.
  - `write_csv` was not used, although it was the recommended solution: it would change the format (empty nulls, `true` in lower case, quotes around values with tabs or new lines).
  - The text is identical for every type except list columns: before, a list cell was copied as the multi-line text of a polars `Series`, which broke the rows of the copied table; now it is copied as `[1, 2]`.
  - The Qt selection queries used by the copy were measured too and are slower than the text itself; registered as LUCK-089.
- **Completion criteria:**
  - Tests: the text of every copy function is identical to the previous cell-by-cell text on a table with integers, decimals, floats, dates, datetimes, times, booleans, nulls and `ñ`, for whole tables, partial selections and single rows; nothing is copied without data; a list column is copied on one line; no cell is read one by one. ✅ (2026-12-06, `tests/unit/test_clipboardCopy.py`: 15 passed and 2 failed (list column, cell reads) with the previous code; Windows and Linux)
  - Time with 10,000 rows × 20 columns (Windows, median of 5 runs, without the Qt selection): before `copyWholeTable` 0.308 s, `copySelectedValue` 0.302 s, `copySelectedValueH` 0.303 s; after 0.051 s, 0.048 s and 0.045 s. ✅ (2026-12-06)
  - Manual check on Windows: copying a large result (Ctrl+A and Ctrl+C, copy row, copy with header) and pasting it gives the same content. ✅ (2026-12-07, by the developer: whole table, partial selection, rows with and without header, types and speed correct)

#### LUCK-110 — The windows with the content of a cell stay in memory after they close
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-10, Windows and Linux)
- **Registered (2026-12-10):** at the developer's request ("Sí, registra LUCK-110 y arréglala en este lote"), found during the memory check of LUCK-082.
- **Problem:** `MyResultTable.showCellInfo` opens a `MyTooltip` window with the error of the last failed query (automatically, when a status table with a failed query is loaded) or with the content of a double-clicked cell. The window has the tab widget as parent, and closing it only hid it: every window stayed in memory until LUCK ended, about 1.4 MB each (mostly memory of Qt). Every failed query, every abandoned query (LUCK-082) and every double click added one.
- **Evidence:** a diagnostic script (not in the repository) ran the real MainWindow with `dsn_impala` (test-only VM), 50 cycles per case, measuring the working set of the process:
  - 50 abandons: +1.4 MB per cycle.
  - 50 queries failing with a SQL error, without abandoning: +1.4 MB per cycle, and 50 live windows at the end.
  - Controls: reconnections only, 0 MB per cycle; normal queries, with or without a reconnection, about 0.13 MB per cycle.
  - The executors (`AsyncExecute`), the threads and the handles were released in every case.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-082-088-075-002-003`):**
  - `MyTooltip`: `WA_DeleteOnClose`, so a closed window is destroyed; `closeEvent` stops its timers first.
  - `MyResultTable.showCellInfo` closes the previous window before opening a new one, unless the user pinned it; `tooltip` starts as `None`.
- **Dependencies:** none. Found while checking LUCK-082.
- **Completion criteria:**
  - Tests: after 20 failed queries only one window is alive; a closed window is destroyed; a pinned window stays when another opens and is destroyed when it is closed; closing stops the timers. They fail without the change. ✅ (2026-12-10, `tests/gui/test_cellWindows.py`, Windows and Linux)
  - Diagnostic script after the change: 50 failed queries, at most 2 live windows and about 0.1 MB per cycle; 50 abandons, 1 live window and about 0.15 MB per cycle. ✅ (2026-12-10, Windows)
  - Manual check: the error window of a failed query, the double click on a cell and the pinned window work as before, on Windows and Linux. ✅ (2026-12-10, case 2 (Linux) and case 4 (Windows) of the batch: repeated errors show one window, a pinned window stays when another opens and closes with its second click, and the window of a double-clicked cell opens and closes with Esc; confirmed by the developer)

#### LUCK-158 — Closed tabs are never freed
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §3 C7; phase A.
- **Problem:** `closeTab` removes the tab with `removeTab` and its entry of `tabInfo`, but never deletes the page. Qt documents that `removeTab` does not delete the page, which keeps the internal `QStackedWidget` as its parent. The editor, its highlighter, the results table with its `PolarsModel` (`ResultDF` and `df_bkp`) and the parameters manager stay in memory until LUCK exits, so memory grows over a long session. `sendPendingParenthesisText` already checks `sip.isdeleted`, as if the editors were deleted.
- **Evidence:** `src/MyPackages/utils/tabs_methods.py:41,53,60`; `src/MyPackages/utils/plain_text_edit_methods.py:452`.
- **Recommended solution:** call `deleteLater()` on the page after `removeTab`, after checking every place that may still reference it: unlinked results (`UnlinkedResultsWindow.syncUnlinkedWindow`, `returnResultToSplitter`), copy windows, `pendingParentheses`, the tab name in `asyncExecute`, the search widgets (`dict_MySearchWidget`).
- **Dependencies:** none. Related to LUCK-110 and LUCK-154.
- **Completion criteria:**
  - Test: after opening five tabs with results and closing them, `findChildren(MyResultTable)` no longer finds them (the test fails before the change).
  - Tests: closing a tab whose results are unlinked or copied, or whose parentheses are being computed, raises no error.
  - The full suite passes on Windows and Linux; memory after closing tabs measured with the script of LUCK-171 (recorded).
- **Implementation (2026-12-14, branch `fix/LUCK-158-free-closed-tabs`):**
  - `src/MyPackages/utils/tabs_methods.py`: the three paths of `closeTab` that remove a tab call the new `removeScriptTab`, which removes the tab and its data and then frees the page with `deleteLater()`, after: disconnecting the window signals `splitHChanged` and `splitVChanged` from the slots that capture the splitters of the page (found by the tests: once the page was deleted, moving the splits raised `RuntimeError`); removing the editor from `pendingParentheses` and from the search windows (`closeMySearchWidget`); with the results unlinked, giving the table back to its page (`syncUnlinkedWindow`); and, when the closed tab was the one bound to the `current_*` attributes (it is closed while the Ecosystem tab is shown), binding another script tab, or opening a new empty one when none is left, as LUCK does when it starts without tabs. Before, the `current_*` attributes kept the editor and the results of the closed tab.
  - `src/MyPackages/utils/plain_text_edit_methods.py`: `newScriptTab` keeps the two split slots on the page (`splitSlots`). `src/MyPackages/MainWindow.py`: `bindCurrentTab(tab_name=None)` can bind a given tab.
  - Copies of results are separate windows with their own frame (they outlive their tab), and the query executor reaches a closed tab only by name (LUCK-154), so neither needed a change.
  - Wiki: `EN-Tabs-sessions-and-history.md` and `ES-Pestanas-sesiones-e-historial.md` say that closing a tab frees its memory and that closing the last script tab opens a new empty one.
  - Tests: `tests/gui/test_closeTab.py`, 8 new tests with the real window (five tabs with results freed; unlinked results; parentheses waiting; search window; a copy of the results outlives its tab; the splits no longer reach a closed tab; the bound tab closed from the Ecosystem tab; the last script tab closed); 5 of them fail before the change. Full suite on Windows: 1654 passed, 5 skipped.
- **Memory measurement (2026-12-14, branch `fix/LUCK-158-model-parent`):** the script of LUCK-171 showed that closing 20 tabs of 100k × 20 results freed almost nothing. Cause: the `PolarsModel` (with `ResultDF` and `df_bkp`) and the `CustomDelegate` of each results table had the main window as QObject parent, so they outlived the deleted table. `src/MyPackages/MyResultTable.py` now gives both the table as parent (`setParent(self)`); they keep the window as the `parent` attribute for translations and settings. With a diagnosis that counts the live frames after each cycle of 20 tabs: before, 20 frames more per cycle (process 472 MB after the first cycle, 803 MB after the second); after, none on Windows and Linux, and the next cycles reuse the memory (Windows 461 → 471 → 471 MB; Linux 499 → 503 → 504 MB). The memory that the process keeps after the first cycle is held by the allocator for reuse, not by LUCK.
  - Test: `testTheModelAndDelegateOfAClosedTabAreFreed` in `tests/gui/test_closeTab.py` (fails before the change). Full suite: Windows 1686 passed, 5 skipped; Linux (WSL) 1689 passed, 2 skipped.

#### LUCK-160 — CSV and Excel exports are written on the interface thread
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §3 C6 and §5 (step 4 of the core without Qt); phase C.
- **Problem:** the query thread emits `toFile`, and the slot `execute_methods.toFile` writes the file on the interface thread: `write_csv`, or for Excel `to_pandas()` plus `to_excel` (a second full copy of the data, up to about 1M rows). The window freezes for the whole write. On Linux, the default save then waits for `xdg-open`.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:1559-1690` (`toFile`, `toFile_save`, `toFile_defaultSave`), `:1630`, `:1673-1674`.
- **Recommended solution:** a writer without Qt that returns the path or the error (instead of showing `QMessageBox`), run in a worker; the interface shows the message when the worker ends and keeps the wait cursor, overwrite and permission paths as they are today. Measure before and after with LUCK-171.
- **Dependencies:** LUCK-171 for the measurement. Related to LUCK-067, LUCK-178 and LUCK-179.
- **Completion criteria:** tests: the export runs outside the interface thread and the existing export tests pass; the interface keeps responding while 1M × 20 rows are exported (measured, recorded); manual check on Windows and Linux (recorded).
- **Implementation (2026-12-14, branch `perf/LUCK-160-export-worker`):**
  - `src/MyPackages/ResultExport.py` (new, without Qt): `ExportPlan` (quick, save, Excel with too many rows, or the data folder), `exportResult` (writes, falls back to the data folder on `PermissionError` as before, and returns an `ExportOutcome` instead of showing messages) and `writeResult`. `src/MyPackages/AsyncExport.py` (new): the `QThread` that runs it and emits the outcome.
  - `src/MyPackages/utils/execute_methods.py`: `toFile` keeps the dialog and the choice of the type on the interface thread; `toFile_save`, `toFile_excelError` and `toFile_defaultSave` keep their signatures and start the worker (`startExport`, with the busy cursor); `finishExport` restores the cursor and shows the same messages as before. The quick export (`F5`) also opens the file from the worker (`openExportedFile`), so `xdg-open` no longer holds the window. Changes of behavior: an error other than a missing permission (for example a missing folder) is now shown as an error instead of reaching the slot as an exception; the pointer is the busy cursor, since the window can be used.
  - `src/MyPackages/utils/window_methods.py`: `closeEvent` waits for the exports still writing (`waitForExports`), so that closing LUCK does not leave a file incomplete. `MainWindow.exportWorkers` keeps the running workers.
  - Wiki (`EN-Results.md`, `ES-Resultados.md`): the file is written in the background and closing LUCK waits for it. Sphinx reference: the two new modules.
  - Tests: `tests/unit/test_resultExport.py` (14: every plan, the fallbacks and the errors), `tests/gui/test_asyncExport.py` (6: the worker, the window stays responsive during a slow write, messages, closing waits); the existing export tests use `bindExportFunctions` (`tests/helpers/fakes.py`), which writes in the calling thread. Full suite: Windows 1771 passed, 12 skipped; Linux (WSL) 1774 passed, 9 skipped.
- **Measurement with the real window (scripted, "save as" with the dialog answered by the script, a timer every 20 ms on the interface thread):** Windows: 1M × 20 CSV, 0.2 s, longest pause of the interface 22 ms; 100k × 20 Excel, 31.9 s, longest pause 160 ms; 990k × 20 Excel (the largest Excel), 265.3 s, 12,242 timer ticks (about 92 % of the expected ones), longest pause 1.25 s, while the conversion to pandas holds the GIL. Linux (WSL): 1M × 20 CSV, 0.2 s, 22 ms; 100k × 20 Excel, 20.3 s, 174 ms. Before, the window was frozen for the whole write (28.5 s for 100k × 20 Excel in the baseline). Files checked: every row present and the success message shown.

#### LUCK-163 — A full garbage collection runs before every query of a block
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §3 C14; phase C.
- **Problem:** in the loop of `AsyncExecute.run`, `if 'data' in locals(): del data; gc.collect()` is always true, because `data = None` is set before the loop. A full collection runs before every query; it runs in the worker but holds the GIL, so the interface also pauses.
- **Evidence:** `src/MyPackages/AsyncExecute.py:209`, `:266-268`.
- **Recommended solution:** release the previous frame (`data = None`) and run `gc.collect()` only when the previous result was large, or not at all; measure with LUCK-171 (a block of 200 small queries).
- **Dependencies:** LUCK-171 for the measurement.
- **Completion criteria:** measurement before and after recorded; the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `perf/LUCK-163-block-gc`):** `src/MyPackages/AsyncExecute.py` no longer runs `gc.collect()` in the loop; `data = None` before each query releases the previous frame, which holds no reference cycles (the `gc` import was removed). Test: `testABlockOfQueriesRunsNoGarbageCollection` (`tests/sql/test_AsyncExecute.py`, fails before). Measurement (script of LUCK-171, `--only block`, 200 small queries with an in-memory cursor and the window loaded): Windows 14.33 → 0.76 ms per query (2.865 → 0.152 s); Linux (WSL) 15.67 → 0.55 ms (3.134 → 0.110 s). Full suite: Windows 1776 passed, 12 skipped; Linux 1779 passed, 9 skipped.

#### LUCK-173 — Painting the results table does work for roles and rows that do not need it
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §6; phase C. Not measured.
- **Problem:**
  - `PolarsModel.data()` runs `str(self.ResultDF[row, col])` before it checks the role, and Qt asks for about 8 roles per painted cell; only the display and tooltip roles use the value.
  - `CustomDelegate.paint` reads `baseSetter` from the settings and creates `QColor`, `QBrush` and `QPen` objects for every cell.
  - `resizeColumnsToContents()` runs on every load and measures up to 1000 rows per column, even when the following code replaces the widths with header-based ones (10 columns or more).
- **Evidence:** `src/MyPackages/MyResultTable.py:531`; `:369-438`; `:1069`, `:1079-1083`.
- **Recommended solution:** return `None` before the lookup for the roles that are not used; read the settings and build the colors once per load; limit the measurement (`setResizeContentsPrecision`) or skip it in the wide branch. Measure before and after with LUCK-171.
- **Dependencies:** LUCK-171 for the measurement.
- **Completion criteria:** measurement before and after recorded; the results table tests (filters, selection, copy, tooltips, truncation) pass on Windows and Linux; manual check of colors and widths (recorded).
- **Implementation (2026-12-14, branch `perf/LUCK-173-results-painting`):** `src/MyPackages/MyResultTable.py`:
  - `PolarsModel.data()` returns `None` before reading the cell for every role but display and tooltip. The two roles are module constants (`displayRole`, `toolTipRole`): looking them up on `Qt.ItemDataRole` in each call made the display role 60 % slower in a first try.
  - `CustomDelegate.updatePaint` builds the `QColor`, `QBrush` and `QPen` objects of the profile once (`textQColor`, `rowBrushes`, `gridPen`, `statusBrushes`, `typeQColors`, and `typeColor(dataType)`); `paint` reuses them. `baseSetter` is still read in `paint`, so changing it applies at the next repaint as before.
  - The table measures the visible rows plus 250 (`resizeContentsRows`, `setResizeContentsPrecision`; Qt's default is 1000) when it fits the columns. With the test data, 250, 500 and 1000 rows gave the same widths; 100 changed 50 of 200 columns.
- **Measurement (script of LUCK-171, Windows / Linux):** `model.data()` for the roles without a value: 2.5 → 0.15 µs / 1.9 → 0.13 µs per call (display: unchanged, 2.45 / 1.83 µs); load of 10k × 200: 7.94 → 1.05 s / 6.11 → 0.85 s; load of 10k × 8: 0.31 → 0.05 s / 0.24 → 0.03 s; one repaint: 0.020 → 0.014 s / 0.017 s.
- **Colors and widths (scripted check, Windows):** a script rendered the results table to images with the code before and after the change: a result with every data type and nulls, a wide result of 30 columns, and a base table, each with and without the session's base colors, plus a status table with the three states. The 7 images are identical pixel by pixel and every column width is the same (the check tells apart the two color modes).
- **Tests:** `tests/gui/test_PolarsModel.py` (the roles without a value do not read the cell; 7 cases, fail before) and `tests/gui/test_resultTablePaint.py` (rows measured, a long value in the measured rows widens its column, the color of each data type and of the traffic light). Full suite: Windows 1748 passed, 12 skipped; Linux (WSL) 1751 passed, 9 skipped.

#### LUCK-174 — The editor processes the whole document on almost every pause while typing
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §6; phase C. The cost on large files is not measured.
- **Problem:** the typing timer waits only the time `toPlainText()` took plus 10 ms. After each pause, the interface thread searches the parameters with a regular expression over the whole text, reads the whole text again in `paintParentheses`, and `applyParentheses` walks every block of the document in Python. Scrolling also highlights the visible blocks again.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py:206-225`, `:255-268`; `src/MyPackages/utils/plain_text_edit_methods.py:475`, `:501-515`, `:572`.
- **Recommended solution:** a minimum delay (about 150–300 ms, a setting if needed); in `applyParentheses`, only the blocks with results and the ones that had data before. Measure with LUCK-171 (typing in a 20k-line file).
- **Dependencies:** LUCK-171. Related to LUCK-069, LUCK-070 and LUCK-143.
- **Completion criteria:** measurement before and after recorded; the editor tests (parentheses, autocompletion, parameters) pass on Windows and Linux.
- **Implementation (2026-12-14, branch `perf/LUCK-174-editor-pause`):** `src/MyPackages/MyPlainTextEdit.py`: the typing timer waits at least `typingPauseMs` (150 ms; before, the time of `toPlainText()` plus 10 ms, about 13 ms on 20k lines). `src/MyPackages/utils/plain_text_edit_methods.py`: `applyParentheses` touches only the lines of the results and the blocks that had parentheses before, kept by the editor in `parenthesisBlocks`, instead of walking every block; a cleared block outside the view is still highlighted again. Scrolling is unchanged.
- **Measurement (Windows, 20k-line script):** typing 40 keys one every 80 ms at the end of the file: the whole text was processed 40 times, after; once, after the last key; longest pause of the interface 46 → 31 ms. `paintParentheses` of the whole file 35.0 → 27.4 ms (script of LUCK-171).
- **Tests:** `tests/gui/test_editorTypingPause.py` (2, fail before: the interval, and several keys in a row processed once); `tests/gui/test_asyncEditorThread.py` (a line inserted above keeps the data of the moved lines; a deleted line raises no error). Full suite: Windows 1775 passed, 12 skipped; Linux (WSL) 1778 passed, 9 skipped.

#### LUCK-175 — The tree search filters on every keystroke
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §6; phase C.
- **Problem:** each change of the search text saves the state of the tree, filters the proxy recursively and expands the matches, with no delay; with many tables, typing a word repeats the work for every letter.
- **Evidence:** `src/MyPackages/MyTreeView.py:164-180`.
- **Recommended solution:** filter after a short pause (about 200 ms, a single-shot `QTimer`).
- **Dependencies:** none.
- **Completion criteria:** test: several quick changes filter once; the tree tests pass on Windows and Linux.
- **Result (2026-12-14, branch `perf/LUCK-175-tree-search-pause`):** `MyTreeView.scheduleFilter` waits for a pause of `filterPauseMs` (200 ms, single-shot `QTimer`) before `filterTree`; an empty text shows the whole tree at once and drops the pending filter. The search bar of the Ecosystem tab connects to it (`ecosystem_methods.py`); `filterTree` still filters at once when called directly. Tests: `tests/gui/test_treeViewDatabases.py` (three changes in a row filter once, with the last text; clearing applies at once) and `tests/gui/test_treeSearchBar.py` (the real search bar; fails before). Full suite: Windows 1797 passed, 14 skipped; Linux (WSL) 1800 passed, 11 skipped.

#### LUCK-176 — The conversion of the rows to a DataFrame is done in Python and guesses the column types
- **Type:** To verify → Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-13):** audit A3 §4 H2 and H3, §6; phase C.
- **Problem:** `rowsToFrame` builds the columns with `dict(zip(names, zip(*rows)))` in pure Python and lets polars guess each type from the Python objects; the types reported by `cursor.description` are not used. To verify: the time and peak memory for 100k–1M rows; whether an all-NULL column becomes `pl.Null`, whether Decimal values with different scales or an int column with a float fail or change; and whether the "file" mode (`pl.read_database`) gives other types than the console mode for the same query.
- **Evidence:** `src/MyPackages/AsyncExecute.py:28-35`, `:473`; `src/MyPackages/SilentRun.py` (same helper).
- **Recommended solution:** first the tests of the listed cases and the measurement (LUCK-171); then, if they show a problem, `pl.DataFrame(rows, schema=names, orient='row', infer_schema_length=None)` with a schema built from `description`, the same in both paths.
- **Dependencies:** LUCK-171. Related to LUCK-169 and LUCK-179.
- **Completion criteria:** tests of the type cases; measurement recorded; if the conversion changes, the exports and the session files keep the same types (tests), and the full suite passes on Windows and Linux.
- **Verification (2026-12-14, branch `perf/LUCK-176-rows-to-frame`):**
  - Confirmed defects: (1) repeated column names (`SELECT a.id, b.id`) lost a column in the console mode, because the dict kept only the last one (seen with the SQLite driver: `SELECT 1 AS id, 2 AS id` showed one column `id` = 2), and made the file mode fail (`DuplicateError` of `pl.read_database`); (2) a column with values of several types (an int and then a float, or a text after ints, at any row) raised `TypeError`. The SQLite driver converts by the declared type, so (2) was not seen with a real driver.
  - Not defects: an all-NULL column becomes `pl.Null` (shown and exported as empty); Decimals with several scales take the largest scale (`1.5` → `1.50`); integers beyond Int64 become Int128.
  - Measurement: the baseline of LUCK-171 timed `rowsToFrame` with `tracemalloc` running, which inflated it (24.7 s for 1M rows); timed alone, 1M × 20 takes 3.07 s before and 3.42 s after the change (Windows); building with `orient='row'` and a schema took 3.95 s, so no faster construction was adopted. The script now times without `tracemalloc` and measures the peak in a second run.
- **Implementation:** `src/MyPackages/AsyncExecute.py`: `uniqueColumnNames` numbers repeated names (`id`, `id_2`, `id_3`); `rowsToFrame` builds one Series per column and, only for a column that fails, builds it again with `strict=False` (common type: float, or text). The file mode (`downloadResult`) now runs on the cursor of the execution and uses `rowsToFrame`, like the console mode: the same columns and types in both, and `killProcess` can cancel it (before, `pl.read_database` used a cursor of its own). The silent mode uses the same helper. Session files keep no results, so only the exports were affected: they now receive every column.
- **Tests:** `tests/unit/test_rowsToFrame.py` (new, 16), file mode in `tests/sql/test_AsyncExecute.py` (5: every row, repeated names, no result set, error, stop cancels the cursor), `tests/realdb/test_realOdbc.py` (repeated names and the same types in both modes, with the real SQLite driver; 9 passed in WSL). Real check with `dsn_impala`: both modes give the same frame (`id`, `id_2`, decimal, text, timestamp, boolean, null). Full suite: Windows 1794 passed, 14 skipped; Linux (WSL) 1797 passed, 11 skipped.

#### LUCK-177 — The syntax highlighter runs more regular expressions than needed per line
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: measured, colors compared and full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §6; phase C. Not measured.
- **Problem:** each block runs 20 or more regular expressions, 11 of them for the `Bloque_i` rules of block headings, even on lines without `--#`, and each pass builds a `special_format` that is not used.
- **Evidence:** `src/MyPackages/MySyntaxHighlighter.py:277-296`.
- **Recommended solution:** one expression with a capture group for the block headings, skipped when the line has no `--#`; remove the unused format. Measure `rehighlight()` of a 20k-line file with LUCK-171.
- **Dependencies:** LUCK-171.
- **Completion criteria:** measurement recorded; `tests/gui/test_syntaxHighlighter.py` and the full suite pass on Windows and Linux; colors unchanged (manual check recorded).
- **Result (2026-12-14, branch `perf/LUCK-177-highlighter-rules`):** the rules of block headings run only on lines that contain `--#`, and one expression with a capture group (`--#(\d+)`) replaces the 11 `Bloque_i` expressions; the colors of each number are prepared once in `updateSettings`. The unused `special_format` is gone. The behavior is kept exactly, including a number with leading zeros (`--#01`) or past `max-colored-blocks`, which takes the last color, and positions after wide characters (UTF-16). `rehighlight()` of 20k lines (`tests/manual/performanceBaseline.py --only editor`, 3 runs): Windows 2.40–2.72 s → 1.58–1.87 s; Linux 1.84–1.86 s → 1.32–1.33 s. Colors: a script compared the format (color, weight, italics, background) of every character of 3,020 lines (fixed cases and random combinations of headings, comments, strings, parentheses and wide characters) between the old and the new highlighter, with the 5 bundled profiles and 4 values of `max-colored-blocks`: no difference. Four new tests in `tests/gui/test_syntaxHighlighter.py` (which also pass with the old highlighter); 23 passed. Full suite: Windows 1801 passed, 14 skipped; Linux (WSL) 1804 passed, 11 skipped.

### 3.11 Dependencies and distribution

#### LUCK-051 — `requirements.txt` mixes runtime, build and documentation
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-09: completion criteria met in clean environments on Windows and Linux; reviewed by the developer)
- **Problem:** a single file includes runtime, build (nuitka, pyarmor, cython, PyInstaller **twice**), documentation and test dependencies. The comment states Python 3.13.7, but the environment uses 3.13.12.
- **Evidence:** `requirements.txt`. Source: A1 §4 and §8 point 7.
- **Recommended solution:** split it into files by purpose (for example, a runtime `requirements.txt` and `requirements-dev.txt`, `-build.txt`, `-docs.txt`) without changing versions in this task, and fix the version comment.
- **Dependencies:** none. Blocks LUCK-052 and LUCK-053.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-051-053-052-040-102`):** authorized by the developer as part of a batch of five tasks.
  - `requirements.txt` keeps only the runtime dependencies, grouped by use (interface; query results and exports; database connections; settings, encryption and text; update check), with the commented packages of disabled features. Versions unchanged.
  - New `requirements-dev.txt` (tests and Qt Designer), `requirements-docs.txt` (Sphinx) and `requirements-build.txt` (PyInstaller, once); each one includes `requirements.txt` with `-r`, because the tests, Sphinx and the build import or pack the application.
  - Not carried over: `nuitka`, `nuitka[pyqt6]`, `ordered-set`, `zstandard`, `pyarmor` and `cython`, the tools of the builds discarded by the developer in LUCK-100.
  - The version comment states Python 3.13.12 (it already did). `tests/README.md` points to `requirements-dev.txt`.
  - Tests: `tests/unit/test_requirements.py` (8): the files exist; the runtime file has no tools and includes nothing; each tool file includes the runtime file and does not repeat its packages; PyInstaller is declared once, in the build file; the discarded build tools are not declared; every third-party module imported by `src` belongs to a runtime dependency (`sparky_bc` excepted: disabled feature, LUCK-019).
- **Completion criteria:**
  - A new environment created only from the runtime file starts the application (test recorded). ✅ (2026-12-09, authorized by the developer, with the files of LUCK-053 and LUCK-052: new virtual environments created only from `requirements.txt` with the base Python 3.13.12 (Windows: in a temporary folder; Linux: WSL Ubuntu 24.04, `/tmp`), removed afterwards. LUCK started from the source with the `offscreen` platform and a temporary user folder, was still running after 25 s, and its debug log reached "Main workspace window initialized successfully" with no ERROR or CRITICAL line, on Windows and Linux)
  - PyInstaller appears only once. ✅ (2026-12-09: only in `requirements-build.txt`; test `testPyInstallerIsDeclaredOnce`)

#### LUCK-052 — Unpinned dependency versions
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-09: completion criteria met in clean environments on Windows and Linux; reviewed by the developer)
- **Problem:** almost everything uses `>=` with no upper bound. pandas is already at 3.x (3.0.3 installed), with a risk of regressions. Versions installed in `.venv` on 2026-12-02: PyQt6 6.7.1, polars 1.41.1, pandas 3.0.3, pyarrow 24.0.0, pyodbc 5.3.0, xlsxwriter 3.2.9, PyYAML 6.0.3, pycryptodome 3.23.0, requests 2.34.2.
- **Evidence:** `requirements.txt`; `pip list` of `.venv`. Source: A1 §4 and §8 point 7.
- **Recommended solution:** pin the tested versions (or ranges with an upper bound) for distribution. **Do not upgrade dependencies without authorization** (CLAUDE.md §3).
- **Dependencies:** depends on LUCK-051 ✅ (implemented).
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-051-053-052-040-102`):** authorized by the developer as part of a batch of five tasks.
  - Every requirement of `requirements.txt`, `requirements-dev.txt`, `requirements-docs.txt` and `requirements-build.txt` is pinned with `==` to the version installed in `.venv`; the Linux test environment (WSL) has the same versions. Nothing was upgraded: numpy 2.4.6, pandas 3.0.3, polars 1.41.1, pyarrow 24.0.0, xlsxwriter 3.2.9, pyodbc 5.3.0, PyYAML 6.0.3, pycryptodome 3.23.0, requests 2.34.2 (PyQt6 6.7.1 was already pinned); pytest 9.0.3, pytest-qt 4.5.0, coverage 7.18.0, openpyxl 3.1.5 (qt6-applications 6.5.0.2.3 was already pinned); Sphinx 9.1.0, sphinx-autodoc-typehints 3.10.3, sphinx-rtd-theme 3.1.0; pyinstaller 6.20.0.
  - `requirements.txt` explains that versions are pinned to the tested ones and are changed only on purpose, with tests and a build afterwards.
  - New test `testEveryVersionIsPinned` (`tests/unit/test_requirements.py`).
  - Not pinned: the indirect dependencies (for example `python-dateutil`, `urllib3`, `certifi`). The clean environments installed newer ones than `.venv` (`python-dateutil` 4.0.0 instead of 2.9.0.post0, `urllib3` 2.8.0 instead of 2.7.0, `PyQt6_sip` 13.13.1 instead of 13.11.1) and every test passed; pinning them (a lock or constraints file) is proposed to the developer as a new task.
- **Completion criteria:** clean installation with pinned versions, and startup and CSV/XLSX export tested (recorded). ✅ (2026-12-09, authorized by the developer: new virtual environments created only from `requirements.txt` with the base Python 3.13.12 (Windows: in a temporary folder; Linux: WSL Ubuntu 24.04, `/tmp`), removed afterwards. Startup from the source as recorded in LUCK-051. Then `requirements-dev.txt` was installed in the same environments and the full suite ran there: Windows 745 passed, 1 skipped; Linux 744 passed, 2 skipped; `tests/export` (CSV and XLSX export, the Excel files read back with openpyxl) 17 passed on Windows)

#### LUCK-053 — Declared dependencies with no apparent use
- **Type:** To verify · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09: completion criteria met in clean environments on Windows and Linux; reviewed by the developer)
- **Problem:** no import of `regex`, `openpyxl`, `PyJWT` or `cryptography` was found. `numpy` is not imported directly (it may be needed transitively by pandas/pyarrow). `datetime>=5.5` is Zope's `DateTime` package on PyPI, not the standard module.
- **Evidence:** `requirements.txt`; search for imports in `src`. Source: A1 §4.
- **Recommended solution:** confirm each one (including indirect uses: pandas engines, packaging) before removing it; remove only with authorization.
- **Note (2026-12-09):** the review of the packaging scripts (LUCK-100) showed that several declared packages were only used by the discarded builds or by the old updater: `PyJWT` and `cryptography` (the old GitHub updater), `tqdm`, `cython` and `nuitka` (discarded builds), and `qt6-applications` (Qt Designer, a development tool). To be confirmed in this task. Correction (2026-12-09, LUCK-100): `pycryptodome` is still used (`Crypto.Cipher.AES` in `window_methods.py`), and so is `requests` (`MyPackages/Updater.py`); `cryptography` is still brought into the build by `requests` (`urllib3.contrib.pyopenssl`), so it may stay as an indirect dependency.
- **Dependencies:** depends on LUCK-051 ✅ (implemented).
- **Per-package analysis (2026-12-09):** imports of `src` and `tests` searched with `ast` and text search; reverse requirements read with `importlib.metadata` in `.venv`.

  | Package | Use found | Decision |
  |---|---|---|
  | `xlsxwriter` | Excel engine of pandas: `to_excel(engine='xlsxwriter')` in `execute_methods.py` | Kept |
  | `numpy` | Not imported by `src`; required by pandas | Kept (to be pinned in LUCK-052) |
  | `openpyxl` | Not used by the application; `tests/export/test_exportFiles.py` reads the exported Excel files with `openpyxl.load_workbook` | Moved to `requirements-dev.txt` |
  | `regex` | No import; the code uses the standard `re` | Removed |
  | `datetime` (Zope `DateTime`, which brings `zope.interface` and `pytz`) | No import; the code uses the standard `datetime` | Removed |
  | `tqdm` | No import (discarded builds) | Removed |
  | `PyJWT` | No import (old GitHub updater) | Removed |
  | `cryptography` | No import, and no installed package requires it. `requests` imports it only when the `ssl` module has no SNI support, inside `try/except ImportError`; Python 3.13 has SNI. The note above about the build is corrected: PyInstaller packed it only because it was installed | Removed |
  | `qt6-applications` | Qt Designer, a development tool | Kept in `requirements-dev.txt` (already moved in LUCK-051) |

  `pycryptodome`, `requests`, `PyQt6`, `pandas`, `polars`, `pyarrow`, `pyodbc` and `PyYAML` are imported directly by `src` and were not changed.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-051-053-052-040-102`):** authorized by the developer ("Sí, autorizo los dos puntos").
  - `requirements.txt`: `regex`, `datetime`, `tqdm`, `PyJWT`, `cryptography` and `openpyxl` removed, with a comment that names them and the reason; `requirements-dev.txt`: `openpyxl>=3.1.5` added for the export tests. Versions unchanged. The developer's `.venv` was not changed (removing a requirement does not uninstall it).
  - `tests/unit/test_requirements.py` (4 new tests): the removed packages are not declared in any file; every runtime dependency is imported by `src` or is one of the two indirect ones with a reason (`numpy`, `xlsxwriter`); those two are still needed (pandas requires numpy; `src` uses the xlsxwriter engine); every third-party import of `tests` is a runtime or development dependency.
- **Completion criteria:**
  - Per-package analysis recorded. ✅ (2026-12-09, table above)
  - After removal, the application starts and CSV/XLSX export works (tests recorded). ✅ (2026-12-09: in the clean environments recorded in LUCK-052, which do not have `regex`, `DateTime`, `tqdm`, `PyJWT` or `cryptography` (`openpyxl` only after the development file), LUCK started on Windows and Linux, and the full suite passed: Windows 745 passed, 1 skipped, including `tests/export` 17 passed; Linux 744 passed, 2 skipped)

#### LUCK-107 — Indirect dependency versions are not pinned
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09: clean installations on Windows and Linux)
- **Registered (2026-12-09):** at the developer's request, after the clean-environment checks of LUCK-052.
- **Problem:** LUCK-052 pinned the packages declared in the requirement files, but not the packages they bring (indirect dependencies). A new environment installs the newest version of each one allowed by its parents, so two installations made on different days may differ, and the build may pack versions never tested.
- **Evidence:** clean environments of LUCK-052 (2026-12-09, Windows and Linux) compared with `.venv`: `python-dateutil` 4.0.0 instead of 2.9.0.post0, `urllib3` 2.8.0 instead of 2.7.0, `PyQt6_sip` 13.13.1 instead of 13.11.1, and newer `certifi`, `idna`, `charset-normalizer` and `tzdata`. All tests passed with the newer versions.
- **Recommended solution:** add a constraints file (for example `constraints.txt`, used with `pip install -r requirements.txt -c constraints.txt`) with the tested versions of the indirect dependencies, generated from a clean environment and kept in step with the requirement files; document how to regenerate it. Decide with the developer which versions to take (the ones in `.venv` or the newer ones tested in the clean environments). **Do not upgrade dependencies without authorization** (CLAUDE.md §3).
- **Dependencies:** depends on LUCK-052. Related to LUCK-102 (the development guide must explain the file) and LUCK-104 (continuous integration).
- **Decision (2026-12-09):** the developer chose the versions of the development environment `.venv` ("Las de mi .venv").
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-000-073-107-091-084`):**
  - New `constraints.txt` with 36 indirect dependencies pinned with `==` to the versions of `.venv` (for example `python-dateutil==2.9.0.post0`, `urllib3==2.7.0`, `PyQt6-sip==13.11.1`), found by walking the requirements of the declared packages with the markers of Windows and Linux; four are only needed on Windows (`colorama`, `pefile`, `pywin32-ctypes`, `tzdata`). A constraint never installs a package by itself.
  - `requirements.txt` applies it with `-c constraints.txt`, so the four requirement files use it with no extra option. `pip install --dry-run -r` of each file in `.venv`: nothing to install or change.
  - `packaging==26.2` declared in `requirements-dev.txt` instead of the constraints file, because the tests import it directly.
  - `docs/DEVELOPMENT.md` explains the file and how to update it.
  - Tests (`tests/unit/test_requirements.py`, 3 new): the runtime file applies the constraints; every constraint is pinned and is not a declared package; every installed indirect dependency of the declared packages is constrained (it fails when a new requirement brings an unlisted package). `tests/unit/test_developmentGuide.py`: the guide names `constraints.txt`.
  - The Linux test environment (WSL) has newer versions of 13 indirect dependencies (installed before this task); every test passes there too.
- **Completion criteria:** a clean installation with the constraints file gets exactly the recorded versions on Windows and Linux; the application starts and the full suite passes there (recorded). ✅ (2026-12-09, downloads authorized by the developer: a new clone of the branch and a new environment from `requirements-dev.txt` on each system, removed afterwards. Windows: 34 distributions installed, every one except pip at the version of the requirement and constraint files, none unpinned; LUCK started from the source (`offscreen`, temporary user folder, still running after 25 s, no ERROR in the debug log); full suite 768 passed, 1 skipped. Linux (WSL2): 32 distributions, every one except pip at the pinned version, none unpinned; LUCK started the same way; 767 passed, 2 skipped.)
- **Linux test environment aligned (2026-12-09, authorized by the developer):** `pip install -r requirements-dev.txt` in `~/Luck/.venv` (WSL) moved 11 of its 13 newer indirect dependencies to the pinned versions; `setuptools` and `tzdata` stay newer because nothing installed there on Linux needs them (PyInstaller is not installed; `tzdata` is only required on Windows). Packages removed from the requirements in LUCK-053 are still installed there, as in `.venv` on Windows: removing a requirement does not uninstall it.

#### LUCK-054 — Undocumented ODBC requirements (Windows and Linux)
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-07, review by the developer in the batch of five tasks)
- **Problem:** LUCK needs an ODBC driver (`version.yaml` requires Cloudera ODBC ≥ 2.6) and a DSN already configured. On Linux, unixODBC, the driver and `odbc.ini` are also needed. None of this is documented. The syntax of the tree and the templates is Impala/Hive. `PRIVACY-POLICY.md` mentions the Windows Registry for DSNs.
- **Evidence:** `src/Settings/version.yaml` (`dependencies`); `src/MyPackages/AsyncConnectionManager.py`; `create_menus.createPMenu` (`pyodbc.dataSources()`, with a guarded exception if it fails); `README.md`; `PRIVACY-POLICY.md`. Source: A1 §4 and §5; A2 §4.
- **Recommended solution:** add a requirements and installation section per platform (README or a document in `docs/`).
- **Dependencies:** related to LUCK-044.
- **Implementation (2026-12-07, branch `docs/LUCK-054-odbc-requirements`, merged into `integration/batch-022-008-054-087-085`):** authorized by the developer as part of a batch of five tasks.
  - New `docs/ODBC_REQUIREMENTS.md`: how LUCK uses ODBC (DSN list from the driver manager, `DSN=<name>` with autocommit, Impala/Hive syntax and the recommended Cloudera ODBC Driver for Impala 2.6 or later), the Windows steps (64-bit driver and administrator, user or system DSN, Registry, MSIX), the Linux steps (unixODBC, the driver package, `DriverManagerEncoding` and `ODBCInstLib` in `cloudera.impalaodbc.ini`, `/etc/odbcinst.ini`, `~/.odbc.ini` or `/etc/odbc.ini` with `chmod 600`, `odbcinst -j` and `-q -s`), the tested configuration and a troubleshooting table.
  - `README.md`: new "Requirements" section with a link to the document.
  - The Linux configuration was taken from the WSL2 test environment (read-only, with the DSN values masked); no credential was read or written.
  - `PRIVACY-POLICY.md` only mentions the Windows Registry; it was not changed and was registered as LUCK-091.
- **Completion criteria:**
  - Linux instructions tested or marked as untested. ✅ (2026-12-07: the document records the configuration tested on 2026-12-05 on Ubuntu 24.04 in WSL2, unixODBC 2.3.12, Cloudera driver 2.9.0.1000, Impala 3.2.0, and marks `.rpm` distributions and native desktops as untested)
  - Document reviewed by the developer. ✅ (2026-12-07)

#### LUCK-100 — The PyInstaller build is not in the repository and no longer matches the resources layout
- **Type:** Confirmed (code review) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED (2026-12-09: Windows build checked by hand in Windows Sandbox; Linux build started automatically in WSL; automated tests on Windows and Linux)
- **Registered (2026-12-09):** at the developer's request, after a review of the packaging scripts kept in a separate repository. The developer asked for their logic to be rewritten with the best practice for each case, not copied, and for only what adds value to come into this repository.
- **Problem:**
  - The build is defined by `.bat` files of another repository. The one used for the published version (`40-Build_ligth.bat`, confirmed by the developer) runs PyInstaller in one-folder mode and then copies `src\Guis`, `src\Settings`, `src\Styles`, `src\i18n` and `src\Update.py` next to the executable. Since LUCK-098 those folders are `src/resources/...`, and `Update.py` no longer exists, so the build would not start: nothing warned about it because the build lives outside this repository.
  - `.gitignore` ignores `*.spec`, so a PyInstaller definition cannot be versioned.
  - PyInstaller 6 puts the data files in `_internal/`, but `Luck.py` takes the parent folder when it detects `_internal`, because the `.bat` files copied the folders next to the executable. The `.spec` and `AppPaths` must agree on where `resources/` is in the packaged build.
  - Other scripts are obsolete: `30-Build.bat` (one-file mode plus copied folders), `50-Build_binary.bat` with `Setup_.py` (Cython compilation) and its list of about 200 `--hidden-import` generated by `50-Import_Searcher.py` (classes, standard modules and leftovers of the old updater such as `jwt`, `Crypto`, `cryptography`, `sparky_bc`), and the PyArmor, Nuitka and Cython scripts of `old/` (PyArmor with an `EXPIRE_DATE`). The root `Luck.py` launcher only served the Cython build.
- **Evidence:** `40-Build_ligth.bat`, `30-Build.bat`, `50-Build_binary.bat`, `50-Import_Searcher.py`, `Setup_.py`, `old/*.bat` of the packaging repository; `.gitignore` (`*.spec`); `src/Luck.py` (`baseDir`, `_internal`); `Luck.py` at the repository root. Source: review of the developer's packaging scripts (`C:\LucknoFunctional`, a separate private repository, read-only), 2026-12-09. The history of both repositories was searched: no private key was ever committed.
- **Decisions of the developer (2026-12-09):** compiling or obfuscating the code (Cython, PyArmor, Nuitka) is discarded: LUCK is GPLv3 and its source is public, so obfuscation protects nothing, complicates the build, and the PyArmor expiry date would stop the program on a date. One-folder mode is kept (it starts faster than one-file mode, which unpacks to the temporary folder on every start, gives fewer antivirus false positives, and the MSIX is already the unit of distribution); UPX stays disabled.
- **Recommended solution:**
  - `packaging/pyinstaller/luck.spec`, versioned, usable on Windows and Linux: the entry script, `src/resources` as data, `collect_submodules('MyPackages')` instead of hand-written hidden imports (hidden imports only for imports that are truly dynamic), the icon, and the version information of the executable read from `version.yaml`.
  - Decide where `resources/` lives in the build (inside `_internal`, found through `sys._MEIPASS`, or next to the executable with `contents_directory`) and make `Luck.py`/`AppPaths` find it in both the source and the frozen cases, with a test.
  - `packaging/build.py` (cross-platform): cleans, runs PyInstaller with the `.spec`, and checks the result (the `resources` tree is complete; the program starts).
  - Measure the effect of `--optimize=2` (it removes docstrings and `assert`) and check the code does not rely on them before keeping it.
  - Remove `*.spec` from `.gitignore` and the entries of the discarded tools (`src_compiled/`, `build_ptgd/`, `release/`, `pyarmor.error.log`, …), and the root `Luck.py` if nothing else uses it.
  - Not brought: the obsolete scripts listed above.
- **Dependencies:** none. LUCK-101, LUCK-103 and LUCK-104 depend on it. It is needed to verify LUCK-067, LUCK-041 and LUCK-080. Related to LUCK-098 and LUCK-047 (resources and fonts in the build) and LUCK-053 (dependencies only used by the discarded builds).
- **Implementation (2026-12-09, branch `feat/LUCK-100-pyinstaller-build`):** authorized by the developer.
  - Where `resources` lives in the build: inside `_internal`, the PyInstaller 6 default, found through `sys._MEIPASS`. `Luck.py` gets the new `resolveBaseDir()`: from the source code it returns the folder of `Luck.py`; in the build, `sys._MEIPASS`. The old rule (take the parent folder when the path ends in `_internal`) is removed; it only served the old scripts, which copied the folders next to the executable. `AppPaths` is unchanged. Putting the files next to the executable (`contents_directory='.'`) was not chosen: it mixes the libraries with the documents of the user.
  - `packaging/pyinstaller/luck.spec`: one-folder build, `console=False`, no UPX, no strip; `src/resources` as data in `_internal/resources`; `collect_submodules('MyPackages')`; one hidden import, `xlsxwriter`, which pandas imports only when it saves an Excel file; the Windows icon (`icons/app/icon0.ico`) and the version resource of the executable built from `version.yaml` (`1.1.0` → `1.1.0.0`, product name "Luck - SQL Studio"); no absolute paths. It excludes the development tools of the environment (Sphinx, Babel, docutils, pytest, Cython, IPython, matplotlib, tkinter): library hooks brought them in, although LUCK never imports them (461 MiB → 411 MiB).
  - `packaging/build.py` (Windows and Linux): cleans `dist/Luck` and `build/luck`, runs PyInstaller with the spec, copies `LICENSE`, `README.md`, `TRADEMARK.md` and `PRIVACY-POLICY.md` next to the executable (as `40-Build_ligth.bat` did), and checks that the executable, every file of `resources` (in `_internal/resources`) and the documents are there. `--smoke-test` starts the build with a temporary user folder and the Qt `offscreen` platform, and checks it is still running after 20 s and its debug log has no error; the user's own settings are never touched.
  - `--optimize=2` is kept (the default of `build.py`): it saves 2.6 MiB (408.3 MiB against 410.9 MiB) and the build takes the same time. The source code of LUCK has no `assert` and does not read `__doc__`. Under `python -OO`, LUCK started from the source code with an empty user folder ran without errors in its log, and the CSV export (polars) and the Excel export (pandas + xlsxwriter) worked.
  - `.gitignore`: `*.spec`, `msix/` (it would also hide the MSIX template of LUCK-101), `src_compiled/`, `build_ptgd/`, `release/` and `pyarmor.error.log` removed. The root `Luck.py` (launcher of the Cython build) removed; nothing referred to it.
  - Tests: `tests/unit/test_packaging.py` (19 tests): the application folder from the source code and in the frozen layout; that the build puts `resources` where the application looks for it; the version read from `version.yaml` and its Windows form, with invalid versions rejected; the check of a build folder, including the layout of the old scripts (resources next to the executable), which it rejects.
  - **Windows: the build cannot be started on the development machine.** Smart App Control is enforced there (`VerifiedAndReputablePolicyState = 1`) and blocks the unsigned, new `Luck.exe` (Code Integrity events 3033, 3077 and 3118, "Una directiva de Control de aplicaciones bloqueó este archivo"). Windows Sandbox inherits the policy and blocked it too. The build was checked in Windows Sandbox after turning Smart App Control off inside the disposable sandbox only (registry value set to 0 and `CiTool --refresh`, no restart needed); the developer's machine was not changed. The packaged MSIX of the Store is signed by Microsoft and is not affected.
  - **Linux:** PyInstaller 6.20.0 and pyinstaller-hooks-contrib 2026.5 (the Windows versions) installed in the WSL environment with the developer's authorization. PyInstaller warns that `libatomic.so.1`, needed only by the Qt PDF module, is missing; LUCK does not use that module. The Linux build uses symbolic links for some libraries; `build.py` no longer counts them twice in the size it shows (609 MiB on disk).
  - **Correction (2026-12-09, branch `fix/LUCK-100-runtime-optimize`):** a comparison with the spec that `40-Build_ligth.bat` generates showed that the interpreter of the build ran without optimization (`sys.flags.optimize == 0`) although its bytecode was optimized: PyInstaller adds the interpreter options `O` (as `python -O`/`-OO`) only for `--optimize` given on its command line, not for the `optimize` of a spec file. `build.py` gets `interpreterOptions(optimize)`, one `O` option per level, and the spec passes it to the executable; the built `PKG-00.toc` holds two `O` options at level 2, as the build of `40-Build_ligth.bat` does. The other differences with that spec favor this one (resources inside the spec and checked, development tools excluded, version resource, paths from the spec, Linux) or have no effect (macOS-only options, default values). The `xlsxwriter` hidden import turned out redundant today (the build of the `.bat` includes it without declaring it); it is kept as a guard because pandas loads it dynamically. The `Luck.spec` that the `.bat` leaves at the repository root was deleted at the developer's request; the build of the repository is `python packaging/build.py`.
- **Completion criteria:**
  - The build is defined only by files of this repository, with no absolute paths of a machine. ✅ (2026-12-09: `packaging/pyinstaller/luck.spec` and `packaging/build.py`; built on Windows with `--optimize` 0 and 2, `checkBuild` without problems)
  - Test that the resources folder is found in the source and in the frozen layout. ✅ (2026-12-09: `tests/unit/test_packaging.py`, 19 passed)
  - Windows build: it starts from an empty user folder and shows the icons, styles and bundled fonts. ✅ (2026-12-09: Windows Sandbox with the build folder mapped read-only, an empty user folder and no network; the developer checked by hand that LUCK opens, with its icons, theme and bundled fonts)
  - Linux build (WSL): same check, or recorded as pending if a library of the system is missing. ✅ (2026-12-09: `build.py --smoke-test` in WSL: build complete, LUCK started with a temporary user folder and the `offscreen` platform, still running after 20 s, no error in its log; no visual check)
  - Full suite on Windows and Linux. ✅ (2026-12-09: Windows 721 passed, 1 skipped; Linux 720 passed, 2 skipped)

#### LUCK-101 — MSIX package and its local test installation built by hand and with an unsafe test certificate
- **Type:** Confirmed (code review) · **Priority:** 🟡 P2 (lowered from P1 on 2026-12-09: the Store is now a secondary channel; the main one is the portable zip of LUCK-106) · **Status:** ⬜ PENDING
- **Registered (2026-12-09):** at the developer's request, grouping the MSIX build and its local test installation in one task.
- **Problem:**
  - `60-Build_Microsoft.bat` writes `AppxManifest.xml` with one `echo` per line; the version (`1.1.0.0`) is typed by hand and differs from the last release tag (`v1.1.0.2`); the logos are resized when packaging, and `StoreLogo.png` is the whole icon instead of 50×50; `MaxVersionTested` is Windows 10 2004 (`10.0.19041.0`); the manifest declares a `windows.fullTrustProcess` extension that a desktop application does not need; the path of the Windows SDK is fixed; the final message says "MSIXBUNDLE" but a `.msix` is built.
  - `70`/`71-Probar_Build_Microsoft*.bat` create a self-signed certificate with the Store publisher name and import it into the **trusted root** store (`CurrentUser\Root` or `LocalMachine\Root`), where it stays: whoever holds its key could sign software that the machine trusts. When signing fails, the script goes on. The WACK report folder is defined but the certification kit is never run.
- **Evidence:** `60-Build_Microsoft.bat`, `70-Probar_Build_Microsoft_v1.bat`, `71-Probar_Build_Microsoft_v2.bat`, `Notas.txt`, `Modo para desarrolladores.txt` of the packaging repository. Source: review of the developer's packaging scripts (`C:\LucknoFunctional`, a separate private repository, read-only), 2026-12-09.
- **Recommended solution:**
  - `packaging/windows/msix/AppxManifest.xml` as a versioned template (identity, display name, languages en-US and es-CO, capabilities), with an up-to-date `MaxVersionTested` and without the unneeded extension. The Store identity and publisher are public values and can be versioned.
  - The logos in every size the Store asks for (including scale and target-size variants), generated once and versioned.
  - `packaging/windows/build_msix.ps1`: takes the PyInstaller build of LUCK-100, fills the version from `version.yaml` (`x.y.z.0`, as the Store requires), finds the installed Windows SDK, packs with `makeappx` and stops on any error; optionally runs the Windows App Certification Kit.
  - `packaging/windows/test_msix.ps1` with an install step and a clean-up step: a test certificate whose public part goes only to `LocalMachine\TrustedPeople` (enough to install an MSIX; this step needs an administrator and is done by the developer), never to `Root`; the private key stays in the user's store; an optional test identity different from the Store one; the clean-up uninstalls the package and removes the certificate. It also shows where the packaged application keeps the user data.
  - The Store signs the published package, so no signing certificate is needed for publishing.
- **Dependencies:** depends on LUCK-100. Needed to verify LUCK-067, LUCK-041 and LUCK-080.
- **Completion criteria:**
  - The MSIX is built only from files of this repository, with the version of `version.yaml`.
  - The package installs with the test certificate, LUCK starts from it, and the clean-up leaves no package or certificate behind (manual check recorded).
  - Where the packaged application writes the user data, and that the installation folder is read-only, recorded.
  - The certification kit report, if it is run, recorded.

#### LUCK-102 — No development guide: environment, run, Qt Designer, tests, documentation and build
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-09: guide followed from scratch on Windows and Linux (WSL); approved by the developer)
- **Registered (2026-12-09):** at the developer's request, from the review of the packaging scripts.
- **Problem:** how to prepare and use the development environment is only in `.bat` files of another repository, and only for Windows: `01-Luck.bat` (run), `02-Open Designer.bat` (Qt Designer of `qt6-applications`), `10-Install env.bat` (a fixed path to Python 3.13; it removes `.venv` without asking and installs `virtualenv` in the global Python, although `python -m venv` is built in), `20-Install requirements.bat` and `80-Build_documentation.bat` (it runs `sphinx-apidoc`, which overwrites the `.rst` files kept in this repository).
- **Evidence:** the scripts cited. Source: review of the developer's packaging scripts (`C:\LucknoFunctional`, a separate private repository, read-only), 2026-12-09.
- **Recommended solution:** a `docs/DEVELOPMENT.md` for Windows and Linux: create the environment (`py -3.13 -m venv .venv` or `python3.13 -m venv .venv`), install the dependencies, run LUCK, open Qt Designer, run the tests, build the documentation with `python -m sphinx -W -b html docs/source <folder>` (no `apidoc`), and build the packages (LUCK-100, LUCK-101). No scripts are brought for these steps.
- **Dependencies:** none; it is updated when LUCK-051/LUCK-052 change the requirement files. Related to LUCK-100 and LUCK-101.
- **Implementation (2026-12-09, batch branch `feat/batch-LUCK-051-053-052-040-102`):** authorized by the developer ("Sí, empieza LUCK-102").
  - New `docs/DEVELOPMENT.md`, for Windows and Linux: prerequisites (Python 3.13.12 with the `py` launcher, or `python3.13` from uv or another source; on Linux `unixodbc`, `libxcb-cursor0`, `libxkbcommon-x11-0` and `libegl1`); the virtual environment with `python -m venv` (no global `virtualenv`, an existing `.venv` is never deleted by the guide); the four requirement files of LUCK-051 and the pinned versions of LUCK-052; running LUCK and its options (`--debug`, `--silent`, `--path`, `--params`), the user folder and how to use an empty one; Qt Designer of `qt6-applications` (the `.ui` files are loaded at startup, no conversion step); the tests (details in `tests/README.md`); the documentation with `python -m sphinx -W -b html docs/source docs/build/html`, without `sphinx-apidoc`; the packages with `packaging/build.py` and its options, what is not available yet (LUCK-101, LUCK-103, LUCK-106); testing an unsigned Windows build in Windows Sandbox, with Smart App Control turned off only inside the sandbox (LUCK-105); the checks before committing.
  - `README.md`: new "Development" section with a link to the guide.
  - New `tests/unit/test_developmentGuide.py` (15 tests): the README links to the guide; every relative link of the guide exists; the guide names every requirement file and the paths it uses; the options documented for `packaging/build.py` and `src/Luck.py` are exactly the ones they declare; no command of the guide runs `sphinx-apidoc`.
  - The `.bat` files of the separate repository are not brought or changed.
- **Completion criteria:**
  - The guide followed from scratch on Windows and on Linux (WSL), with the result recorded. ✅ (2026-12-09, downloads authorized by the developer; a new clone of the branch and a new environment on each system, removed afterwards; the developer's `.venv` and `~/Luck` were not used):
    - Windows: `py -3.13 -m venv .venv` (Python 3.13.12); `requirements-dev.txt` installed; `python -m pytest` 760 passed, 1 skipped; `requirements-docs.txt` and `python -m sphinx -W -b html docs/source docs/build/html`: no warnings; `requirements-build.txt` and `python packaging/build.py --smoke-test`: build of 398.3 MiB, "The build is complete and the application starts" (Smart App Control let this build run); LUCK and Qt Designer (with `MainWindow.ui`) opened from the new environment and checked by the developer.
    - Linux (WSL2 Ubuntu 24.04, system packages of the guide already installed): `python3.13` is not on the `PATH` of a non-login shell, so the guide's alternative `~/.local/bin/python3.13 -m venv .venv` was used; `requirements-dev.txt` installed; 759 passed, 2 skipped; Designer at the path of the guide; Sphinx with `-W`: no warnings (first Sphinx run on Linux); build of 590.5 MiB, starts; LUCK and Qt Designer (X11 through WSLg) opened and checked by the developer. Designer printed that it cannot create an OpenGL context under WSLg, with no effect on the form.
    - Both LUCK windows closed with "Luck ended well". The Git status of the clones stayed clean (`docs/build`, `build` and `dist` are ignored).
  - Reviewed by the developer. ✅ (2026-12-09: "Todo se ve bien, apruebo la guía")

#### LUCK-103 — No distribution format for Linux
- **Type:** Decision · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Linux in WSL; the menu entry on a Linux desktop not checked, by decision of the developer)
- **Registered (2026-12-09):** at the developer's request. LUCK supports Linux, but the packaging scripts only build for Windows.
- **Problem:** a Linux user can only run LUCK from the source code.
- **Recommended solution:** choose a format: the PyInstaller folder of LUCK-100 in a `.tar.gz` with a `.desktop` file and the icon (simplest), an AppImage (one file, no installation), or a Flatpak (sandboxed, store; the ODBC drivers of the system must be reachable). The ODBC requirements of LUCK-054 apply to all of them.
- **Dependencies:** depends on LUCK-100. Related to LUCK-054.
- **Decision of the developer (2026-12-10):** the PyInstaller folder of LUCK-100 in a `.tar.gz`, with a `.desktop` file, the icon and an optional script that adds the menu entry for the user; the ODBC driver manager and drivers of the system are used.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-011-019-103-104`):**
  - New `packaging/linux/luck.desktop.in`: menu entry template (`Name=Luck - SQL Studio`, categories `Development;Database;`, `StartupWMClass=Luck`); `Exec` and `Icon` hold `@APPDIR@`, replaced by the script.
  - New `packaging/linux/install-desktop-entry.sh` (POSIX `sh`): writes `luck.desktop` in the `applications` folder of `XDG_DATA_HOME` (default `~/.local/share`) with the absolute path of the extracted folder; `--uninstall` removes it; it rejects unknown options and folder paths with characters that a `.desktop` `Exec` key cannot hold unescaped (`"`, `` ` ``, `$`, `\`); it runs `update-desktop-database` only when it exists. No administrator rights.
  - `packaging/build.py`: new `--package` option, Linux only (on Windows it is an argument error: the Windows package is LUCK-106). After the build and its checks, `packageLinux` copies the template, the script (Unix line ends, mode 755) and the icon (`icons/app/icon.png` as `luck.png`) next to the executable and writes `dist/Luck-<version>-linux-<machine>.tar.gz`, with one top folder `Luck`, empty owners, symbolic links kept, and the executable and the script with mode 755 whatever system builds it. `checkLinuxPackage` checks the archive: no entry outside `Luck`, the executable, the desktop files, the icon and the documents present, the executable and the script executable.
  - `docs/DEVELOPMENT.md`: the option and a "Linux package" section (extract, run, menu entry, removal, system ODBC).
  - Tests: `tests/unit/test_packaging.py`, 11 new tests: the template, the icon, the package name, a package built from a fake build folder (layout, modes, owners, line ends), the check of a broken archive; on Linux only, the script run on an extracted package in a folder with spaces and `&` (entry written with the absolute path, removal, unknown option, rejected path).
- **Completion criteria:**
  - Format chosen by the developer. ✅ (2026-12-10: `.tar.gz` + `.desktop`)
  - The package starts on Linux (WSL) from an empty user folder and connects through ODBC. Automated part ✅ (2026-12-10: `build.py --package` in WSL, 197 MiB archive, check without problems; the archive extracted in a temporary folder, the script installed the entry in a temporary `XDG_DATA_HOME`, and `smokeTest` of the extracted folder passed: started with an empty user folder and the `offscreen` platform, still running after 20 s, no error in its log, including its startup connection through the unixODBC of the system). The default DSN `dsn_impala` did not answer on Windows or WSL that day (Cloudera error 1110, the test VM), so the check ran with a temporary `ODBCINI` where `dsn_impala` pointed to the SQLite test database of `LUCK_TEST`; nothing of the developer's ODBC settings was changed. Manual check ✅ (2026-12-10, after the rebase on `dev_1.2.0`): the package built again in WSL (`build.py --smoke-test --package`, `Luck-1.1.0-linux-x86_64.tar.gz`, 197.7 MiB, start check passed), extracted in a temporary folder; `install-desktop-entry.sh` wrote the entry in a temporary `XDG_DATA_HOME` (its `Exec` is the extracted executable, its `Icon` exists) and `--uninstall` removed it; LUCK started with the `Exec` command of the entry and the developer ran a query against `LUCK_TEST` in its window: "Todo funcionó en Linux". Not checked: the entry in the menu of a Linux desktop, because WSL has none (`desktop-file-validate` is not installed there either); the developer marked the task as verified with that limitation ("márcalas como verificadas"). The temporary folders and the build were removed afterwards.
  - Full suite on Windows and Linux. ✅ (2026-12-10: Windows 1041 passed, 5 skipped; Linux 1044 passed, 2 skipped)

#### LUCK-104 — No continuous integration: tests and packages are only built by hand
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, runs on GitHub after the integration of version 1.2.0 into `main`)
- **Registered (2026-12-09):** at the developer's request, from the review of the packaging scripts.
- **Problem:** the tests and the packages only run on the developer's machine; a change that breaks the build (as LUCK-098 did for the packaging scripts) is not noticed.
- **Recommended solution:** GitHub Actions: the test suite on Windows and Linux for every push and pull request, and the build of the packages (LUCK-100, LUCK-101, and LUCK-103 when it exists) as artifacts when a version tag is created. No secrets are needed for this: the Store signs the published package.
- **Dependencies:** depends on LUCK-100; works best with pinned versions (LUCK-052).
- **Update (2026-12-09):** the main package is now the signed portable zip (LUCK-105, LUCK-106), so the workflow builds it first and the MSIX (LUCK-101) when it exists; it no longer depends on LUCK-101. With SignPath (LUCK-105), the signing itself runs in this workflow.
- **Completion criteria:** a workflow run recorded with the suite passing on both systems and the packages built.
- **Decision of the developer (2026-12-10):** the suite on Windows and Linux for every push and pull request; on a version tag (`v*`), the unsigned packages (the Windows folder and the Linux package of LUCK-103) as artifacts. Signing is added when LUCK-105 resumes (on hold until the developer has the certificate).
- **Implementation (2026-12-10, branch `feat/batch-LUCK-011-019-103-104`):**
  - New `.github/workflows/ci.yml`. Job `tests`: `windows-latest` and `ubuntu-24.04`, Python 3.13.12 (`actions/setup-python`, pip cache keyed by the requirement files), on Linux unixODBC and the Qt libraries of the `offscreen` platform (`tests/README.md`), `pip install -r requirements-dev.txt` and `python -m pytest -q`. Job `packages`: only for a `v*` tag or a manual run (`workflow_dispatch`, available once the workflow is on the default branch), after `tests`, on both systems with `requirements-build.txt`; Linux: `build.py --smoke-test --package` with a temporary `ODBCINI` where the default DSN `dsn_impala` is an empty SQLite database (`libsqliteodbc`), so the start check also covers the ODBC connection; Windows: `build.py` with its file-by-file check only (the runner has no ODBC driver for a test database, and LUCK logs an error when its default DSN fails). Artifacts: `Luck-linux-x86_64` (the `.tar.gz`) and `Luck-windows-x64-unsigned` (`dist/Luck`); nothing is published.
  - Security: `permissions: contents: read`, no secret, the actions pinned to the commit of their release (`checkout` v7.0.1, `setup-python` v7.1.0, `upload-artifact` v7.0.2), `concurrency` cancels older runs of the same ref.
  - `docs/DEVELOPMENT.md`: "Continuous integration (GitHub Actions)" section, and the check of the workflow after a push in "Before committing".
  - Tests: new `tests/unit/test_ciWorkflow.py` (10 tests): triggers, both systems, the Python version of the guide, the packages only for tags or by hand and after the tests, the build options and requirement files it names exist, no secret, read-only permissions, actions pinned to a commit.
  - Checked in WSL: the start check of the Linux build passes with the default DSN mapped to an empty SQLite database, as the workflow does (LUCK connected and created the database file).
  - The workflow was not run on GitHub: it needs a push of the branch, and a `v*` tag or the default branch for the packages. Not checked with `actionlint` (not installed; no new dependency).
- **Completion criteria status:** a workflow run with the suite passing on both systems ✅ (every push of the release branch since 2026-12-10, the Pull Request #7 and `main` at `534ec15`, 2026-12-11). The packages built by the workflow ✅ (2026-12-11: tag `v1.2.0`, run 48857555015: the jobs Tests and Package on `windows-latest` and `ubuntu-24.04` passed; artifacts `Luck-windows-x64-unsigned`, 140.5 MiB, and `Luck-linux-x86_64`, 204.5 MiB). Full local suite: ✅ (2026-12-10: Windows 1051 passed, 5 skipped; Linux 1054 passed, 2 skipped).

#### LUCK-105 — The Windows build is not code-signed: Smart App Control and corporate policies block it
- **Type:** Confirmed (test) · **Priority:** 🟠 P1 · **Status:** ⬜ PENDING
- **Registered (2026-12-09):** at the developer's request, after the verification of LUCK-100. The developer stated that the main distribution channel is now the build outside the Microsoft Store, because of the corporate limitations of the Store; the Store stays as a secondary channel.
- **Problem:** Smart App Control (Windows 11) checks every executable and library (`.exe`, `.dll`, `.pyd`) when it is loaded, and lets it run only if Microsoft's cloud service knows it as safe or if it is signed with a certificate of an authority of the Microsoft Trusted Root Program; a self-signed certificate is not accepted. A new build has no reputation, so an unsigned LUCK is blocked on every machine where Smart App Control is enforced, as it was on the developer's machine and in Windows Sandbox. Corporate machines often have AppLocker or WDAC policies that also only accept signed software, and SmartScreen warns about unsigned downloads. The Store version is not affected: Microsoft signs the package.
- **Evidence:** LUCK-100 verification (2026-12-09): Code Integrity events 3033, 3077 and 3118 for `dist\Luck\Luck.exe`, "Una directiva de Control de aplicaciones bloqueó este archivo", on the developer's machine and in Windows Sandbox. `Get-AuthenticodeSignature` over the Windows build: 245 `.exe`/`.dll`/`.pyd` files, 99 already signed by their makers (Microsoft 51, Python Software Foundation 25, The Qt Company 23) and 146 not signed (`Luck.exe` and libraries of PyQt6, polars, pyarrow, numpy, pandas and others).
- **Recommended solution:**
  - Choose the signing provider (decision of the developer, after checking current prices and conditions): SignPath Foundation (free for open-source projects, signs builds made in CI) or a certificate for open-source developers such as Certum Open Source Code Signing (the key on a token or HSM, as every code-signing certificate requires since 2023). Azure Trusted Signing may not accept individual developers outside the USA and Canada.
  - Add a signing step to `packaging/build.py` after PyInstaller: sign with `signtool` every `.exe`, `.dll` and `.pyd` of the build that has no valid signature, with SHA-256 and an RFC 3161 timestamp (so the signature stays valid after the certificate expires); files already signed by their makers are left as they are. No key or password in the repository.
  - Check the result: every binary with a valid signature (`Get-AuthenticodeSignature`).
- **Dependencies:** depends on LUCK-100 ✅. LUCK-106 depends on it. Related to LUCK-104 (signing in CI) and LUCK-101 (the Store signs the MSIX itself).
- **Completion criteria:**
  - Signing provider chosen by the developer and recorded.
  - Every `.exe`, `.dll` and `.pyd` of the build has a valid, timestamped signature (check recorded).
  - The signed build starts on a machine, or in Windows Sandbox, with Smart App Control enforced (manual check recorded).

#### LUCK-106 — No portable zip package for Windows, the main distribution channel
- **Type:** Improvement · **Priority:** 🟠 P1 · **Status:** ⬜ PENDING
- **Registered (2026-12-09):** at the developer's request. The developer chose a portable zip as the format of the Windows build outside the Store (instead of an installer or a sideloaded MSIX).
- **Problem:** LUCK-100 leaves the build in `dist/Luck`, but there is no package to publish: no zip, no version in its name and no checksum.
- **Evidence:** `packaging/build.py` (output folder `dist/Luck`); `src/resources/settings/version.yaml` (empty `checksum` key).
- **Recommended solution:**
  - A step of `packaging/build.py` (after the signing of LUCK-105) that compresses the `Luck` folder into `dist/Luck-<version>-windows-x64.zip` and writes its SHA-256 next to it, to publish with each release.
  - Notes for the user (README or release notes): extract the zip to any folder (no administrator rights needed; the program folder may be read-only, because the user data is kept in `%LOCALAPPDATA%\Luck`); update by replacing the folder; SmartScreen may warn until the certificate gains reputation.
  - Checked facts: the longest path inside the build is 94 characters, far from the 260-character limit of Windows.
  - Not part of this task: an installer, and how the updater of LUCK points to the zip (related to LUCK-041).
- **Dependencies:** depends on LUCK-100 ✅ and LUCK-105. Related to LUCK-041 and LUCK-104.
- **Completion criteria:**
  - The zip and its SHA-256 are produced by `build.py` with the version of `version.yaml`.
  - The zip, downloaded or copied with the mark of the web, extracted in Windows Sandbox with Smart App Control enforced: LUCK starts from an empty user folder (manual check recorded).

#### LUCK-152 — The GitHub release of a version is made by hand from the artifacts of its workflow run
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟨 IMPLEMENTED (2026-12-11; verified with the tag of the next version)
- **Registered (2026-12-11):** at the developer's request, after the integration of version 1.2.0 ("se puede crear un action que crear el Release v1.2.0?").
- **Problem:** for a version tag, the CI workflow (LUCK-104) builds the packages but only keeps them as artifacts of the run. The GitHub release, where the installation page of the wiki sends users and where the update check of LUCK (`Updater.py`, `releases/latest`) looks for new versions, is made by hand: download both artifacts, compress the Windows folder, upload the files and write the notes. A step can be forgotten, or a file of another run attached.
- **Evidence:** `.github/workflows/ci.yml` (job `packages`, "nothing is published"); version 1.2.0: the tag `v1.2.0` built its packages in run 48857555015, and its release is made by hand.
- **Recommended solution:**
  - A `release` job in `ci.yml`, only for `v*` tags and after `packages`: it downloads both artifacts of the same run, checks that the tag is the version of `version.yaml`, compresses the Windows folder into `Luck-<version>-windows-x64-unsigned.zip` (with a `Luck` folder inside, like the Linux package), writes `SHA256SUMS.txt`, and creates the release as a **draft** with `gh release create`, its notes read from `docs/releases/<version>.md`.
  - The release stays a draft: the developer reviews it and publishes it. Drafts are not visible to the update check.
  - Only this job gets `contents: write`; the rest of the workflow keeps `contents: read`. No secret: the token of the run (`github.token`). The download action pinned to the commit of its release.
  - Not part of this task: signing (LUCK-105), the zip of `build.py` (LUCK-106: when it exists, the job attaches it instead of compressing the folder), the MSIX (LUCK-101).
  - Version 1.2.0: its tag already exists and tags are never moved, so its release is made by hand by the developer.
- **Dependencies:** depends on LUCK-104 ✅. Related to LUCK-105 and LUCK-106.
- **Completion criteria:**
  - The unit tests of the workflow pass on Windows and Linux.
  - The tag of the next version creates a draft release with the Windows zip, the Linux package, `SHA256SUMS.txt` and the notes of that version (run recorded).
  - The downloaded zip and package start, and their checksums match (manual check recorded).
- **Implementation (2026-12-11, branch `feat/LUCK-152-draft-release`):** the recommended solution, approved by the developer ("si apruebo las recomendaciones"); the release of 1.2.0 is made by hand by the developer.
  - `.github/workflows/ci.yml`: new job `release` (`ubuntu-24.04`), only for `v*` tags, after `packages`, with `permissions: contents: write`. It downloads both artifacts (`actions/download-artifact` v8.0.2, pinned to its commit), stops if the tag is not the version of `version.yaml` or if `docs/releases/<version>.md` is missing, compresses the Windows folder into `Luck-<version>-windows-x64-unsigned.zip` with a `Luck` folder inside, copies the Linux package, writes `SHA256SUMS.txt`, and runs `gh release create <tag> --draft --verify-tag` with the notes file, using the token of the run (`github.token`). The header of the workflow describes it.
  - `docs/releases/1.2.0.md`: the notes of version 1.2.0, the ones of its release made by hand; the first file of the folder.
  - `tests/unit/test_ciWorkflow.py` (13 tests, 3 new): only the release job may write, only a version tag drafts it and after the packages, it attaches the artifacts of the packages job and checks `version.yaml`, and the notes of the version of `version.yaml` exist (so a missing notes file fails the suite before the tag).
  - Documentation: `docs/DEVELOPMENT.md` (continuous integration section), `CLAUDE.md` (integration flow: notes before the Pull Request, the draft after the tag; `docs/releases/` in the list of documentation; the update check compares with the latest published release, not with the tags), and the installation pages of the wiki (EN and ES: the zip creates a `Luck` folder).
  - Checked in WSL with simulated artifacts (no release created): with the tag `v1.2.0`, the step wrote the zip (with `Luck/Luck.exe` and `Luck/_internal`), the Linux package and `SHA256SUMS.txt`; with `v1.3.0` it stopped with the error that the tag is not the version of `version.yaml`. `zip` is not installed in WSL, so a stand-in was used there; the runner image of GitHub includes it. The job itself has not run on GitHub: it needs the next version tag.
  - Full suite: Windows 1615 passed, 5 skipped; Linux (WSL) 1618 passed, 2 skipped.

#### LUCK-178 — Excel exports go through pandas, which also makes pandas and pyarrow load at start
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟨 IMPLEMENTED (2026-12-14: tests, measurements and full suite on Windows and Linux; the manual check on the Windows package is pending)
- **Registered (2026-12-13):** audit A3 §4 H5; phase C.
- **Problem:** the Excel export converts the frame with `to_pandas()` before `to_excel(engine='xlsxwriter')`, a second full copy of the data. To avoid the native crash of LUCK-067, `Luck.py` imports `pyarrow` and `pandas` before the window, which adds to the start time and to the package size. Polars can write Excel itself with xlsxwriter (`write_excel`), without pandas.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:1673-1674`; `src/Luck.py:34-38`; `requirements.txt` (pandas, pyarrow, numpy).
- **Recommended solution:** to verify first: export with `write_excel` (formats, dates, large numbers, the row limit), then test on Windows whether the crash of LUCK-067 can still happen, and measure the start time (`python -X importtime`) and the package size. Only if everything holds: remove the early imports and, if nothing else uses them, the dependencies (with the developer's authorization, CLAUDE.md section 3).
- **Dependencies:** related to LUCK-067 and LUCK-160.
- **Completion criteria:** the export tests (read back with openpyxl) pass with `write_excel`; manual check on the Windows package that saving to Excel does not close LUCK (recorded); measurements recorded.
- **Result (2026-12-14, branch `perf/LUCK-178-excel-without-pandas`; dependencies removed with the developer's authorization of 2026-12-14):**
  - **Verification of `write_excel`:** it keeps the values but always writes an Excel table (banded style and filter buttons), changes the formats (thousands separators, negative numbers in red, floats shown with 3 decimals) and fails with binary columns; 100k × 20: 14.5 s and 526 MB of extra peak memory, against 27.9 s and 337 MB through pandas. Writing with xlsxwriter itself in `constant_memory` mode took 12.6 s and 3 MB. The latter was chosen: same sheet as before (header in bold with a border, no table), less memory, no pandas.
  - **Defects of the previous export found on the way:** a text that starts with `=` was written as a formula (formula injection: a value from the database such as `=HYPERLINK(...)` became an active formula), and a result with an `Int128` column (integers beyond Int64, kept since LUCK-176) failed with `ArrowInvalid`.
  - **Change:** `ResultExport.writeExcel` and `excelColumnWriter`: rows written one by one in constant memory; numbers, booleans, dates (`yyyy-mm-dd`), date-times, times and durations by their type; texts always as texts (`strings_to_formulas`, `strings_to_urls` and `strings_to_numbers` off); NaN and null as empty cells, infinities as the text `inf`; time zones removed; other types (binary, lists) as their text. `Luck.py` no longer imports `pyarrow` and `pandas`; `pandas`, `pyarrow` and `numpy` leave `requirements.txt`, and their own dependencies (`python-dateutil`, `six`, `tzdata`) leave `constraints.txt`; `luck.spec` excludes the three libraries, which the hooks of PyInstaller bundled whenever they were installed. Tests: 6 new tests in `tests/unit/test_resultExport.py` (4 fail with the previous code), `test_startupImports.py` and `test_requirements.py` rewritten, a test of the spec in `test_packaging.py`; wiki pages "Results" (EN/ES): types and texts in Excel.
  - **Measurements:** 1M × 20 to Excel: 130 s and about 50 MB of extra memory (baseline through pandas: 261 s and about 2.6 GB). Real window, "save as" Excel in the background: 100k rows 12.0 s with a longest pause of the interface of 34 ms (before: 31.9 s, 160 ms); 990k rows 118.5 s, 33 ms (before: 265.3 s, 1247 ms). Linux, `performanceBaseline.py --only export --quick` (100k × 20): 9.0 s. Start: importing pyarrow and pandas cost 0.52 to 0.55 s (warm cache, Windows), no longer paid. Package: Windows folder 413 → 288 MiB (284.8 MiB in a second build); Linux folder 604.0 → 397.7 MiB, `.tar.gz` 197.7 → 129.8 MiB.
  - **Tests run:** full suite: Windows 1831 passed, 14 skipped; Linux (WSL) 1834 passed, 11 skipped; Linux in a clean environment created only from the requirement files (without pandas, pyarrow and numpy): 1829 passed, 15 skipped (the 4 extra skips need the documentation packages). Linux package built and started (`build.py --smoke-test --package`).
  - **Pending:** the manual check on the Windows package that saving to Excel does not close LUCK. The Windows package builds, but Smart App Control blocked the unsigned executable in two of three builds on this machine, so the check was not run; the cause of the old crash (pyarrow loaded inside the running application) no longer exists, since pyarrow is neither imported nor bundled.

#### LUCK-205 — The CI workflow runs for every push to any branch, and twice while a pull request is open
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟨 IMPLEMENTED (2026-12-13; verified with the first pull request into `main`)
- **Registered (2026-12-13):** at the developer's request ("Quisiera que estos se activaran en github solo cuando hay afectacion en el main").
- **Problem:** the test suite of `.github/workflows/ci.yml` runs for every push to any branch (`branches: ['**']`) and for every pull request. Task branches are local, so in practice it runs for each push to the release and hotfix branches, and twice for the same commit while their pull request into `main` is open (once for the push, once for the pull request). The other workflows (`docs.yml`, `wiki.yml`) already run only for `main`.
- **Evidence:** `.github/workflows/ci.yml` (`on:`); `tests/unit/test_ciWorkflow.py` (`branches == ['**']`); `docs/DEVELOPMENT.md` (continuous integration, "for every push and pull request").
- **Recommended solution (approved by the developer, "si"):**
  - The suite runs for a pull request into `main` (the check before merging) and for a push to `main` (the commit merged), and by hand from the Actions tab on any branch. Pushes to the release and hotfix branches do not run it. Not only on the push to `main`: with squash merges, the tests would run after the change is merged.
  - Unchanged: the packages and the draft release for version tags `v*` (tags are on `main`) or by hand; `docs.yml` and `wiki.yml`.
  - Before the pull request, a branch can be checked with a manual run, or with a pull request opened as a draft.
- **Dependencies:** none. Related to LUCK-104 and LUCK-152.
- **Completion criteria:**
  - `tests/unit/test_ciWorkflow.py` checks the triggers and passes on Windows and Linux; the full suite passes. ✅ (2026-12-13, see below)
  - On GitHub: a push to `release/1.3.0` starts no CI run; the pull request into `main` starts one run per push; the merge into `main` starts one run (runs recorded).
- **Implementation (2026-12-13, branch `chore/LUCK-205-ci-main-only`):**
  - `.github/workflows/ci.yml`: `push: branches: [main]` (tags `v*` unchanged), `pull_request: branches: [main]`, `workflow_dispatch` unchanged; the header describes it.
  - `tests/unit/test_ciWorkflow.py`: `testTheSuiteRunsOnlyForMainOrByHand` replaces `testTheSuiteRunsForEveryPushAndPullRequest`: push and pull request only for `main`, a manual run allowed, no other trigger.
  - `docs/DEVELOPMENT.md`: continuous integration (when the suite runs, how to check a branch before its pull request) and section 9 (check the CI on the pull request before merging it).
  - Tests (2026-12-13): `tests/unit/test_ciWorkflow.py` 13 passed; full suite: Windows 1615 passed, 5 skipped; Linux (WSL) 1618 passed, 2 skipped. The runs on GitHub are pending.

---

### 3.12 Documentation

#### LUCK-123 — No wiki: structure, languages and publishing of the GitHub wiki
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, runs on GitHub after the integration of version 1.2.0 into `main`)
- **Registered (2026-12-10):** at the developer's request: document LUCK in the GitHub wiki, in Spanish and English, for users and for other developers.
- **Problem:** the GitHub wiki of the repository only has its default home page ("Welcome to the Luck wiki!"). The documentation is the README, `docs/DEVELOPMENT.md` (development setup), `docs/ODBC_REQUIREMENTS.md`, `tests/README.md` and the Sphinx reference; there is no user documentation.
- **Developer decisions (2026-12-10):**
  - The pages live in the repository, in `docs/wiki`, reviewed and tested as the code, and a GitHub Actions workflow publishes them to the wiki when they reach the default branch.
  - Every page in English and in Spanish. **Exception to the language policy of the repository**, requested explicitly by the developer: the Spanish pages of `docs/wiki` are written in Spanish; everything else stays in English.
  - Screenshots generated automatically with fictitious data (LUCK-126).
- **Recommended solution:** `docs/wiki` with a bilingual home page, a sidebar with both languages and one file per page and language (the wiki has no folders, so the language is part of the page name); tests that every page exists in both languages, that the links between pages and to the repository resolve, and that the options and shortcuts the pages name exist; a workflow that copies `docs/wiki` to the wiki repository with the `GITHUB_TOKEN` of the run (`contents: write`), without other secrets.
- **Dependencies:** none. LUCK-124, LUCK-125 and LUCK-126 depend on it. Related to LUCK-102 (development guide) and LUCK-104 (CI).
- **Completion criteria:** the structure and the tests in the repository; the workflow checked (a run on GitHub, recorded, once it is on the default branch).
- **Implementation (2026-12-10, branch `feat/batch-LUCK-123-126`):**
  - `docs/wiki`: `pages.yaml` (each page with its English and Spanish names and its audience; not published), `Home.md` (bilingual home page: a table with one row per page, English and Spanish side by side, grouped "For users" and "For developers"), `_Sidebar.md` (English and Spanish blocks, each with both groups), `_Footer.md` (the pages are generated from `docs/wiki`; edit them there), and the first page in both languages, `EN-About-this-wiki` / `ES-Acerca-de-esta-wiki`: where the pages live, the names (`EN-`/`ES-` prefixes, as the wiki has no folders), how to add a page, and the language exception.
  - New `.github/workflows/wiki.yml`: on a push to `main` that changes `docs/wiki`, or by hand, it clones the wiki repository with the `GITHUB_TOKEN` of the run (`contents: write`, no other secret), copies `docs/wiki` over it with `rsync --delete` (without `pages.yaml`) and pushes a commit only when something changed. `actions/checkout` pinned to the commit of v7.0.1.
  - `README.md`: new "Documentation" section with the link to the wiki.
  - New `tests/unit/test_wiki.py` (16 tests): the manifest; every page exists in both languages and no other file; each page starts with its title and a link to its other language; both languages have the same number of headings and the same images; every page in the sidebar, in its language and group; the home page pairs both languages in their group; every link leads to a page, an image or a file of the repository that exists (links to the repository use `https://github.com/jlondohi/Luck/blob|tree/main/...`); every image is used; the workflow: triggers, permissions, token, copy without the manifest, pinned actions.
  - The GitHub wiki was not changed: it is published by the workflow once it reaches `main`.
- **Completion criteria status:** structure and tests ✅ (2026-12-10: full suite Windows 1123 passed, 1 skipped; Linux 1122 passed, 2 skipped). Run of the workflow on GitHub ✅ (2026-12-11: workflow Wiki on `main` at `534ec15` passed; the published wiki shows the pages of the repository, for example the architecture page with `SessionBackupWriter`).

#### LUCK-124 — No user guide
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, review by the developer)
- **Registered (2026-12-10):** at the developer's request (see LUCK-123).
- **Problem:** a user has no guide to install LUCK, configure an ODBC data source, or use its features.
- **Recommended solution:** wiki pages in English and Spanish: installation (Windows build and Store, Linux package), ODBC data sources on Windows and Linux, the editor and running queries, parameters, results (copy, unlink, pin, export), block execution and the status table menu, tabs, sessions and history, settings (themes, fonts, language, shortcuts), silent mode, troubleshooting and privacy. The behavior described is checked against the code.
- **Dependencies:** depends on LUCK-123.
- **Completion criteria:** every page in both languages, with the tests of LUCK-123 passing; review by the developer.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-123-126`):**
  - Ten pages in English and Spanish in `docs/wiki`, audience `users` in `pages.yaml`, listed in `Home.md` and `_Sidebar.md`: `EN-Installation` / `ES-Instalacion` (Windows build and Microsoft Store, Linux package, the user folder, updates, uninstalling), `EN-ODBC-data-sources` / `ES-Origenes-de-datos-ODBC` (summary of `docs/ODBC_REQUIREMENTS.md`, connecting from LUCK), `EN-Editor-and-queries` / `ES-Editor-y-consultas` (files, running queries, stop and abandon, editing, moving around, templates), `EN-Parameters` / `ES-Parametros` (values, the parameter panel, `.sqlp` files), `EN-Results` / `ES-Resultados` (fetch limit, copying, sorting and filtering, saving, the buttons of the title bar), `EN-Block-execution` / `ES-Ejecucion-en-bloque` (the status table and its menu), `EN-Tabs-sessions-and-history` / `ES-Pestanas-sesiones-e-historial` (sessions, the Ecosystem tab, history, log recording), `EN-Settings` / `ES-Configuracion` (language, appearance, shortcuts, `config_app.yaml`, the policy file), `EN-Silent-mode` / `ES-Modo-silencioso` and `EN-Troubleshooting-and-privacy` / `ES-Solucion-de-problemas-y-privacidad`.
  - The behavior described was checked against the code. Two problems found on the way were registered: LUCK-127 and LUCK-128. The Spanish sentence of `Home.md` about Luck was corrected ("un querido perro lobo siberiano").
  - The user pages name the interface in bold, exactly as the language file of the page has it, and keys and command-line options in code spans. New tests in `tests/unit/test_wiki.py` (146 more test cases, 162 in all): every bold name of a user page is a text of its language file (`en-US.yaml` or `es-CO.yaml`); every key is a shortcut of `config_shortcut.yaml` or a key reserved for the editor; each menu path shows the shortcut that `create_menus.py` and `set_shortcuts.py` give its action (or none); every command-line option exists in `Luck.py`, and the silent mode pages list them all; every link to a heading (`Page#anchor`) leads to a heading that exists. Each check was shown to fail on a wrong key, a key given to a menu without one, a wrong name, a wrong option and a wrong anchor.
- **Completion criteria status:** every page in both languages, with the tests passing ✅ (2026-12-10: full suite Windows 1269 passed, 1 skipped; Linux 1268 passed, 2 skipped). Review by the developer: ✅ (2026-12-10, "marcala como verificada").

#### LUCK-125 — No guide for other developers beyond the setup guide
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, review by the developer)
- **Registered (2026-12-10):** at the developer's request (see LUCK-123).
- **Problem:** `docs/DEVELOPMENT.md` explains how to set up, run, test and build LUCK, but not how it is organized (modules, threads, signals, settings, paths), its conventions, or how to contribute.
- **Recommended solution:** wiki pages in English and Spanish: architecture, development environment (linking to `docs/DEVELOPMENT.md` instead of repeating it), conventions (names, languages), tests, packaging and CI, contributing (roadmap and log, branches, Conventional Commits), adding a language or a theme.
- **Dependencies:** depends on LUCK-123.
- **Completion criteria:** every page in both languages, with the tests of LUCK-123 passing; review by the developer.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-123-126`):**
  - Four pages in English and Spanish in `docs/wiki`, audience `developers` in `pages.yaml`, listed in `Home.md` and `_Sidebar.md` before "About this wiki": `EN-Architecture` / `ES-Arquitectura` (layout of the repository, start and the user folder, `AppPaths`, `MainWindow` and the `utils/*_methods.py` functions bound to it, the workers and their threads, settings, languages and styles, sessions, silent mode), `EN-Development-setup-and-tests` / `ES-Entorno-de-desarrollo-y-pruebas` (a summary of `docs/DEVELOPMENT.md` and `tests/README.md` that links to them: environment, tests, Sphinx, packages, the wiki), `EN-Contributing` / `ES-Contribuir` (languages, code conventions, the roadmap and the log, branches and Conventional Commits, reporting a problem) and `EN-Adding-a-language-or-a-style-profile` / `ES-Agregar-un-idioma-o-un-perfil-de-estilo` (a language, a style profile, the default shortcuts and templates and how they reach existing users).
  - The pages were checked against the code. CI is not described: the CI workflow (LUCK-104) is in another branch, not merged yet. Found on the way: `testBothLanguagesHaveTheSameKeys` (`tests/unit/test_i18nKeys.py`) compares exactly two languages; the page on adding a language says to extend it.
  - New tests in `tests/unit/test_wiki.py` (226 test cases in all): every path of the repository named in a code span of a page (`src/...`, `tests/...`, `docs/...`, `packaging/...`, `.github/...`, and the `.txt` files of the root) exists; every class or module named in PascalCase by a developer page exists in `src`. Each check was shown to fail on a wrong path, a wrong class name and a wrong root file.
- **Completion criteria status:** every page in both languages, with the tests passing ✅ (2026-12-10: full suite Windows 1333 passed, 1 skipped; Linux 1332 passed, 2 skipped). Review by the developer: ✅ (2026-12-10, "marcala como verificada").

#### LUCK-126 — The user guide has no screenshots
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, review by the developer)
- **Registered (2026-12-10):** at the developer's request: screenshots generated automatically, with fictitious data.
- **Problem:** the user guide (LUCK-124) is text only.
- **Recommended solution:** a development script that opens LUCK with an empty, temporary user folder, runs queries on the fictitious test database (`LUCK_TEST`) and saves captures of the main parts of the window in `docs/wiki/images`, so they can be generated again for each version; the pages of the user guide show them.
- **Dependencies:** depends on LUCK-124.
- **Completion criteria:** the script and the images in the repository, generated with fictitious data only; the pages show them; review by the developer.
- **Developer decision (2026-12-10):** one set of captures for each language: the English pages show LUCK in English and the Spanish pages LUCK in Spanish.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-123-126`):**
  - New `tests/manual/wikiScreenshots.py` (not run by pytest): starts `MainWindow` on the Qt `offscreen` platform, without showing it, with a new temporary user folder (`LOCALAPPDATA` and `XDG_DATA_HOME` point to it, so the user's own folder is never touched), connects to the DSN given with `--dsn`, runs a read-only script on the tables `dogs` and `orders` of the Linux test DSN `LUCK_TEST` (fictitious data) and saves four captures per language in `docs/wiki/images/<en|es>/`: the main window with a parameter and the rows of a query (`main-window.png`), the editor with its parameter panel (`parameters.png`), a copy of the results (`results-copy.png`) and the status table of a block (`block-status.png`). Each language runs in its own process; the confirmation of "Run all" is answered by the script. The temporary folder is deleted at the end.
  - The images were generated on 2026-12-10 in WSL (Ubuntu 24.04, `LUCK_TEST`) and reviewed; they show only fictitious data and no user name or path. Shown in `EN-/ES-Editor-and-queries`, `Parameters`, `Results` and `Block-execution`. `EN-/ES-About-this-wiki` and `tests/README.md` mention the script.
  - `tests/unit/test_wiki.py`: the images of an English page are under `images/en/` and those of its Spanish page under `images/es/`, with the same names in the same order; both folders hold the same files and `images/` holds nothing else; every image is one that the script makes. Each check was shown to fail on an image of the wrong language or the wrong name.
  - The guide now says that "Run all" asks for confirmation (found while writing the script).
- **Completion criteria status:** script and images in the repository, fictitious data only, shown by the pages ✅ (2026-12-10: full suite Windows 1335 passed, 1 skipped; Linux 1334 passed, 2 skipped). Review by the developer: ✅ (2026-12-10, "marcala como verificada").

#### LUCK-129 — The Sphinx build writes to the user folder, imports every module twice and fails with -W
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Registered (2026-12-10):** at the developer's request: review the Sphinx documentation, which is incomplete, disconnected from the rest of the documentation and does not work as it should.
- **Problem:**
  - The `.rst` files document `src.Luck`, and importing `Luck.py` creates the `Settings`, `Sessions` and `Logs` folders in the real user folder of LUCK: building the documentation changes the developer's LUCK folder.
  - The modules are documented as `src.MyPackages.*`, but the code imports them as `MyPackages.*`: every module is imported twice (`conf.py` puts both the repository and `src` on `sys.path`), and the type hints of the signatures (`MyPackages.X`) do not link to the documented objects.
  - Two docstrings of `MySyntaxHighlighter` break the reStructuredText ("Inline emphasis start-string without end-string"), so the command of `docs/DEVELOPMENT.md`, with `-W`, fails.
- **Evidence:** build of 2026-12-10 (Sphinx 9.1.0) with `LOCALAPPDATA` pointed to an empty temporary folder: a `Luck` folder was created in it; 2 warnings in `MySyntaxHighlighter.MySyntaxHighlighter` and `blockCommentRanges`.
- **Recommended solution:** document the modules with the names the code uses (`MyPackages.*`, `Luck`), with only `src` on `sys.path`; point the user folder (`LOCALAPPDATA`, `XDG_DATA_HOME`) to a temporary folder in `conf.py` before anything is imported; fix the two docstrings; a test that builds the documentation with `-W` when Sphinx is installed (skipped otherwise).
- **Dependencies:** none. LUCK-130 depends on it. Related to LUCK-008 and LUCK-090.
- **Completion criteria:** the build with `-W` passes on Windows and Linux without writing to the user folder; the test.
- **Correction (2026-12-10):** the type hints did link to the documented objects before the change: Sphinx found `src.MyPackages.X` from `MyPackages.X` by searching for the end of the name. The build gives the same 29 links before and after; they now point to the names the code uses. The other two problems were confirmed.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-129-133`):**
  - `docs/source/conf.py`: only `src` is on `sys.path`; before anything of LUCK is imported, `LOCALAPPDATA` and `XDG_DATA_HOME` point to a temporary folder, deleted when the build ends.
  - `docs/source/src.rst` and `src.MyPackages.rst`: the modules are documented as `Luck`, `MyPackages` and `MyPackages.*`; the `automodule:: src` block was removed (`src/__init__.py` is empty).
  - `MySyntaxHighlighter.py`: `/* */`, `/*` and `--` written as code in two docstrings.
  - New `tests/unit/test_sphinxDocs.py`, 4 tests: no module documented as `src.*`; only `srcDir` on the path; the build with `-W` passes; the build leaves the temporary `LOCALAPPDATA`/`XDG_DATA_HOME` it receives empty. The two build tests are skipped when the packages of `requirements-docs.txt` are not installed. The last two were shown to fail without the redirection and with one of the two docstrings as before.
- **Completion criteria status:** build with `-W` on Windows without writing to the user folder ✅ (2026-12-10: full suite Windows 1355 passed, 1 skipped). Linux: full suite 1352 passed, 4 skipped; the two build tests were skipped there because Sphinx is not installed in the WSL environment (installing `requirements-docs.txt` there needs authorization) ⏳. Linux ✅ (2026-12-10: `requirements-docs.txt` installed in the WSL environment with the authorization of the developer; with the whole batch applied, full suite 1410 passed, 2 skipped, the build tests included: the build with `-W` passes and leaves the temporary user folder empty). Review by the developer ⏳.

- **Verification (2026-12-10):** the developer reviewed the reference and confirmed the batch ("Todo funcionó, márcalas como verificadas").

#### LUCK-130 — The Sphinx reference lacks 17 modules and repeats the functions of utils in MainWindow
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Registered (2026-12-10):** see LUCK-129.
- **Problem:** the `.rst` files were written once and not kept up to date: `AdminPolicy`, `ResultCopyWindow`, `SilentRun`, `UnlinkedResultsWindow` and the 13 modules of `MyPackages/utils` are not documented. The page of `MainWindow` lists 185 members, because the functions of `utils/*_methods.py` bound to the class are listed as its own, without their module.
- **Recommended solution:** one page for each module, grouped by area (start, main window and its functions, widgets and windows, workers, settings and files, silent mode); `MainWindow` lists only the members defined in its module, and the functions are documented in their `utils` modules; a test that fails when a module of `src` is not in the reference.
- **Dependencies:** depends on LUCK-129.
- **Completion criteria:** every module in the reference; the test; the build with `-W` passes.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-129-133`):**
  - New `docs/source/reference/`: one page for each of the 42 modules of `src`, named after the module (for example `MyPackages.utils.execute_methods.rst`), and `reference/index.rst`, which lists them in seven areas: start; main window (with the 10 modules of `utils` bound to it); shared helpers (`file_methods`, `polars_methods`, `window_frames`); widgets and windows; workers; settings, styles and sessions; silent mode. `index.rst` links to it.
  - `src.rst`, `src.MyPackages.rst` and `modules.rst` removed.
  - `docs/source/conf.py`: new `autodoc-skip-member` handler, `skipBoundFunctions`: a function written at module level and bound to a class is not listed as a member of the class. The page of `MainWindow` now lists 31 objects (its own methods, signals and attributes) instead of 185, and says that its other methods are documented in the modules of `utils`.
  - `ai_methods.py` is empty (kept for the future, see LUCK-003): its page has no members.
  - `tests/unit/test_sphinxDocs.py`, 3 new tests: every module of `src` is documented once and nothing else is; every page of `reference/` is in its index and documents the module it is named after; in the built reference, `MainWindow` lists `restartApp` but not `runQueries`, which is on the page of `execute_methods`. They were shown to fail with a page removed and without the handler.
- **Completion criteria status:** every module in the reference, the tests and the build with `-W` ✅ (2026-12-10, Windows: full suite 1358 passed, 1 skipped). Linux: full suite 1354 passed, 5 skipped (the three build tests, because Sphinx is not installed in WSL); after installing it, 1410 passed, 2 skipped with the whole batch, the build tests included ✅. Review of the pages by the developer ⏳.

- **Verification (2026-12-10):** the developer reviewed the reference and confirmed the batch ("Todo funcionó, márcalas como verificadas").

#### LUCK-131 — The Sphinx reference is not connected to the rest of the documentation
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Registered (2026-12-10):** see LUCK-129.
- **Problem:** the home page of the Sphinx documentation still has the text of `sphinx-quickstart` ("Add your content using reStructuredText syntax"); it does not say what LUCK is or how the reference is organized, and it does not link to the wiki, the README, `docs/DEVELOPMENT.md`, `docs/ODBC_REQUIREMENTS.md` or `tests/README.md`. Nothing links to the reference either.
- **Recommended solution:** a home page with a short presentation, the map of the reference and the links to the rest of the documentation; the guides stay in the wiki and the repository, not repeated; links to the reference from the architecture page of the wiki and from `docs/DEVELOPMENT.md`.
- **Dependencies:** depends on LUCK-130.
- **Completion criteria:** the home page and the links, checked by tests; the build with `-W` passes.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-129-133`):**
  - `docs/source/index.rst` rewritten: what LUCK is, what the reference holds, links to the wiki, the README, `docs/DEVELOPMENT.md`, `docs/ODBC_REQUIREMENTS.md` and `tests/README.md` (on `main` in GitHub, so they also work from a published copy), and a table of contents that leads to the seven areas of the reference.
  - `EN-Architecture` / `ES-Arquitectura` link to the section on the code reference of `EN-Development-setup-and-tests` / `ES-Entorno-de-desarrollo-y-pruebas`, which now says what the home page and `docs/source/reference` hold and that a new module needs its page. `docs/DEVELOPMENT.md` (section 7) says the same, and that the build does not touch the user folder.
  - `tests/unit/test_sphinxDocs.py`, 4 new tests: the home page is not the text of `sphinx-quickstart`; it links to the wiki and the four documents, and every repository link leads to a file that exists; in the built reference, the home page leads to each of the seven areas; the wiki pages and the guide link to the reference. The wiki tests already check the anchors of the wiki links. Two of them were shown to fail with a wrong link and a shallower table of contents.
- **Completion criteria status:** home page, links, tests and the build with `-W` ✅ (2026-12-10, Windows: full suite 1362 passed, 1 skipped). Linux: full suite 1357 passed, 6 skipped (the four build tests, because Sphinx is not installed in WSL); after installing it, 1410 passed, 2 skipped with the whole batch, the build tests included ✅. Review by the developer ⏳.

- **Verification (2026-12-10):** the developer reviewed the reference and confirmed the batch ("Todo funcionó, márcalas como verificadas").

#### LUCK-132 — 40 modules have no description, and nothing keeps the docstrings from decreasing
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10)
- **Registered (2026-12-10):** see LUCK-129.
- **Problem:** 40 modules of `src` have no module docstring, so their page of the reference starts without saying what they hold; 260 of the 576 classes and functions have no docstring (LUCK-134), and nothing stops new code from adding more.
- **Recommended solution:** a docstring for every module; a test that fails when a module has no docstring or when the number of classes and functions without one grows.
- **Dependencies:** depends on LUCK-130. LUCK-134 depends on it.
- **Completion criteria:** every module with a docstring; the test; the build with `-W` passes.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-129-133`):**
  - A module docstring in the 40 modules that had none (`src/__init__.py`, `Luck.py`, `MyPackages/__init__.py`, 24 modules of `MyPackages` and the 13 of `utils`): what the module holds, written from the code. The modules of `utils` bound to `MainWindow` say so; `UploadDBWidget` says that it is disabled and does not work (LUCK-019), and `ai_methods` that it is empty (LUCK-003). In `Luck.py` and `window_frames.py` the docstring follows the header comment. No code changed.
  - New `tests/unit/test_docstrings.py`, 45 tests: each module of `src` has a docstring (one test per module, 40 of them fail without the change), and the classes and functions without a docstring are exactly `undocumentedLimit` = 260: more fails (write the docstring), fewer fails too, asking to lower the limit, so it only goes down (LUCK-134).
- **Completion criteria status:** every module with a docstring, the test and the build with `-W` ✅ (2026-12-10, Windows: full suite 1406 passed, 1 skipped). Linux: full suite 1401 passed, 6 skipped (the build tests, because Sphinx is not installed in WSL); after installing it, 1410 passed, 2 skipped with the whole batch ✅. Review of the texts by the developer ⏳.

- **Verification (2026-12-10):** the developer reviewed the reference and confirmed the batch ("Todo funcionó, márcalas como verificadas").

#### LUCK-133 — The Sphinx reference is only built by hand: nobody can read it without building it
- **Type:** Decision · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, runs on GitHub after the integration of version 1.2.0 into `main`)
- **Registered (2026-12-10):** see LUCK-129.
- **Problem:** the reference is built on each computer with `requirements-docs.txt`; it is not published anywhere.
- **Recommended solution:** a GitHub Actions workflow that builds the reference with `-W` and publishes it to GitHub Pages when it changes on `main`, like the wiki workflow (LUCK-123). GitHub Pages must be enabled in the settings of the repository (source: GitHub Actions), a decision and a step of the developer.
- **Dependencies:** depends on LUCK-131. Related to LUCK-123 and LUCK-104.
- **Completion criteria:** the workflow in the repository, checked by tests; a run on GitHub that publishes the reference, once Pages is enabled and the workflow is on `main`.
- **Implementation (2026-12-10, branch `feat/batch-LUCK-129-133`):** decision of the developer: the batch was authorized with this task as proposed ("Sí, regístralas e implementa el lote").
  - New `.github/workflows/docs.yml`: runs on a push to `main` that changes `docs/source`, `src`, the requirement files, `constraints.txt` or the workflow, and by hand. Job `build` (`contents: read`): Python 3.13.12 (offered by `setup-python` for Ubuntu 24.04, checked in its manifest), unixODBC and the EGL, OpenGL and xkbcommon libraries, `requirements-docs.txt`, `python -m sphinx -W -b html docs/source docs/build/html` with `QT_QPA_PLATFORM=offscreen`, and the output uploaded as the Pages artifact. Job `deploy` (`pages: write`, `id-token: write`, environment `github-pages`). No secrets; the four actions pinned to the commit of their latest release (checkout v7.0.1, setup-python v7.1.0, upload-pages-artifact v5.0.0, deploy-pages v5.0.1, looked up with `git ls-remote`).
  - `docs/DEVELOPMENT.md` (section 7), `EN-Development-setup-and-tests` and `ES-Entorno-de-desarrollo-y-pruebas`: the workflow, the address https://jlondohi.github.io/Luck/ and the step of enabling GitHub Pages.
  - `tests/unit/test_sphinxDocs.py`, 5 new tests: triggers (`main` and by hand, no pull requests), the same build and output folder as the guide, only the deploy job writes to Pages, actions pinned, the guides name the workflow. Two of them were shown to fail without `-W` and with a write permission added.
- **Completion criteria status:** workflow and tests ✅ (2026-12-10: full suite Windows 1411 passed, 1 skipped; Linux 1406 passed, 6 skipped). Run on GitHub ⏳: it needs GitHub Pages enabled (source: GitHub Actions) by the developer and the workflow on `main`. GitHub Pages enabled by the developer (2026-12-10, source: GitHub Actions) ✅; the run waits for the workflow to reach `main`, so the task stays IMPLEMENTED. Run on GitHub ✅ (2026-12-11: workflow Code reference on `main` at `534ec15` passed; https://jlondohi.github.io/Luck/ serves the reference, including the page of `MyPackages.WindowEdges`). The steps were not run on GitHub; the same build passes on Linux (WSL, Ubuntu 24.04, Python 3.13.12) since `requirements-docs.txt` was installed there (2026-12-10).

#### LUCK-134 — About 260 classes and functions have no docstring
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, Windows and Linux)
- **Registered (2026-12-10):** split from LUCK-132, to be done in several rounds.
- **Problem:** 260 of the 576 classes and functions of `src` have no docstring (2026-12-10). The ones with most: `utils/window_methods.py` (59 of 77), `MyResultTable.py` (43 of 57), `utils/execute_methods.py` (37 of 69), `MyPlainTextEdit.py` (34 of 35), `utils/plain_text_edit_methods.py` (31 of 38), `UploadDBWidget.py` (15 of 15).
- **Recommended solution:** docstrings module by module, describing what each class or function does, as the code does it; the test of LUCK-132 lowers its limit each round.
- **Dependencies:** depends on LUCK-132.
- **Completion criteria:** every public class and function with a docstring; the limit of the test at zero.
- **Round 1 (2026-12-10, branch `feat/LUCK-134-docstrings-round-1`):** authorized by the developer ("Sí, implementa la primera ronda de LUCK-134"). The 12 modules with few missing docstrings are complete: `UnlinkedResultsWindow` (8), `Updater` (7), `utils/tabs_methods` (7), `MainWindow` (5), `AsyncEditor` (3), `utils/results_table_methods` (3), `utils/ecosystem_methods` (3), and `Luck`, `SessionHandler`, `CssHandler`, `utils/create_menus` and `utils/set_shortcuts` (1 each): 41 docstrings, written from the code, in the Google style of the project. Only docstrings were added. The limit of `tests/unit/test_docstrings.py` went from 244 to 203. Found while writing them: `Updater.checkForUpdate_render` is never called (LUCK-135). Full suite: Windows 1431 passed, 5 skipped; Linux 1434 passed, 2 skipped (the Sphinx build with `-W` included).
- **Remaining (203):** `utils/window_methods.py` (59), `MyResultTable.py` (43), `utils/execute_methods.py` (36), `MyPlainTextEdit.py` (34), `utils/plain_text_edit_methods.py` (31). One module per round.
- **Round 2 (2026-12-11, branch `feat/LUCK-134-docstrings-round-2`):** authorized by the developer ("Sí, implementa la segunda ronda de LUCK-134"). `utils/plain_text_edit_methods.py` is complete: 31 docstrings (30 functions and the nested `adjust_width`), written from the code; only docstrings were added. The limit of `tests/unit/test_docstrings.py` went from 203 to 172. Found while writing them, and checked: the two defects of the search window (LUCK-136, reproduced with the real window and with Qt) and the unused branch of `specialFind` (LUCK-137); the docstrings of `searchText`, `replaceText` and `specialFind` say so. Full suite: Windows 1432 passed, 5 skipped; Linux 1435 passed, 2 skipped (the Sphinx build with `-W` included).
- **Remaining (172):** `utils/window_methods.py` (59), `MyResultTable.py` (43), `utils/execute_methods.py` (36), `MyPlainTextEdit.py` (34).
- **Round 3 (2026-12-11, branch `feat/LUCK-134-docstrings-round-3`):** authorized by the developer ("Sí, implementa la tercera ronda de LUCK-134"). `MyPlainTextEdit.py` is complete: 34 docstrings (every method of the editor), written from the code; only docstrings were added. The limit of `tests/unit/test_docstrings.py` went from 172 to 138. After LUCK-137, every behavior that looked wrong was checked with the real editor before writing it down: three defects were confirmed and registered (LUCK-138, LUCK-139, LUCK-140), and the docstrings of `keyPressEvent`, `unindentSelection` and `manageAutocomplete` point to them. A fourth one, reported by the developer during the round (Tab does not complete), was confirmed and registered as LUCK-141. The callers of `commentSelection` were read to describe its `plus` (``'#'`` for the super comment). Full suite: Windows 1437 passed, 5 skipped; Linux 1440 passed, 2 skipped (the Sphinx build with `-W` included).
- **Remaining (138):** `utils/window_methods.py` (59), `MyResultTable.py` (43), `utils/execute_methods.py` (36).
- **Last rounds (2026-12-11, branch `feat/LUCK-134-docstrings-final-rounds`):** authorized by the developer ("realiza las rondas restantes de docstrings de LUCK-134"). The three modules left are complete: `utils/execute_methods.py` (36), `MyResultTable.py` (43: the delegate, the model and the table) and `utils/window_methods.py` (59, with the `__init__` of `NoValidProfileError`): 138 docstrings, written from the code. Only docstrings were added, and the docstring of `reportData` corrects the result type its comments give (`'result'`, not `'results'`). The limit of `tests/unit/test_docstrings.py` went from 138 to 0, so every new class or function needs a docstring. Found while writing them, and checked: the tooltip of a tab never shows its partial or full result line (LUCK-144, the type it looks for is never set) and dropping several parameter files without combining them fails (LUCK-145, `YamlHandler` rejects the list with `TypeError`); the docstrings of `buildTabTooltip` and `dropEventParam` point to them. Full suite: Windows 1474 passed, 5 skipped; Linux 1477 passed, 2 skipped (the Sphinx build with `-W` included).
- **Verified (2026-12-11):** the completion criteria are met: no class or function of `src` without a docstring, and the limit of the test at zero; `test_docstrings.py` and `test_sphinxDocs.py` passed on Windows and on Linux (WSL), with the full suites.

#### LUCK-135 — `Updater.checkForUpdate_render` and `server_url` are never used
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-10, Windows)
- **Registered (2026-12-10):** found during the first round of LUCK-134.
- **Problem:** `Updater.checkForUpdate_render` asks a server for `<server_url>/api/latest`, an update check older than the one of GitHub (`checkForUpdate`), and nothing calls it. `window_methods.py` still sets `updater.server_url` from `github_url` of `version.yaml` in two places, only for that method; the method also reads `self.parent.i18nNes` into a variable it never uses.
- **Evidence:** `src/MyPackages/Updater.py` (`checkForUpdate_render`, `server_url`); `src/MyPackages/utils/window_methods.py` (two assignments of `updater.server_url`); no other reference in `src` or `tests` (2026-12-10).
- **Recommended solution:** developer decision: remove the method and `server_url` (and the two assignments), keeping `github_url` of `version.yaml` if something else reads it; or keep it, documented as unused.
- **Dependencies:** none. Related to LUCK-034 and LUCK-108.
- **Completion criteria:** decision recorded; if removed, the full suite passes and the update check still works (`tests/unit/test_Updater.py`, `test_automaticUpdateCheck.py`).
- **Decision of the developer (2026-12-10):** remove the method and `server_url`; keep `github_url` in `version.yaml`, as metadata of the version file ("Sí, implementa LUCK-135").
- **Implementation (2026-12-10, branch `fix/LUCK-135-unused-update-check`):**
  - `src/MyPackages/Updater.py`: `checkForUpdate_render`, the attribute `server_url` and the `os` import, used only by the method, removed.
  - `src/MyPackages/utils/window_methods.py`: the two assignments `updater.server_url = ...` removed (manual check and automatic check).
  - `tests/unit/test_Updater.py`: new `testTheOnlyUpdateCheckIsTheOneOfGitHub` (no `checkForUpdate_render`, no `server_url` attribute nor any mention of it in `src`); it fails without the change.
- **Completion criteria status:** decision recorded ✅; full suite and the update check tests ✅ (2026-12-10: `test_Updater.py` 19 passed, `test_automaticUpdateCheck.py` passed; full suite Windows 1432 passed, 5 skipped; Linux 1435 passed, 2 skipped). Manual check ✅ (2026-12-10: the developer ran Help > Update in LUCK started from the branch on Windows, "Todo funcionó en Windows", and confirmed the verification).

#### LUCK-136 — The search window: Replace opens in another editor's window, and a selection of several lines becomes the text to find
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the second round of LUCK-134.
- **Problem:**
  - Each editor has its own search window (`dict_MySearchWidget`), but `replaceText` shows the replacement field, disables its button and resizes the window through `self.MySearchWidget`, the search window created last. With search windows open in two tabs, Edit > Replace in the first tab opens the replacement field in the window of the second tab; only the style of the right window is changed.
  - `searchText` means to leave out a selection of several lines (`'' if '\n' in selectedText`), but `QTextCursor.selectedText` separates lines with U+2029, never `\n`: the whole selection, with that character, becomes the text to find.
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `replaceText`, `searchText`. Reproduced on 2026-12-11 with the real window (offscreen, three tabs: search in tabs 1 and 2, back to tab 1, Replace: the replacement field of tab 1 stays hidden and the one of tab 2 is shown) and with Qt (`selectedText` of two lines is `'select 1;\u2029select 2;'`).
- **Recommended solution:** `replaceText` uses the search window of the current editor (`dict_MySearchWidget[textEditor.objectName()]`) for every change; `searchText` checks for `\u2029` (and `\n`). Tests with the real window for both.
- **Dependencies:** none.
- **Completion criteria:** tests that fail before the change; manual check of Find and Replace in two tabs on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-136-search-window`):** authorized by the developer ("Sí, implementa LUCK-136").
  - `replaceText` shows the replacement field, disables its button and resizes the search window of the current editor (`dict_MySearchWidget[textEditor.objectName()]`), which it already used for the style. `self.MySearchWidget` is still set by `searchText` and nothing else changes.
  - `searchText` leaves the field empty when the selection has U+2029 or `\n`.
  - The notes of the two docstrings that pointed to this task are replaced by the behavior.
  - New `tests/gui/test_searchWindow.py` (3 tests, real window): Replace in the first of two script tabs with a search window shows the field only in its own window; a selection of two lines leaves the field empty; a selection of one line is the text to find. The first two fail without the change (checked). The tests use script tabs only: the Ecosystem tab has no editor, and `current_etlEditor` keeps the last one there (documented in `bindCurrentTab`).
  - Full suite: Windows 1435 passed, 5 skipped; Linux 1438 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked Find and Replace in two tabs, and the selections of several lines and of one line, on Windows and on Linux (WSL, xcb): everything worked.

#### LUCK-137 — Go > Previous block does not wrap: with no block heading before the cursor, nothing is found
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the second round of LUCK-134.
- **Correction of the registration (2026-12-11):** the task was first registered as "`specialFind` keeps an unused search of any character, which does not wrap backwards" (Quality, Confirmed by code reading), with a decision to remove that search. The premise was wrong: only lines 391–392 of `create_menus.py` were read, and lines 393–394 connect Go > Previous block and Next block to `specialFind(self, '--#-', ...)`, which use that search. Removing it would have broken both menus. The docstring of `specialFind` added in the second round of LUCK-134 said the same and is corrected with this task.
- **Problem:** Go > Previous block looks for the previous `--#-` heading (the headings written when files are opened in a block). When there is none before the cursor, `specialFind` moves the cursor to the **start** of the document and searches backwards again, which finds nothing: the cursor stays at the start instead of going to the last heading. Go > Next block wraps correctly (to the start).
- **Evidence:** `src/MyPackages/utils/plain_text_edit_methods.py` → `specialFind`; `create_menus.py` lines 393–394. Reproduced on 2026-12-11 with a real editor: `--#- block` after the cursor at position 0, Previous block → the selection stays at (0, 0).
- **Recommended solution:** move the cursor to the end of the document before the second backward search. Query navigation (`;`, `findQuerySeparator`) is not affected.
- **Dependencies:** none. Related to LUCK-058.
- **Completion criteria:** a test of the backward wrap that fails before the change; the query and block navigation tests still pass; manual check of Previous and Next block on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-137-previous-block`):** authorized by the developer ("Sí, implementa LUCK-137").
  - `specialFind` moves to the end (`MoveOperation.End`) before the second backward search. Its docstring now says that any other text is found as it is, and that the menus use it for the `--#-` block headings.
  - Two new tests in `tests/gui/test_queryNavigation.py`: Previous block from the end selects the last heading; from the start, with no heading before the cursor, it wraps to the last heading. The second fails without the change (checked); the first passes before and after.
  - Full suite: Windows 1437 passed, 5 skipped; Linux 1440 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked, with two files opened in a block, Previous block from the start (it goes to the last heading), Previous and Next block in both directions, and Previous and Next query, on Windows and on Linux (WSL, xcb): everything worked.

#### LUCK-138 — Ctrl+V in the editor with no text in the clipboard raises an error
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the third round of LUCK-134.
- **Problem:** `MyPlainTextEdit.keyPressEvent` removes the final line feed of the clipboard with `clipboard_mod[-1] == '\n'`. When the clipboard has no text (empty, or after copying an image or a file), that raises `IndexError: string index out of range`; the global error handler of LUCK (LUCK-078) writes it to the debug log and shows the user an error message, and nothing is pasted.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` → `keyPressEvent`, block "Trim newline at the end of clipboard text". Reproduced on 2026-12-11 with the real editor (offscreen): empty clipboard, Ctrl+V → `IndexError('string index out of range')`, text unchanged.
- **Recommended solution:** check the end with `clipboard_mod.endswith('\n')`; with no text, Ctrl+V does nothing (one cursor and several cursors).
- **Dependencies:** none.
- **Completion criteria:** a test with the real editor that fails before the change (empty clipboard, one cursor and several cursors); manual check on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-138-empty-clipboard-paste`):** authorized by the developer ("Sí, implementa LUCK-138").
  - `MyPlainTextEdit.keyPressEvent` checks the final line feed with `clipboard_mod.endswith('\n')`. With no text in the clipboard the text is empty: Ctrl+V inserts nothing, with one cursor or several, and no error is raised. A text is still pasted without its final line feed. The docstring of `keyPressEvent` says so, and its note about this task was removed.
  - New `tests/gui/test_editorPaste.py` (4 tests, real window; the uncaught errors are collected from `sys.excepthook`): empty clipboard and an image copied, with one cursor; empty clipboard with several cursors; a text that ends in a line feed is pasted without it. The three about the defect fail without the change with `IndexError` (checked); the last passes before and after.
  - Full suite: Windows 1456 passed, 5 skipped; Linux 1459 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked on Windows and on Linux (WSL, xcb): Ctrl+V with an image copied, with one cursor and with several, shows no error and leaves the text unchanged; a text that ends in a line feed is pasted without it. Everything worked.

#### LUCK-139 — Shift+Tab on selected lines removes one space more than a tab
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the third round of LUCK-134.
- **Problem:** `MyPlainTextEdit.unindentSelection` removes one character when the line starts with the spaces of a tab (or a tab character), and then up to `tabSpaces` leading spaces more. A selected line with 8 spaces (tab of 4) keeps 3 instead of 4. Shift+Tab on one line (`unindentLine`) removes 4, as expected.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` → `unindentSelection`. Reproduced on 2026-12-11 with the real editor: `'        x\n        y'` selected, Shift+Tab → `'   x\n   y'`; one line `'        x'` → `'    x'`.
- **Recommended solution:** remove one tab character, or up to `tabSpaces` leading spaces, as `unindentLine` does (reuse it per line if it fits).
- **Dependencies:** none.
- **Completion criteria:** a test that fails before the change (lines with 8 spaces, 2 spaces and a tab); manual check on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-139-unindent-selection`):** authorized by the developer ("implementa 139 con tus recomendaciones").
  - `MyPlainTextEdit.unindentSelection` removes from each selected line a tab character at its start, or else up to `tabSpaces` leading spaces, in one undo step as before. A second case of the same defect was found while writing the tests: a line with a tab character followed by spaces lost the tab and up to `tabSpaces` spaces after it; it now loses only the tab. `unindentLine` (one line without a selection, and several cursors) is unchanged. Docstring updated.
  - New `tests/gui/test_unindent.py` (8 tests, real window, tab of 4 spaces): selected lines with 8 spaces, 4, 2, a tab, a tab and spaces, and no indentation; one undo restores the lines; one line without a selection is unindented as before. The cases of 8 spaces and of a tab and spaces fail without the change (checked); the others pass before and after.
  - Full suite: Windows 1474 passed, 5 skipped; Linux 1477 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked on Windows and on Linux (WSL, xcb): selected lines with 8 spaces keep 4, with 2 spaces keep none, Ctrl+Z restores them, and one line without a selection is unindented as before. Everything worked.

#### LUCK-140 — The autocompletion list is one key behind: it appears at the fourth letter, filtered by the first three
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the third round of LUCK-134.
- **Problem:** `MyPlainTextEdit.keyPressEvent` calls `manageAutocomplete` before the key is applied, so the word under the cursor does not include the letter just typed. The list is meant to appear from three letters on, but it appears when the fourth is typed, filtered by the first three; the filter stays one letter behind while typing.
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` → `keyPressEvent`, `manageAutocomplete`. Reproduced on 2026-12-11 with the real editor: typing `s`, `se`, `sel` → no list; `sele` → list shown with the prefix `sel`.
- **Recommended solution:** update the list after the key is applied (for example, call `manageAutocomplete` after the default handling of the key, or from the text change), keeping the keys of several cursors and the shortcuts as they are. Check the interaction with the keys that close quotes and parentheses.
- **Dependencies:** none.
- **Completion criteria:** a test that fails before the change (the list appears at the third letter with that prefix); manual check of typing and of choosing a word on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-140-autocomplete-lag`):** requested by the developer ("implementemos Luck-140").
  - `MyPlainTextEdit.keyPressEvent` now calls `handleKeyPress` (the previous body of `keyPressEvent`, unchanged except that it no longer calls `manageAutocomplete` first) and then `manageAutocomplete`, only when the editor accepted the key: a shortcut the editor ignores, so that the window gets it, does not update the list, as before. The keys of several cursors, the shortcuts and the closing of quotes and parentheses are unchanged.
  - Docstrings of `keyPressEvent`, `handleKeyPress` and `manageAutocomplete` and the method list of the class updated; the note about this task was removed.
  - New `tests/gui/test_autocomplete.py` (4 tests, real window): the list appears at the third letter with that prefix; the filter follows each letter; the list is hidden after a space; an ignored shortcut does not update it. The first three fail without the change (checked); the last one passes before and after.
  - Full suite: Windows 1460 passed, 5 skipped; Linux 1463 passed, 2 skipped.
  - Not changed (separate tasks): Tab does not complete (LUCK-141).
  - **Verified (2026-12-11):** the developer checked on Windows and on Linux (WSL, xcb): the list appears at the third letter and filters with each letter, a click inserts the item, a space hides the list, and deleting letters down to one or two behaves well. Everything worked. During the check on Windows the developer also confirmed that Tab and Enter do not complete (LUCK-141, recorded there).

#### LUCK-141 — Tab does not complete the word chosen in the autocompletion list: it inserts the spaces of a tab
- **Type:** Confirmed (test) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** reported by the developer during the third round of LUCK-134 ("Con tab debería completar, pero no lo hace") and confirmed.
- **Problem:** with the autocompletion list open, Tab should insert the word chosen in it. Instead, the key reaches the Tab handling of `MyPlainTextEdit.keyPressEvent`, which inserts the spaces of a tab, and the list stays open. The handling of Tab (and of Enter and Escape) in the list was written in `manageAutocomplete` but is commented out with the note "PENDING -- It doesn work".
- **Evidence:** `src/MyPackages/MyPlainTextEdit.py` → `manageAutocomplete` (commented block), `keyPressEvent` (Tab). Reproduced on 2026-12-11 with the real editor (offscreen): typing `sele` opens the list with `SELECT count(*) FROM` as the current item; Tab → the text is `'sele    '` and the list is still visible. The keyboard navigation inside the list could not be checked offscreen (the popup does not take the keys there): to be checked by hand.
- **Confirmed by hand (2026-12-11, Windows, during the manual check of LUCK-140):** the list opens with its first item selected and Down moves the selection, but neither Tab nor Enter completes: Tab inserts the spaces of a tab and Enter a new line. A click on an item completes it.
- **Recommended solution (registered at the developer's request, 2026-12-11):** with the list visible:
  - **Tab** inserts the selected item with `insertCompletion` and hides the list, instead of the Tab of the editor;
  - **Enter** also inserts the selected item and hides the list, as most editors do (to get a new line instead, Escape closes the list first). The alternative, that Enter always makes a new line, was the intent of the commented code; it remains open to the developer's choice when the task is implemented;
  - **Escape** hides the list without inserting anything (and, with several cursors, does not stop them in the same key press);
  - with the list hidden, Tab indents and Enter makes a new line as now.
  - Remove the commented block of `manageAutocomplete` once replaced. Check the keys with several cursors.
- **Dependencies:** none. Related to LUCK-140 (same code, separate task).
- **Completion criteria:** a test that fails before the change (Tab with the list open inserts the item); Tab without the list still indents; manual check on Windows and Linux, also with several cursors.
- **Implementation (2026-12-11, branch `fix/LUCK-141-autocomplete-keys`):** authorized by the developer, who chose that both Tab and Enter complete ("Implementa LUCK-141 complementando con tab y enter").
  - **Cause:** `QCompleter` gives every key of the open list to the editor first, and only handles Tab, Enter and Escape itself when the editor does not accept them. The editor always accepted Tab (indentation) and Enter (new line), so the completer never completed.
  - **Change (`MyPlainTextEdit.py`):** at the start of `keyPressEvent`, with the list open, Tab, Return, Enter, Escape and Shift+Tab (module constant `completerKeys`) are ignored by the editor, so the completer handles them: Tab and Enter insert the selected item through its `activated` signal (already connected to `insertCompletion`) and close the list; Escape and Shift+Tab close it. With the list closed nothing changes. This is the approach of the Qt example of a custom completer. The commented block of `manageAutocomplete` ("PENDING -- It doesn work") and its unused `key` variable were removed; docstrings updated.
  - With several cursors the editor has no single cursor (`startMultiCursor` sets a null one), so the list does not open while typing with them.
  - Tests in `tests/gui/test_autocomplete.py` (6 new, real window; the keys are sent to the list, where they arrive in the application): Tab, Return and Enter insert the selected word and close the list; Escape closes it without inserting; without the list, Tab indents and Enter makes a new line. The three of Tab and Enter fail without the change (checked); the others pass before and after.
  - Full suite: Windows 1466 passed, 5 skipped; Linux 1469 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked on Windows and on Linux (WSL, xcb): with the list open, Tab and Enter insert the selected word (also after moving the selection with Down) and Escape closes the list without inserting; with the list closed, Tab indents and Enter makes a new line; several cursors work as before. Everything worked.

#### LUCK-142 — The session is only saved on a few events: text typed since the last query is lost if LUCK is closed by force
- **Type:** Confirmed (code reading) · **Priority:** 🟠 P1 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** requested by the developer ("que autoguardar lo haga en más eventos específicos y cada tanto tiempo"); registered with the recommendation below, approved by the developer, and as P1 (risk of loss of data).
- **Problem:** the session (text, parameters and results of every script tab) is saved only when a query is executed, a tab is closed, an ETL is reloaded from its file, and the window is closed. Text typed since then is lost if LUCK ends without its normal close: a forced close, a power failure, a crash, or a Windows restart for updates. The end of the user's session or the shutdown of the system is not handled either, so the save of the window close may not run. Nothing is saved after typing, after opening or creating a tab, or after saving a file.
- **Constraint found:** every save writes again the results of every tab to new Arrow files (`SessionHandler.writeSessionFiles`, a new name on every save), in the interface thread. With large results a save is slow, so saving the whole session more often would freeze LUCK periodically. The writes are already atomic (`file_methods.writeAtomically`, LUCK-035, LUCK-095): an interrupted save does not damage the session.
- **Evidence:** `src/MyPackages/SessionHandler.py` → `saveSession`, `writeSessionFiles`; its only callers: `utils/execute_methods.py` (before executing), `utils/tabs_methods.py` (closing a tab), `utils/window_methods.py` → `reloadETL` and `closeEvent` (2026-12-11).
- **Recommended solution:** separate the text from the results instead of saving everything more often.
  1. **Light save of the text:** a save that only writes the JSON session file (small and fast), run:
     - a few seconds after typing stops (debounced, reusing the text change of the editors);
     - every N minutes (for example 2) only when something changed since the last save;
     - on specific events: opening or creating a tab, saving a file, LUCK losing the focus (`QGuiApplication.applicationStateChanged`), and the end of the user's session or the shutdown of the system (`QGuiApplication.commitDataRequest`).
  2. **Results only when they change:** a tab's result is written after an execution (or when it changes) and its file is reused while it does not change, so any save stays cheap.
  3. **Optional:** the interval configurable in the settings.
  - Keep the current saves and the atomic writes; no work blocks the interface noticeably. Windows and Linux: the Qt signals above exist on both; check `commitDataRequest` with the desktop environments of Linux.
- **Dependencies:** none. Related to LUCK-035 and LUCK-095 (atomic writes).
- **Completion criteria:** tests for: the light save after typing stops and on the events above; the periodic save only with changes; a result file reused while the result does not change and rewritten after an execution; a session restored after a forced end (the process ended without its close) with the text typed up to the last light save. Full suite on Windows and Linux. Manual check on Windows and Linux: type without executing, end LUCK by force, start it again and find the text; a large result does not freeze the typing.
- **Implementation (2026-12-11, branch `feat/LUCK-142-autosave`):** authorized by the developer ("Sí, implementa LUCK-142"), with the plan approved: 3 s after typing stops, every 2 minutes, no setting for the interval.
  - `SessionHandler`: the save reuses the file of a result already written (`writtenResults`: the same DataFrame object, whose file still exists; the results only change by replacement, in `execute_methods`, line 1385 at that date), also for the results read when loading. A session whose JSON is equal to the last one written is not written again (`lastSessionContent`; the JSON bytes are compared, so a value changed in place is still written). The JSON is built by the new `jsonContent`, shared with `writeJson`. So a save without new results only writes `session.json`, and one without changes writes nothing: the single save path stays, light enough to run often.
  - `MainWindow`: `autosaveTimer` (single shot, 3 s, restarted by the `textChanged` of every editor) and `autosavePeriodicTimer` (2 minutes), with the constants `autosaveDelay` and `autosaveInterval`. Both call `autosaveSession`.
  - `window_methods`: `startAutosave` (after the previous session is restored: enables the autosave, starts the periodic timer and connects `applicationStateChanged` and `commitDataRequest`), `stopAutosave` (in `closeEvent`, after the last save), `autosaveSession` (saves only when enabled) and `autosaveOnStateChange` (saves when LUCK stops being the active application).
  - Events: a new or opened tab (end of `newScriptTab`) and a script saved (`savingChanges`, both successful paths) save at once.
  - **Risk avoided:** the autosave is off while the previous session is restored: a save in the middle would have written the session half restored and removed the result files of the tabs not restored yet.
  - The saves that existed (executing, closing a tab, reloading an ETL, closing the window) are unchanged.
  - Tests: 5 new in `tests/unit/test_SessionHandler.py` (a result that did not change keeps its file; a new result gets a new file and the old one is removed; the first save after loading keeps the result files; an equal session is not written again, and a value changed in place is; a removed session file is written again) and new `tests/gui/test_autosave.py` (10, real window: started with the window and its intervals, save after typing stops, periodic save only with changes, new tab, LUCK not active, end of the user's session, text restored after a forced end, nothing saved while the session is restored, close stops the autosave, saving a script). Three of the unit tests and the 10 window tests fail without the change (checked). The fake windows of `test_closeThreads.py`, `test_restartApp.py` and `tests/sql/test_connectionLifecycle.py` got `stopAutosave`, and the order of the close steps of `test_restartApp.py` includes it (after the last save, before the new process).
  - Full suite: Windows 1452 passed, 5 skipped; Linux 1455 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked on Windows and on Linux (WSL, xcb): text typed without executing is restored after LUCK is ended by force (on Windows from the Task Manager; on Linux with `kill -9`, run at the developer's request), typing with a large result does not freeze, and the result is kept after a normal close and start. Everything worked.

#### LUCK-143 — The text cursor of the editor stops being drawn after intensive use, while the editor keeps working
- **Type:** Confirmed (test) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** reported by the developer, who could not reproduce it; registered at the developer's request.
- **Problem (as reported):** after working in an editor for a while with every tool, several cursors included, the text cursor is no longer drawn. With several cursors, their cursors are drawn; when they are stopped, the single cursor is still not drawn. A click moves the cursor and typing continues from there, and a double click selects as usual: only the drawing of the single cursor is missing.
- **Analysis (2026-12-11):**
  - The single cursor is drawn by Qt (`QWidgetTextControl`), which hides it when the editor loses the focus and shows it again when the editor gets it back. The cursors of several cursors are drawn by `MyPlainTextEdit.paintEvent` with its own timer (`blinkCursors`), which explains why they are still drawn. The report fits a state where Qt keeps its cursor hidden while the editor has the keyboard focus, as if a focus-in were missed.
  - Ruled out with the real window (offscreen, a temporary probe that compared the painted cursor area over a blink period, removed afterwards): leaving several cursors with Escape, with Up and Down until one cursor is left, with Ctrl+click and a click, with two Escape after adding cursors from the menu, after Add next occurrence and after cursors at the line borders; typing with several cursors while the autocompletion list opens; the Insert key; opening the search window and coming back. In all of them the cursor was drawn.
  - The debug log of the developer has no uncaught exception from the editor (only old ones from a build), so it is not an error that stopped a method halfway.
  - Lead, not confirmed: closing the autocompletion list with Escape left no widget with the focus in the offscreen probe. The popup does not take the keys there as it does in the real application, so this may not happen on a desktop.
  - Code to review: `MyPlainTextEdit.startMultiCursor` and `plain_text_edit_methods.addCursorToAboveBelow` set a null cursor (`setTextCursor(QTextCursor())`) while several cursors are active; `focusInEvent` / `focusOutEvent` of the editor; the autocompletion popup (`manageAutocomplete`).
- **Information to collect when it happens again:** whether the cursor comes back after changing the tab and back, or after switching to another application (Alt+Tab) and back; the last action before noticing it (autocompletion list, search window, leaving several cursors with Escape or a click); whether it happens only in that tab.
- **Recommended solution:** first reproduce it, with the information above, on a desktop (Windows and Linux). If it is the missed focus-in, a possible protection is to restore the visibility of the cursor when the editor gets the focus or several cursors stop (for example, a focus-out and focus-in of the text control, or `setCursorWidth` again). Do not change the code before it is reproduced.
- **Dependencies:** none. Related to LUCK-140 and LUCK-141 (autocompletion).
- **Completion criteria:** reproduction steps recorded; a test that fails before the change; manual check on Windows and Linux with the steps found. If it cannot be reproduced after the information is collected, a decision with the developer.
- **Reproduced (2026-12-11, Windows):** it happened again to the developer during the manual check of LUCK-145, right after dragging two parameter files (`.sqlp`) from the Downloads folder. Observed then: a caret that does not blink stays drawn at a fixed place; Enter typed before it moves it down with the text, while the real cursor, not drawn, is elsewhere; the debug log has no error. Reproduced on purpose by the developer in the same session:
  1. In a tab, click the editor: the cursor is drawn and blinks.
  2. Drag a `.sqlp` file from the file explorer and drop it on the text of the editor (not on the parameter bar): a fixed caret stays where it was dropped, and the real cursor is no longer drawn.
  3. Dropping a `.sql` file on the editor opens it in a new tab, but the editor where it was dropped keeps the fixed caret.
- **Cause (confirmed by the reproduction and the code):** the fixed caret is the drop indicator of Qt, not the text cursor. While something is dragged over a `QPlainTextEdit`, its `dragMoveEvent` creates an indicator at the drop position (a text cursor of its own, which follows the text as it changes) and the real cursor is not drawn while it exists; Qt removes it in its own `dragLeaveEvent` or `dropEvent`. In `plain_text_edit_methods.newScriptTab`, the editor's `dragEnterEvent` and `dropEvent` are replaced by those of the main window (`window_methods.dragEnterEvent`, `window_methods.dropEvent`), which open `.sql` files and never call the handlers of Qt; `dragMoveEvent` is not replaced. A drop on the editor (accepted for a `.sql` file, ignored otherwise) therefore leaves the indicator forever. The several cursors are drawn by `MyPlainTextEdit.paintEvent`, so they are still drawn. The parameter bar is a `QWidget` and has no such indicator. The parameter typed before (the closing brace added by the editor) is not involved.
- **Recommended solution (updated):** the editor does not insert dropped content (dragging text inside it is already refused by `dragEnterEvent`), so it should not show the indicator: give the editor a `dragMoveEvent` that accepts the files that `dragEnterEvent` accepts without calling the handler of Qt, so no indicator is created. Alternative: after the drop, clear the indicator through the handler of Qt (`QPlainTextEdit.dragLeaveEvent`). A test with the real window that sends drag enter, drag move and drop events with a file to the editor and checks that its cursor is drawn again; it must fail before the change. Manual check on Windows and Linux with the steps above.
- **Implementation (2026-12-11, branch `fix/LUCK-143-editor-drop-indicator`):** authorized by the developer ("implementemos la tarea 143").
  - New `window_methods.dragMoveEvent`: accepts a drag of files or links, as `dragEnterEvent` does, without the handling of Qt, so no drop indicator is created. Bound as `MainWindow.editorDragMoveEvent` (not as `dragMoveEvent`, which would replace the main window's own handler) and given to each editor in `plain_text_edit_methods.newScriptTab`, next to its `dragEnterEvent` and `dropEvent`. What a drop does is unchanged.
  - New `tests/gui/test_editorDropIndicator.py` (5 tests, real window): sends drag enter, drag move and drop (or leave) events to the editor without the focus and compares the painted editor before and after. A `.sqlp` file (its link, also as text, as the file explorer gives it) leaves no indicator and opens nothing; a `.sql` file opens a new tab and the editor where it was dropped has no indicator; a cancelled file drag leaves no indicator; a dragged text is refused and changes nothing; a control checks that the painted editor does not change without a drag. The first two fail without the change (checked); the cancelled drag and the dragged text already behaved well and guard against regressions.
  - Other drags, reviewed at the developer's request and checked with a temporary probe (removed): a dragged text is refused by `dragEnterEvent` (only files and links are accepted), so dragging a selection inside the editor did nothing before and does nothing now, with one cursor or several (Ctrl+click adds or removes a cursor and never starts a drag; a click stops several cursors first); a cancelled file drag was already cleaned by Qt's `dragLeaveEvent`, which is not replaced; a drop that fails (a file that is not `.sql`, or a `.sql` that cannot be opened) leaves nothing, since the indicator is never created. The only visible change: no drop indicator while a file is dragged over the editor, which never inserts what is dropped.
  - Full suite: Windows 1487 passed, 5 skipped; Linux 1490 passed, 2 skipped.
  - **Manual check on Windows (2026-12-11):** done by the developer: a `.sqlp` file dropped on the editor leaves no fixed caret and the cursor is drawn after a click; a `.sql` file dropped on it opens in a new tab and the previous editor keeps a normal cursor; a file dragged over the editor and dropped on the parameter bar is loaded; a cancelled file drag and a text dragged inside the editor (with one cursor and after several) leave the cursor normal.
  - **Verified (2026-12-11):** the same checks done by the developer on Linux (WSL, xcb) passed.

#### LUCK-144 — The tooltip of a tab never says whether its result is partial or full
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the last rounds of LUCK-134.
- **Problem:**
  - `buildTabTooltip` adds the line of the result ("Partial result" or "Full result") only when the type of the tab's result is `'results'`, but the type stored in `tabInfo` is `'base'`, `'status'` or `'result'` (`AsyncExecute` emits `'result'`, and `reportData` stores it): the line is never shown.
  - Its label, `Resultado:`, is written in Spanish in the code, outside the translations.
  - Comments document the wrong value: `MainWindow.py` (`'rType'` of the tab data) and `MyResultTable.py` (the `rType` of the delegate and its docstring) list `'results'`.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `buildTabTooltip`; `src/MyPackages/AsyncExecute.py` (the emitted type); `src/MyPackages/utils/execute_methods.py` → `reportData` (`tab_data['rType'] = rType`). No other place sets the type of a tab.
- **Recommended solution:** compare with `'result'`; take the label from the translations (`tab-tooltips`, a new key in `en-US` and `es-CO`), or show only the translated "Partial result" / "Full result" texts, which already say what they are; correct the comments. A test that builds the tooltip of a tab with a partial and with a full result.
- **Dependencies:** none.
- **Completion criteria:** a test that fails before the change; manual check of the tooltip of a tab after a query cut at the fetch limit and after a full one, on Windows and Linux.
- **Implementation (2026-12-11, branch `fix/LUCK-144-tab-tooltip-result`):** authorized by the developer ("Sí, implementa LUCK-144").
  - `buildTabTooltip` compares the type with `'result'` and adds the translated text alone ("Partial result" / "Full result", "Resul. parcial" / "Resul. completo"), which says what it is: the Spanish label `Resultado:` is removed and no translation key is added. Its docstring describes the behavior.
  - The comments of `MainWindow.py` (tab data) and `MyResultTable.py` (the delegate's `rType` and its docstring) list `'result'`.
  - New `tests/unit/test_tabTooltip.py` (5 tests, fake window): partial and full result lines, no untranslated label, no result line for a status table or an empty tab, and a tab without a file. Three fail without the change (checked).
  - Full suite: Windows 1479 passed, 5 skipped; Linux 1482 passed, 2 skipped.
  - **Manual check on Windows (2026-12-11), first attempt:** the developer saw no tooltip after running queries. Cause, found by reading the callers: the tooltips were only rebuilt when the session is restored, a tab is created, a file is saved and the text becomes unsaved, never when a result arrives; a new tab without a file kept an empty tooltip, which Qt does not show.
  - **Correction (authorized: "Sí, aplica la corrección"):** `execute_methods.reportData` calls `updateTabTooltips` after loading the result in its tab (not for an abandoned query). The fake windows of `tests/gui/test_abandonQuery.py` and `tests/gui/test_statusTableMenu.py` get a stub `updateTabTooltips`. One more test in `tests/unit/test_tabTooltip.py` (6 in all) checks that `reportData` updates the tooltips; it fails without the correction (checked). Full suite: Windows 1480 passed, 5 skipped; Linux 1483 passed, 2 skipped.
  - **Verified (2026-12-11):** the developer checked the tooltips on Windows and on Linux (WSL, xcb): a query cut at the fetch limit shows the partial result line, a small one the full result line, a tab with a file shows its name, path and saved state before it, a status table has no result line, and no untranslated label appears.
  - Not part of this task: the `Saved:` line shows Python's `True` or `False`, not a translated text (noticed while preparing the proposal; not registered: offered to the developer as a separate task).

#### LUCK-145 — Dropping several parameter files and not combining them fails
- **Type:** Confirmed (code reading) · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED
- **Registered (2026-12-11):** found during the last rounds of LUCK-134.
- **Problem:** when several parameter files (.sqlp or .txt) are dropped on the parameter bar, LUCK asks whether to open them in a single block. Answering No calls `openFileP(False, final_list)`, which loads the whole list as if it were one file (`addParmScriptTab(list)`); `YamlHandler` rejects a list with `TypeError` (checked: `path should be string, bytes, os.PathLike or integer, not list`). `dropEventParam` only catches `ValueError`, so the error reaches the exception hook of LUCK (LUCK-078): it is logged and shown, and no parameters are loaded.
- **Evidence:** `src/MyPackages/utils/window_methods.py` → `dropEventParam`, `openFileP`; `src/MyPackages/utils/plain_text_edit_methods.py` → `addParmScriptTab`.
- **Recommended solution:** a tab has one parameter file, so not combining several has no meaning of its own: decide with the developer between not asking (always combining them, as Yes does) or, with No, loading none (cancel). A test with the real window that drops two files and answers No.
- **Dependencies:** none.
- **Completion criteria:** a test that fails before the change; manual check of dropping one and several parameter files on Windows and Linux.
- **Decision (2026-12-11):** the developer chose not to ask and always combine the files ("autorizo opcion A").
- **Implementation (2026-12-11, branch `fix/LUCK-145-drop-parameter-files`):**
  - `dropEventParam` combines several dropped files with `openBlockFilesP`, as the Yes answer did, without the question; one file is loaded as before. `openFileP` and `openBlockFilesP` are unchanged. Its docstring describes the behavior.
  - The texts `open-file.openP1` and `open-file.openP2` of the question are no longer used; they stay in the language files.
  - New `tests/gui/test_dropParameterFiles.py` (2 tests, real window, the folder of LUCK's files in a temporary folder, a question answered No): two dropped files are combined into `combined_params.sqlp` without a question, the last file winning for a shared parameter; one dropped file is loaded as it is, without a question or a combined file. The first fails without the change with the `TypeError` of the task (checked).
  - Full suite: Windows 1482 passed, 5 skipped; Linux 1485 passed, 2 skipped.
  - **Manual check on Windows (2026-12-11):** done by the developer: one `.sqlp` file dropped on the parameter bar is loaded without a question, several are combined into a new `combined_params` file without a question, and a file of another type does nothing.
  - **Verified (2026-12-11):** the same checks done by the developer on Linux (WSL, xcb) passed.

#### LUCK-147 — Unused Sphinx make files in `docs` build without treating warnings as errors
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-11, Windows and Linux)
- **Registered (2026-12-11):** raised by the developer, who asked whether `docs/Makefile` and `docs/make.bat` were still needed; registered and authorized together ("si").
- **Problem:** `docs/Makefile` and `docs/make.bat` are the files generated by `sphinx-quickstart`. Nothing uses them: the development guide (`docs/DEVELOPMENT.md`), the workflow that publishes the reference (`.github/workflows/docs.yml`) and `tests/unit/test_sphinxDocs.py` build with `python -m sphinx -W -b html docs/source docs/build/html`, and the test checks that the workflow uses that command. `make html` builds without `-W`, so a contributor using it would see a successful build where the tests and the workflow fail on the same warnings.
- **Evidence:** a search of the repository finds no reference to `make html`, `Makefile` or `make.bat` outside the two files themselves.
- **Recommended solution:** remove both files; the documented command works the same on Windows and Linux.
- **Dependencies:** none (related to LUCK-130, LUCK-131 and LUCK-133, which set up the Sphinx build).
- **Completion criteria:** the files removed and no reference left; `tests/unit/test_sphinxDocs.py` and the full suite on Windows and Linux.
- **Implementation (2026-12-11, branch `chore/LUCK-147-remove-sphinx-make-files`):** `docs/Makefile` and `docs/make.bat` removed; nothing else changed.
- **Verified (2026-12-11):** no reference to the files is left; `tests/unit/test_sphinxDocs.py` passed (16), and the full suite: Windows 1487 passed, 5 skipped; Linux 1490 passed, 2 skipped. No manual check is needed: LUCK itself does not use them.

#### LUCK-166 — The limits of the SQL splitter and of the parameter substitution are not documented
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: wiki EN/ES, `test_wiki.py`)
- **Registered (2026-12-13):** audit A3 §3 (design limitations); phase D.
- **Problem:** the splitter was designed for Impala, Hive and MySQL (LUCK-028), and some of its rules are wrong for other databases: inside quotes a backslash is always an escape, so in SQL Server, Oracle or PostgreSQL a string such as `'C:\'` never closes and the rest of the text becomes one statement; `$$` bodies, nested comments, `#` comments and `GO` batches are not handled. Parameters are replaced as plain text, with no quoting: a value with `;`, `--` or `'` reaches the driver as it is. A user cannot know any of this.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:66-69` (`findQuotedEnd`); `src/MyPackages/AsyncExecute.py:16-26` (`applyParams`).
- **Recommended solution:** describe the limits in the wiki pages on the editor and queries and on parameters (both languages), with the advice of checking parameter values that come from files or the clipboard; optionally, a warning when a value contains `;` or `--`. A dialect option would be part of LUCK-165.
- **Dependencies:** none. Related to LUCK-028, LUCK-165 and LUCK-170.
- **Completion criteria:** the wiki pages updated in both languages; `test_wiki.py` passes.
- **Result (2026-12-14, branch `docs/LUCK-166-splitter-limits`):** each limit was first checked with the functions of `MyPackages.core.sqlText`: `'C:\'` keeps the rest of the script in one statement; a `$$` body is split at its `;`; a nested comment ends at the first `*/`; a `#` comment is kept and split; `GO` is not a separator; `applyParams` writes `O'Brien` and `1; DROP TABLE t --` as they are, after the script is split. "Editor and queries" (EN/ES) gains the list of these limits with advice; "Parameters" (EN/ES) gains the section "Values are text" (quotes, `;` and `--` in values, checking values from files or the clipboard). The optional warning for values with `;` or `--` was not added (left with the dialect option of LUCK-165). `test_wiki.py`: 228 passed. Documentation only: the full suite was not run for this change.

---

### 3.13 Data-engineering capabilities

Capabilities proposed by the audit A3 (§8) for data engineers. The type **Feature** and its priorities are described in section 1.

#### LUCK-164 — The schema tree only works with Impala and Hive
- **Type:** Confirmed (code reading) · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-17: Impala, SQLite, Access and PostgreSQL checked; the full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §3 C9 and §8 F1; phase E.
- **Problem:** the tree lists databases and tables with `SHOW DATABASES` and `SHOW TABLES IN`, which only Impala, Hive and a few others understand; with SQL Server, PostgreSQL, Oracle or SQLite it stays empty (the wiki says so). The portable ODBC catalog functions of pyodbc (`cursor.tables()`, `cursor.columns()`, `getinfo(SQL_DBMS_NAME)`) are never used.
- **Evidence:** `src/MyPackages/AsynTree.py:97`, `:107`; `src/MyPackages/AsyncMetadata.py`; `src/MyPackages/MyTreeView.py`.
- **Recommended solution:** a metadata provider chosen by the DBMS name: the current Impala SQL for Impala and Hive (unchanged behavior), the ODBC catalog functions otherwise. Lazy loading (one database or schema at a time) and the existing cache (`session_tree.json`), in the existing threads.
- **Dependencies:** none. LUCK-185, LUCK-192 and LUCK-204 depend on it.
- **Completion criteria:** tests with a fake catalog; the tree fills from a SQLite DSN on Linux (LUCK-169) and from SQL Server or PostgreSQL on Windows (manual check recorded); Impala behaves as before (manual check with `dsn_impala` recorded); the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-164-catalog-tree`):**
  - **Implementation:** new `src/MyPackages/core/metadataCatalog.py` (no Qt): `dbmsName` (`getinfo(SQL_DBMS_NAME)`), `usesShowStatements` (Impala, Hive), `readTree`, `readTables`, `describeTable`. Impala and Hive keep `SHOW DATABASES`, `SHOW TABLES IN` and `describe db.table;`. Other databases use `cursor.tables()` (types TABLE and VIEW, grouped by schema, else catalog, else `main`) and `cursor.columns()` (columns name, type, comment, like DESCRIBE; the search arguments are patterns, so the rows are checked by name, and a rejected schema or catalog argument falls back to the next search). `AsyncTree.downloadTree` takes the connection; `AsyncMetadata` gains the kinds `treeTables` and `treeColumns`, used by **Update DB** and by a click on a table (`requestMetadata` gains a `payload` keyword). The assistants keep their DESCRIBE (Impala, LUCK-165). Not lazy per schema: the catalog is read in one call per refresh (a refresh of one schema filters it).
  - **Tests:** `tests/unit/test_metadataCatalog.py` (19, fake catalog), a worker test in `test_asyncMetadata.py`, a real SQLite test in `tests/realdb` (tree and columns against `sqlite_master` and `PRAGMA table_info`); `FakeConnection.getinfo` reports Impala. Full suite: Windows 1893 passed, 15 skipped; Linux (WSL) 1896 passed, 12 skipped; realdb with `LUCK_TEST` 10 passed.
  - **Manual checks (scripted, read-only):** `dsn_impala` in the real window: the tree, **Update DB** and the description of a table as before. Linux, real window with the SQLite DSN `LUCK_TEST`: `main` with its tables, update and description. Windows, a temporary Access file made with the Windows driver: tables and a view, columns. The Windows Excel driver reports the sheets as `SYSTEM TABLE`, so its tree stays empty (LUCK-211).
  - **Pending for VERIFIED:** a check with SQL Server or PostgreSQL on Windows (no such DSN on the development machine).
- **Verification (2026-12-17):**
  - **PostgreSQL check (scripted, read-only):** PostgreSQL 16.16 with the psqlODBC driver 16.00 (`PostgreSQL Unicode`), installed in WSL (Ubuntu 24.04) at the developer's request; a test database with fictitious data (schemas `ventas` and `public`, two tables, a view) and the DSN `LUCK_PG`. The catalog functions: DBMS `PostgreSQL`, no SHOW statements, the tree `public` and `ventas` with their tables and the view, the columns of a table (name, type). The real window (offscreen): the tree, **Update DB** and the description of a table.
  - **Criterion on Windows:** the developer chose to check PostgreSQL in WSL instead of on Windows, since the development machine has no SQL Server or PostgreSQL; the catalog code is the same on both systems, and the Windows ODBC catalog path was already checked with the Access driver.
  - **Observation:** psqlODBC returns an empty `REMARKS` from `SQLColumns` even for a column with a comment (`col_description` returns it), so the comment column of the description stays empty with this driver. A driver behavior, not a defect of LUCK.
  - **Full suite** (at the current head of the release branch, unchanged code since): Windows 2243 passed, 19 skipped; Linux (WSL) 2246 passed, 16 skipped.

#### LUCK-165 — The assistants, templates and default DSN belong to one organization: an optional profile
- **Type:** Improvement · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: pack and default tests, real first start, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §3 C13 and §8 F7; phase E.
- **Problem:** the defaults shipped with LUCK follow one organization's Impala conventions: the default DSN `dsn_impala`; the assistants "Count by f_analisis", "Count by ingestion", "Show zones LZ"; templates on the schema `proceso`, the zones `{STARTING_ZONE}`/`{END_ZONE}` and the columns `ingestion_*`, including `DROP TABLE … PURGE`; the query of `ingestionCountQuery`. Other users and other databases get assistants that do not apply to them.
- **Evidence:** `src/resources/settings/config_session.yaml:4`; `src/resources/settings/config_assistant.yaml`; `src/resources/settings/config_templates.yaml`; `src/MyPackages/MyTreeView.py:21-33`.
- **Decision of the developer (2026-12-13):** they become an optional profile.
- **Recommended solution:** generic defaults (no default DSN, assistants and templates valid for standard SQL); the current ones moved to an optional profile (for example "Impala — ingestion zones") that the user can choose, with the dialect as part of the profile. Users who already have the current settings keep them (the merge of LUCK-037 does not overwrite their files). Update the wiki pages in both languages.
- **Dependencies:** none. Related to LUCK-164 and LUCK-192.
- **Completion criteria:** a new installation shows the generic assistants; choosing the optional profile gives the current ones; existing user settings are not changed (tests); the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-165-optional-assistant-pack`):**
  - **Defaults:** `config_session.yaml` has no default DSN (`prede_dsn: ''`); the status bar then says "No DSN chosen: choose one in SQL > Select DSN" (key `status-bar.no-dsn`). `config_assistant.yaml` and `config_templates.yaml` keep the general items; the organization's items moved, unchanged, to the optional pack `src/resources/packs/impala-ingestion` (assistants "Count by ingestion", "Count by f_analisis", "Show zones LZ", "Show tables of zone"; templates "Copy table", "Create table", "Duplicates validation", "Group by ingestions", "Ingestions", "Ingestions bigint", "Order by ingestions", "Row number", "Select from"). Two general assistants replace the zone ones: "Show databases", "Show tables of database". The general files plus the pack give exactly the previous items (checked by script).
  - **Choosing the pack:** **SQL** > **Add assistants and templates** lists the folders of `AppPaths.settingPacksDir`, by the name of the `setting-packs` section of the language file ("Impala — ingestion zones" / "Impala — zonas de ingesta"). `window_methods.addSettingPack` adds only the items the user does not have (an item with the same name keeps the user's value; nothing is removed) and the window offers to restart, since the menus are built at the start. A pack that cannot be read is reported and changes nothing.
  - **Existing users:** unchanged: the version merge keeps the user's `prede_dsn` and does not complete the assistant and template files (`test_prepareEnvironment.py`); a user with the previous items gets "nothing was added" from the pack.
  - **Decisions to review:** the general items keep the Impala statements that are not specific to the organization (`COMPUTE STATS`, `DESCRIBE`, `SHOW CREATE TABLE`, `LIMIT`): LUCK is written for Impala and Hive, and the dialect of the items is left to LUCK-192. The wiki page on settings files said that a new template reaches existing users; it was corrected (templates and assistants are not merged).
  - **Tests:** new `tests/gui/test_settingPacks.py` (9: the general files have no item of the organization and no DSN, the pack holds its items, no pack folder, adding only the missing items, adding twice, a pack that is not a dictionary, the menu of the real window adds the pack and offers the restart, a pack that cannot be read, the status bar without a DSN); `test_treeAssistants.py` uses the general files plus the pack, and checks the tree menu of a new installation. Real first start without DSN (script): the status bar asks for a DSN, no warning logged. Full suite: Windows 1903 passed, 15 skipped; Linux (WSL) 1906 passed, 12 skipped; `test_wiki.py` passes.

#### LUCK-185 — Autocompletion with the names of the tables and columns
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-18: fake catalog tests, typing measured on 200,000 names, real PostgreSQL check, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F1b; phase E.
- **Problem:** autocompletion only offers a static word list; it knows no table or column of the connected source.
- **Evidence:** `src/MyPackages/MainWindow.py:381`; `src/resources/settings/config_autocomplete_list.yaml`; `MyPlainTextEdit.completerModel`.
- **Recommended solution:** add the names of the metadata provider (LUCK-164) to the completion model: databases and tables from the tree, and the columns of the tables described or used in the current query, loaded in the metadata thread.
- **Dependencies:** depends on LUCK-164.
- **Completion criteria:** tests with a fake catalog; the list never blocks the editor (measured on a large catalog); the autocompletion tests pass on Windows and Linux.
- **Result (2026-12-18, branch `feat/LUCK-185-catalog-completion`):**
  - **Implementation:** new `src/MyPackages/core/completionNames.py` (no Qt): `completionWords` (one list without repetitions, sorted without case), `treeNames`, `columnNames` (without the section rows of a DESCRIBE), `referencedTables` (the tables of the tree after FROM or JOIN, without comments and string literals). The editors share one `QStringListModel` of the window (`completionModel`), sorted, so the completer searches it by halves (`CaseInsensitivelySortedModel`). The words: `levelOne`, the databases or schemas and tables of the tree, and the columns of the current DSN, from a description in the tree and, one second after typing stops, from the metadata worker for the tables of the query of the cursor (at most 3 per pause, once per DSN and table, nothing without a connection). The list is rebuilt when the tree is read, a database is updated, columns arrive or the DSN changes.
  - **Defects found and fixed while measuring:** the width of the list measured every match (`sizeHintForColumn`), and the list laid out each row: a short prefix that matched 200,000 names made a key wait 4.2 s. Now only the first 50 words are measured and the rows have one height (`setUniformItemSizes`).
  - **Measurement (scripted, real window):** 200,000 names (50 schemas of 4,000 tables): typing a 36-key query with a list of up to 200,000 matches, at most 19.5 ms per key on Windows (mean 4.0) and 12.9 ms on Linux (mean 2.0); rebuilding the list, 147 ms on Windows and 171 ms on Linux, once per change of the names.
  - **Real check (scripted, read-only):** the DSN `LUCK_PG` (PostgreSQL 16 in WSL): the tree names in the list; after a pause, the columns of `ventas.pedidos` read from the query; `tot` offers `total`; the description of `public.perros` adds its columns.
  - **Tests:** `tests/unit/test_completionNames.py` (32), `tests/gui/test_completionSource.py` (11, including the sorted search against a full reading with accents and `ß`), tree view tests (+3), the DSN change (lifecycle test); the light fakes of the window gained the new methods. Full suite: Windows 2290 passed, 19 skipped; Linux (WSL) 2293 passed, 16 skipped.
  - **Limits:** the columns of a query come only from tables of the tree written after FROM or JOIN (not from a comma list); a table whose columns failed to load is not asked again in the session; Impala was not checked in the real window for this task (the requests are the DESCRIBE of the tree, already checked in LUCK-164).

#### LUCK-186 — A richer, searchable query history
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: history, filter and executor tests, real window on dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F2; phase E.
- **Problem:** the history keeps 100 rows with the type, time, query and parameters; it has no DSN, duration, status or row count, and it cannot be searched.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:1363`, `:1449` (`processHistory`); `SessionHandler.normalizeHistory`.
- **Recommended solution:** add the DSN, duration, status and rows; a migration in `normalizeHistory` for older sessions; a filter box on the history table; the row limit as a setting.
- **Dependencies:** none.
- **Completion criteria:** tests: an older session file loads with the new columns empty; the filter; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-186-richer-history`):**
  - **Columns:** the history keeps `type`, `time`, `query`, `params`, `dsn`, `seconds`, `status` (`executed` or `failed`, translated when shown) and `rows` (the rows of the result; empty for a statement without a result or whose rows are not downloaded, as in a block). `normalizeHistory` gives the four former columns the new ones empty. The DSN is the one of the session.
  - **Details:** `AsyncExecute` emits a new signal `statementFinished(query, params, details)` after each statement, connected to `processHistory` (which gains an optional `details` argument) instead of `inProcess`, which is still emitted; an abandoned executor is detached from it too.
  - **Filter:** a box "Filter the history" above the table (`showHistory`) shows the rows with its text in any column, in any letter case; a new row respects it.
  - **Row limit:** `history-rows` in `config_app.yaml` (100 by default, 1 to 10000), resolved at start with the administrator's policy like the other whole-number settings (`resolveHistoryRows`).
  - **Column widths:** a session with the four former widths loads (the new columns keep their default width) and a width of a new column is kept (`rememberHistoryColumnSize`); the distributed session has eight widths.
  - **Tests:** `tests/unit/test_queryHistory.py` (updated, plus: older session with the new columns empty, details kept and translated, the filter, the row limit, 6 cases of the setting), `tests/sql/test_AsyncExecute.py` (3: rows and status of a result, a block without rows, a failed statement), new `tests/gui/test_historyFilter.py` (4, real window: a former session with its widths, the filter box, a new row and the filter, the width of a new column). First full run: the Sphinx build rejected the indentation of the signal docstring (fixed in 058a83c). Then Windows 1920 passed, 15 skipped; Linux (WSL) 1923 passed, 12 skipped.
  - **Manual check (scripted, read-only):** real window on `dsn_impala`: a block (`SELECT 1`, then a statement with a syntax error) and a single `SELECT * ... LIMIT 3` give the DSN, the seconds, `executed`/`failed` and 3 rows; the filter shows one row.

#### LUCK-187 — Profile a result: nulls, distinct values, ranges and the most frequent values
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: computation and window tests, real result of dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F3; phase E.
- **Problem:** to understand a result, the user has to write the aggregate queries by hand.
- **Recommended solution:** a "Profile" action on the results that computes with Polars, per column, the null %, distinct count, min, max, top values and a histogram, shown in a window like the copy window; when the result is partial, the window says so (the partial/full flag). Optional later: a template that profiles the whole table in the database.
- **Dependencies:** none. LUCK-189 and LUCK-204 may use it.
- **Completion criteria:** tests of the computation (types, nulls, empty result, partial result); the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-187-result-profile`):**
  - **Computation:** new `src/MyPackages/core/resultProfile.py` (Polars, no Qt): `profileFrame` gives one row per column, as text: type, rows, nulls, % nulls, distinct values (nulls left out), minimum and maximum (numbers, dates and times, texts, booleans; NaN left out of the range), the five most frequent values with their counts (ties in the order of their values), and a histogram of the finite numbers in 8 ranges of equal width (bar characters). Nested columns get only their counts. The counts use fixed column names, so a column of the user named like them is profiled (found by a test).
  - **Window:** **Profile the results**, a new action at the end of the cell menu of a result table, calls `window_methods.profileResults(table)`: the profile of the results as they are shown (filters and order), with translated headers, in a `ResultCopyWindow` (new optional argument `titleText`), kept and closed like the copies. A partial result (the `fetched` flag of its tab) is profiled on its fetched rows, and the title says how many. A status table or an empty table gives a message.
  - **Tests:** new `tests/unit/test_resultProfile.py` (17 tests, 21 cases: columns and order, numbers with nulls, floats with NaN, texts, dates and booleans, nested columns, a column of nulls, an empty result, a result without columns, a partial result, the frequent values and their ties, a column named like the counts, 5 histogram cases), new `tests/gui/test_resultProfileWindow.py` (4, real window: the profile of the filtered results, the title of a partial result and of a full one, a status table), `test_ResultTableCellMenu.py` (the fifth action). Full suite: Windows 1943 passed, 15 skipped; Linux (WSL) 1946 passed, 12 skipped.
  - **Manual check (scripted, read-only):** the profile of `SELECT * FROM default.luck_dogs` (24 rows, 6 columns) on `dsn_impala` in the real window: counts, ranges, frequent values and histograms as expected. Not done: the optional template that profiles a whole table in the database.

#### LUCK-188 — Export results to Parquet and NDJSON
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: export tests read back, real result of dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F4; phase E.
- **Problem:** results can only be saved as CSV or Excel; data pipelines usually exchange Parquet or JSON lines.
- **Recommended solution:** Parquet and NDJSON filters in the save dialog (`toFile_save`), written with Polars (`write_parquet`, `write_ndjson`); the same formats in the silent mode through LUCK-196.
- **Dependencies:** none. Related to LUCK-160 and LUCK-196.
- **Completion criteria:** export tests read the files back with the same types; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-188-parquet-ndjson-export`):** `ResultExport.writeResult` writes `'parquet'` (`write_parquet`, native to Polars: pyarrow is not needed) and `'ndjson'` (`write_ndjson`). The **Save as** dialog of `toFile` offers "Parquet file (*.parquet)" and "JSON lines file (NDJSON) (*.ndjson)" (keys `save-files.toFile8`, `toFile9`); a typed `.csv`, `.xlsx`, `.parquet` or `.ndjson` decides the type (`savedFileTypes`), otherwise the filter does; a `.csv` saved with another filter uses the comma, as before. NDJSON has no decimal type: decimals are written as text, which keeps every digit; dates are ISO text. The silent mode is left to LUCK-196. Tests (`tests/export/test_exportFiles.py`, 8 new cases): Parquet read back with the same schema and values (integers, floats, decimals, texts with quotes and line breaks, booleans, dates, datetimes, 64-bit integers, nulls); NDJSON one object per row, read back with the same values (decimals read as text and cast); the typed extension or the filter decides (5 cases); a result that Parquet cannot hold (objects) is reported. Real result of `dsn_impala` (24 rows: integers, texts, floats, `DECIMAL(9,2)`, timestamps) written and read back equal in both formats (script, read-only). Full suite: Windows 1951 passed, 15 skipped; Linux (WSL) 1954 passed, 12 skipped; `test_wiki.py` passes. Wiki Results EN/ES updated.

#### LUCK-189 — Data-quality assertions in a block of queries
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: syntax and check tests, window and silent mode on dsn_impala, real SQLite tests, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F5; phase E.
- **Problem:** checking data (no duplicates, no rows out of range, a non-empty load) needs the user to read each result.
- **Recommended solution:** an assertion written in the heading of a query (for example `--#assert empty`, `--#assert rows >= 1`), checked after the query runs; the result shown in the status table, and in the silent mode a new exit code (for example 4) when an assertion fails. The syntax must not change the block navigation of `--#` headings.
- **Dependencies:** none. Related to LUCK-187 and LUCK-196.
- **Completion criteria:** tests of the syntax and of the checks in the window and in silent mode; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-189-row-assertions`):** new module `MyPackages.core.rowAssertions` (without Qt): a line comment `--#assert empty`, `--#assert not empty` or `--#assert rows <op> N` (`=`, `==`, `!=`, `<>`, `<`, `<=`, `>`, `>=`) belongs to the statement it is written in or to the next one; several must all hold. The `--#-` headings and their navigation are not changed (the mark is a different comment). `queryRunner.countRows` counts the rows left on a cursor in batches, without keeping them. Window: `runQueries` reads the assertions from the editor text (aligned with the statements as the "Go to query" anchors; a text that does not match gives none) into a hidden `assert` column of the status table; an invalid assertion shows a message and runs nothing. `AsyncExecute.checkAssertions` counts the rows (a single query: the rows shown, plus the rest past the fetch limit; a block: the cursor; **Query and save**: the saved frame), and a condition not met marks the query as failed with "Assertion not met: <condition> (<n> rows)", stops the block and saves no file; a statement without a result set fails. The query history records the counted rows. Silent mode: `readScriptStatements`, `checkRows`, exit code 4 (`exitAssertion`); rows that fail are not saved; an invalid assertion ends with code 2. Tests: `tests/unit/test_rowAssertions.py` (34 cases), `tests/sql/test_AsyncExecute.py` (+6), `tests/unit/test_executeMethods.py` (+3), `tests/unit/test_silentRun.py` (+7 cases), `tests/realdb/test_realOdbc.py` (+2, SQLite in WSL: 12 passed). Real window on `dsn_impala` with a fetch limit of 5 (script, read-only): `rows = 24` holds with 5 rows shown, `rows > 24` fails with its message, a block stops at its failed `empty` and leaves the third query waiting; the silent mode ends with 4 and with 0 (CSV saved). Full suite: Windows 2002 passed, 17 skipped; Linux (WSL) 2005 passed, 14 skipped; `test_wiki.py` passes. Wiki Block execution and Silent mode EN/ES, `docs/DEVELOPMENT.md` and Sphinx updated.

#### LUCK-190 — Optional typed parameters with default values
- **Type:** Feature · **Priority:** 🟡 P2 · **Status:** 🟩 VERIFIED (2026-12-14: tests of each type, escaping and colon parameters; window and silent mode on dsn_impala; full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F6; phase E.
- **Problem:** parameters are untyped text: the user writes the quotes of strings, joins lists by hand and has no dates relative to today.
- **Recommended solution:** an opt-in syntax such as `{region:str}` (adds and escapes the quotes), `{ids:list}`, `{d:date=today-1}`, implemented once in `applyParams` so that the window and the silent mode stay the same. The current pattern already accepts `:`, so existing scripts that use a colon inside braces must keep working (search the cases first).
- **Dependencies:** none. Related to LUCK-166 and LUCK-170.
- **Completion criteria:** tests of each type, of escaping and of existing parameters with `:`; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-190-typed-parameters`):** new module `MyPackages.core.typedParameters` (without Qt). A placeholder written exactly `{name:type}` or `{name:type=default}`, with the types `str` (quoted, quotes doubled), `num` (checked number), `list` (items separated by commas or line breaks, each quoted), `numlist` (checked numbers) and `date` (`YYYY-MM-DD`, `today`, `today-N`, `today+N`, written quoted; relative dates are evaluated when the query runs), is written by `applyParams`, shared by the window and the silent mode. Any other text between braces (`{12:30}`, `{a:other}`, `{"a":1}`) is an ordinary parameter, unchanged; the bundled settings contain no colon parameter. The parameter keys stay the placeholders as written, so `{region}` and `{region:str}` are two fields. Window: `verifyFilterParams` fills an empty typed field with its default (shown as the field's placeholder text), does not count it as missing, and reports values that do not fit their type (new key `execution.msgs.param-invalid`) without running. Silent mode: `bindParams` fills a typed parameter from the value of its name (`--params '{"region": "North"}'` fills `{region:str}`) or as written, then its default; an invalid value ends with code 2. `docs/DEVELOPMENT.md` also corrected: a parameter without a value runs nothing in silent mode (it said it was left as written). Tests: `tests/unit/test_typedParameters.py` (49 cases), `tests/unit/test_executeMethods.py` (+3), `tests/unit/test_silentRun.py` (+5), `tests/sql/test_AsyncExecute.py` (+1), `tests/gui/test_paramsManagerTabs.py` (+1). Real window on `dsn_impala` (script, SELECT of literals): `{r:str}` = `O'Brien`, `{d:date=today-1}` empty (placeholder `today-1`) gave 2026-12-13, `{n:num=2}` default, `{c:list}` and `{i:numlist}` in `IN`; the silent mode saved the same row and ended with 2 for `1,two`. Full suite: Windows 2062 passed, 17 skipped; Linux (WSL) 2065 passed, 14 skipped; realdb SQLite 12 passed; `test_wiki.py` passes. Wiki Parameters EN/ES updated.

#### LUCK-191 — Compare two results
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: comparison and window tests, real results of dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F8; phase E.
- **Problem:** comparing two results (before and after a change, two environments) needs manual work outside LUCK.
- **Recommended solution:** compare the result of a tab with another tab or a copy window on key columns chosen by the user (Polars joins): added, removed and changed rows, with a summary. Limited to the fetched rows, stated in the window.
- **Dependencies:** none.
- **Completion criteria:** tests of the comparison; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-191-compare-results`):** new module `MyPackages.core.resultCompare` (without Qt): `compareFrames(first, second, keys)` joins on the keys (as text, so an integer key matches a text one; null keys match), and lists one line per difference: `removed` (only in the first), `added` (only in the second) and, per changed row, one `changed` line per changed column with both values as text. Values of the same type or two numbers are compared as they are, others as text; two nulls are equal. The summary counts the added, removed, changed and unchanged rows and names the columns only in one result (not compared). A missing, repeated or reserved key (`change`, `column`, `first`, `second`) is a `CompareError`. Window: **Compare with another result** in the cell menu of a result (`MyResultTable.compareAction`); `window_methods.comparableResults` lists the other tabs and copy windows with results; two `QInputDialog` steps choose the other result (taken as the earlier one) and the key columns (the first common column proposed); the differences open in a `ResultCopyWindow` with translated headers and kinds, the summary in its title, and a note when a result is partial (fetched rows only). i18n `tab-result.compare.*` and `cell-menu.compare`. Tests: `tests/unit/test_resultCompare.py` (12), `tests/gui/test_resultCompareWindow.py` (6), `test_ResultTableCellMenu.py` (six actions). Real results of `dsn_impala` (script, read-only): `luck_dogs` has repeated rows, and the repeated `dog_id` was reported; with `SELECT DISTINCT`, a copy compared with a query without one row and with one name changed gave 1 removed, 1 changed (`dog_name`), 10 unchanged. Full suite: Linux (WSL) 2084 passed, 14 skipped; Windows: a first run had 1 failure in `test_sphinxDocs.py::testTheBuildDoesNotTouchTheUserFolder` (passed alone; registered as LUCK-212), the second full run passed: 2081 passed, 17 skipped. `test_wiki.py` passes. Wiki Results EN/ES and Sphinx updated.

#### LUCK-192 — View the execution plan of a query
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-18: sample plan tests, real check on dsn_impala, PostgreSQL and SQLite, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F9; phase E.
- **Problem:** "Explain" is an assistant that runs `explain` + the query and shows the plan as plain rows; it only fits Impala.
- **Evidence:** `src/MyPackages/utils/execute_methods.py:1260`.
- **Recommended solution:** the EXPLAIN chosen by the dialect (from LUCK-164), the plan in a monospace window; for Impala, warnings on scans without partition filter, exchanges and missing statistics.
- **Dependencies:** depends on LUCK-164. Related to LUCK-165.
- **Completion criteria:** tests of the parsing of sample plans; manual check on `dsn_impala` (recorded); the full suite passes on Windows and Linux.
- **Result (2026-12-18, branch `feat/LUCK-192-query-plan`):**
  - **Implementation:** new `src/MyPackages/core/queryPlan.py` (no Qt): `planQuery` (one statement without comments; refuses none, several, or one that is already an EXPLAIN, since EXPLAIN ANALYZE runs the query), `explainStatement` (EXPLAIN for Impala, Hive, PostgreSQL, MySQL, MariaDB; EXPLAIN QUERY PLAN for SQLite; None for SQL Server, Oracle and the file drivers), `planLines` (one column, the SQLite tree, an aligned table for several columns), `impalaWarnings` (tables without statistics, scans of every partition of a table with several, BROADCAST exchanges), `readPlan`. `AsyncMetadata` gains the kind `plan` (its own connection, its own thread). New **SQL** > **View the execution plan** (`showQueryPlan`, `endQueryPlan`, `informQueryPlan`); the assistant `Explain` opens it instead of running `explain` in the results. The plan opens in a `ResultCopyWindow` (one line per row, warnings first, the fixed font of the system), like the profile, the comparison and the local SQL.
  - **Tests:** `tests/unit/test_queryPlan.py` (35, with plans read from Impala, PostgreSQL and SQLite), `tests/gui/test_queryPlanWindow.py` (11), a worker test in `test_asyncMetadata.py`. Full suite: Windows 2338 passed, 19 skipped; Linux (WSL) 2341 passed, 16 skipped.
  - **Manual checks (scripted, real window, EXPLAIN only, no query run):** `dsn_impala`: a join with GROUP BY gives its plan with two missing statistics warnings and one BROADCAST warning; a count gives one missing statistics warning; `explain analyze` is refused. WSL: `LUCK_PG` (the PostgreSQL plan with its indentation) and `LUCK_TEST` (the SQLite steps); EXPLAIN ANALYZE refused.
  - **Decisions for review:** the plan opens in a copy window instead of a dedicated text window (same features: copy, filter, save); the warning for scans of every partition was checked with a sample plan only (the Impala test tables are not partitioned); there is no warning for HASH exchanges (every distributed plan has them), only for BROADCAST ones.

#### LUCK-193 — SQL over the results and local files
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-17: tests of the queries over registered results, real window on dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §8 F10; phase E.
- **Problem:** to join or filter results already fetched, or a CSV or Parquet file, the user must load them into a database.
- **Recommended solution:** a "Local" pseudo-connection that registers the results of the tabs (and later files) in `pl.SQLContext`; clearly labeled, because its SQL dialect is not the database's. DuckDB would be a later option (larger package; evaluation needed).
- **Dependencies:** depends on LUCK-179.
- **Completion criteria:** tests of queries over registered results; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-17, branch `feat/LUCK-193-local-sql`):** new module `MyPackages.core.localSql` (without Qt): `tableName` makes a table name of each title (lowercase ASCII letters, digits and `_`; `t_` before a leading digit or an SQL word; a number for a repeated name), `localTables` registers the results, `localQuery` accepts only one query that reads (`SELECT` or `WITH`, comments removed) and `runLocalSql` runs it in a new `pl.SQLContext` each time, so no statement can change what the next query sees (polars itself accepts `DELETE` and `CREATE TABLE` over its context). Errors are a `LocalSqlError` with a reason (`no-query`, `several`, `not-reading`, `failed`) that the window translates; a panic of polars is caught too. The table functions of polars (`read_csv`, `read_parquet`, ...) read local files in the same query, which covers the files of the title. Instead of a pseudo-connection in the DSN menu, which would change the connection flow, the window has **SQL** > **Query the results** (`queryResultsLocally`): the selection or the query at the cursor runs over the results of the tabs and copy windows (`comparableResults`), and the rows open in a `ResultCopyWindow` titled "Local SQL (polars) - Tables: ..."; a partial result is named in the title; a refused query is explained with the table names. Parameters are not replaced. i18n `sql.query-results` and `tab-result.local-sql.*`; wiki Results EN/ES (SQL over the results); Sphinx page. Tests: `tests/unit/test_localSql.py` (22 cases) and `tests/gui/test_localSqlWindow.py` (7). Real window on `dsn_impala` (script, read-only queries): a copy of `SELECT DISTINCT * FROM default.luck_dogs` joined locally with a tab of the counts per breed gave the same 12 rows as the same join run on Impala; `DELETE FROM <tab>` was refused locally (it never uses the connection). Full suite: Windows 2228 passed, 19 skipped (on `90897fe`); Linux (WSL) 2231 passed, 16 skipped (on `d117c60`; the later commit only changes the window title). `test_wiki.py` passes.

#### LUCK-194 — One data source per tab
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §8 F11; phase E.
- **Problem:** the DSN menu is an exclusive group: every tab uses the same connection, so working with two sources means changing the DSN back and forth.
- **Evidence:** `src/MyPackages/utils/create_menus.py:251`.
- **Recommended solution:** a registry of connections by DSN, the DSN saved per tab in the session, and the status bar, the metadata and the history following the active tab. Architectural change: plan to be approved before starting.
- **Dependencies:** depends on LUCK-153 and LUCK-179.
- **Completion criteria:** defined in the approved plan.

#### LUCK-195 — Copy data from one database to another
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §8 F12; phase E, deferred.
- **Problem:** moving a result to another source needs an external tool. The previous upload feature (`UploadDBWidget`) was disabled (LUCK-019).
- **Recommended solution:** deferred: it writes data, so it needs explicit confirmation flows (CLAUDE.md section 10), a design of types and batches per dialect, and the developer's approval before any work.
- **Dependencies:** depends on LUCK-179 and LUCK-194.
- **Completion criteria:** defined when the design is approved.

### 3.14 Automation and integration with other tools

Stages of the integration with the command line and with editors such as Visual Studio Code (audit A3 §9). LUCK stays independent of them: the contract is the command line, the `.sql`/`.sqlp` files and a versioned JSON summary.

#### LUCK-196 — The silent mode has no machine-readable output, ignores the parameter files and cannot list data sources
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests of each option and of the summary, real runs on dsn_impala and SQLite, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §9, stage 1; phase F.
- **Problem:** another tool can only read the exit code and the CSV files of a silent run: there is no summary per statement, the companion `.sqlp` file is ignored, the output is CSV only, and the DSNs cannot be listed or tested from the command line.
- **Evidence:** `src/Luck.py:187-262` (options); `src/MyPackages/SilentRun.py`.
- **Recommended solution:** new options, without changing the current ones: `--params-file` (a `.sqlp`), `--format csv|parquet|ndjson`, `--summary FILE.json` (status, rows, seconds, error and line of each statement, with a schema version), `--list-dsn`, `--check-dsn`. Documented in the wiki pages of the silent mode (both languages).
- **Dependencies:** depends on LUCK-159. Related to LUCK-167, LUCK-188 and LUCK-189.
- **Completion criteria:** tests of each option and of the summary schema; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-196-silent-mode-options`):** new options, the current ones unchanged. `--params-file` reads a `.sqlp` (YAML mapping, keys with or without braces; `SilentRun.readParamsFile`), and `--params` replaces its values. `--format csv|parquet|ndjson` (needs `--output`) saves through `ResultExport.writeResult`. `--summary FILE.json` (`writeSummary`, `summarySchemaVersion = 1`): file, DSN, start and end times, exit code, and per statement its number, line in the file (`readScriptDetails` with `statementStarts`), status (`executed`, `failed`, `assertion-failed`, `stopped`, `not-run`), seconds, rows (saved or counted by an assertion; null when not read), error and output file; written also when the run fails or is invalid; a summary that cannot be written is told without changing the exit code. `--list-dsn` (`listDataSources`) and `--check-dsn DSN` (`checkDsn`: 0 connected, 3 not) run without the window, alone (`Luck.runDsnCommand`). `checkRows` now also returns the rows. Tests: `tests/unit/test_silentRun.py` (+22 cases: parameter file, formats, summary of a run, a failure, an assertion and an invalid run, unwritable summary, data sources, command line), `tests/realdb/test_realOdbc.py` (+2: Parquet and summary on SQLite, check and list of the DSN; 14 passed in WSL). Real runs: Windows `src/Luck.py` against `dsn_impala` (read-only): `--list-dsn` listed 7 sources, `--check-dsn` connected, and a script with `--params-file`, `--params`, `--format ndjson` and `--summary` saved both results and the right lines and rows; Linux: `--list-dsn`, `--check-dsn LUCK_TEST` (0) and an unknown DSN (3). Full suite: Windows 2111 passed, 19 skipped; Linux (WSL) 2114 passed, 16 skipped; `test_wiki.py` passes. Wiki Silent mode EN/ES and `docs/DEVELOPMENT.md` updated.

#### LUCK-197 — The Windows build has no console, so the command line writes nothing
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §3 C10 and §9, stage 2; phase F.
- **Problem:** the Windows executable is built with `console=False` and `Luck.py` sends the output to `devnull`, so on the main distribution channel the silent mode only gives its exit code and files.
- **Evidence:** `packaging/pyinstaller/luck.spec:69`; `src/Luck.py:623-625`.
- **Recommended solution:** a second, console executable (for example `luck-cli.exe`) in the same PyInstaller bundle, sharing its files; the windowed executable unchanged.
- **Dependencies:** depends on LUCK-196. Related to LUCK-100 and LUCK-105 (the new executable must be signed too).
- **Completion criteria:** the package test checks both executables; the console one prints the progress and the summary (manual check on Windows recorded); the CI build passes.

#### LUCK-198 — A Visual Studio Code extension that runs SQL files through LUCK
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §9, stage 3; phase F.
- **Problem:** users who edit SQL in VS Code have to switch to LUCK to run it.
- **Recommended solution:** a thin extension, in its own folder or repository (decision of the developer), that runs the active file with the command line of LUCK-196 and LUCK-197, shows the summary, opens the outputs and links the errors to their lines. No dependency on LUCK's internals.
- **Dependencies:** depends on LUCK-196 and LUCK-197.
- **Completion criteria:** defined when the location and the publishing of the extension are decided.

#### LUCK-199 — Open a file in the running LUCK
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests of the argument and the handoff, two real starts on Windows and Linux, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §9, stage 4; phase F.
- **Problem:** LUCK accepts no file to open on its command line, and starting it again opens a second window.
- **Recommended solution:** a positional file argument; a single instance with `QLocalServer`/`QLocalSocket` (Windows and Linux), so that a second start sends the file to the running LUCK and ends. The local socket only accepts the current user.
- **Dependencies:** none. Related to LUCK-080.
- **Completion criteria:** tests of the argument and of the handoff; manual check on Windows and Linux (recorded).
- **Result (2026-12-14, branch `feat/LUCK-199-open-in-running-luck`):** `Luck.py` accepts `.sql` files as positional arguments (a missing file, or files with `--silent`, `--list-dsn` or `--check-dsn`, end with code 2) and opens each in a tab (`openReceivedFiles`, which also brings the window to the front). New module `MyPackages.SingleInstance`: a `QLocalServer` named from a hash of the user and the data folder (so the tests and a temporary user folder never meet the real LUCK), with `UserAccessOption` (current user only); a second start sends one JSON line `{"files": [...]}` (at most 1 MiB, anything else is logged and ignored) and ends with code 0. Setting `single-instance` (true by default, resolved with `AdminPolicy.resolveBool`, so an administrator can lock it). The restart closes the server before the new process starts (otherwise the new process would hand its start to the ending one) and no longer passes the files again (they come back with the session). Decisions for the developer: on by default; `QtNetwork` is now imported, so the builds include `Qt6Network`; files received while the splash screen is up wait until the window exists. Tests: `tests/gui/test_singleInstance.py` (24 cases: name, message format, handoff, size limit, window, arguments, setting) and `tests/gui/test_restartApp.py` (+3). Process check with a temporary `LOCALAPPDATA`/`XDG_DATA_HOME` (script): a first start opened its file, a second start with another file ended with code 0 in under 1 s and the first one opened that file; the same on Linux (WSL, offscreen). Full suite: Windows 2189 passed, 19 skipped; Linux (WSL) 2192 passed, 16 skipped. Wiki Editor and queries and Settings EN/ES and `docs/DEVELOPMENT.md` updated.

#### LUCK-200 — A local service for editors (deferred)
- **Type:** Decision · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §9, stage 5; phase F, deferred.
- **Problem:** a richer integration (run a selection, get the metadata, show results in the editor) would need a local service (JSON-RPC or similar to a language server).
- **Recommended solution:** do not start it before the core without Qt exists (LUCK-179): today it would wrap `MainWindow`. It opens a local socket, so it needs a security review (authentication, current user only, no remote access) and the developer's decision.
- **Dependencies:** depends on LUCK-179 and LUCK-196.
- **Completion criteria:** a decision of the developer recorded.

### 3.15 AI assistance

Optional assistance proposed by the audit A3 (§10). Any feature that sends data out of the computer changes the privacy policy and needs the developer's explicit authorization (CLAUDE.md section 11).

#### LUCK-201 — Review a query with deterministic rules before it runs
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: tests of each rule, real window on dsn_impala, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §10; phase G.
- **Problem:** common mistakes (`SELECT *` on large tables, no partition filter, a JOIN without a condition, `UPDATE` or `DELETE` without `WHERE`) are only noticed after the query runs.
- **Recommended solution:** a review with rules, without AI and without sending anything, shown as warnings for the current query; the rules configurable; the risky ones (DML without `WHERE`) may ask for confirmation.
- **Dependencies:** none. Related to LUCK-203.
- **Completion criteria:** tests of each rule; the full suite and `test_wiki.py` pass on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-201-query-review`):** new module `MyPackages.core.queryReview` (without Qt, no AI, nothing sent): the words of each statement outside quotes and comments, with their depth of parentheses, are checked by four rules: `select-star` (`SELECT *` in any SELECT; `t.*` and `count(*)` are not reported), `dml-without-where` (UPDATE/DELETE without a top-level WHERE; risky), `join-without-condition` (a JOIN without ON/USING; CROSS and NATURAL JOIN are not reported) and `drop-or-truncate` (risky). Settings in `config_app.yaml`, resolved with the policy types of LUCK-202 (`resolveQueryReview`): `query-review-rules` (list, default all but `select-star`, which would be noise) and `query-review-confirm` (true). In the window, `runQueries` calls `confirmQueryReview` after the connection check and before the parameters: with findings, a question lists them per statement (warning icon when one is risky, No by default); without confirmation they are only logged. Decisions for the developer: the non-risky findings also ask (a confirmation was preferred to a status-bar note, which would hide the connection state); a partition-filter rule needs the table metadata and was not done; the silent mode does not review its file; statements run again from a status table are not reviewed again. i18n `execution.review.*`. Tests: `tests/unit/test_queryReview.py` (35 cases: each rule, quotes, depth, settings and policy, the question, the log, `runQueries` stopping). Real window on `dsn_impala` (script; the executor was intercepted for the DELETE case so that nothing could reach the database): `DELETE FROM default.luck_dogs` was reported and, answered No, never reached the executor; a JOIN without ON was reported and, answered Yes, ran (576 rows). Full suite: Windows 2161 passed, 19 skipped; Linux (WSL) 2164 passed, 16 skipped; `test_wiki.py` passes. Wiki Editor and queries and Settings EN/ES updated.

#### LUCK-202 — The administrator policy only accepts whole numbers
- **Type:** Improvement · **Priority:** 🔵 P3 · **Status:** 🟩 VERIFIED (2026-12-14: policy tests, full suite on Windows and Linux)
- **Registered (2026-12-13):** audit A3 §10; phase G.
- **Problem:** `AdminPolicy` only resolves integers (`resolveInt`), so an administrator cannot lock a feature on or off, choose among values or give a list (for example, allowed AI endpoints).
- **Evidence:** `src/MyPackages/AdminPolicy.py`.
- **Recommended solution:** `resolveBool`, `resolveChoice` and `resolveList` with the same order of sources and the same handling of invalid values; documented in `docs/DEVELOPMENT.md`.
- **Dependencies:** none. LUCK-203 depends on it. Related to LUCK-088.
- **Completion criteria:** tests like the existing ones of `test_adminPolicy.py`; the full suite passes on Windows and Linux.
- **Result (2026-12-14, branch `feat/LUCK-202-admin-policy-types`):** `AdminPolicy` gains `resolveBool` (YAML `true`/`false` only; texts and numbers refused), `resolveChoice` (one of the given texts, written exactly) and `resolveList` (a list of texts, optionally limited to allowed items; an empty list is valid; a copy is returned), all through a shared `resolveValue` with the order locked → user → defaults → built-in and the warning "Invalid value … is ignored: … is expected". `resolveInt` keeps its behavior and messages (the existing tests pass unchanged). Documented in `docs/DEVELOPMENT.md`. Tests: `tests/unit/test_adminPolicy.py` (+16 cases). Full suite: Windows 2125 passed, 19 skipped; Linux (WSL) 2128 passed, 16 skipped.

#### LUCK-203 — Optional AI assistance: explain a query and diagnose an error
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §10; phase G.
- **Problem:** the AI menu exists but is disabled and hidden, with two actions connected to nothing.
- **Evidence:** `src/MyPackages/MyTitleBar.py:367-371`; `src/MyPackages/utils/create_menus.py:116-117,233-235`; `src/MyPackages/utils/ai_methods.py` (no function).
- **Recommended solution:**
  - A provider interface run in a thread; the first implementation for OpenAI-compatible HTTP endpoints (Ollama, llama.cpp, LM Studio, corporate gateways), with the existing `requests` and `truststore`; no vendor SDK.
  - Off by default; administrator keys `ai-enabled`, `ai-local-only`, `ai-allowed-endpoints`, `ai-max-context-level` (LUCK-202).
  - Context level 1 only: the query and the driver error. Never DSN names, host names, paths or parameter values. A preview of the exact payload and the endpoint before sending.
  - API keys only from an environment variable or the system keychain (a new dependency such as `keyring` needs evaluation and authorization); never in settings, sessions, backups or logs; prompts not logged.
  - The answer is never run: it is shown or inserted as a suggestion, with DDL and DML flagged.
  - The privacy policy and the privacy pages of the wiki updated.
- **Dependencies:** depends on LUCK-202. Related to LUCK-182 and LUCK-201. Needs the developer's authorization of the privacy change before it starts.
- **Completion criteria:** tests: no request is sent while the feature is off or locked by the policy; the preview equals the bytes sent; nothing of the exchange reaches the logs; manual check with a local endpoint on Windows and Linux (recorded).

#### LUCK-204 — AI assistance with the schema as context
- **Type:** Feature · **Priority:** 🔵 P3 · **Status:** ⬜ PENDING
- **Registered (2026-12-13):** audit A3 §10; phase G.
- **Problem:** writing SQL from a question, documenting tables or suggesting quality rules needs the names and types of the tables, which LUCK-203 does not send.
- **Recommended solution:** context level 2 (names and types of the tables and columns referenced, from LUCK-164) and, on request, level 3 (statistics from LUCK-187); data from the database (column comments, values) treated as untrusted and placed in delimited blocks; no tool calling that runs queries.
- **Dependencies:** depends on LUCK-164 and LUCK-203. Related to LUCK-187 and LUCK-189.
- **Completion criteria:** defined when LUCK-203 is verified.

## 4. Recorded observations (no associated task)

Relevant facts from the audit that require no action for now. They are kept so no information is lost; any of them can become a task with authorization.

1. **Method injection pattern:** `MainWindow` receives more than 150 functions from `utils/*_methods.py`, assigned as methods at the end of `MainWindow.py`. Widgets receive the `MainWindow` as `parent` and read its attributes directly (tight coupling). This is the established architecture; **it is not changed without authorization** (A1 §1).
2. **Side effect on import:** `src/Luck.py` creates the user `Settings`, `Sessions` and `Logs` folders when the module is imported, before `main()` (A1 §3).
3. **AES key in the code:** used only by `disguiseFrame` to hide a message; it does not protect sensitive information (A1 §6 point 17; see LUCK-039).
4. **Audit corrections:** the "possible shortcut inversion" is not a bug (see LUCK-011); `MySearchWidget` has no positioning problem on Wayland because it is a child widget (A2 §3).
5. **Positive checks:**
   - `en-US` and `es-CO` have the same 282 keys and the 5 style profiles have the same structure (A2 §2 point 14).
   - The `.ui` and CSS files contain no absolute paths or Windows-dependent resources (A2 §4).
   - `pyodbc.dataSources()` is guarded with an exception in the menu (A2 §4).
   - Correct user paths in `Luck.py` (LOCALAPPDATA / XDG) and no writes to the installation folder, suitable for MSIX (A1 §5).
6. **Strengths** (A1 §7):
   - SQL, connection and tree in threads, communicating through signals.
   - `pathlib` at startup.
   - Configuration, languages, themes and shortcuts in YAML.
   - Polars as the internal format, with `fetch+1` to detect truncation.
   - Consistent docstrings and camelCase.
7. **Block execution without visible results, not reproduced (2026-12-06, Linux WSL2):** during the manual check of LUCK-049, the developer reported that "run this and the following queries" asked for confirmation but showed no status table or results. Nothing was written to the debug log or the console. In the next session, started with a diagnostic launcher that traced the execution, the same action worked twice (26 queries sent, status table updated, results shown). Cause unknown; if it happens again, it should be traced with the same kind of launcher before opening a task.
8. **Names that are not renamed (A3 §7, decision of the developer, 2026-12-13):** the setting keys `prede_dsn`, `prede_font`, `prede_geo` and `worldWrap`, the file names of the style profiles, the keys of the session files, the columns of the status tables, the command-line options and exit codes, and the `.sqlp` format are saved in the users' files or documented: they keep their names (only their display may change, LUCK-184). The setting keys mix `kebab-case`, `snake_case` and `camelCase`, and many i18n keys are numbered (`msg0`…`msg15`, `sb1`…`sb11`, `tb1`…`tb12`); they are kept as they are.
9. **Strengths confirmed by the audit A3** (§2): secondary threads with their own connections; one SQL splitter shared by the window and the silent mode; atomic settings and JSON plus Arrow sessions; Polars clones that share memory; the silent mode's exit codes and replaceable connect function; tests that guard the project conventions.

---

## 5. Recommended order

Tasks with no pending dependencies, by priority (state on 2026-12-13):

1. 🔴 **P0:** none pending; all 8 P0 tasks are VERIFIED (LUCK-028, LUCK-036, LUCK-042, LUCK-043, LUCK-044, LUCK-057, LUCK-059, LUCK-092).
2. 🟠 **P1:** LUCK-153 and LUCK-154 (audit A3, phase A) are VERIFIED. LUCK-105 is on hold until a code-signing certificate is available, and LUCK-106 depends on it. Every other P1 task is VERIFIED.
3. 🟡 **P2:** the tasks of the audit A3, in the order of its phases (below). LUCK-101 is pending and related to the signing of LUCK-105; the verification of LUCK-041 comes after LUCK-101.
4. 🔵 **P3:** the tasks of the audit A3, in the order of its phases. Implemented and waiting for their verification: LUCK-088 (check of the MSIX package, on hold with LUCK-105) and LUCK-152 (the tag of the next version).
5. **Recommended enabler:** LUCK-171 (performance baseline), even though it is P2, because the optimizations of phase C are measured with it. The earlier enablers are done: the test infrastructure (LUCK-000) and the isolated tests (LUCK-007) are VERIFIED, and no `xfail` test is pending.

Main dependency chains of the tasks up to LUCK-152 (all resolved except LUCK-101, LUCK-105, LUCK-106 and the verification of LUCK-041):

```
LUCK-036 ─┐
LUCK-042 ─┼─► LUCK-044 ─┬─► LUCK-045
LUCK-043 ─┘             └─► LUCK-046
LUCK-028 ─┬─► LUCK-004
          └─► LUCK-058
LUCK-000 ─► LUCK-007
LUCK-029 ─► LUCK-031 ─► LUCK-071
LUCK-073 ─► LUCK-075
LUCK-032 ─► LUCK-022
LUCK-034 ─► LUCK-040
LUCK-051 ─┬─► LUCK-052 ─► LUCK-107
          └─► LUCK-053
LUCK-100 ─┬─► LUCK-105 ─► LUCK-106
          ├─► LUCK-101 ─► verification of LUCK-041
          ├─► LUCK-103
          ├─► LUCK-104
          └─► verification of LUCK-067, LUCK-080 (PyInstaller build)
```

### Audit A3 (2026-12-13)

Tasks LUCK-153 to LUCK-204, by phase (section 1.5). Nothing is started without the developer's authorization; within a phase, the order below is the recommended one.

1. **Phase A — Correctness:** LUCK-153 and LUCK-154 (P1), then LUCK-155, LUCK-157, LUCK-156, LUCK-158, LUCK-159, LUCK-207 (UTF-8 BOM, found on 2026-12-14) and LUCK-206 (login timeout, requested by the developer).
2. **Phase B — Tests:** LUCK-171 (needed by the measurements of phase C), LUCK-168, LUCK-169, LUCK-170, LUCK-172.
3. **Phase C — Responsiveness:** LUCK-173, LUCK-160, LUCK-174, LUCK-163, LUCK-176, LUCK-175, LUCK-177, LUCK-161, LUCK-162, LUCK-178.
4. **Phase D — Foundations:** LUCK-167, LUCK-166, LUCK-179, LUCK-180.
5. **Phase E — Data engineering:** LUCK-164, LUCK-165, LUCK-185, LUCK-186, LUCK-187, LUCK-188, LUCK-189, LUCK-190, then LUCK-191 to LUCK-195.
6. **Phase F — Automation and integration:** LUCK-196, LUCK-197, LUCK-198, LUCK-199, LUCK-200.
7. **Phase G — AI:** LUCK-201, LUCK-202, LUCK-203, LUCK-204.
8. **Language:** LUCK-181, LUCK-182, LUCK-183, LUCK-184, whenever convenient (independent).

```
LUCK-171 ─► LUCK-160, LUCK-163, LUCK-173, LUCK-174, LUCK-176, LUCK-177 (measurements)
LUCK-167 ─► LUCK-179 ─┬─► LUCK-180
                      ├─► LUCK-193
                      ├─► LUCK-194 ─► LUCK-195   (LUCK-194 also after LUCK-153)
                      └─► LUCK-200
LUCK-164 ─┬─► LUCK-185
          ├─► LUCK-192
          └─► LUCK-204
LUCK-159 ─► LUCK-196 ─► LUCK-197 ─► LUCK-198
LUCK-202 ─► LUCK-203 ─► LUCK-204
```
