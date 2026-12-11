# LUCK — Development History (Development Log)

> **Official history of interventions in LUCK.**
> Tasks and their status are in [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

## Recording rules

- One entry per intervention, in chronological order (most recent last).
- Each entry states the task (`LUCK-XXX`), or `N/A` if it is organizational.
- Only tests that were **actually run** are recorded, with their real result (including failures).
- A task is not recorded as fixed unless it has been verified. If the tests were not run, this is stated explicitly.
- If an intervention uncovers new problems, they are noted under "Pending issues" and added to the roadmap as new tasks.

### Template

```markdown
## YYYY-MM-DD — LUCK-XXX — Short title

- **Task:** LUCK-XXX (previous status → new status)
- **Work description:**
- **Files modified:**
- **Changes implemented:**
- **Tests run:** (command or procedure, platform)
- **Results:** (real output; "not run" if they were not run)
- **Pending issues:**
- **Commit:** (hash, if a commit was made)
```

---

## 2026-12-02 — N/A — Initial technical audit (read-only)

- **Task:** N/A (analysis prior to creating the roadmap).
- **Work description:** static analysis of the whole project in two parts: general architecture and pending modules.
- **Files modified:** none.
- **Changes implemented:** none.
- **Tests run:**
  - Neither the application nor the tests were run.
  - Two read-only scripts were run with `.venv/Scripts/python.exe -I` (Windows), comparing YAML keys: i18n `en-US` vs `es-CO`, the structure of the style profiles, and the `i18nNes`/`shc` keys used in the code vs the YAML files.
  - Informational queries: `pip list` of `.venv` and reading Python 3.13.12's `ctypes/wintypes.py`.
- **Results:**
  - i18n: 282 keys in both languages, no differences.
  - Profiles: all 5 with the same structure.
  - Keys used in the code that do not exist: `update-app.title4` and `sql.query-file`.
  - Shortcuts: no missing keys.
- **Pending issues:** all findings are recorded in the roadmap (LUCK-001 to LUCK-054).
- **Reports:** `docs/audits/2026-12-02_audit_part1_architecture.md`, `docs/audits/2026-12-02_audit_part2_pending_modules.md`.

## 2026-12-02 — N/A — Creation of the tracking system

- **Task:** N/A (organizational).
- **Work description:** conversion of the audit into a permanent work plan.
- **Files created:**
  - `docs/DEVELOPMENT_ROADMAP.md` (54 tasks: P0 5, P1 10, P2 18, P3 21).
  - `docs/DEVELOPMENT_LOG.md` (this file).
  - `docs/audits/2026-12-02_audit_part1_architecture.md` and `docs/audits/2026-12-02_audit_part2_pending_modules.md` (original reports preserved, without altering their conclusions).
- **Files modified:** `CLAUDE.md` (new section 17, "Development Tracking (Roadmap and Log)"; the "Fundamental Rule" becomes section 18).
- **Changes implemented:** none to the source code.
- **Tests run:** not applicable (documentation only). No tests were run.
- **Results:** all tasks remain PENDING.
- **Pending issues:** those in the roadmap. Next step: choose the first P0 task with the developer.

## 2026-12-02 — N/A — Language policy and translation of documentation into English

- **Task:** N/A (organizational).
- **Work description:** a permanent language policy was established (communication with the developer in Spanish; repository documentation, source code, code documentation and commit messages in English), and the documentation created during the audit, originally written in Spanish, was translated into English.
- **Files modified:**
  - `docs/audits/2026-12-02_audit_part1_architecture.md` (full translation; header notes that the original was delivered in Spanish).
  - `docs/audits/2026-12-02_audit_part2_pending_modules.md` (full translation; same note).
  - `docs/DEVELOPMENT_ROADMAP.md` (full translation).
  - `docs/DEVELOPMENT_LOG.md` (full translation and this entry).
  - `CLAUDE.md` (section 1 rewritten as "Language Policy"; section 17 already in English).
- **Changes implemented:**
  - No change to the source code.
  - No change to task identifiers, priorities, dependencies, evidence or conclusions.
  - Status and type labels translated one-to-one: PENDIENTE → PENDING, EN CURSO → IN PROGRESS, IMPLEMENTADA → IMPLEMENTED, VERIFICADA → VERIFIED, BLOQUEADA → BLOCKED, DESCARTADA → DISCARDED; Confirmado (lectura) → Confirmed (code reading), Por verificar → To verify, Mejora → Improvement, Funcionalidad incompleta → Incomplete feature, Decisión → Decision.
  - The Spanish versions were backed up outside the repository (session scratchpad, not versioned) before being overwritten, because these files had never been committed.
- **Tests run** (Windows, `.venv/Scripts/python.exe -I`, read-only scripts):
  1. Consistency check of the roadmap: the summary table and the detail sections are compared by ID, priority and status.
  2. Comparison with the Spanish backup: IDs, priorities and dependencies of the summary table, plus the Markdown structure of each file (headings, list items, table rows, code blocks, links).
  3. Search for residual Spanish text in `CLAUDE.md` and the four translated documents (accented characters and common Spanish words).
- **Results:**
  1. 54 tasks in both the table and the details; matching IDs and priorities; P0 5, P1 10, P2 18, P3 21; all 54 PENDING.
  2. IDs, priorities and dependencies identical to the Spanish version. The structure of both audit reports and the roadmap is identical (same counts). The log differs only by this new entry.
  3. No Spanish text found, except the intentional one-to-one label mapping in this entry, which quotes the former Spanish labels.
- **Pending issues:** none.

## 2026-12-03 — LUCK-000 — Automated test infrastructure

- **Task:** LUCK-000 (new task → IMPLEMENTED). Windows criteria met; the Linux run is pending because no Linux environment is available.
- **Branch:** `test/LUCK-000-test-infrastructure`, created from `dev_1.2.0` (`136373d`). Start of the branch-per-task workflow for version 1.2.0.
- **Work description:** pytest + pytest-qt + coverage.py infrastructure that tests components without starting the whole application, without real databases, network or user data. No source code was modified.
- **Developer decisions:**
  - The uncommitted deletion of the obsolete `tests/test_MainWindow.py` (made by the developer before the task) is carried into this branch as part of the task (option A).
  - Installation of `coverage` authorized.
  - LUCK-007 stays open (isolated test of `MainWindow` itself).
- **Files created:**
  - `pytest.ini`, `.coveragerc`.
  - `tests/conftest.py`, `tests/README.md`, `tests/helpers/__init__.py`, `tests/helpers/fakes.py`.
  - `tests/unit/`: `test_YamlHandler.py`, `test_CssHandler.py`, `test_JsonHandler.py`, `test_polarsMethods.py`, `test_SessionHandler.py`, `test_executeMethods.py`.
  - `tests/sql/`: `test_AsyncExecute.py`, `test_AsyncConnectionManager.py`.
  - `tests/export/test_exportFiles.py`.
  - `tests/gui/`: `test_PolarsModel.py`, `test_MyTooltip.py`.
  - `tests/integration/test_queryToResultModel.py`.
- **Files modified:**
  - `requirements.txt`: `pytest>=9.0.3` and `coverage>=7.18.0` added to the existing "Dependencies for tests" section (no reorganization; that is LUCK-051/052).
  - `.gitignore`: `.coverage`, `.coverage.*`, `htmlcov/`.
  - `docs/DEVELOPMENT_ROADMAP.md`: LUCK-000, LUCK-055 and LUCK-056 added; new type "Confirmed (test)"; LUCK-007 now depends on LUCK-000, with a progress note; totals updated.
- **Files deleted:** `tests/test_MainWindow.py` (developer's deletion, see decisions).
- **Changes implemented:**
  - Isolation applied to every test: offscreen Qt; `LOCALAPPDATA`, `APPDATA`, `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `HOME` and `USERPROFILE` redirected to a temporary folder; `pyodbc.connect`, `pyodbc.dataSources`, `requests` and `os.startfile` blocked unless mocked.
  - Markers assigned from the folder (`unit`, `sql`, `export`, `gui`, `integration`); `windows_only` skipped outside Windows; `--strict-markers` and `xfail_strict`.
  - Test doubles: `makeFakeMain` / `makeFakeQtParent` (fake `MainWindow` for the `*_methods.py` functions and widgets), `FakeConfig`, `FakeConnection`, `FakeCursor`, `fakeI18n`.
  - Known defects documented as strict xfail tests: LUCK-021, LUCK-028 (2), LUCK-036, LUCK-055 (2), LUCK-056.
- **Environment change:** `coverage 7.18.0` installed in `.venv` (authorized). `pytest 9.0.3` and `pytest-qt 4.5.0` were already installed.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1 / Qt runtime 6.7.3, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. `.venv/Scripts/python.exe -m coverage run -m pytest` followed by `coverage report`.
  3. `--runxfail` on `tests/gui/test_PolarsModel.py`, to confirm that both LUCK-055 xfails fail for the documented reason.
  4. Check of the real `%LOCALAPPDATA%\Luck` folder for files modified in the last two hours.
- **Results:**
  1. 59 tests collected: 52 passed, 7 xfailed, 0 failed (about 3.6 s, plus about 10 s for the first import of `MyPackages`).
  2. Baseline coverage (statements + branches): **19 %** total. Examples: `AsyncConnectionManager` 97 %, `polars_methods` 100 %, `YamlHandler` 93 %, `JsonHandler` 91 %, `CssHandler` 81 %, `AsyncExecute` 74 %, `SessionHandler` 54 %, `execute_methods` 20 %, `MainWindow` 0 %. The total excludes the `utils/` modules that are never imported, because `utils/` has no `__init__.py`.
  3. Both fail because `rowCount`/`columnCount` return the frame size for a cell index.
  4. No file modified: the suite did not touch the real user data.
- **Not run:** the suite on Linux (no environment available). The LUCK-000 status stays IMPLEMENTED until that run is recorded (see LUCK-044).
- **Pending issues:**
  - New tasks LUCK-055 (`PolarsModel` ignores the parent index) and LUCK-056 (malformed debug log in `CssHandler`), both found while writing the tests.
  - Known limitations, documented in `tests/README.md`:
    - Tests that need `MainWindow` or `window_methods` must be `windows_only` until LUCK-042 is resolved.
    - Code running inside a started `QThread` is not measured; worker logic is tested by calling `run()` directly.
    - `src/Luck.py` is not imported in tests (it creates user folders on import).
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-028 (+ LUCK-057) — Quote- and comment-aware SQL preparation

- **Task:** LUCK-028 (PENDING → IMPLEMENTED) and LUCK-057 (new → IMPLEMENTED). All automated completion criteria passed on Windows; the manual check in the running application is pending, so neither task is VERIFIED.
- **Branch:** `fix/LUCK-028-sql-preprocessing`, created from `dev_1.2.0` after the developer authorized merging `test/LUCK-000-test-infrastructure` into it (fast-forward to `6b56c7c`; nothing pushed).
- **Developer decisions:**
  - Do not collapse whitespace: the user's spacing and line breaks are sent as written; only comments are removed.
  - Treat backticks as identifier quotes.
  - Solve LUCK-057 (found while analyzing LUCK-028) within this task.
- **Work description:** the regex cleanup (`cleanQ`) and the plain `split(';')` / `find(';')` calls were replaced by a character scanner that knows quoted text and comments.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py`.
  - `tests/unit/test_executeMethods.py` (the two LUCK-028 xfail tests are now regular tests; new tests added).
  - `tests/integration/test_queryToResultModel.py` (expected text updated: the line break after a removed comment is now kept).
  - `docs/DEVELOPMENT_ROADMAP.md`.
- **Changes implemented** (`execute_methods.py`):
  - New plain helper functions (not bound to `MainWindow`):
    - `normalizeLineBreaks`: U+2029, U+2028, `\r\n` and `\r` become `\n`.
    - `findQuotedEnd` and `iterSqlSegments`: split the text into code, quoted text, line comments and block comments.
    - `sqlSeparatorPositions` and `splitSqlStatements`: find and split on the `;` outside quotes and comments.
  - Recognized syntax: `'...'` and `"..."` with doubled quotes (`''`) or backslash escapes (`\'`); `` `...` `` with doubled backticks; `--` line comments; `/* */` block comments.
  - Functions updated, all with unchanged signatures:
    - `cleanQ`: normalizes line breaks; removes line comments (keeping the line break); replaces block comments with a space; strips the result.
    - `runQueries`: uses `splitSqlStatements`.
    - `identifyQuery`: delimits the query under the cursor with `sqlSeparatorPositions`. This is the same defect in the Ctrl+Enter path, also used by run above/below and save result.
    - `runLongTaskSelected`: counts separators with `sqlSeparatorPositions`.
    - `processHistory`: decides the single/block type with `sqlSeparatorPositions`.
  - **Behavior changes, all intended:**
    - Queries keep their line breaks and spacing, also in the status table and the history.
    - An unterminated `/*` now removes the rest of the text, as the database would do. Before, it was sent unchanged. *(Superseded by the next entry: an unclosed `/*` is now left in the SQL.)*
    - A `;` inside a comment is no longer a query boundary.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. The new `tests/unit/test_executeMethods.py` against a temporary copy of `src` with the former `cleanQ`, `runQueries` and `identifyQuery`; only the new helpers were added to the copy so that the imports work. Purpose: check that the tests detect the defects.
  3. `coverage run -m pytest` + `coverage report`.
  4. Script reproducing `runLongTaskBelow` with an offscreen `QPlainTextEdit` and a mocked confirmation dialog (for LUCK-059).
- **Results:**
  1. 85 tests collected: 80 passed, 5 xfailed (LUCK-021, LUCK-036, LUCK-055 ×2, LUCK-056), 0 failed. The LUCK-028 tests are no longer xfail.
  2. 21 of the 34 tests fail with the former code (every quote, comment, selection, `runQueries` and `identifyQuery` case). The 13 that pass are the helper tests and the `verifyFilterParams` tests, as expected.
  3. Total coverage 21 % (19 % before).
  4. `runQueries` received `'SELECT 1;; SELECT 2; SELECT 3'` for the text `SELECT 1; SELECT 2; SELECT 30`: LUCK-059 confirmed.
- **Not run:** the application itself (manual check pending, see the LUCK-028 completion criteria) and Linux (no environment available; the change is pure Python).
- **Pending issues:**
  - New tasks LUCK-058 (P3, query navigation ignores quotes) and LUCK-059 (P0, "Run below" drops the last character).
  - Known limitations of the scanner:
    - Backslash escapes are always honored inside `'...'` and `"..."`. In dialects without them (SQL Server, standard SQL), a literal ending in a backslash (`'C:\'`) is read as unterminated, so later comments and separators are not recognized. The query is then sent as one statement and is not altered.
    - Dialect-specific syntax is not recognized: `#` comments (MySQL), `$$` and `E'...'` strings (PostgreSQL), nested comments.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-028 (follow-up) + LUCK-060 — Unclosed `/*` and crash with nothing to execute

- **Tasks:**
  - LUCK-028: stays IMPLEMENTED, behavior adjusted.
  - LUCK-060: new → IMPLEMENTED.
- **Branch:** `fix/LUCK-028-sql-preprocessing` (same branch, no commit yet).
- **Trigger:** the developer's manual test of LUCK-028 ran "Run all" on a text that starts with an unclosed `/*`:
  ```
  /*

  select 1 as a, 2 as b, '--c' as b; --this is a test
  select 2 as b;
  select 3 as c;
  ```
  The application closed with `UnboundLocalError: cannot access local variable 'data'` in `AsyncExecute.run`.
- **Diagnosis:**
  - With the scanner of the previous entry, the unclosed `/*` turned the whole text into a comment, so `cleanQ` returned `''`.
  - `runLongTask` does not check for empty text, so `runQueries('')` started `AsyncExecute` with zero tasks. `run()` skipped its loop and failed on `data`, an unhandled exception in the worker thread that closes the application.
  - Reproduced with a script: the same crash happens with the former `cleanQ` for an empty editor, only spaces, only a `--` comment or only `;`. The crash is therefore a pre-existing defect, registered as LUCK-060; LUCK-028 only added one more way to reach it.
- **Developer decisions:**
  - An unclosed `/*` is left in the SQL (option 2), so the database reports the syntax error.
  - LUCK-060 is fixed in this branch.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py`.
  - `src/MyPackages/AsyncExecute.py`.
  - `tests/unit/test_executeMethods.py`.
  - `tests/sql/test_AsyncExecute.py`.
  - `docs/DEVELOPMENT_ROADMAP.md`.
- **Changes implemented:**
  - `iterSqlSegments`: an unclosed `/*` is treated as code. Later quotes and comments are still recognized; for example, `--this is a test` is still removed and `'--c'` is kept.
  - `runQueries`: returns before verifying the connection when there is no statement.
  - `runLongTask`: returns before the confirmation dialog when the cleaned text is empty, like the other run functions.
  - `AsyncExecute.run`: with zero tasks, it emits `finished` with the "executed" status and returns. The loop was not modified; initializing `data` before the loop was avoided because it would trigger the existing `del data` + `gc.collect()` on the first iteration.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. The new LUCK-060 tests against a temporary copy of `src` with each of the three guards removed.
- **Results:**
  1. 94 tests collected: 89 passed, 5 xfailed (the same known defects as before), 0 failed. The new tests include the developer's exact text: it is split into three statements, the first one starting with `/*` (the database will report the error).
  2. All 8 LUCK-060 tests fail without the guards: `runQueries` ×4, `AsyncExecute` ×1, `runLongTask` ×3.
- **Not run:** the application (new manual check pending for LUCK-028, LUCK-057 and LUCK-060); Linux.
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-028, LUCK-057, LUCK-060 — Manual verification

- **Tasks:** LUCK-028, LUCK-057 and LUCK-060 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-028-sql-preprocessing`.
- **Work description:** manual check in the running application, the only completion criterion still pending for the three tasks.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` and this log (statuses only).
- **Changes implemented:** none to the code.
- **Tests run:** manual test in LUCK on Windows, **performed by the developer**, not by Claude Code. Scope requested:
  - "Run all" on the text with an unclosed `/*` reported earlier;
  - "Run all" on an empty editor and on a text with only comments;
  - a multi-line query with Ctrl+Enter;
  - a multi-line selection with `--` comments;
  - `SELECT 'a;b' AS x`.
- **Results:** the developer reported that everything works correctly. The automated suite had already passed (89 passed, 5 xfailed, 0 failed).
- **Not run:** Linux (no environment available). The completion criteria of these tasks do not require it, and the change is pure Python.
- **Pending issues:** none new. Next recommended task: LUCK-059 (P0, "Run below" drops the last character).
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-059 — "Run below" no longer drops the last character

- **Task:** LUCK-059 (PENDING → IMPLEMENTED). The automated criterion passed on Windows; the manual check is pending.
- **Branch:** `fix/LUCK-059-run-below-last-char`, created from `dev_1.2.0` after the developer authorized merging `fix/LUCK-028-sql-preprocessing` (fast-forward to `4ecd901`; nothing pushed).
- **Work description:** `runLongTaskBelow` took the remaining text with `etl_text[right_index:-1]`, excluding the last character of the editor. `SELECT 1; SELECT 2; SELECT 30` ran `SELECT 3` as its last query.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`runLongTaskBelow`, one line).
  - `tests/unit/test_executeMethods.py`.
  - `docs/DEVELOPMENT_ROADMAP.md`.
- **Changes implemented:**
  - `etl_text[right_index:-1]` → `etl_text[right_index:]`.
  - The leading empty statement produced by `query + ";" + text_right` is left unchanged, because `splitSqlStatements` discards it.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. The new tests against the original `execute_methods.py`, temporarily restored with `git stash` and then reapplied.
- **New tests:** `testRunBelowSendsTheTextUpToTheEnd`, with an offscreen `QPlainTextEdit` and a mocked confirmation dialog. It checks the exact text passed to `runQueries` in three cases:
  - text not ending in `;`;
  - text ending in `;`;
  - cursor on the last query.
- **Results:**
  1. 97 tests collected: 92 passed, 5 xfailed (the same known defects), 0 failed.
  2. With the original code, 2 of the 3 cases fail:
     - `SELECT 30` becomes `SELECT 3`;
     - the final `;` is lost, which is harmless.

     The case with the cursor on the last query passes, because `right_index` is already the end of the text.
- **Not run:** the application (manual check pending); Linux.
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-059 — Manual verification

- **Task:** LUCK-059 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-059-run-below-last-char`.
- **Tests run:** manual test in LUCK on Windows, **performed by the developer**. "Run below" with the text:
  ```
  select 1 as a, 2 as b, '--c' as c, --this is a test;
      'd' as d ;
  select 5 as b;
  select 30
  ```
- **Results:**
  - The developer reported that it works correctly.
  - For reference, the preparation functions produce three statements from this text (computed with a script, not in the application):
    1. `select 1 as a, 2 as b, '--c' as c, ⏎    'd' as d`: the `;` inside the comment is not a separator and `'--c'` is kept.
    2. `select 5 as b`.
    3. `select 30`: no character lost.
  - The text also exercises LUCK-028 (`;` inside a comment, `--` inside quotes).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` and this log (statuses only).
- **Not run:** Linux (not required by the completion criteria; pure Python change).
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-020 — Parameters restored in the wrong tab

- **Task:** LUCK-020 (PENDING → IMPLEMENTED). The automated criterion passed on Windows; the manual check is pending.
- **Branch:** `fix/LUCK-020-session-params`, created from `dev_1.2.0` (`444ceb5`, after the developer authorized merging LUCK-059).
- **Developer decisions:**
  - LUCK-020 is prioritized over LUCK-032.
  - The developer also authorized fixing the shallow copy of `tabInfoTemplate` within this task. It was **not** changed: the review showed it does not cause the symptom (see Changes implemented).
- **Work description:** with a restored multi-tab session, the parameter fields of every tab appeared in the panel of the last tab, and the other tabs stayed empty.
- **Diagnosis:**
  1. As recorded in the roadmap, `updatePManager((manager, params))` cleared the right panel, but `addParamToManager` always created the fields in `current_pManager`.
  2. **New cause:** each field wrote its value through `paramDefiner` into `current_paramsEtl`. Restoring a tab therefore copied its values into the active tab's dictionary, which is saved in the session.
  3. **New cause:** after `setPlainText`, each restored editor later emits `textReady`. `paramSearcher` then compared and changed the active tab's dictionary with another editor's parameters and redrew the active panel.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py`.
  - `tests/gui/test_paramsManagerTabs.py` (new).
  - `docs/DEVELOPMENT_ROADMAP.md`.
- **Changes implemented:**
  - `addParamToManager` gains two optional arguments, `params_manager` and `params`; the field is created in that manager and bound with `partial` to that dictionary.
  - `updatePManager` passes its own manager and dictionary.
  - `paramDefiner` gains two optional arguments, `sender` and `params`.
  - `paramSearcher` gains an optional `tabData` and works on that tab.
  - `findSpecialEntries` looks up the editor's tab with the new plain helper `findTabDataByEditor` and passes it to `paramSearcher`.
  - All new arguments default to the active tab, so the existing calls behave as before. No change to `MainWindow.py`.
  - The shallow copy of `tabInfoTemplate` was left unchanged: `newScriptTab` always replaces `dict_paramsEtl` with a new dictionary, and `result_data` is only replaced, never modified in place. In the previous intervention I had stated that new tabs share `dict_paramsEtl`; that statement was wrong. The fragility remains recorded in LUCK-001.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. `tests/gui/test_paramsManagerTabs.py` against the original `plain_text_edit_methods.py` (`git stash` and restore).
- **New tests** (`tests/gui/test_paramsManagerTabs.py`): a fake `MainWindow` (QObject) with 3 tabs, the last one active, as after a restore. They check:
  - the fields shown in each panel;
  - the dictionary of the active tab;
  - editing a field of tab 1;
  - the text of tab 1's editor arriving while tab 3 is active;
  - the default calls on the active tab.
- **Results:**
  1. 102 tests collected: 97 passed, 5 xfailed (same known defects), 0 failed.
  2. With the original code, 4 of the 5 tests fail and reproduce the reported symptom:
     - tab 3 shows `{day}`, `{month}` and `{year}`, while tabs 1 and 2 are empty;
     - the active tab's dictionary gains `{month}` and `{year}`;
     - tab 1's text is not applied to tab 1.

     The default-behavior test passes with both versions, as expected.
- **Not run:** the application (manual check pending); Linux.
- **Pending issues:**
  - New task LUCK-061 (P3): `onTextChanged` marks the active tab as unsaved instead of the editor's tab.
  - The debug `print` in `MainWindow` cited by LUCK-006 no longer exists. The roadmap evidence is annotated; LUCK-006 stays PENDING because of `MyPlainTextEdit.mousePressEvent`.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-020 — Manual verification

- **Task:** LUCK-020 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-020-session-params`.
- **Tests run:** manual test in LUCK on Windows, **performed by the developer**. Procedure:
  1. A session of 3 tabs with different parameters and values.
  2. Close and reopen LUCK.
  3. Check that each tab shows its own parameters and values.
  4. Edit a value, switch tabs and come back.
- **Results:** the developer reported that it works correctly. The automated suite had already passed (97 passed, 5 xfailed, 0 failed).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` and this log (statuses only).
- **Not run:** Linux (not required by the completion criteria; pure Python/Qt change).
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-032 — Exact numeric filters and input validation

- **Task:** LUCK-032 (PENDING → IMPLEMENTED). The automated criteria passed on Windows; the manual check is pending.
- **Branch:** `fix/LUCK-032-numeric-filters`, created from `dev_1.2.0` (`b70421b`, after the developer authorized merging LUCK-020).
- **Developer decisions:**
  - The developer asked to continue with LUCK-032 without answering the two open questions, so the recommended options were applied:
    - a warning and cancel for non-numeric input;
    - support for `Decimal` columns.
  - Both are recorded in the roadmap entry and can be changed.
- **Work description:** `filterNumColumn` cast the column to `Float32`. A script on 2026-12-03 showed that on `[123456789, 123456790, 123456791]`, "equals 123456789" returned the 3 rows and "greater than 123456789" returned none. Non-numeric input raised an uncaught `ValueError`, and `Decimal` columns had no numeric filters.
- **Files modified:**
  - `src/MyPackages/MyResultTable.py`.
  - `src/i18n/en-US.yaml` and `src/i18n/es-CO.yaml` (new key `tab-result.filter-value-num.invalid`).
  - `tests/unit/test_numericFilters.py` and `tests/gui/test_ResultTableNumFilters.py` (both new).
  - `docs/DEVELOPMENT_ROADMAP.md` (LUCK-032; progress note in LUCK-022).
- **Changes implemented:**
  - `parseFilterNumber`: converts the input into an exact `Decimal`. It rejects non-numbers, comma decimals, empty text, NaN and infinities.
  - `numericFilterMask`:
    - float columns are compared in their own type;
    - integer and `Decimal(p, s)` columns are compared with an exact threshold on the column grid (floor or ceil according to the operator), computed in a 200-digit decimal context;
    - values outside the type's range are resolved without comparing. Checked with Polars 1.41: comparing an `Int64` with `2**63` raises `OverflowError`; a `Decimal` literal with more scale than precision panics; and `Decimal(38,2) < 1E+40` returned a wrong result.
    - null cells never match, as before.
  - `filterNumColumn`: validates the input before creating the "Restore" backup; invalid input calls the new `showInvalidNumber` (warning with the typed value, the same QMessageBox style as the rest of the application).
  - `headerMenuH`: uses `dtype.is_numeric()`, which adds `Decimal`, `Int128` and `UInt128`.
  - The hidden filters of LUCK-022 now cast to `Float64` and no longer call `float(value)`; they are still not reachable from the menu.
- **Tests run** (Windows 11, Python 3.13.12, PyQt6 6.7.1, Polars 1.41.1, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. `tests/gui/test_ResultTableNumFilters.py` against the original `MyResultTable.py` (`git stash` and restore).
  3. Comparison of the i18n keys of both languages.
- **Results:**
  1. 157 tests collected: 152 passed, 5 xfailed (same known defects), 0 failed. The 50 new unit cases cover:
     - every operator on 9-digit integers;
     - the largest `Int64` values;
     - integer columns with decimal values;
     - values outside the range of `Int8`, `UInt8` and `Int64`;
     - `Float32` and `Float64`;
     - `Decimal(38,2)`, including a 38-digit value and the values `1e40` and `1e-39`;
     - null cells;
     - valid and invalid inputs.
  2. All 6 tests fail with the original code, reproducing the defects:
     - "equals" returns 3 rows;
     - "greater than" returns none;
     - `ValueError: could not convert string to float` for `abc`, `1,5` and the empty text.

     The message test fails because `showInvalidNumber` did not exist.
  3. `en-US` and `es-CO` have the same 283 keys.
- **Not run:** the application (manual check pending); Linux.
- **Pending issues:** none new. LUCK-022 remains PENDING (texts and menu entries).
- **Commit:** none (no commit was requested).

## 2026-12-03 — LUCK-032 — Manual check (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-032 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-032-numeric-filters`.
- **Manual check:** the developer ran the application on Windows and confirmed that the numeric filters work correctly:
  - "Equals" and "Greater than" return the right rows on large IDs and DECIMAL columns;
  - non-numeric input shows the warning without closing LUCK.
- **Automated tests:** unchanged since the previous entry (152 passed, 5 xfailed, 0 failed).
- **Files modified:**
  - `docs/DEVELOPMENT_ROADMAP.md` (status, completion criteria, totals, suggested order);
  - `docs/DEVELOPMENT_LOG.md` (this entry).
- **Not run:** Linux.
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-036 — Sessions folder taken from `UserDataDir`

- **Task:** LUCK-036 (PENDING → IMPLEMENTED). The automated criteria passed on Windows; the manual check is pending.
- **Branch:** `fix/LUCK-036-session-path`, created from `dev_1.2.0` (`626808c`, clean and synchronized with `origin`).
- **Developer authorization:** the solution proposed on 2026-12-05 was approved without changes.
- **Work description:**
  - `SessionHandler.__init__` built the sessions folder with `Path(os.getenv('LOCALAPPDATA')) / 'Luck' / 'Sessions'`. On Linux `LOCALAPPDATA` does not exist, `Path(None)` raises `TypeError` and the main window cannot be created.
  - `src/Luck.py` already computes the user data folder for each OS (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` or `~/.local/share` on Linux), creates `Sessions` inside it and passes it to `MainWindow` as `UserDataDir`.
  - The handler now uses `Path(parent.UserDataDir) / 'Sessions'`. On Windows the path is the same as before (`%LOCALAPPDATA%\Luck\Sessions`, also under MSIX), so existing sessions are kept.
- **Files modified:**
  - `src/MyPackages/SessionHandler.py` (one line, plus a comment).
  - `tests/unit/test_SessionHandler.py`:
    - `makeParent` passes `UserDataDir` (computed as `Luck.py` does on Windows);
    - the xfail marker of `testWorksWithoutLocalAppData` was removed and the test now checks the resulting path;
    - new tests `testWindowsSessionsPathIsUnchanged` and `testUsesTheUserDataDirOfTheApplication` (save and reload in a non-`LOCALAPPDATA` folder).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals, recommended order, xfail list) and this log.
- **Tests run** (Windows 11, Python 3.13.12, `.venv`):
  1. `.venv/Scripts/python.exe -m pytest`.
  2. `tests/unit/test_SessionHandler.py` against the original `SessionHandler.py` (temporary copy, then restored).
- **Results:**
  1. 159 tests collected: 155 passed, 4 xfailed (LUCK-021, LUCK-055 ×2, LUCK-056), 0 failed.
  2. With the original code, `testWorksWithoutLocalAppData` fails with `TypeError` and `testUsesTheUserDataDirOfTheApplication` fails (it reads `LOCALAPPDATA` instead of `UserDataDir`); `testWindowsSessionsPathIsUnchanged` passes with both versions, as expected, because the Windows path does not change.
- **Not run:** the application (manual check pending: an existing session must be restored on Windows); Linux (full startup is validated in LUCK-044, which still requires LUCK-042 and LUCK-043).
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-036 — Manual check (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-036 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-036-session-path`.
- **Manual check:** the developer ran the application on Windows and confirmed that the existing session is restored and saved correctly from `%LOCALAPPDATA%` (Luck/Sessions).
- **Automated tests:** unchanged since the previous entry (155 passed, 4 xfailed, 0 failed).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals, recommended order) and this log.
- **Not run:** Linux (covered by LUCK-044).
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-042 — Unused `winreg` import removed

- **Task:** LUCK-042 (PENDING → IMPLEMENTED). The automated criteria passed on Windows; the manual check is pending.
- **Branch:** `fix/LUCK-042-winreg-import`, created from `dev_1.2.0` (`2d9b91a`, after merging LUCK-036 as requested by the developer).
- **Developer authorization:** the developer asked to continue with LUCK-042 after merging LUCK-036. The roadmap's recommended solution was applied: `grep` confirmed that the import is unused, so it was removed instead of being guarded.
- **Work description:** `src/MyPackages/utils/window_methods.py` imported `winreg` unconditionally, without using it. On Linux the module does not exist, so importing `MainWindow` raised `ModuleNotFoundError` and the application could not start.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (import line only).
  - `tests/unit/test_windowMethods.py` (new): the module no longer references `winreg`; the module loads when `winreg` is missing (`sys.modules['winreg'] = None`, loaded as a separate copy so the shared module is not reloaded); a sanity check of that simulation.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals, recommended order) and this log.
- **Tests run** (Windows 11, Python 3.13.12, `.venv`):
  1. `grep -rn winreg src --include=*.py`.
  2. `.venv/Scripts/python.exe -m pytest`.
  3. `tests/unit/test_windowMethods.py` against the original `window_methods.py` (temporary copy, then restored).
  4. `import MyPackages.MainWindow` from `src` with `sys.modules['winreg'] = None` and `QT_QPA_PLATFORM=offscreen`.
- **Results:**
  1. No references to `winreg` remain in `src`.
  2. 162 tests collected: 158 passed, 4 xfailed (LUCK-021, LUCK-055 x2, LUCK-056), 0 failed.
  3. With the original code, `testModuleDoesNotUseWinreg` and `testModuleLoadsWithoutWinreg` fail (`ModuleNotFoundError`); the sanity check passes.
  4. `MainWindow` imported without errors. On Windows this does not exercise `ctypes.wintypes` (LUCK-043), which still has to be checked on Linux.
- **Not run:** the application (manual check pending: LUCK starts on Windows); Linux.
- **Pending issues:** none new.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-042 — Manual check (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-042 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-042-winreg-import`.
- **Manual check:** the developer ran the application on Windows and confirmed that it starts and works correctly.
- **Automated tests:** unchanged since the previous entry (158 passed, 4 xfailed, 0 failed).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals, recommended order) and this log.
- **Not run:** Linux (covered by LUCK-044).
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-043 — `ctypes.wintypes` imported only on Windows

- **Task:** LUCK-043 (PENDING → IMPLEMENTED). The automated criteria passed on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-043-wintypes-import`, created from `dev_1.2.0` (`e68d862`, synchronized with `origin`).
- **Developer authorization:** the developer asked to continue with LUCK-043; the roadmap's recommended solution was applied.
- **Linux environment:** set up on 2026-12-05 with the developer's authorization:
  - WSL2 with Ubuntu 24.04.5 and WSLg;
  - Python 3.13.12 (installed with uv) and a separate clone in `~/Luck`;
  - package versions aligned with the Windows `.venv`;
  - SQLite test DSN `LUCK_TEST` with fictitious data;
  - the developer's test-only Impala DSN `dsn_impala` (Cloudera ODBC 2.9.0.1000).
- **Work description:**
  - `import ctypes.wintypes` imports without error on Linux (Python 3.13.12), so the import did not block startup.
  - It was moved anyway from the general import line of `src/MyPackages/utils/execute_methods.py` into the existing platform block (`else` branch of `if sys.platform != 'win32'`, next to `pwd`).
  - `getFullUsername`, its only user, is unchanged.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (import lines only).
  - `tests/unit/test_executeMethodsPlatform.py` (new):
    - the module loads with `ctypes.wintypes` blocked and `sys.platform = 'linux'` (separate copy, fake `pwd`);
    - a sanity check of the simulation;
    - two `windows_only` tests: `ctypes.wintypes` is still imported on Windows, and `getFullUsername` runs.
  - `docs/DEVELOPMENT_ROADMAP.md` (LUCK-043; new task LUCK-062; totals; recommended order) and this log.
- **Tests run:**
  1. On Linux (WSL2): `python -c "import ctypes.wintypes"`.
  2. On Windows: `.venv/Scripts/python.exe -m pytest`.
  3. On Windows: `tests/unit/test_executeMethodsPlatform.py` against the original `execute_methods.py` (temporary copy, then restored).
  4. On Windows: `getFullUsername` with the original and the new code, plus `GetUserNameExW` called directly.
  5. On Linux: the changed files copied into the `~/Luck` clone, `pytest` run, then the clone restored.
- **Results:**
  1. The import worked without error.
  2. 166 tests collected: 162 passed, 4 xfailed (LUCK-021, LUCK-055 x2, LUCK-056), 0 failed.
  3. `testModuleLoadsWithoutWintypes` fails with the original code; the other 3 pass.
  4. Both versions return `None`: `GetUserNameExW(NameDisplay)` fails with error 1332 (`ERROR_NONE_MAPPED`) for this local account without a display name. This is pre-existing behavior, not a regression.
  5. 160 passed, 2 skipped (the `windows_only` tests), 4 xfailed, 0 failed.
- **New problem found:**
  - **LUCK-062 (P1):** in WSL without a terminal, `os.getlogin()` raised `OSError: [Errno -25]` and `getFullUsername` propagated it, because only `KeyError` is caught.
  - `recLog` calls it when the log recording starts, so on Linux that action could end the application. This was not reproduced in the full application.
  - The GECOS field of the test user is `',,,'`, which yields an empty name.
  - It was recorded as a new task and was not fixed here.
- **Not run:** the application on Windows (manual check pending: LUCK starts and the log recording writes the user line).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-043 — Manual check (IMPLEMENTED → VERIFIED); new task LUCK-063

- **Task:** LUCK-043 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-043-wintypes-import`.
- **Manual check:**
  - The developer ran LUCK on Windows: it starts normally.
  - A recorded log starts with the user line `[USER]: (Js-TorreLocal) None`. `None` is the expected value for this local account, as recorded in the previous entry.
- **New problem found (LUCK-063, P3, PENDING):**
  - In the same log, the closing block was appended to the last entry: `  [EXECUTION TIME]: 0 Sec=====...`.
  - Cause: entries are written with a leading line break and no trailing one, and `recLog` writes the closing block without a leading break.
  - The problem existed before LUCK-043 and is unrelated to it.
  - At the developer's request it was not mixed into this branch; it was recorded in the roadmap for a separate intervention.
- **Automated tests:** unchanged since the previous entry (Windows: 162 passed, 4 xfailed; Linux: 160 passed, 2 skipped, 4 xfailed).
- **Files modified:**
  - `docs/DEVELOPMENT_ROADMAP.md` (LUCK-043 status and criteria; LUCK-063 added; totals; recommended order).
  - This log.
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-063 — Log closing block on its own line

- **Task:** LUCK-063 (PENDING → IMPLEMENTED). The automated criteria passed on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-063-log-closing-line`, created from `dev_1.2.0` (`bcf6b97`, after merging LUCK-043 as requested by the developer).
- **Developer authorization:** the developer asked to continue with LUCK-063 in its own branch (not mixed with LUCK-043). The solution proposed on 2026-12-05 was applied.
- **Work description:**
  - Log entries are written with a leading line break and no trailing one (`AsyncExecute.toLog`, the DSN change line).
  - The closing block written by `recLog` assumed it started on a new line, so it was appended to the last entry (`  [EXECUTION TIME]: 0 Sec=====...`).
  - The closing write now starts with `\n`.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`recLog`: one line plus a comment).
  - `tests/unit/test_logRecording.py` (new). It runs the real flow (start → `reportLog` → end) on a fake window, with the save dialog mocked and the log in a temporary folder:
    - the closing block starts on its own line after an entry;
    - entries keep their format;
    - a recording without entries (header, user, DSN, blank line, closing block).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `.venv/Scripts/python.exe -m pytest`.
  2. Windows: `tests/unit/test_logRecording.py` against the original `execute_methods.py` (temporary copy, then restored).
  3. Linux (WSL2): changed files copied into the `~/Luck` clone, `pytest` run, clone restored.
- **Results:**
  1. 169 tests collected: 165 passed, 4 xfailed, 0 failed.
  2. All 3 new tests fail with the original code. The third one fails because it expects the blank line chosen for recordings without entries.
  3. 163 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:** the application (manual check pending: record a log with at least one query on Windows and check the closing block).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-063 — Manual check (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-063 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-063-log-closing-line`.
- **Manual check:** the developer recorded a log with queries on Windows and confirmed that the closing block starts on its own line.
- **Automated tests:** unchanged since the previous entry (Windows: 165 passed, 4 xfailed; Linux: 163 passed, 2 skipped, 4 xfailed).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-062 — `getFullUsername` without a terminal on Linux

- **Task:** LUCK-062 (PENDING → IMPLEMENTED). The automated criteria passed on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-062-full-username-linux`, created from `dev_1.2.0` (`93f3600`, after merging LUCK-063 as requested by the developer).
- **Developer authorization:** the developer asked to continue with LUCK-062; the roadmap's recommended solution was applied. For an empty GECOS name, `None` was chosen instead of the login name, because `recLog` already writes the login name on the same line, and `None` is what Windows returns for a local account.
- **Work description:**
  - `os.getlogin()` raises `OSError` when the process has no controlling terminal (desktop launcher, WSLg), and only `KeyError` was caught.
  - The Linux/macOS branch now uses `pwd.getpwuid(os.getuid())`.
  - It returns `None` for an empty GECOS name (`',,,'`, the Ubuntu default) and for an unknown account.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`getFullUsername`, Linux/macOS branch only).
  - `tests/unit/test_executeMethodsPlatform.py`. New tests simulate the Linux branch with a fake `pwd`; they run on both platforms:
    - full name with `os.getlogin()` raising `OSError`;
    - empty GECOS values (3 cases);
    - unknown account.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `.venv/Scripts/python.exe -m pytest`.
  2. Windows: `tests/unit/test_executeMethodsPlatform.py` against the original `execute_methods.py` (temporary copy, then restored).
  3. Linux (WSL2): changed files copied into the `~/Luck` clone, `pytest` run, `getFullUsername` called without a terminal, clone restored.
- **Results:**
  1. 174 tests collected: 170 passed, 4 xfailed, 0 failed.
  2. The 5 new test cases fail with the original code; the 4 existing ones pass.
  3. 168 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed. `getFullUsername` returns `None` without a terminal; it raised `OSError: [Errno -25]` before the change.
- **Not run:** starting the log recording in the Linux application (manual check pending).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-062 — Manual check on Linux (IMPLEMENTED → VERIFIED); new task LUCK-064

- **Task:** LUCK-062 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-062-full-username-linux`.
- **Procedure:**
  - The changed `execute_methods.py` was copied temporarily into the WSL2 clone `~/Luck`.
  - LUCK was started on WSLg (X11) from `wsl.exe` with stdin from `/dev/null`, so there was no controlling terminal; under those conditions `os.getlogin()` raises `OSError`, as checked beforehand.
  - The developer ran the test. The clone was restored afterwards.
- **First attempt (interrupted):**
  - Clicking the downloads button of the title bar ended LUCK: `FileNotFoundError: 'xdg-open'`, then `Aborted (core dumped)`, exit code 134.
  - `xdg-utils` is not installed in this WSL2 Ubuntu, and `openDownloadsFolder` does not handle the error.
  - This is unrelated to LUCK-062. It was recorded as **LUCK-064 (P1, PENDING)** and not fixed. `xdg-utils` was deliberately left uninstalled, so that LUCK-064 can be reproduced.
- **Second attempt (result):**
  - The developer connected to `dsn_impala` and started the log recording without a terminal, and LUCK stayed open.
  - The developer ran 3 single and 3 block executions, then ended the recording and closed LUCK normally (exit code 0, no errors in `Luck-Debug.log`).
  - The log file contains `[USER]: (js-torrelocal) None` (empty GECOS name, as expected).
  - The closing block starts on its own line, which also confirms LUCK-063 on Linux.
- **Observation (no task):** the log labels were written in English although LUCK was started with `LANG=es_CO.UTF-8`. The language is expected to come from LUCK's own configuration, not from the system locale.
- **Files modified:**
  - `docs/DEVELOPMENT_ROADMAP.md` (LUCK-062 status and criteria; LUCK-064 added; totals; recommended order).
  - This log.
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-064 — Downloads folder opened through `QDesktopServices`

- **Task:** LUCK-064 (PENDING → IMPLEMENTED). The automated criteria and the Linux manual check passed; the Windows manual check is pending.
- **Branch:** `fix/LUCK-064-open-downloads-folder`, created from `dev_1.2.0` (`ad6a4cb`, after merging LUCK-062 as requested by the developer).
- **Developer authorization:** the developer asked to continue with LUCK-064; the roadmap's recommended solution was applied.
- **Work description:**
  - `openDownloadsFolder` ran `os.startfile` (Windows) or `subprocess.run(['xdg-open', ...])` (Linux) without error handling. Without `xdg-utils`, the `FileNotFoundError` ended LUCK (`Aborted`, exit code 134).
  - It now uses `QDesktopServices.openUrl(QUrl.fromLocalFile(path))`, which returns `False` on failure. A missing folder or a failing opener produces a logged warning and a `QMessageBox` with the path.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`openDownloadsFolder`).
  - `src/i18n/en-US.yaml` and `src/i18n/es-CO.yaml` (new key `open-file.folder-error`; 284 keys, identical in both).
  - `tests/gui/test_openDownloadsFolder.py` (new). The old openers are replaced by functions that raise `FileNotFoundError`; the tests cover:
    - the folder is opened with the system opener;
    - the opener fails: a warning is shown and no exception;
    - the folder is missing: a warning is shown.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `.venv/Scripts/python.exe -m pytest`.
  2. Windows: `tests/gui/test_openDownloadsFolder.py` against the original `window_methods.py` (temporary copy, then restored).
  3. Linux (WSL2): changed files copied into the `~/Luck` clone, `pytest` run.
  4. Linux (WSL2): the real `QDesktopServices.openUrl` on a folder without `xdg-utils`.
  5. Linux (WSL2): manual check by the developer. LUCK was started without a terminal and the downloads button was pressed. The clone was restored afterwards.
- **Results:**
  1. 177 tests collected: 173 passed, 4 xfailed, 0 failed.
  2. All 3 new tests fail with the original code.
  3. 171 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
  4. It returned `False` without raising; Qt printed "Unable to detect a launcher for 'file:///home/js-torrelocal/Downloads'".
  5. `Luck-Debug.log` recorded "Unable to open the downloads folder: /home/js-torrelocal/Downloads"; LUCK stayed open and later closed normally (exit code 0).
- **Not run:** the Windows manual check (the downloads button must open Explorer as before).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-064 — Manual check on Windows (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-064 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-064-open-downloads-folder`.
- **Manual check:** the developer ran LUCK on Windows from this branch and confirmed that the downloads button opens the folder as before. The Linux check was recorded in the previous entry.
- **Automated tests:** unchanged since the previous entry (Windows: 173 passed, 4 xfailed; Linux: 171 passed, 2 skipped, 4 xfailed).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-044 — Full startup and basic flow validated on Linux

- **Task:** LUCK-044 (PENDING → VERIFIED).
- **Branch:** `test/LUCK-044-linux-startup`, created from `dev_1.2.0` (`201ba2f`). Documentation only; no source code was changed.
- **Developer authorization:** the checklist proposed on 2026-12-05 was approved.
- **Environment:**
  - WSL2 Ubuntu 24.04.5 with WSLg, Python 3.13.12 (uv), and the `~/Luck` clone at `201ba2f`.
  - Package versions are aligned with the Windows `.venv` (PyQt6 6.7.1, Qt 6.7.1, Polars 1.41.1).
  - Two DSNs: `LUCK_TEST` (SQLite, fictitious data) and `dsn_impala` (Impala 3.2.0-cdh6.3.2, test-only VM).
  - LUCK was always started from `wsl.exe` with stdin from `/dev/null`, so without a controlling terminal, as from a desktop launcher.
  - `xdg-utils` is not installed.
- **Checklist and results:**

  | # | Check | X11 | Wayland |
  |---|---|---|---|
  | 1 | `pytest` on Linux | 171 passed, 2 skipped (`windows_only`), 4 xfailed | — |
  | 2 | Clean start (no previous user data): `Logs`, `Settings` (8 files), `Sessions` created, 0 errors | OK | OK |
  | 3 | Custom `XDG_DATA_HOME` respected; nothing written to `~/.local/share/Luck` | OK | OK |
  | 4 | New tab, SQL editor, syntax highlighting, parameter `{minWeight}` | OK | — |
  | 5 | Open `Sample Query.sql` (space and capitals in the name) and save `.sql` files | OK, see LUCK-065 | OK (open) |
  | 6 | Queries on `LUCK_TEST` and `dsn_impala` (single and block); connection tree | OK | OK |
  | 7 | Sorting, text filter and numeric filter (`weight_kg > 30`) | OK | — |
  | 8 | Export: F5 quick CSV, "Save as" CSV and Excel | Files correct, see LUCK-065/066 and LUCK-005 | Excel OK |
  | 9 | Close and reopen: 3 tabs, each with its own parameters (`{a}` = `3`, `{minWeight}` = `30`), history | OK | OK |
  | 10 | Close from the window and from the menu: exit code 0, "Luck ended well", no errors | OK (window and menu) | OK (menu) |

- **Further results:**
  - LUCK was started 8 times on Linux during this task: 2 automatic clean starts and 6 sessions used by the developer. All ended with exit code 0.
  - Besides the known WSLg messages (`MESA`/`libEGL`, and the tray D-Bus error on Wayland), stderr showed only Qt's "Unable to detect a launcher" line, expected without `xdg-utils`.
  - Excel export: `prueba2` is a valid Excel 2007+ file. Pandas reads the 4 rows with the large IDs exact and the null weight as an empty cell.
  - Session restore with a query run immediately after opening, without changing tabs: the right parameters and results were used (LUCK-020 behavior also holds on Linux).
- **Findings:**
  - **LUCK-065 (new, P1):** the save dialogs do not add the extension on Linux. "Save as" with the name `a` wrote `~/luck-test/a`, which does not appear in the open dialog. The file type is decided by the selected filter, not by the typed extension: `prueba.xlsx`, saved with a CSV filter, is a CSV text file. With the Excel filter, `prueba2` (no extension) is a real Excel file.
  - **LUCK-066 (new, P1):** the CSV "Save as" filters write a different separator than their label. The default filter, labelled pipe-delimited, wrote commas.
  - **LUCK-005 (evidence):** F5 writes `~/Downloads/<timestamp>.csv` correctly, but the silenced `except` hides that the file could not be opened (no `xdg-open`).
  - **LUCK-003 (confirmed, not Linux-specific):** the export button of the title bar is connected to `print`.
  - **LUCK-045 (evidence):** on Wayland the window can be resized but not moved.
  - **LUCK-046 (evidence):** no tray on WSLg (D-Bus error); LUCK keeps working.
  - Found earlier while preparing this task, recorded and fixed separately: LUCK-062 and LUCK-064 (both VERIFIED).
- **Observation (no task):** the log labels were written in English while LUCK was started with `LANG=es_CO.UTF-8`; the language comes from LUCK's configuration.
- **Limitations:** WSLg is not a full desktop (no GNOME/KDE, no tray, its own Wayland compositor). LUCK-045 and LUCK-046 still need a Linux desktop. Moving the window was not checked on X11.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (LUCK-044 status and result; LUCK-065 and LUCK-066 added; evidence in LUCK-005, LUCK-045 and LUCK-046; totals; recommended order) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-066 — CSV "Save as" filters write the separator of their label

- **Task:** LUCK-066 (PENDING → IMPLEMENTED). The automated criteria passed on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-066-csv-separators`, created from `dev_1.2.0` (`ed37efc`). The merged branch `test/LUCK-044-linux-startup` was deleted at the developer's request.
- **Developer authorization:** the solution proposed on 2026-12-05 was approved: fix the labels and keep comma as the default.
- **Work description:**
  - In `toFile`, the filter labels were in the order `toFile3`, `toFile1`, `toFile2` (pipe, comma, semicolon) next to the separators `,`, `;`, `|`. Every CSV filter therefore wrote a different separator than it announced.
  - The labels are now in the order `toFile1`, `toFile2`, `toFile3`, so each matches its separator.
  - The default (first) filter still writes commas and is now labelled "comma-delimited".
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`toFile`: `dic_clss` labels and comments).
  - `tests/export/test_exportFiles.py`. Five new test cases:
    - each CSV filter writes the separator named by its label (3 cases);
    - the order of the dialog filters, with comma first;
    - the en-US and es-CO texts of `toFile1`–`toFile3` name the separators `,` `;` `|` (2 cases).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `.venv/Scripts/python.exe -m pytest`.
  2. Windows: `tests/export/test_exportFiles.py` against the original `execute_methods.py` (temporary copy, then restored).
  3. Linux (WSL2): changed files copied into the `~/Luck` clone, `pytest` run, clone restored.
- **Results:**
  1. 183 tests collected: 179 passed, 4 xfailed, 0 failed.
  2. The 4 behavior tests fail with the original code (wrong separator for each filter; pipe label first). The 2 label-text tests pass with both versions, because the texts did not change.
  3. 177 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:** the manual check ("Save as" with each CSV filter, typing the `.csv` extension because of LUCK-065).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-066 — Manual check (IMPLEMENTED → VERIFIED); new task LUCK-067

- **Task:** LUCK-066 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-066-csv-separators`.
- **Manual check (Windows):** the developer saved results with the comma, semicolon and pipe filters; each file used the separator named by its filter.
- **New problem found (LUCK-067, P1, PENDING):** saving the same results with the Excel filter closed LUCK without any message. It is not related to LUCK-066, because the Excel branch was not changed. Diagnosis:
  1. `Luck-Debug.log` showed two sessions (12:42, 12:44) without "Luck ended well".
  2. LUCK was started with stderr captured to a file and ended with a segmentation fault (exit code 139), without a Python traceback.
  3. Run with `python -X faulthandler`, it showed `Windows fatal exception: access violation` while importing `pyarrow.lib`. The import was triggered by `data.to_pandas()` in `toFile_save` (`execute_methods.py`, line 885), and a second access violation followed in `pandas/core/arrays/string_arrow.py`.
  4. Isolated scripts (data types, `QApplication` first, Impala ODBC connection first, native save dialog first) did not crash.
  5. PyQt6 loads `Qt6/bin/MSVCP140.dll` v14.26, but the pyarrow DLLs import a private renamed runtime (`pyarrow.libs/msvcp140-f22b….dll`, v14.44), checked by reading their PE import tables. The C++ runtime is therefore not the cause.
  6. `arrow.dll` also imports shared system DLLs (`dbghelp.dll`, `webservices.dll`, `winhttp.dll`, `wininet.dll`, …). A conflict with a version already loaded in the running application is the working hypothesis; the exact DLL was not identified.
  7. Experiment without code changes: LUCK was started from a launcher that imports `pyarrow` and `pandas` before running `Luck.py`. The developer saved the same results to Excel without a crash. `d.xlsx` was checked with openpyxl: 11 rows × 13 columns of Impala types (tinyint, smallint, int, bigint, float, double, decimal, string, varchar, char, timestamp, date, boolean), values correct.
- **Recommended solution (not implemented):** import `pyarrow` (and pandas) at the start of `src/Luck.py`, before PyQt6. Recorded in LUCK-067 with its completion criteria.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (LUCK-066 status and criteria; LUCK-067 added in "Windows compatibility"; totals; recommended order) and this log.
- **Temporary files:** the diagnostic scripts and outputs were kept outside the repository (session scratchpad).
- **Commit:** none (the developer commits manually).

## 2026-12-05 — LUCK-067 — pyarrow and pandas loaded before PyQt6

- **Task:** LUCK-067 (PENDING → IMPLEMENTED). Verified on Windows from the source code; one Excel save on Linux and the packaged build (MSIX) are pending.
- **Branch:** `fix/LUCK-067-excel-pyarrow-crash`, at `d70ef7b`.
- **Git incident (no data lost):**
  - When merging LUCK-066, the merge command did not check that the commit existed. The developer had not committed yet, so `fix/LUCK-067-excel-pyarrow-crash` was created from `dev_1.2.0` (`ed37efc`), carrying the uncommitted LUCK-066 changes.
  - The developer then committed LUCK-066 (`d70ef7b`) on that branch.
  - `fix/LUCK-066-csv-separators` and `dev_1.2.0` were fast-forwarded to `d70ef7b`; no history was rewritten.
  - From now on, the existence of the commit is checked before merging.
- **Developer authorization:** the developer asked to continue with LUCK-067; the recommended solution, the one tested in the experiment, was applied.
- **Work description:** `src/Luck.py` imports `pyarrow` and `pandas` before `PyQt6.QtWidgets`, with a comment that explains the crash.
- **Files modified:**
  - `src/Luck.py` (imports and comment).
  - `tests/unit/test_startupImports.py` (new): reads `Luck.py` with `ast`, without running it, and checks that `pyarrow` and `pandas` are imported before the first PyQt6 import.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `.venv/Scripts/python.exe -m pytest`.
  2. Windows: the new test without the `Luck.py` change.
  3. Windows: import time of `pyarrow` and `pandas` (3 runs).
  4. Linux (WSL2): changed files copied into the `~/Luck` clone, `pytest` run, LUCK started for 15 s on X11, clone restored.
  5. Windows, manual check by the developer: LUCK started from this branch with `-X faulthandler`, `dsn_impala` results saved with the Excel filter.
- **Results:**
  1. 184 tests collected: 180 passed, 4 xfailed, 0 failed.
  2. It fails, as expected.
  3. pyarrow about 0.14 s, pandas about 0.37 s, total about 0.5 s.
  4. 178 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed; LUCK started without errors.
  5. `d2.xlsx` was saved: 11 rows × 13 columns, values correct, checked with openpyxl. LUCK closed normally (exit code 0, "Luck ended well"), and stderr and `faulthandler` recorded nothing.
- **Not run:** an Excel save on Linux with this change; the packaged build (MSIX).
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-067 — Excel save checked on Linux

- **Task:** LUCK-067 (remains IMPLEMENTED; only the packaged build (MSIX) is pending).
- **Branch:** `fix/LUCK-067-excel-pyarrow-crash`.
- **Procedure:** the changed `src/Luck.py` was copied temporarily into the WSL2 clone `~/Luck`; LUCK was started on X11 without a terminal and with `-X faulthandler`; the clone was restored afterwards.
- **Result:** the developer saved `LUCK_TEST` results with the Excel filter. `~/Downloads/d.xlsx` is a valid Excel 2007+ file (5 rows × 3 columns, checked with openpyxl). LUCK closed normally (exit code 0, "Luck ended well"), and `faulthandler` recorded nothing.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status and Linux criterion) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-065 — Save dialogs append the extension of the selected filter

- **Task:** LUCK-065 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual checks on Linux and Windows are pending.
- **Branch:** `fix/LUCK-065-save-dialog-extensions`, created from `dev_1.2.0` (`f86141a`).
- **Developer authorization:** option A, where the typed extension of an offered type decides the type of the exported results.
- **Work description:**
  - `ensureFileExtension(fileName, selectedFilter)` was added to `window_methods.py` as a plain function, not a `MainWindow` method. It appends the extension of the selected filter when the name has none, and returns any other name unchanged.
  - `saveFileAs`, `saveFilePAs` and `recLog` apply it to the name returned by the dialog.
  - `toFile` ("Save as") applies it, then resolves the type:
    - a `.xlsx` name saves Excel;
    - a `.csv` name with the Excel filter saves CSV with a comma;
    - otherwise, the selected filter decides, as before.
  - An unknown filter now falls back to the comma separator instead of raising `KeyError`.
  - `execute_methods.py` imports the function from `window_methods.py`. `MyPackages/__init__.py` does not import the `utils` modules, so there is no circular import.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (new function, `saveFileAs`, `saveFilePAs`).
  - `src/MyPackages/utils/execute_methods.py` (import, `toFile`, `recLog`).
  - `tests/unit/test_saveDialogExtensions.py` (new). It covers the function for each filter, names that already have an extension, a dotted folder, filters without an extension, a cancelled dialog, `saveFileAs`, `saveFilePAs` and `recLog`.
  - `tests/export/test_exportFiles.py` (new tests). They cover a name without an extension with the CSV and Excel filters, `.xlsx` with a CSV filter, `.csv` with the Excel filter, and `.txt` with a CSV filter.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the new tests against the original code, in the `~/Luck` clone.
  3. Linux (WSL2): the changed files copied into the clone, full `pytest` run, clone restored.
- **Results:**
  1. 204 passed, 4 xfailed, 0 failed.
  2. `test_saveDialogExtensions.py` does not import, because the function does not exist yet. In `test_exportFiles.py`, 4 of the new tests failed. The test for `.txt` with a CSV filter passed, because that behavior did not change.
  3. 202 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:**
  - The manual check on Linux: a name typed without an extension must appear in the open dialog.
  - The manual check on Windows: the behavior must be unchanged.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-065 — Manual check on Linux

- **Task:** LUCK-065 (remains IMPLEMENTED; the Windows manual check is pending).
- **Branch:** `fix/LUCK-065-save-dialog-extensions`.
- **Procedure:** the changed `window_methods.py` and `execute_methods.py` were copied temporarily into the WSL2 clone `~/Luck`. LUCK was started on Wayland without a terminal and with `-X faulthandler`. The clone was restored afterwards.
- **Result:** the developer typed each name and selected each filter in the save dialogs. The saved files were then checked:
  - SQL `b` → `~/luck-test/b.sql`; parameters `b` → `~/luck-test/b.sqlp`.
  - Results `r1` with the semicolon filter → `r1.csv`, separated by `;`.
  - Results `r2` with the Excel filter → `r2.xlsx`, a valid Excel 2007+ file (5 rows × 3 columns, checked with openpyxl).
  - Results `prueba2.xlsx` with a CSV filter → a valid Excel file (5 rows × 3 columns). The dialog warned that `prueba.xlsx` already existed (saved during LUCK-044), so the developer used another name.
  - Results `datos.csv` with the Excel filter → `datos.csv`, separated by commas.
  - Log with the default name → `Luck Log-2026-12-05 13-24-15.log`.
  - LUCK closed normally (exit code 0, "Luck ended well"), and `faulthandler` recorded nothing.
- **Observation (not tested):** the dialog only checks whether the typed name already exists. If the developer types a name without an extension and the completed name already exists (for example `r1` when `r1.csv` exists), it would probably be overwritten without the usual warning. This must be confirmed before it is recorded.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-065 — Overwrite without warning confirmed on Linux; new task LUCK-068

- **Task:** LUCK-065 (remains IMPLEMENTED). New task LUCK-068 (P1, PENDING).
- **Procedure:** the changed `window_methods.py` and `execute_methods.py` were copied temporarily into the WSL2 clone `~/Luck`. Before starting LUCK, the state of `~/Downloads/r1.csv` was recorded: 93 bytes, `;` separator, 13:21:10. The developer ran a query on `LUCK_TEST` and used "Save as" with the name `r1` (no extension) and the comma filter. The clone was restored afterwards.
- **Result:** no "file already exists" warning was shown. `r1.csv` was replaced: 95 bytes, comma separator, different rows, 13:28:30. The observation of the previous entry is confirmed. LUCK closed normally ("Luck ended well").
- **Decision:** the developer chose to confirm it first and record it as a new task (LUCK-068), instead of fixing it within LUCK-065.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task LUCK-068, totals, recommended order) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-065 — Manual check on Windows (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-065 (IMPLEMENTED → VERIFIED). All completion criteria were run: automated tests on Windows and Linux, and manual checks on Linux and Windows.
- **Branch:** `fix/LUCK-065-save-dialog-extensions` (uncommitted changes).
- **Procedure:** LUCK was started on Windows 11 from the working tree of the branch, with `-X faulthandler`. The developer used the suggested names; the saved files in `Downloads` were then checked.
- **Result:**
  - SQL `w1` → `w1.sql`.
  - Results `w2` with the semicolon filter → `w2.csv`, separated by `;` (`dsn_impala` test data, 13 columns).
  - Results `w3` with the Excel filter → `w3.xlsx`, a valid Excel file (11 rows × 13 columns, checked with openpyxl).
  - Results `w4.xlsx` with a CSV filter → `w4.xlsx`, a valid Excel file (11 rows × 13 columns). The native dialog kept the typed name, and option A saved it as Excel.
  - Log with the default name → `Luck Log-2026-12-05 13-34-15.log`.
  - A quick export (`20261205-133154.csv`) was saved by mistake; it is not part of the check.
  - LUCK closed normally (exit code 0, "Luck ended well"); stderr and `faulthandler` recorded nothing.
- **Pending (separate task):** LUCK-068, the overwrite without warning of a completed name on Linux.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals, recommended order, LUCK-068 dependency) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-068 — Confirm the replacement of a completed name

- **Task:** LUCK-068 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual checks are pending.
- **Branch:** `fix/LUCK-068-overwrite-completed-name`, created from `fix/LUCK-065-save-dialog-extensions` (`487f2d8`), as agreed with the developer.
- **Developer authorization:** the proposed solution (a shared function that confirms the replacement), not the `setDefaultSuffix` alternative.
- **Work description:**
  - `askSaveFileName` (new, `window_methods.py`) opens the save dialog, completes the name with `ensureFileExtension` and, when the completed name already exists, asks through `confirmFileReplace` (new). Declining reopens the dialog with the completed name and the same filter; cancelling returns `('', '')`.
  - `saveFileAs`, `saveFilePAs`, `toFile` ("Save as") and `recLog` use it. `execute_methods.py` imports `askSaveFileName` instead of `ensureFileExtension`. Cancelling keeps the previous behavior (for example, `toFile` still saves to the downloads folder).
  - Windows is unchanged: the native dialog returns the completed name, so there is no second question.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`confirmFileReplace`, `askSaveFileName`, `saveFileAs`, `saveFilePAs`).
  - `src/MyPackages/utils/execute_methods.py` (import, `toFile`, `recLog`).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`save-files.overwrite`).
  - `tests/unit/test_saveOverwriteConfirmation.py` (new). It covers: Yes replaces; No reopens the dialog with the completed name and filter; No then cancel writes nothing; no question without a conflict or when the typed name already had the extension; SQL, SQL parameters, CSV, Excel and log with Yes and No; and the message in both languages.
  - `tests/export/test_exportFiles.py`, `tests/unit/test_logRecording.py`: the fixtures also mock `QFileDialog` in `window_methods`, where the dialog is opened now. What they check did not change.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the new tests against the LUCK-065 code (`487f2d8`), in the `~/Luck` clone.
  3. Linux (WSL2): the changed files copied into the clone, full `pytest` run.
- **Results:**
  1. 221 passed, 4 xfailed, 0 failed.
  2. 12 failed and 5 passed. The passing cases are the "Yes" and "no conflict" ones, whose behavior was already correct.
  3. 219 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:**
  - The manual check on Linux: typing `r1` when `r1.csv` exists must show the question, and No must keep the file.
  - The manual check on Windows: the behavior must be unchanged, with no second question.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-068 — Manual check on Linux

- **Task:** LUCK-068 (remains IMPLEMENTED; the Windows manual check is pending).
- **Branch:** `fix/LUCK-068-overwrite-completed-name` (uncommitted changes).
- **Procedure:**
  - The changed files were copied temporarily into the WSL2 clone `~/Luck`, on top of `487f2d8`. LUCK was started on Wayland without a terminal and with `-X faulthandler`.
  - Before the test, `~/Downloads/r1.csv` was recorded: 95 bytes, comma separator, 13:28:30.
  - The developer saved results as `r1` with the semicolon filter, answered No and then Yes, and also tried other dialogs.
  - The clone was restored to `dev_1.2.0` afterwards.
- **Result:**
  - The developer reported that no error was found.
  - `r1.csv` was replaced only after the confirmation: 93 bytes, `;` separator, 13:44:48.
  - A log saved with a new default name (`Luck Log-2026-12-05 13-45-30.log`) was written without a question.
  - No other file was written.
  - LUCK closed normally ("Luck ended well"), and stderr recorded only the usual WSLg graphics messages.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-068 — Manual check on Windows (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-068 (IMPLEMENTED → VERIFIED). All completion criteria were run: automated tests on Windows and Linux, and manual checks on Linux and Windows.
- **Branch:** `fix/LUCK-068-overwrite-completed-name` (uncommitted changes).
- **Procedure:** LUCK was started on Windows 11 from the working tree of the branch, with `-X faulthandler`. The developer saved results as `w1`, `w2` (`w2.csv` already existed) and `w5`.
- **Result:**
  - The developer reported that everything behaved as expected: for `w2`, only the native Windows warning appeared, with no second question from LUCK; for `w1` and `w5`, no question appeared.
  - Files in `Downloads`: `w1.csv` (new, 13:48:49), `w2.csv` (replaced after the confirmation, 13:49:20), `w5.csv` (new, 13:49:33).
  - LUCK closed normally (exit code 0, "Luck ended well"); stderr and `faulthandler` recorded nothing.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals, recommended order) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — Roadmap — Color marks for priorities and statuses

- **Task:** none (documentation style, requested by the developer). No task status changed.
- **Branch:** `docs/roadmap-colors`, created from `dev_1.2.0` (`6891bc9`).
- **Work description:**
  - In `docs/DEVELOPMENT_ROADMAP.md`, each priority and status starts with a colored emoji mark. GitHub Markdown removes inline styles, so emoji are used instead.
  - Priorities use circles, from warm to cool: 🔴 P0, 🟠 P1, 🟡 P2, 🔵 P3.
  - Statuses use squares: ⬜ PENDING, 🟦 IN PROGRESS, 🟨 IMPLEMENTED, 🟩 VERIFIED, 🟥 BLOCKED, ⬛ DISCARDED.
  - The two shapes keep priorities and statuses apart.
  - Where the marks are used:
    - the legends in sections 1.1 and 1.3;
    - the rows of section 2 (Task summary) and its totals line;
    - the `Priority` and `Status` fields of every task in section 3;
    - the priority items of section 5 (Recommended order).
  - Statuses mentioned inside sentences keep plain text.
- **Content:** unchanged. A script checked that the document without the marks is identical to the previous version. 152 lines changed: 69 summary rows, 4 priority and 6 status legend rows, 69 task fields lines, the totals line and 2 recommended-order items.
- **Note for future updates:** when the priority or status of a task changes, its marks must change too, both in section 2 and in its entry in section 3.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-012 — Parenthesis results applied on the interface thread; new tasks LUCK-069 and LUCK-070

- **Task:** LUCK-012 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-012-async-editor-thread`, created from `dev_1.2.0` (`f2b5a46`).
- **Developer authorization:** the recommended solution of the roadmap, and recording the two problems below as new tasks.
- **Work description:**
  - `AsyncEditor.processTextEditor` (editor thread) only computes the parenthesis results and emits `finished(textEditor, results)`. The signal changed from `pyqtSignal(object)` to `pyqtSignal(object, object)`.
  - `paintParentheses` (interface thread) stores the results in the document blocks before repainting. It uses the same code that the thread used, with `ParenthesisBlockData` imported from `AsyncEditor`.
  - The `MainWindow` connections and the matching algorithm are unchanged.
- **New tasks:** the developer has observed both problems in daily use. They are recorded as "Confirmed (test)", as was done for LUCK-065, with the source stated in the evidence. Both depend on LUCK-012, because they change the same code.
  - **LUCK-069 (P2, PENDING):** a line whose parentheses were all deleted keeps its old parenthesis colors.
  - **LUCK-070 (P2, PENDING):** text typed while the parentheses are being computed is not processed until the next key press.
- **Files modified:**
  - `src/MyPackages/AsyncEditor.py` (signal, `processTextEditor`, docstrings).
  - `src/MyPackages/utils/plain_text_edit_methods.py` (import, `paintParentheses`).
  - `tests/gui/test_asyncEditorThread.py` (new). It covers:
    - the computation (nested pairs, an extra `)`, an unclosed `(`) without any call to the editor;
    - storing the results in the blocks, reusing the existing data and ignoring lines that no longer exist;
    - the `MainWindow` wiring with a real `QThread`: the processing runs outside the interface thread, and the editor document is only requested from the interface thread.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, new tasks, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the new tests against the original code, in the `~/Luck` clone updated to `f2b5a46`.
  3. Linux (WSL2): the changed files copied into the clone, full `pytest` run, clone restored.
- **Results:**
  1. 227 passed, 4 xfailed, 0 failed.
  2. The new tests fail on the original code. In the thread test, the document was requested from the editor thread.
  3. 225 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:** the manual check of the parenthesis colors (large text, fast typing, unbalanced parentheses) on Windows and Linux.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-012 — Manual check on Windows (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-012 (IMPLEMENTED → VERIFIED). All completion criteria were run: no document access from the editor thread and the unit tests of the computation (automated, Windows and Linux), and the manual check of the parenthesis coloring.
- **Branch:** `fix/LUCK-012-async-editor-thread` (uncommitted changes).
- **Procedure:** LUCK was started on Windows 11 from the working tree of the branch, with `-X faulthandler`. The developer opened `tests/manual/LuckShowcase.sql` (559 lines, many nested parentheses; added on a separate branch), scrolled through the whole text, typed and deleted parentheses quickly and left unbalanced ones.
- **Result:**
  - The developer reported that the coloring works correctly.
  - LUCK closed normally (exit code 0, "Luck ended well"); stderr and `faulthandler` recorded nothing.
  - LUCK-069 and LUCK-070 remain PENDING; they were not part of this check.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals, recommended order, dependencies of LUCK-069 and LUCK-070) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — Manual test SQL script (`tests/manual/LuckShowcase.sql`)

- **Task:** none (test material requested by the developer). No task status changed.
- **Branch:** `test/manual-sql-showcase`, created from `dev_1.2.0` (`6a3349e`). The file was first committed by mistake together with LUCK-012; that commit was amended before it was pushed, so the file only reaches `dev_1.2.0` through this branch.
- **Purpose:** a long, working SQL script for editor screenshots and for the manual checks of future tasks (editor, parenthesis coloring, execution, results, exports, parameters and log recording).
- **Content:**
  - 559 lines, 32 statements, with many explanatory comments, numbered super comments and `--#-` blocks.
  - Section 1 creates three tables with fictitious data about a dog clinic: `luck_owners` (8 rows), `luck_dogs` (12) and `luck_visits` (24). The data includes edge cases: an owner without dogs, a dog without an owner or weight, a dog without visits, and a visit without cost.
  - Sections 2 to 13 contain one query per major reading technique: `SELECT`, `WHERE`, `ORDER BY`/`LIMIT`, `DISTINCT`, `GROUP BY`/`HAVING`, `CASE`, joins, subqueries, `EXISTS`, `UNION ALL`, `WITH` and window functions.
  - Section 14 is an advanced report: several CTEs, joins (including a `CROSS JOIN`), aggregation, `CASE` and window functions.
  - Section 15 contains a `{min_weight_kg}` parameter.
  - The script only uses `CREATE TABLE IF NOT EXISTS` and `INSERT`; running section 1 twice duplicates the rows.
  - It is written in the common subset of SQLite (3.25 or later) and Impala (3.2 or later).
  - It is not placed in `src/`, so it is not distributed with the application.
- **Files modified:** `tests/manual/LuckShowcase.sql` (new), `tests/README.md` (layout table) and this log.
- **Tests run:** each run split the script with `splitSqlStatements` and removed the comments with `cleanQ`, as LUCK does.
  1. SQLite 3.50.4 (Python `sqlite3`, in-memory database).
  2. SQLite ODBC driver 3.45.1 in WSL2 (the `LUCK_TEST` driver), on a temporary database file.
  3. Impala 3.2.0-cdh6.3.2 (`dsn_impala`, test VM).
- **Results:**
  1. 32 of 32 statements succeeded. The advanced report returns 6 owners with the expected ranking.
  2. 32 of 32 statements succeeded. With the comments left in, every statement failed; LUCK always removes them first, so LUCK is not affected.
  3. 31 of 32 statements succeeded:
     - The first version of the advanced report used a subquery in the select list, which Impala 3.2 does not support ("Subqueries are not supported in the select list"). It was replaced by a `CROSS JOIN` with a one-row CTE.
     - With that change the report passes analysis, but its execution fails with an empty "Runtime Error".
     - In the same sessions, other aggregations over joins failed and then succeeded without changes. Queries usually worked at the start of a session and failed later, and `SET NUM_NODES=1` helped only sometimes.
     - Conclusion: an environment problem of the VM cluster (resources or communication between nodes), not of the SQL. To be confirmed with the full error in the Impala query log (Cloudera Manager).
- **Test data left on the VM:** the tables `luck_owners`, `luck_dogs` and `luck_visits` exist in the `default` database of `dsn_impala`; section 1 must not be run again there.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-013 — Tree download failure reported to the interface

- **Task:** LUCK-013 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-013-asyntree-error-path`, created from `dev_1.2.0` (`f1ec0fc`).
- **Developer authorization:** the proposed solution (signal of type `object`, no widget access from the thread, unchanged `endAsynTree`).
- **Work description:** in `AsynTree.run`:
  - the cursor creation moved inside the `try`;
  - a failure is logged with `logging.warning` (exception type and message), and `None` is emitted on `asynTreeFinished`, now declared as `pyqtSignal(object)`;
  - the calls to `self.i18nNes`, which did not exist, and to `self.parent.lbl_status` were removed.

  `endAsynTree` already shows "Could not download tree" for an empty result and now receives it.
- **Files modified:**
  - `src/MyPackages/AsynTree.py` (`logging` import, signal, error path, docstrings).
  - `tests/sql/test_AsynTree.py` (new, 6 tests, with a cursor that answers `SHOW DATABASES` / `SHOW TABLES IN` from a dictionary).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the new tests against the original code, in the `~/Luck` clone updated to `f1ec0fc`.
  3. Linux (WSL2): the changed file copied into the clone, full `pytest` run, clone restored.
- **Results:**
  1. 233 passed, 4 xfailed, 0 failed.
  2. The 3 error-path tests failed (one also with an error). The 3 tests of the normal path and of `endAsynTree`, which were already correct, passed.
  3. 231 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Not run:** the manual check. With `dsn_impala`, the tree must still load; with a DSN that cannot list databases (for example `LUCK_TEST`, SQLite, on Linux), the status bar must show "Could not download tree".
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-013 — Manual check on Linux (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-013 (IMPLEMENTED → VERIFIED). All completion criteria were run. The failing connection, the error message and the normal path were covered by automated tests on Windows and Linux; the error path was also checked manually.
- **Branch:** `fix/LUCK-013-asyntree-error-path` (uncommitted changes).
- **Procedure:** the changed `AsynTree.py` was copied temporarily into the WSL2 clone `~/Luck`. LUCK was started on Wayland without a terminal and with `-X faulthandler`. The developer connected `LUCK_TEST` (SQLite, which does not support `SHOW DATABASES`) and updated the tree. The clone was restored afterwards.
- **Result:**
  - The developer reported that it works correctly: the status bar showed the error and LUCK kept working.
  - `Luck-Debug.log` recorded `[WARNING] Unable to download the database tree: Error: ('HY000', '[HY000] [SQLite]near "SHOW": syntax error ...')`, with no connection data.
  - LUCK closed normally ("Luck ended well"), and stderr recorded only the usual WSLg graphics messages.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals, recommended order) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-029 — The tree uses its own connection

- **Task:** LUCK-029 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-029-tree-own-connection`, created from `dev_1.2.0` (`66358a0`).
- **Developer authorization:** the proposed design: the tree has its own short-lived connection, and the shared connection is used only by the query execution and the interface thread, which take turns.
- **Code review:** every use of `self.conn` was reviewed; the table is in the roadmap entry. The only overlapping use was `AsynTree`, a second thread without any check that starts right after connecting. The interface uses (`describeOfTree`, `updateTables`, `runAssist`) and `AsyncExecute` already take turns through `cursorIsWorking`, which is only changed on the interface thread.
- **Work description:**
  - `AsynTree.run` opens a connection to the DSN of the session (`cfg_session['prede_dsn']`) inside the thread, uses it through the new method `downloadTree(cursor)`, and closes it in `finally`. A failure to close is logged.
  - A failure to connect is handled like the other errors of LUCK-013: it is logged, and `None` is emitted.
  - `MainWindow` has a comment about who may use `self.conn`.
  - `AsyncExecute`, `MyTreeView`, `runAssist`, the reconnection and the connection manager are unchanged.
- **Files modified:**
  - `src/MyPackages/AsynTree.py` (`pyodbc` import, `run`, new `downloadTree`, docstrings).
  - `src/MyPackages/MainWindow.py` (comment only).
  - `tests/sql/test_AsynTree.py`:
    - `pyodbc.connect` is mocked, and the shared `parent.conn` raises if it is used.
    - New tests: own connection to the session DSN, closed after use; failing connection.
    - The other tests now also check that the connection is closed.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, code review, design, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the changed files copied into the `~/Luck` clone (updated to `66358a0`), full `pytest` run.
  3. Linux (WSL2): the new tests against the previous code, then clone restored.
- **Results:**
  1. 235 passed, 4 xfailed, 0 failed.
  2. 233 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
  3. 6 failed and 2 passed. The failures came from the previous code using the shared connection or not opening its own; the 2 passing tests (failing connection, `endAsynTree`) do not depend on the change.
- **Not run:** the manual check of the completion criteria: a long query running while the tree is refreshed and a table is described, without errors or freezes.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-029 — Manual check on Windows (IMPLEMENTED → VERIFIED)

- **Task:** LUCK-029 (IMPLEMENTED → VERIFIED). All completion criteria were met: the code review is recorded in the roadmap, and the manual check was run.
- **Branch:** `fix/LUCK-029-tree-own-connection` (uncommitted changes).
- **Procedure:** LUCK was started on Windows 11 from the working tree of the branch, with `-X faulthandler` and `dsn_impala`. The developer ran a long query (`SELECT sleep(30000);`), forced the tree update and clicked a table while it was running, then described a table after it ended.
- **Result:**
  - The developer reported that everything works correctly.
  - `Luck-Debug.log` has no tree download warning.
  - LUCK closed normally (exit code 0, "Luck ended well"); stderr and `faulthandler` recorded nothing.
- **Follow-up (developer question):** whether the tree `DESCRIBE` could run on its own connection, also while a query is running. This is the scope of LUCK-031, which no longer has pending dependencies. Two decisions will be proposed with it:
  - a new connection per request, or one reused metadata connection (related to LUCK-030);
  - allowing `DESCRIBE` during a running query, which changes the current behavior.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals, recommended order) and this log.
- **Commit:** none (no commit was requested).

## 2026-12-05 — LUCK-031 — Metadata queries in a second thread with their own connection; new task LUCK-071

- **Task:** LUCK-031 (PENDING → IMPLEMENTED → VERIFIED). The automated tests pass on Windows and Linux; the manual check on Windows passed (see below).
- **Branch:** `fix/LUCK-031-metadata-worker`, created from `dev_1.2.0` (`35b7e51`).
- **Developer authorization and decisions:**
  - the metadata worker with its own connection (the pattern of LUCK-029);
  - one reused connection, opened when LUCK starts, closed after 5 minutes without use and reopened on demand;
  - the tree `DESCRIBE`, the `SHOW TABLES` of a database and the assistants are allowed while a query is running.
- **Work description:** see the implementation in the roadmap entry. In short:
  - `AsyncMetadata` (new) runs the requests in `metadataThread`.
  - `requestMetadata` / `endMetadataRequest` connect the requests with their callbacks.
  - `describeOfTree`, `updateTables` and `runAssist` send requests and continue in `endDescribe`, `endUpdateTables` and `finishAssist`.
  - `connectedDSN` opens the metadata connection on the first connection and on a DSN change.
  - `closeEvent` closes the connection in the worker thread and stops the thread.
- **Behavior changes:**
  - These queries no longer freeze the interface, and they work while a query is running.
  - Only the answer to the last `DESCRIBE` of the tree is shown.
  - The wait cursor during a `DESCRIBE` was removed.
  - While a query runs, assistants other than "Count by ingestion" and "Copy columns" are queued instead of ignored.
  - One extra connection (the metadata connection) is open while it is in use, and for up to 5 minutes after its last use.
- **Files modified:**
  - `src/MyPackages/AsyncMetadata.py` (new).
  - `src/MyPackages/__init__.py` (export).
  - `src/MyPackages/MainWindow.py` (signals, thread, attributes, method bindings, comment).
  - `src/MyPackages/MyTreeView.py`.
  - `src/MyPackages/utils/execute_methods.py` (`connectedDSN`, `runAssist`, new `finishAssist`, `requestMetadata`, `endMetadataRequest`).
  - `src/MyPackages/utils/window_methods.py` (`closeEvent`).
  - `tests/gui/test_asyncMetadata.py` (new, 23 tests), covering:
    - the worker: reuse of the connection, opening at start, DSN change, failure and reopening, failure at start, closing after the idle time and reopening on demand, and restart of the idle time on use;
    - the wiring with a real `QThread` and a slow server: the interface keeps running, the answer arrives on the interface thread, and the callbacks match their requests;
    - the tree and the assistants while a query is running, with the shared connection raising if it is used;
    - `connectedDSN`.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, decisions, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  2. Linux (WSL2): the new test file against the previous code, in the `~/Luck` clone updated to `35b7e51`.
  3. Linux (WSL2): the changed files copied into the clone; a full `pytest` run, then the new file run 3 more times to detect timing problems; clone restored.
- **Results:**
  1. 258 passed, 4 xfailed, 0 failed.
  2. The new file cannot be collected, because `AsyncMetadata` does not exist.
  3. 256 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed; the new file passed 23 of 23 in each of the 3 repeated runs.
- **Not run:**
  - The 5-minute idle close with a real server; it is covered with a short time in the tests.
- **Manual check (2026-12-05, Windows, `dsn_impala`):** run by the developer with LUCK started from this branch; result: works correctly. Covered: `DESCRIBE` from the tree and the database update during a long query, "Count by ingestion" and "Copy columns" with and without a running query, and closing LUCK. LUCK exited with code 0, with no console output and "Luck ended well" in the debug log, without warnings from the metadata worker.
- **Status:** LUCK-031 IMPLEMENTED → VERIFIED.
- **New task registered (not implemented):** LUCK-071 (Improvement, P3, PENDING, depends on LUCK-031): table assistants in the tree context menu. While checking LUCK-031, the developer noted that the assistants are only in the editor menu. Decisions: only assistants with few result columns, rows limited to the fetch limit, results in the active script tab, and a warning (no queue) when a query is running in that tab.
- **Commit:** none (no commit was requested).

## 2026-12-05 — Roadmap — Totals of the task summary as a table

- **Task:** none (documentation format, requested by the developer). No task status changed.
- **Branch:** `docs/roadmap-totals-table`, created from `dev_1.2.0` (`15a0d1c`).
- **Work description:** in section 2 of `docs/DEVELOPMENT_ROADMAP.md`, the totals line (counts plus the list of IMPLEMENTED and VERIFIED task IDs) was replaced by a small table: one row per priority and a total row, with the number of PENDING, IMPLEMENTED and VERIFIED tasks and the verified fraction (for example `12/17`).
  - The task IDs are no longer repeated there; the status of each task is in its row of the summary.
  - Only the statuses in use have a column; a column is added when a task first gets another status (IN PROGRESS, BLOCKED, DISCARDED).
- **Content:** the counts were computed by a script from the rows of the summary (72 tasks) and match the previous totals line.
- **Note for future updates:** when the status or priority of a task changes, update the counts of its row and of the total row.
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-030 — The replaced shared connection is closed

- **Task:** LUCK-030 (PENDING → IMPLEMENTED → VERIFIED). The automated tests and the manual checks pass on Windows and Linux.
- **Branch:** `fix/LUCK-030-close-replaced-connection`, created from `dev_1.2.0` (`4e203f9`).
- **Developer authorization:** 2026-12-06, solution as proposed (close the replaced connection, deferred while a query is running).
- **Work description:** see the implementation in the roadmap entry. In short, `retireConnection` closes the shared connection replaced by `applySelectedDSN` and `connectedDSN`, or keeps it in `retiredConnections` until `endAsyncExecute` when a query is running; `closeEvent` closes the connections when LUCK exits.
- **Behavior changes:** the periodic reconnection (every 1795 s), the connect button and the DSN change no longer leave the previous connection open on the server. A failed reconnection still keeps the current connection.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`applySelectedDSN`, `connectedDSN`, `endAsyncExecute`; new `retireConnection`, `closeRetiredConnections`, `closeConnection`).
  - `src/MyPackages/MainWindow.py` (`retiredConnections` attribute and docstring, method bindings).
  - `src/MyPackages/utils/window_methods.py` (`closeEvent`).
  - `tests/sql/test_connectionLifecycle.py` (new, 9 tests): reconnections and DSN changes keep one open connection, the DSN change closes the current connection, the connection of a running query is closed when it ends, a failed reconnection or the same connection is not closed, a close failure is logged, and closing LUCK closes the connections except during a query.
  - `tests/gui/test_asyncMetadata.py` (the helper of the `connectedDSN` test binds `retireConnection`).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source changes stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `4e203f9`, the changed files copied in, full `pytest`.
- **Results:**
  1. 6 failed (open connections accumulate, nothing closed), 3 passed (the cases that keep the current behavior).
  2. 267 passed, 4 xfailed, 0 failed.
  3. 265 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Manual check, Windows (2026-12-06, `dsn_impala`):** run by the developer with LUCK started from this branch; result: works as expected. Covered: repeated manual reconnections without growing sessions, a DSN change and back to `dsn_impala`, a reconnection during `SELECT sleep(30000);` (the query ended correctly), and closing LUCK. The developer also changed to a DSN that is not enabled: the connection failed as expected (driver error 1110 logged by `AsyncConnectionManager`), the previous connection had already been closed, and LUCK kept running. LUCK exited with code 0, with no console output and "Luck ended well" in the debug log.
- **Manual check, Linux (2026-12-06, WSL2 Ubuntu 24.04, `dsn_impala`):** run by the developer with LUCK started from the `~/Luck` clone with the changed files; result: all cases work as expected (same cases as on Windows). LUCK exited with code 0 and "Luck ended well" in the debug log; the console only shows the usual WSLg messages (EGL, D-Bus tray, Wayland popups).
- **Status:** LUCK-030 IMPLEMENTED → VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-037 — User settings are merged on a version change

- **Task:** LUCK-037 (PENDING → IMPLEMENTED → VERIFIED). The automated tests and the manual checks pass on Windows and Linux.
- **Branch:** `fix/LUCK-037-merge-user-settings`, created from `dev_1.2.0` (`fbb421b`).
- **Developer authorization and decisions (2026-12-06):** the proposed merge, with the recommended options: `config_syntax_list.yaml` is replaced like `version.yaml`; keys removed from the distribution are kept; comments may be lost when a file is rewritten, without a new dependency.
- **Work description:** see the implementation in the roadmap entry. In short, `prepareEnvironment` no longer overwrites every user settings file when the version changes: it backs them up to `Settings/backup-<previous version>`, replaces the application files and merges the user's files (`mergeSettings`, `mergeSettingsFile`, `backupSettings`).
- **Behavior changes:**
  - On a version update, the user keeps the DSN, language, theme, fonts, shortcuts, templates, assistants and autocomplete list; new settings keys appear with their default values.
  - A file is only rewritten when keys are added; then its comments are lost.
  - A backup folder is created in the user's `Settings` on every version change.
- **Files modified:**
  - `src/Luck.py` (`prepareEnvironment`; new `replacedSettingsFiles`, `mergeSettings`, `mergeSettingsFile`, `backupSettings`; `yaml` import).
  - `tests/unit/test_prepareEnvironment.py` (new, 10 tests): user values kept and new keys added (nested keys, lists, user-only keys), application files replaced, backup before the update, comments kept when nothing is added, unreadable file kept, same version unchanged, missing files copied, first installation, changed structure, and the real distributed files of an older version are kept.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, decisions, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source changes stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `fbb421b`, the changed files copied in, full `pytest`.
- **Results:**
  1. 5 failed (values overwritten, no backup, comments lost, unreadable file replaced, `mergeSettings` missing), 5 passed (the cases that keep the current behavior).
  2. 277 passed, 4 xfailed, 0 failed.
  3. 275 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Correction after the tests above (2026-12-06):** before the manual check, the user's folder showed that the distribution includes `.sqlfluff`, an INI file that the merge would try to read as YAML (one logged error per update). Only `.yaml` files are merged now; other distributed files are replaced on a version change, as before (`isReplacedSettingsFile`). A test was added (`tests/unit/test_prepareEnvironment.py`, now 11 tests). Windows: 278 passed, 4 xfailed, 0 failed.
- **Manual check, Windows (2026-12-06):** the user's settings were copied to the session scratchpad and the user's `version.yaml` was set to `1.0.0`; LUCK was started from this branch. Result: `Settings/backup-1.0.0` holds the 9 previous files; `version.yaml` is `1.1.0` again; `config_syntax_list.yaml` was replaced; `config_assistant.yaml` was merged (4 distributed assistants added, the user's kept, the file reformatted by the YAML writer); the other 6 files are byte-identical. The developer confirmed that the preferences were kept and the new assistants appear: works correctly.
- **New task registered (not implemented):** LUCK-072 (Confirmed (code reading), P2, PENDING): during this check the developer changed the language; `restartApp` ends the process with `QApplication.exit(0)` without `closeEvent`, so the session, the log and "Luck ended well" are not written.
- **Linux tests after the correction:** full `pytest` in the WSL2 clone: 276 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Manual check, Linux (2026-12-06, WSL2 Ubuntu 24.04):** the user's settings were copied to `~/luck-test/settings-before-037` and the user's `version.yaml` was set to `1.0.0`; LUCK was started from the clone with the changed files. Result: `Settings/backup-1.0.0` holds the 9 previous files, `version.yaml` is `1.1.0` again, and the other files are byte-identical (this user copy already had every distributed key); no merge error was logged. The developer confirmed that it works correctly.
- **Added to LUCK-072:** the developer also changed the language on Linux; the restart printed `QObject::killTimer: Timers cannot be stopped from another thread` (the metadata thread is not stopped without `closeEvent`). The restarted instance did not appear, probably because the new process belonged to the `wsl.exe` session used to start LUCK, which ended with the original process (not confirmed).
- **Status:** LUCK-037 IMPLEMENTED → VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-034 — The updater opens the release page instead of downloading

- **Task:** LUCK-034 (PENDING → IMPLEMENTED → VERIFIED, with a reservation on Windows). The automated tests pass on Windows and Linux; the manual check passed on Linux.
- **Branch:** `fix/LUCK-034-updater-release-page`, created from `dev_1.2.0` (`fa32d50`).
- **Developer authorization (2026-12-06):** option A, the minimal alternative of the roadmap, with explicit authorization to remove the download flow and to delete `src/Update.py`.
- **Work description:** see the implementation in the roadmap entry. In short, "Check for updates" still compares the latest GitHub release with the current version (now with a timeout), and when the user accepts, it opens the release page in the browser. LUCK no longer downloads the first release asset, runs `cmd /k python Update.py`, extracts a zip or closes itself with `sys.exit()`.
- **Behavior changes:**
  - Accepting an update opens the release page; the user downloads the new version from there.
  - The question of the dialog changed accordingly (en-US and es-CO).
  - The request to GitHub ends after 10 s instead of possibly freezing the interface.
  - The MSIX branch (Microsoft Store page) is unchanged.
- **Files modified:**
  - `src/MyPackages/Updater.py` (`downloadUpdate` and `UpdateAndExit` removed, new `releasePageUrl`, timeout in `getLatestRelease`, unused imports removed).
  - `src/MyPackages/utils/window_methods.py` (`startUpdate`).
  - `src/Update.py` (deleted).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`update-app.outdated`).
  - `tests/unit/test_Updater.py` (new, 10 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, decision, implementation, adapted criteria, totals, note in LUCK-040) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source changes stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `fa32d50`, the changed files copied in and `Update.py` removed, full `pytest`.
- **Results:**
  1. 9 failed (no timeout, no `releasePageUrl`, download flow present, accepting the update ran the download and `sys.exit()`), 1 passed (declining the update).
  2. 288 passed, 4 xfailed, 0 failed.
  3. 286 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Related task:** LUCK-040 (`cmd` and `python` on the PATH) no longer has a cause in the code; a note was added to it, and its status is unchanged until the developer decides how to close it.
- **Manual check, Windows (2026-12-06):** `src/Settings/version.yaml` was set to `1.0.0` temporarily (and restored after the check) so that a newer release would be offered. "Check for updates" showed "Error connecting to Luck repository". Cause: AVG Web/Mail Shield inspects HTTPS and presents its own root certificate, which `requests` (`certifi`) does not trust (`CERTIFICATE_VERIFY_FAILED`); the previous code made the same request, so it is not caused by this change. From WSL2 the same request succeeds (latest release: `v1.0.1`). The page opening could not be checked on Windows. LUCK exited with "Luck ended well".
- **New task registered (not implemented):** LUCK-073 (Confirmed (test), P2, PENDING): the update check fails under HTTPS inspection, and the reason is not logged. The developer chose option B (`truststore`, a new dependency to be authorized before implementing it).
- **Manual check, Linux (2026-12-06, WSL2 Ubuntu 24.04):** `src/Settings/version.yaml` of the clone was set to `1.0.0` temporarily (restored after the check). The developer confirmed: the dialog offered `v1.0.1`, "No" did nothing, and "Yes" sent `https://github.com/jlondohi/Luck/releases/tag/v1.0.1` to the browser; WSL2 has no browser, so Qt printed "Unable to detect a web browser to launch …". Nothing was downloaded or run, LUCK kept running and exited with "Luck ended well".
- **Not run:** the opening of the release page on Windows (the request is blocked on the test machine by LUCK-073).
- **Status:** LUCK-034 IMPLEMENTED → VERIFIED, by decision of the developer, with the Windows reservation recorded in the roadmap.
- **New task registered (not implemented):** LUCK-074 (Improvement, P3, PENDING): no message is shown when the release page cannot be opened (no browser); the URL should be shown to the user.
- **Commit:** none (no commit was requested).

## 2026-12-06 — Roadmap — New task LUCK-075 (optional automatic update check)

- **Task:** none implemented; a new task was registered at the request of the developer. No task status changed.
- **Branch:** `docs/register-LUCK-075`, created from `dev_1.2.0` (`e21e568`).
- **Context:** the developer asked how often LUCK checks for updates automatically. It never does: `startUpdate` only runs from Help → Update (its `silent` mode is unused). After discussing the usual practice for corporate security (no automatic connections by default, updates through managed channels such as signed MSIX packages, at most a notice that links to the official page), the developer asked to register an optional automatic check, disabled by default.
- **New task:** LUCK-075 (Improvement, P3, PENDING, depends on LUCK-073): a setting in `config_app.yaml`, disabled by default; when enabled, a silent check at most once every N days, without freezing the interface and without downloading anything; not in MSIX; optionally lockable by an administrator later.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (summary row, task entry, totals, dependency chain) and this log.
- **Tests:** none (documentation only).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-049 — The log entries are written without waiting

- **Task:** LUCK-049 (PENDING → IMPLEMENTED → VERIFIED). The automated tests and the manual checks pass on Windows and Linux.
- **Branch:** `fix/LUCK-049-log-without-sleep`, created from `dev_1.2.0` (`000e233`).
- **Developer authorization:** 2026-12-06, solution as proposed (remove the wait), and registration of the problem found while preparing it as a new task.
- **Work description:** `reportLog`, the slot that writes each log entry on the interface thread, no longer sleeps 0.5 s before writing. The `time` import of `execute_methods.py` was removed (no other use). The entries keep their order because they arrive through the queued `recInLog` signal of `AsyncExecute`.
- **Behavior change:** while the log is being recorded, the interface no longer freezes half a second per query.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`reportLog`, imports).
  - `tests/unit/test_logRecording.py` (3 new tests: no wait per entry, nothing written when not recording, entries from a second thread written in order without waiting; the mock of the wait was removed).
  - `tests/unit/test_saveDialogExtensions.py`, `tests/unit/test_saveOverwriteConfirmation.py` (mock of the wait removed).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals, new task) and this log.
- **Tests run:**
  1. Windows: `tests/unit/test_logRecording.py` against the previous code (source change stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `000e233`, the changed files copied in, full `pytest`.
- **Results:**
  1. 2 failed (the two timing tests), 4 passed; the file took 17.3 s.
  2. 291 passed, 4 xfailed, 0 failed.
  3. 289 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **New task registered (not implemented):** LUCK-076 (Confirmed (code reading), P3, PENDING): `AsyncConnectionManager` copies `parent.log_file` at startup (`None`), so connection errors never reach the recorded log; writing it from the connection thread would also be unsafe.
- **Manual check, Windows, first attempt (2026-12-06):** the developer recorded the log and ran a block of queries on `dsn_impala`; LUCK closed by itself without a message (exit code 0, no "Luck ended well", the recorded log only had its header). A diagnostic launcher (session scratchpad, not in the repository) that records uncaught exceptions, Qt messages and the quit path showed the cause: `processHistory` raised `ShapeError` (history columns "Type" saved in English, "Tipo" built in Spanish after the language change made during the check of LUCK-037). It is not caused by this change. With the launcher, the same block ran: the recorded log has the 25 queries in order (11:02:57 to 11:03:04) and its closing block; LUCK was closed by the developer ("Luck ended well"). Why the process exit code was 0 in the first attempt was not explained.
- **Workaround for the checks:** the language of the developer's Windows settings was set back to `en-US` (option (a), chosen by the developer).
- **New tasks registered (not implemented):** LUCK-077 (Confirmed (test), P1, PENDING): a query after a language change closes LUCK (translated history columns). LUCK-078 (Confirmed (test), P2, PENDING): an uncaught exception in a slot closes LUCK silently, without logging it.
- **Manual check, Windows, second attempt (2026-12-06):** LUCK started normally (without the launcher) with the language in `en-US`; the developer ran blocks of queries while recording the log and confirmed that it works correctly and that the interface is more fluid. LUCK exited with "Luck ended well".
- **Manual check, Linux (2026-12-06, WSL2 Ubuntu 24.04):** the language of the developer's WSL settings was set to `en-US` first (LUCK-077). In a first session, "run this and the following queries" showed its confirmation but no status table or results, with nothing in the debug log or the console. The next session was started with a diagnostic launcher (session scratchpad, not in the repository) that traced the execution: the same action worked twice (26 queries sent, status table and results shown, no exception). The second run was recorded: `Luck Log-2026-12-06 11-14-43.log` has 8 entries in order (11:14:49 to 11:14:51) and its closing block; the 8th query failed with the intermittent Impala "Runtime Error" of the test VM, which ended the block. The developer confirmed that it works. The first symptom could not be reproduced and was recorded as observation 7 in section 4 of the roadmap.
- **Status:** LUCK-049 IMPLEMENTED → VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-077 — The query history no longer depends on the language

- **Task:** LUCK-077 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-077-language-independent-history`, created from `dev_1.2.0` (`09d8a96`).
- **Developer authorization:** 2026-12-06, option A (internal names, translated only when shown).
- **Work description:** see the implementation in the roadmap entry. In short, the history is stored with internal column names and type values, and translated only to show it; saved histories of any language are converted (`normalizeHistory`) and shown in the current language (`historyForDisplay`).
- **Behavior changes:** running a query after a language change no longer closes LUCK; the history table shows every row in the current language, including the rows saved in the other one; a history file with an unexpected shape is restarted (logged) instead of failing.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`processHistory`; new `historyColumns`, `historyHeaderKeys`, `historyTypeKeys`, `emptyHistory`, `normalizeHistory`, `historyForDisplay`).
  - `src/MyPackages/utils/ecosystem_methods.py` (history loaded at startup).
  - `src/MyPackages/MainWindow.py` (method bindings).
  - `tests/unit/test_queryHistory.py` (new, 8 tests with the real language files and a real `SessionHandler`): a history of the other language is extended (both directions), saved with internal names and shown translated, a new history, the 100-row limit, an unexpected history restarted without stopping the execution (two cases), and a loaded history shown in the current language.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals, new task) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source changes stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `09d8a96`, the changed files copied in, full `pytest`.
- **Results:**
  1. 8 failed (the language change tests with the real `ShapeError`).
  2. 299 passed, 4 xfailed, 0 failed.
  3. 297 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **New task registered (not implemented):** LUCK-079 (Confirmed (test), P3, PENDING): `SessionHandler.saveSessionHistory(object)` uses `object==None`, which fails with a DataFrame; LUCK only calls it without arguments, so it is latent. Found while writing the tests.
- **Manual check (2026-12-06, Windows):** LUCK started in English with the developer's real history; queries were run, the language was changed to Spanish (LUCK restarted, see LUCK-072) and more queries were run. The developer confirmed that LUCK did not close and that the whole history, including the rows saved before the change, is shown in Spanish. The debug log recorded no errors.
- **Not run:** the manual check on Linux, by the developer's decision (the change does not touch code that behaves differently on Linux; the automated tests pass there).
- **Final status:** LUCK-077 VERIFIED (Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-078 — Uncaught exceptions no longer close LUCK silently

- **Task:** LUCK-078 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-078-uncaught-exception-handler`, created from `dev_1.2.0` (`c12fe9c`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** see the implementation in the roadmap entry. In short, `Luck.py` installs its own `sys.excepthook`: the traceback goes to the debug log, the user gets a translated message and LUCK keeps running.
- **Behavior changes:** an error that escapes from a slot no longer ends LUCK without a trace. It is written to `Luck-Debug.log` with its traceback and a critical message is shown ("An unexpected error occurred. LUCK is still running…"). Errors in worker threads are only logged. Ctrl+C in a console behaves as before.
- **Files modified:**
  - `src/Luck.py` (`threading` and `QMessageBox` imports; new `uncaughtExceptionMessage`, `showingUncaughtException`, `findMainWindow`, `showUncaughtExceptionMessage`, `handleUncaughtException`; handler installed in `main()`).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`msgs.msg4`).
  - `tests/gui/test_uncaughtExceptions.py` (new, 9 tests, message box mocked): an exception in a slot is logged with its traceback and shown; an exception in a `QThread` is only logged; the message uses the language of the main window, or English without it; no second message while one is shown; a failing message is logged and released; `KeyboardInterrupt` keeps the default hook; and a real application run in a child process, without a handler (PyQt6 ends it) and with the handler of LUCK (the event loop goes on).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source changes stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `c12fe9c`, the changed files copied in, full `pytest`.
- **Results:**
  1. 7 errors and 1 failure (the handler does not exist); the control run passed, confirming that PyQt6 ends the application without a handler.
  2. 308 passed, 4 xfailed, 0 failed.
  3. 306 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Manual check (2026-12-06, Windows):** LUCK was run unchanged from a launcher outside the repository that raised a `RuntimeError` in a slot 20 seconds after start. The developer saw the message in Spanish and LUCK kept responding normally. `Luck-Debug.log` recorded the error at 11:41:50 (CRITICAL, with its traceback) and "Luck ended well" at 11:42:44; nothing was written to the console.
- **Not run:** the manual check on Linux, by the developer's decision (the change does not touch code that behaves differently on Linux; the automated tests there include a real application run).
- **Final status:** LUCK-078 VERIFIED (Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-072 — The language change restart runs the closing tasks

- **Task:** LUCK-072 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-072-restart-runs-closing-tasks`, created from `dev_1.2.0` (`f4f9bdb`).
- **Developer authorization:** 2026-12-06, with the proposed solution and the registration of the new task.
- **Work description:** `restartApp` closes the window before restarting, so `closeEvent` runs, and starts the new process only if the close was accepted.
- **Behavior changes:** after a language change, the tab session and a log being recorded are saved, the connections and the metadata thread are closed, and "Luck ended well" is written before the new process starts. The new process reads the saved session.
- **Files modified:**
  - `src/MyPackages/MainWindow.py` (`restartApp` and its docstring line).
  - `tests/gui/test_restartApp.py` (new, 3 tests; the new process and the exit are mocked): the closing tasks run before the new process (session saved, log saved, connection closed, "Luck ended well", window closed); a refused close does not restart; the language is still saved before the restart.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals, new task) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source change stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `f4f9bdb`, the changed files copied in, full `pytest`.
- **Results:**
  1. 2 failed (the new process started without saving anything; a refused close still restarted), 1 passed (the language test describes unchanged behavior).
  2. 311 passed, 4 xfailed, 0 failed.
  3. 309 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **New task registered (not implemented):** LUCK-080 (To verify, P2, PENDING): in a PyInstaller build, `[sys.executable] + sys.argv` may pass the executable path as an argument, which `parseArguments` would reject, so LUCK would not open again after a language change. It needs a packaged build to be checked.
- **Manual check (2026-12-06, Windows):** with modified tabs and a log being recorded, the language was changed from es-CO to en-US. The developer confirmed that LUCK restarted in English with the tabs and the recorded log saved. `Luck-Debug.log`: "Luck ended well" at 11:54:16, new start at 11:54:17; session files saved at 11:54; nothing written to the console.
- **Manual check (2026-12-06, Linux, WSL2):**
  - First run (en-US → es-CO): the closing tasks ran ("Luck ended well" at 11:55:54, session saved, language saved) and the `QObject::killTimer` warnings seen before no longer appear, but the new process did not start. Cause: WSL ends the child processes when the `wsl.exe` command that launched LUCK returns. Checked with a harmless `sleep` child: it was gone after `wsl.exe` returned, and it survived when started in its own session with `setsid`. The same happened before the change (no automatic restart in the LUCK-037 check); it is an effect of the test environment, not of LUCK.
  - Second run, launched with `setsid` (es-CO → en-US): the developer confirmed the restart in English, the tabs and the recorded log. "Luck ended well" at 11:57:11, new start at 11:57:12; no Qt warnings or errors.
- **Final status:** LUCK-072 VERIFIED (Windows and Linux).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-014 — The second threads are stopped when LUCK is closed

- **Task:** LUCK-014 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-014-thread-shutdown-on-close`, created from `dev_1.2.0` (`f6208a0`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** see the implementation in the roadmap entry. In short, `closeEvent` cancels a running query and waits for each second thread, with a 10 s limit, instead of calling `quit()` on threads that override `run()`.
- **Behavior changes:** closing LUCK (or restarting it after a language change) with a query running cancels the query and waits for it before closing the shared connection; a thread that does not stop within 10 s is logged. Without anything running, the close does not wait.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`closeEvent`; new `threadStopTimeout` and `waitForThread`).
  - `tests/gui/test_closeThreads.py` (new, 5 tests with real `QThread`s and a fake query that blocks until it is cancelled).
  - `tests/sql/test_connectionLifecycle.py`: the close helper also has the tree thread; `testClosingLuckDuringAQueryDoesNotCloseItsConnection` became `testClosingLuckDuringAQueryThatDoesNotStopDoesNotCloseItsConnection`, because a query that stops is now cancelled and its connection closed (intended change).
  - `tests/gui/test_restartApp.py`: the fake window also has the tree thread.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals; note in LUCK-015) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source change stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `f6208a0`, the changed files copied in, full `pytest`.
- **Results:**
  1. 5 failed (the query was not cancelled, the cancel error was not logged, the editor thread was still running after the close, `waitForThread` did not exist).
  2. 316 passed, 4 xfailed, 0 failed.
  3. 314 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **First manual check (2026-12-06, Windows):** a long read-only query on `dsn_impala` was running when the developer closed LUCK. "Luck ended well" at 12:07:33; at 12:07:55 the queued `closeCursor` slot raised `pyodbc.ProgrammingError: The cursor's connection has been closed.`, because the close had already closed the shared connection, and the LUCK-078 message was shown. Afterwards the process stayed alive without windows (registered as LUCK-081); it was ended with `Stop-Process`, with the developer's authorization. No thread time limit warning was logged.
- **Design change (developer's decision, 2026-12-06):** whether a query can be cancelled depends on the engine, so LUCK asks instead of deciding. With a query running, closing (or restarting after a language change) shows three choices: keep working (default and Escape), cancel the query and close, or close without waiting (everything saved, then the process ends with `os._exit(0)` when the event loop ends; the query is left to the server).
- **Additional files modified:**
  - `src/MyPackages/utils/window_methods.py` (new `askCloseWithRunningQuery` and `exitWithoutWaiting`; `closeEvent` asks first; `QApplication` import).
  - `src/MyPackages/MainWindow.py` (binding of `askCloseWithRunningQuery`).
  - `src/MyPackages/AsyncExecute.py` (`closeCursor` tolerates a closed connection; `logging` import).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`close-app`).
  - `tests/gui/test_closeThreads.py` (now 13 tests: keep working, close without waiting, no question without a running query, `exitWithoutWaiting`, and the dialog choices including Escape); `tests/sql/test_AsyncExecute.py` (closed connection in `closeCursor`); `tests/sql/test_connectionLifecycle.py` and `tests/gui/test_restartApp.py` (fake windows without a running query by default).
- **Tests run after the design change:**
  1. Windows: the new tests against the previous code (source changes stashed): 13 failed, 8 passed (the tests that describe unchanged behavior).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`: 325 passed, 4 xfailed, 0 failed.
  3. Linux (WSL2), clone at `f6208a0` with the changed files: 323 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **New tasks registered (not implemented):**
  - LUCK-081 (Confirmed (test), P2, PENDING): the process stays alive after the LUCK-078 message is shown once the main window is closed.
  - LUCK-082 (Improvement, P3, PENDING, depends on LUCK-014): abandon a running query and keep working with a new connection, requested by the developer.
- **Second manual check (2026-12-06, Windows, `dsn_impala`):**
  - Keep working: LUCK stayed open and the query went on (confirmed by the developer).
  - Close without waiting: "Luck ended well" and "LUCK was closed without waiting for the running query" at 12:27:09; exit code 0; nothing on the console; no LUCK process left.
  - Cancel the query and close, with `select sleep(30000)`: "Luck ended well" and "Cancelling the running query to close LUCK" at 12:28:00; exit code 0, no `closeCursor` error, no process left. But the developer reported that the close took the 30 s of the query: `cursor.cancel()` ran on the interface thread and the Impala driver did not return from it until the query ended, so the window froze and the 10 s limit never applied.
- **Adjustment (authorized by the developer, 10 s limit kept):** `closeEvent` sends the cancel request from a helper thread (new `cancelRunningQuery`), waits for the query thread with the time limit and a wait cursor, logs how long the query took to stop and, if it did not stop within the limit, ends the process as with "close without waiting" (tray icon hidden, `exitWithoutWaiting` connected to `aboutToQuit`).
  - Tests: `tests/gui/test_closeThreads.py` now has 14 tests (new: a cancel request that blocks does not freeze the close beyond the limit; a query that does not stop ends the process cleanly). `tests/sql/test_connectionLifecycle.py`: the test of a query that does not stop mocks `QApplication` and has a tray icon.
  - Windows `pytest`: 326 passed, 4 xfailed, 0 failed. Linux (WSL2) `pytest`: 324 passed, 2 skipped, 4 xfailed, 0 failed.
- **Third manual check (2026-12-06, Windows, after the adjustment):** cancel the query and close with `select sleep(30000)`: "Cancelling the running query to close LUCK" at 12:35:24, the time limit warning at 12:35:34 and "LUCK ends without waiting for the query that did not stop"; the developer confirmed that the window closed after 10 s; exit code 0, nothing on the console, no process left. The three choices are correct on Windows.
- **Manual check (2026-12-06, Linux, WSL2, LUCK launched with `setsid`, `select sleep(30000)` on `dsn_impala`):**
  - Keep working: LUCK stayed open (confirmed by the developer).
  - First attempt at "cancel the query and close": the log shows "LUCK was closed without waiting for the running query" at 12:37:58, so "Close without waiting" was pressed; it closed at once, with no Qt warnings and no process left. On Linux the buttons are shown in another order than on Windows ("Cancel the query and close", "Close without waiting", "Keep working"): Qt places buttons by platform. The choice is identified by the button object, not by its position.
  - Second attempt: "Cancelling the running query to close LUCK" at 12:40:19, time limit warning at 12:40:29 and "LUCK ends without waiting for the query that did not stop"; the developer confirmed the close after 10 s; nothing on the console; no process left.
- **Final status:** LUCK-014 VERIFIED (Windows and Linux).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-083 — Stop execution no longer freezes the interface

- **Task:** LUCK-083, registered and implemented in the same intervention (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-083-stop-execution`, created from `dev_1.2.0` (`1833719`).
- **Developer authorization:** 2026-12-06. The developer asked to review "stop execution" and align it with the close of LUCK-014; the registration of the task and the proposed solution were authorized.
- **Work description:** see the roadmap entry. In short, the cancel request is sent from a helper thread, the status bar shows that the query is being stopped, repeated stops are ignored, a cancel error is reported with a clear message, and new queries are refused while a stop is pending.
- **Behavior changes:** pressing Stop never freezes LUCK. While the query stops, the status bar shows "Stopping the query ..." and a new query in the queue shows "The previous query is being stopped. Try again when it ends." If the driver rejects the cancel, a warning explains that the query may keep running until it ends.
- **Files modified:**
  - `src/MyPackages/utils/execute_methods.py` (`stopExcWorker`, `runQueries`, `endAsyncExecute`; new `requestQueryCancel`, `showQueryCancelFailed`; `threading` import).
  - `src/MyPackages/MainWindow.py` (`queryCancelFailed` signal and connection, `stoppingQuery` flag and its docstring line, binding).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`status-bar.stopping`, `execution.msgs.msg12`, `execution.msgs.msg13`).
  - `tests/gui/test_stopExecution.py` (new, 8 tests; the executor and the dialogs are mocked, the cancel runs in a real helper thread).
  - `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:**
  1. Diagnostic script (not in the repository) with the real `AsyncExecute` and a query that ignores the cancel: after Stop and a new block `SELECT 2; SELECT 3`, the executed queries were `SELECT sleep(30000)` and `SELECT 3` (`SELECT 2` skipped, the stop undone).
  2. Windows: the new file against the previous code (source changes stashed).
  3. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  4. Linux (WSL2): the `~/Luck` clone updated to `1833719`, the changed files copied in, full `pytest`.
- **Results:**
  1. Problem 4 confirmed.
  2. 6 failed, 2 passed (the two tests that describe unchanged behavior); the blocking cancel test took 5 s, the interface was frozen.
  3. 334 passed, 4 xfailed, 0 failed.
  4. 332 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Manual check (2026-12-06, Windows, `select sleep(30000)` on `dsn_impala`):** after Stop, LUCK kept responding and the status bar showed "Stopping the query ..."; a new query showed "The previous query is being stopped…"; when the `sleep` ended, queries ran normally (confirmed by the developer). Debug log: "The user asked to stop the running query" at 12:59:21, "Luck ended well" at 13:00:06; exit code 0, nothing on the console, no process left. Two LUCK instances were open during the test; the developer closed the older one (12:59:08) before running the query.
- **Not run:** the manual check on Linux, by the developer's decision (a helper thread and a Qt signal behave the same on both systems; the automated tests with real threads pass on Linux).
- **Final status:** LUCK-083 VERIFIED (Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-081 — An error message after the close no longer leaves the process alive

- **Task:** LUCK-081 (PENDING → IMPLEMENTED). The automated tests pass on Windows and Linux; the manual check is pending.
- **Branch:** `fix/LUCK-081-message-after-close`, created from `dev_1.2.0` (`540ed6b`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** the message of an uncaught exception (LUCK-078) uses the main window as its parent only while that window is visible; after the window was closed it has no parent, so closing the message ends the application.
- **Behavior changes:** an unexpected error raised while LUCK closes still shows the translated message, and accepting it ends the process instead of leaving it alive without windows.
- **Files modified:**
  - `src/Luck.py` (`showUncaughtExceptionMessage`).
  - `tests/gui/test_uncaughtExceptions.py` (3 new tests: a visible main window is the parent; a closed one is not, but still gives the texts and the style; a real application in a child process with an error raised while the main window closes ends after the message is accepted).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: the test file against the previous code (source change stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `540ed6b`, the changed files copied in, full `pytest`.
- **Results:**
  1. 2 failed, 10 passed: the closed window was used as the parent, and the real application printed "message shown" and stayed alive until its safety timer ended it (the defect reproduced).
  2. 337 passed, 4 xfailed, 0 failed.
  3. 335 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Manual check (2026-12-06, Windows):** LUCK was run unchanged from a launcher outside the repository that raises a test error from a slot of `QApplication.lastWindowClosed`. The developer closed LUCK, saw the message and LUCK ended when it was accepted. Debug log: "Luck ended well" and the test error (CRITICAL) at 13:10:51; exit code 0; no process left.
- **Finding:** when the message was accepted (13:10:56), `msg.exec()` raised `SystemError: ... returned a result with an exception set`; it was caught and logged as "Unable to show the message of an uncaught exception", and the close went on normally. Registered as LUCK-084 (To verify, P3).
- **Not run:** the manual check on Linux (the automated real application test passes on Linux).
- **Final status:** LUCK-081 VERIFIED (Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-033 — Text filters search the typed text literally

- **Task:** LUCK-033 (PENDING → VERIFIED).
- **Branch:** `fix/LUCK-033-literal-text-filters`, created from `dev_1.2.0` (`0e0a77e`).
- **Developer authorization:** 2026-12-06, with the proposed solution; the developer decided that the automated tests are enough, because the change does not involve Qt.
- **Work description:** "Contains" and "Does not contain" of the results grid use `str.contains(value, literal=True)` instead of a regular expression.
- **Behavior changes:** searching `S.A.` only finds rows with that text (before, `.` matched any character, so "Contains" showed extra rows and "Does not contain" hid rows it should show); searching `(`, `[` or `*` filters instead of raising an error.
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (`filterTextColumn`).
  - `tests/unit/test_textFilters.py` (new, 14 tests: `S.A.`, `(`, `[0]`, `*`, `.` and case-insensitive search with "Contains"; `S.A.`, `(`, `[` and `*` with "Does not contain"; the original data kept for restoring; the other text filters unchanged).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, confirmation, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: the new file against the previous code (source change stashed).
  2. Windows: `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `0e0a77e`, the changed files copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. 10 failed (wrong rows with `.` and errors with `(`, `[` and `*`), 4 passed (the unchanged filters and `[0]`, which as a regular expression happens to match the same row).
  2. 351 passed, 4 xfailed, 0 failed.
  3. 349 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
- **Final status:** LUCK-033 VERIFIED (automated tests, Windows and Linux).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-015 — The execution signal no longer hides `QThread.finished`

- **Task:** LUCK-015 (PENDING → VERIFIED). New tasks: LUCK-085 (P3) and LUCK-086 (P1).
- **Branch:** `fix/LUCK-015-execution-finished-signal`, created from `dev_1.2.0` (`4917ce5`).
- **Developer authorization:** 2026-12-06, with the proposed solution and the registration of LUCK-085.
- **Work description:** the custom signal of `AsyncExecute` is renamed from `finished` to `executionFinished`, so the inherited `QThread.finished` is available again; the `self.deleteLater` line without parentheses (it did nothing) is removed from `closeCursor`. No behavior change is intended.
- **Files modified:**
  - `src/MyPackages/AsyncExecute.py` (signal declaration, docstrings, emissions in `run`, connection to `closeCursor`, `closeCursor`).
  - `src/MyPackages/MainWindow.py` (connection to `endAsyncExecute`).
  - `tests/sql/test_AsyncExecute.py` (the existing tests use the new name; 3 new tests: a stopped execution emits `executionFinished` with the failed status and closes the cursor; the same executor runs two executions; `QThread.finished` is emitted without arguments after `executionFinished` when the thread really runs).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, LUCK-085, LUCK-086, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/sql/test_AsyncExecute.py` with `QT_QPA_PLATFORM=offscreen`.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone at `4917ce5`, the changed files copied in, full `pytest`; the clone was restored afterwards.
  4. Manual check on Windows: LUCK run from the branch; one query, `select 1; select 2`, a query with a syntax error, and `select sleep(30000)` on `dsn_impala` stopped with Stop execution.
- **Results:**
  1. First version of the stop test (the stopped query ends normally): failed with `polars.exceptions.SchemaError: type Boolean is incompatible with expected type String` in `run`. It is a problem of the existing code, registered as LUCK-086 and not fixed here; the test was changed to the usual path (the engine cancels the query and `execute` fails). Then 11 passed.
  2. 354 passed, 4 xfailed, 0 failed.
  3. 352 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
  4. The developer confirmed that everything works correctly (results, status bar, working animation, tray icon, new queries accepted). Debug log: stop request at 19:01:06, "Luck ended well" at 19:01:39, no errors; exit code 0.
- **Not run:** the manual check on Linux (the change only renames a signal; the automated tests pass on Linux).
- **Pending issues:** LUCK-085 (`AsyncEditor` and `AsyncMetadata` hide `QThread.finished`); LUCK-086 (stopping a block whose current query is not cancelled breaks the execution).
- **Final status:** LUCK-015 VERIFIED (automated tests on Windows and Linux, manual check on Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-086 — Stopping a block whose query is not cancelled ends the execution

- **Task:** LUCK-086 (PENDING → VERIFIED).
- **Branch:** `fix/LUCK-086-stop-block-status`, created from `dev_1.2.0` (`98e3991`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** the stop branch of `AsyncExecute.run` used the stop flag (`True`) as the status of the task that is not run, which broke the task list with a `SchemaError` when the stopped query ended normally and more queries were queued. It now uses the failed status text and keeps the "Process interrupted by user" message, so the execution ends, emits `executionFinished` and the interface is released.
- **Files modified:**
  - `src/MyPackages/AsyncExecute.py` (`run`, stop branch).
  - `tests/sql/test_AsyncExecute.py` (1 new test with a cursor that is stopped during the first of two queries and ends normally).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/sql/test_AsyncExecute.py` with the new test, before the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`, after the change.
  3. Linux (WSL2): the `~/Luck` clone at `98e3991`, the changed files copied in, full `pytest`; the clone was restored afterwards.
  4. Manual check on Windows: LUCK run from the branch; `select sleep(30000); select 1` on `dsn_impala`, stopped with Stop execution during the `sleep`; then a new query.
- **Results:**
  1. 1 failed (`polars.exceptions.SchemaError: type Boolean is incompatible with expected type String`), 11 passed.
  2. 355 passed, 4 xfailed, 0 failed.
  3. 353 passed, 2 skipped (`windows_only`), 4 xfailed, 0 failed.
  4. The developer confirmed that everything works correctly (no unexpected error message, `select 1` not run and shown as failed with the stop message, red traffic light and tray icon, new query accepted). Debug log: stop request at 19:08:46, "Luck ended well" at 19:09:48, no errors; exit code 0.
- **Not run:** the manual check on Linux (plain Python logic; the automated tests pass on Linux).
- **Final status:** LUCK-086 VERIFIED (automated tests on Windows and Linux, manual check on Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-021 — The cell tooltip shows and copies the value literally

- **Task:** LUCK-021 (PENDING → VERIFIED). New task: LUCK-087 (P3).
- **Branch:** `fix/LUCK-021-tooltip-escape-html`, created from `dev_1.2.0` (`36b0cfe`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** `MyTooltip.setText` passed the value to `setHtml` without escaping it, so `<`, `>` and `&` were read as HTML, and stored the text with `<br>`, so Copy pasted `<br>` instead of the line breaks. The value is now escaped for display and kept unchanged for the copy; the malformed style is replaced by `white-space: pre-wrap`; `clickPosition` is initialized so a mouse move before a click does not raise `AttributeError`.
- **Behavior changes:** values with `<`, `>` or `&` are shown complete; Copy pastes the original text with its line breaks; consecutive spaces and tabs are kept.
- **Files modified:**
  - `src/MyPackages/MyTooltip.py` (`html` import, `__init__`, `setText`).
  - `tests/gui/test_MyTooltip.py` (the `xfail` test of LUCK-021 is now a normal test; 4 new tests: copy of `<a & b>`, display and copy of several lines, consecutive spaces, mouse move before a click).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, confirmation, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/gui/test_MyTooltip.py` against the previous code (source change stashed) and after the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `36b0cfe`, the changed files copied in, full `pytest`; the clone was restored afterwards.
  4. Manual check on Windows: LUCK run from the branch, `dsn_impala`. A first query with `char(10)` failed in Impala (`char` is a reserved word), and its error was used as a check; then `select '<a & b>' as x, concat('linea 1', chr(10), 'linea 2 <tag>') as y`.
- **Results:**
  1. Before: 4 failed (special characters, several lines, consecutive spaces, mouse move), 4 passed (the copy of `<a & b>` already worked because it has no line break). After: 8 passed.
  2. 360 passed, 3 xfailed, 0 failed.
  3. 358 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
  4. The developer confirmed: `<a & b>` shown complete; the second value shown in two lines with `<tag>`; Copy pastes two real lines; the error tooltip shows `<tag>`, and the copied error pasted in a monospaced editor has the `^` under `char`. Inside the tooltip the `^` was under `'linea 1'`, because the tooltip uses the proportional system font: registered as LUCK-087 with the developer's agreement. No errors in the debug log of the session.
- **Not run:** the manual check on Linux (plain Qt and Python; the automated tests pass on Linux).
- **Pending issues:** LUCK-087 (monospaced font in the tooltip).
- **Final status:** LUCK-021 VERIFIED (automated tests on Windows and Linux, manual check on Windows).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-038 — The debug log is rotated

- **Task:** LUCK-038 (PENDING → VERIFIED).
- **Branch:** `fix/LUCK-038-log-rotation`, created from `dev_1.2.0` (`2436785`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** `setupLogging` used `logging.basicConfig(filemode='a')` without a size limit. It now uses a `RotatingFileHandler` created by the new `createLogHandler`: 5 MB per file and 3 older files (`Luck-Debug.log.1` to `.3`). The folder, file name, level and line format do not change. The unused `RotatingFileHandler` import of `MainWindow.py` was removed.
- **Files modified:**
  - `src/Luck.py` (`RotatingFileHandler` import, `logMaxBytes`, `logBackupCount`, `createLogHandler`, `setupLogging`).
  - `src/MyPackages/MainWindow.py` (unused import removed).
  - `tests/unit/test_logRotation.py` (new, 5 tests: the limits; the handler settings; rotation with small limits keeps 2 backups and no file passes the limit; appending to an existing log with the same format; `setupLogging` in a child process installs the rotating handler and writes to `Luck-Debug.log` in the isolated logs folder).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, known limitation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/unit/test_logRotation.py` against the previous code and after the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone at `2436785`, the changed and new files copied in, full `pytest`; the clone was restored afterwards.
  4. Manual check on Windows: LUCK run from the branch; a query, a stopped query, close.
  5. Manual check on Linux (WSL2): the changed source files copied into the clone, LUCK launched with `setsid`; a query, a stopped query, close; the clone was restored afterwards.
- **Results:**
  1. Before: 5 failed (`createLogHandler`, `logMaxBytes` and the rotating handler did not exist). After: 5 passed.
  2. 365 passed, 3 xfailed, 0 failed.
  3. 363 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
  4. The developer confirmed that it works. The lines of the session (19:32:42 to "Luck ended well" at 19:33:50) were appended to `Luck-Debug.log` with the same format; empty console output (no logging error); exit code 0. The LUCK instance of the LUCK-021 check was still open and also wrote to the same file without errors ("Luck ended well" at 19:34:27).
  5. The developer confirmed that it works. The lines of the session (19:34:55 to "Luck ended well" at 19:35:52) were appended to `~/.local/share/Luck/Logs/Luck-Debug.log` with the same format; the console only has the usual WSL graphics (EGL/MESA) and tray (D-Bus) messages, no logging error.
- **Final status:** LUCK-038 VERIFIED (automated tests and manual checks on Windows and Linux).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-088 — Registration: configurable debug log limits

- **Task:** LUCK-088 (new, PENDING).
- **Branch:** `docs/LUCK-088-register-log-settings`, created from `dev_1.2.0` (`8dd8599`).
- **Work description:** at the developer's request, a new task was registered so that the size limit (5 MB per file) and the number of copies (3) of the debug log, fixed in the code since LUCK-038, can be set by the user and by an administrator for a team or an office. The entry records the open design questions (administrator mechanism compatible with MSIX and Linux, precedence and locking, reading the settings before `prepareEnvironment`, validation) and its relation to LUCK-075.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** none (documentation only).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-035 and LUCK-079 — Sessions saved as JSON and Arrow instead of `pickle`

- **Tasks:** LUCK-035 (PENDING → VERIFIED) and LUCK-079 (PENDING → VERIFIED).
- **Branch:** `feat/LUCK-035-session-json-arrow`, created from `dev_1.2.0` (`0c5e97d`).
- **Developer authorization:** 2026-12-06. The developer chose the medium-term solution of LUCK-035 (a new format) and decided that the previous `.pkl` sessions do not need to be read or preserved at this point; LUCK-079 was included because the same method is rewritten.
- **Work description:** `SessionHandler` no longer uses `pickle`. The session and the tree are JSON files, and the DataFrames (the result of each tab and the history) are Arrow IPC files, which keep the column types. Every write goes to a temporary file of the same folder that then replaces the previous file, so a failed write never loses the saved session. Load and save errors are logged; a corrupt file is ignored without stopping LUCK. The interface of `SessionHandler` does not change. `saveSessionHistory` uses `is None` (LUCK-079).
- **Behavior changes:** the session, tree and history saved by previous versions (`.pkl`) are not restored; the `.pkl` files are left in the folder. The tree is downloaded again by LUCK. A result that cannot be saved is left out of the session with a warning in the log.
- **Files modified:**
  - `src/MyPackages/SessionHandler.py` (new format, atomic writes, error handling, LUCK-079).
  - `tests/unit/test_SessionHandler.py` (the tests that saved lists as tree values and as the history now use the real types; 16 new test cases for LUCK-035 and LUCK-079).
  - `tests/unit/test_queryHistory.py` (fixture: a history that is not a DataFrame is put in memory instead of in the file).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, decision, implementation, criteria of LUCK-035 and LUCK-079, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/unit/test_SessionHandler.py` against the previous code (source change stashed) and after the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `0c5e97d`, the changed files copied in, full `pytest`; the clone was restored afterwards.
  4. Manual check on Windows: LUCK run twice from the branch. First run: three tabs (two with parameters, one with `select now() as ts, cast(1.5 as decimal(5,2)) as d, 1 as n, cast(null as string) as s` on `dsn_impala`), a few queries, close. Second run: restore checked by the developer, close.
  5. Manual check on Linux (WSL2): the new `SessionHandler.py` copied into the clone, LUCK launched twice with `setsid`, the same steps; the clone was restored afterwards.
- **Results:**
  1. Before: 15 failed, 12 passed. After: 27 passed. A first run of the new tests failed in `testAFailedWriteKeepsThePreviousFile` because the test called `monkeypatch.undo()`, which also undid the isolation of the user folders; the following check of that test only read files and the developer's `Sessions` folder was confirmed unchanged. The test now uses `monkeypatch.context()`.
  2. First run: 1 failed (`test_queryHistory.py`, the history saved as a list, adjusted as described). Then 381 passed, 3 xfailed, 0 failed.
  3. 379 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
  4. LUCK started without the previous session, as expected. The first close (19:57) wrote `session.json` (format 1, 3 tabs with their SQL, parameters `{1}` and `{2}` and `rType`), two result files with the types kept (`Datetime`, `Decimal(38,2)`, `Int64`, null), `session_history.arrow` (3 queries) and `session_tree.json`; no temporary files. The developer confirmed that the tabs, parameters, results, history and tree were restored. The second close (19:59) replaced `session.json` and wrote the results with new names, removing the previous ones. No errors in the debug log; exit code 0 both times.
  5. The same results (3 tabs, 2 results with the same types, 2 queries in the history); the developer confirmed the restore; the second close replaced the files; no errors in the debug log; the console only has the usual WSL graphics and tray messages. On Linux the new files have mode `0600` (only the user can read them), because they are created through `tempfile`; the `.pkl` files had `0644`. This is kept: the session holds SQL and results.
- **Final status:** LUCK-035 and LUCK-079 VERIFIED (automated tests and manual checks on Windows and Linux).
- **Commit:** none (no commit was requested).

## 2026-12-06 — LUCK-050 — The clipboard copy no longer reads the cells one by one

- **Task:** LUCK-050 (PENDING → IMPLEMENTED). New task: LUCK-089 (P2).
- **Branch:** `perf/LUCK-050-fast-clipboard-copy`, created from `dev_1.2.0` (`28576e2`).
- **Developer authorization:** 2026-12-06, with the proposed solution.
- **Work description:** the copy functions of the results grid built the text reading every cell with `df[i, j]`. The new `frameToClipboardText` builds it from `DataFrame.rows()`, with the same format (`str()` of every value, tabs, new lines, optional header), and is used by the five functions that read cells. `write_csv` was not used because it changes the format.
- **Behavior changes:** none in the copied text, except list columns, which were copied as the multi-line text of a polars `Series` and are now copied on one line (`[1, 2]`).
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (`frameToClipboardText`; `copyWholeTable`, `copySelectedValue`, `copySelectedValueH`, `copySelectedRow`, `copySelectedRowWithHeader`).
  - `tests/unit/test_clipboardCopy.py` (new, 17 test cases; the reference is the previous cell-by-cell text).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, LUCK-089, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/unit/test_clipboardCopy.py` against the previous code and after the change.
  2. Windows: time of `copyWholeTable`, `copySelectedValue` and `copySelectedValueH` with 10,000 rows × 20 columns (integers, text, decimals, datetimes, booleans with nulls, floats), median of 5 runs, with a script outside the repository, before (source change stashed) and after.
  3. Windows: time of the Qt selection queries of a Ctrl+A copy (`QTableView` with a minimal model of 10,000 × 20 cells, `selectAll()`), with a script outside the repository.
  4. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  5. Linux (WSL2): the `~/Luck` clone updated to `28576e2`, the changed and new files copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. Before: 15 passed, 2 failed (the list column and the check that no cell is read one by one). After: 17 passed.
  2. Before: 0.308 s, 0.302 s and 0.303 s. After: 0.051 s, 0.048 s and 0.045 s (about 6 times faster).
  3. `selectedColumns` + `selectedRows`: 0.616 s; `selectedIndexes` with the sets of rows and columns: 0.414 s (200,000 indexes). Registered as LUCK-089.
  4. 398 passed, 3 xfailed, 0 failed.
  5. 396 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
- **Not run yet:** the manual check on Windows.
- **Pending issues:** LUCK-089 (the Qt selection queries of a large copy).
- **Final status:** LUCK-050 IMPLEMENTED (automated tests on Windows and Linux, times recorded; manual check pending).
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-050 — Manual check on Windows

- **Task:** LUCK-050 (IMPLEMENTED → VERIFIED).
- **Branch:** `perf/LUCK-050-fast-clipboard-copy`.
- **Work description:** LUCK was started on Windows from the branch and the developer checked the clipboard copy by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer: a query with integers, decimals, floats, dates, datetimes, booleans, nulls and `ñ`, and a large result; Ctrl+A and Ctrl+C, partial selection with and without header, copy row and copy row with header, pasted into another application.
- **Results:** the developer reported that everything works correctly. LUCK closed with exit code 0, with no console output and no errors in the debug log.
- **Pending issues:** LUCK-089.
- **Final status:** LUCK-050 VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-089 — The results grid reads the selection by ranges

- **Task:** LUCK-089 (PENDING → IMPLEMENTED).
- **Branch:** `perf/LUCK-089-selection-ranges`, created from `dev_1.2.0` (`1ebbbe5`).
- **Developer authorization:** 2026-12-07, with the proposed solution, including the cell count of the status bar (option a).
- **Work description:** `controlC`, `copySelected` and `onSelectionChanged` asked Qt for the selected rows, columns and indexes, which creates one object per selected cell. They now use `MyResultTable.selectionSummary`, which reads the few (top, bottom, left, right) blocks of `selectionModel().selection()` and computes from them the rows and columns with selected cells, the cell count and the complete rows and columns (new module code: `SelectionSummary`, `mergeSpans`, `sweepSpans`, `summarizeSelection`).
- **Behavior changes:** none: the kind of copy, the copied cells and the status bar text are the same.
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (the new module code; `selectionSummary`; `onSelectionChanged`, `copySelected`, `controlC`; class docstring).
  - `tests/gui/test_ResultTableSelection.py` (new, 62 test cases; the references are the Qt per-cell queries).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, scope decision, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/gui/test_ResultTableSelection.py` against the previous code and after the change.
  2. Windows: time of `controlC` (copy functions mocked), `copySelected` and `onSelectionChanged` with 10,000 rows × 20 columns, selected with Ctrl+A and as a 10,000 × 10 block, median of 5 runs, with a script outside the repository, before and after.
  3. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  4. Linux (WSL2): the `~/Luck` clone updated to `1ebbbe5`, the changed and new files copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. Before: 46 passed, 16 failed (the summary does not exist; the selection is read cell by cell). After: 62 passed.
  2. Ctrl+A: before 0.672 s, 0.588 s and 0.437 s; after 0.000 s, 0.001 s and 0.000 s. Block: before 0.370 s, 0.291 s and 0.213 s; after 0.000 s, 0.001 s and 0.000 s.
  3. 460 passed, 3 xfailed, 0 failed.
  4. 458 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
- **Not run yet:** the manual check on Windows.
- **Pending issues:** none new.
- **Final status:** LUCK-089 IMPLEMENTED (automated tests on Windows and Linux, times recorded; manual check pending).
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-089 — Manual check on Windows

- **Task:** LUCK-089 (IMPLEMENTED → VERIFIED).
- **Branch:** `perf/LUCK-089-selection-ranges`.
- **Work description:** LUCK was started on Windows from the branch and the developer checked the selection and the copy by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer with a large result: Ctrl+A and the status bar cell count, Ctrl+C of the whole table, a whole column, a whole row, a partial block, separate cells selected with Ctrl+click, and a cell removed from the whole selection with Ctrl+click, pasted into another application.
- **Results:** the developer reported that everything works correctly. LUCK closed with exit code 0, with no console output and no errors in the debug log.
- **Pending issues:** none new.
- **Final status:** LUCK-089 VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-069 — The parenthesis colors of deleted parentheses are cleared

- **Task:** LUCK-069 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-069-clear-stale-parentheses`, created from `dev_1.2.0` (`3e6178a`).
- **Developer authorization:** 2026-12-07, with the proposed solution.
- **Work description:** `paintParentheses` only stored data for the lines in the results, which only contain the lines that still have parentheses, and stored nothing when the results were empty. The lines whose parentheses were deleted kept their old data and the highlighter kept coloring the old columns. It now walks every block: the lines in the results get their data, the other lines with data get an empty list, and the cleared lines outside the view are rehighlighted too.
- **Behavior changes:** the old parenthesis colors disappear from the lines whose parentheses were deleted.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`paintParentheses`).
  - `tests/gui/test_asyncEditorThread.py` (5 new tests).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/gui/test_asyncEditorThread.py` against the previous code and after the change.
  2. Windows: time of `paintParentheses` with 10,000 lines (results of `AsyncEditor`, highlighter mocked), median of 5 runs, with a script outside the repository, before (source change stashed) and after.
  3. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  4. Linux (WSL2): the `~/Luck` clone updated to `3e6178a`, the changed files copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. Before: 4 of the 5 new tests failed (the one with `None` results passed); 7 passed in all. After: 11 passed.
  2. Parentheses on every line: 9.7 ms before, 8.6 ms after; on 1 line in 10: 1.3 ms before, 7.6 ms after.
  3. 465 passed, 3 xfailed, 0 failed.
  4. 463 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
- **Not run yet:** the manual check on Windows and Linux.
- **Pending issues:** LUCK-070 (text typed while the parentheses are computed), not changed.
- **Final status:** LUCK-069 IMPLEMENTED (automated tests on Windows and Linux, times recorded; manual check pending).
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-069 — Manual check on Windows and Linux

- **Task:** LUCK-069 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-069-clear-stale-parentheses`.
- **Work description:** LUCK was started on Windows from the branch, and on Linux (WSL2) from the `~/Luck` clone at `3e6178a` with the changed files copied in; the developer checked the parenthesis colors by hand. The clone was restored afterwards.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows and Linux by the developer: deleting the parentheses of a line one by one, deleting every parenthesis of the editor, deleting a `(` at the top of a long script and scrolling to the end, and replacing the whole text with one without parentheses.
- **Results:** the developer reported that everything works correctly on both systems. LUCK closed with exit code 0 on Windows; no console output other than the usual messages and no errors in the debug log on either system.
- **Pending issues:** LUCK-070.
- **Final status:** LUCK-069 VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-070 — The text typed while the parentheses are computed waits instead of being dropped

- **Task:** LUCK-070 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-070-queue-parenthesis-text`, created from `dev_1.2.0` (`b4600fb`).
- **Developer authorization:** 2026-12-07, with the proposed solution.
- **Work description:** `findSpecialEntries` dropped the text while `asyncEditor.working` was true and nothing sent it again, so the parenthesis colors did not match the text until the next key press, and only the first of several tabs sending their text at once was processed. The state now lives on the interface thread: the text being processed and the latest waiting text of each editor. The results are applied only if the editor still has the text that was sent, and then the next waiting text is sent; the editors of closed tabs are skipped. `AsyncEditor` always emits `finished`, with `None` if the computation fails. Empty texts are processed too.
- **Behavior changes:** the colors follow the final text after fast typing; restored tabs get their colors without typing; an empty editor clears its colors.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`findSpecialEntries`, `paintParentheses`; new `sendParenthesisText`, `sendPendingParenthesisText` and `applyParentheses`, the previous body of `paintParentheses`).
  - `src/MyPackages/AsyncEditor.py` (`processTextEditor`; new `findParentheses`).
  - `src/MyPackages/MainWindow.py` (`parenthesisInFlight` and `pendingParentheses`).
  - `tests/gui/test_parenthesisQueue.py` (new, 10 tests); `tests/helpers/fakes.py` (`makeFakeMain`: the two new attributes); `tests/gui/test_paramsManagerTabs.py` (the fixture marks the worker as busy with `parenthesisInFlight` instead of `asyncEditor.working`, same effect; unused `MagicMock` import removed).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/gui/test_parenthesisQueue.py` against the previous code (source changes stashed) and after the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone updated to `b4600fb`, the changed and new files copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. Before: 10 failed. After: 10 passed.
  2. 475 passed, 3 xfailed, 0 failed.
  3. 473 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
- **Not run yet:** the manual check on Windows and Linux.
- **Pending issues:** none new.
- **Final status:** LUCK-070 IMPLEMENTED (automated tests on Windows and Linux; manual check pending).
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-070 — Manual check on Windows and Linux

- **Task:** LUCK-070 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-070-queue-parenthesis-text`.
- **Work description:** LUCK was started on Windows from the branch, and on Linux (WSL2) from the `~/Luck` clone at `b4600fb` with the changed and new files copied in; on both systems it was started a second time to check the session restore. The developer checked the parenthesis colors by hand with a 2,000-line script generated outside the repository. The clone was restored afterwards.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:**
  1. Manual check on Windows and Linux by the developer: fast typing and deleting of parentheses, a restored session with several tabs, closing a tab right after typing in it, and emptying an editor.
  2. Windows: time of `AsyncEditor.findParentheses` on the 2,000-line script, with a one-off command outside the repository.
- **Results:**
  1. The developer reported that everything works correctly on both systems. Observation: on Linux (WSL2) the restored tabs had no colors right after the window opened and got them a few seconds later; on Windows they appeared almost at once. LUCK closed with exit code 0 on Windows; no console output other than the usual messages and no errors in the debug log on either system.
  2. About 23 ms. The delay seen on WSL2 is therefore attributed to the slower start of LUCK there (software rendering through WSLg): the texts are only sent once the window has started. It was not measured in detail; to be checked on a native Linux desktop if it is noticed there.
- **Pending issues:** none new.
- **Final status:** LUCK-070 VERIFIED.
- **Commit:** none (no commit was requested).

## 2026-12-07 — LUCK-022 — The between, top 10 and average numeric filters are shown

- **Task:** LUCK-022 (PENDING → IMPLEMENTED).
- **Branch:** `feat/LUCK-022-numeric-filters`, created from `integration/batch-022-008-054-087-085` (created from `dev_1.2.0`, `1b702d7`).
- **Developer authorization:** 2026-12-07, as the first of a batch of five tasks (LUCK-022, LUCK-008, LUCK-054, LUCK-087, LUCK-085). The developer authorized one commit per task and asked to merge them into an integration branch; the manual check of the five tasks is done after all of them are implemented, and only then is the integration branch merged into `dev_1.2.0`.
- **Work description:** the four filters had no text in `filtersTexts`, so the menu took them as separators. The texts were added (the language keys already existed). `between` now asks for text limits, validates them and compares them exactly; `top_10` leaves the nulls out.
- **Behavior changes:** the numeric filter menu shows "Between", "Top ten", "Above average" and "Below average".
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (`filtersTexts`, `showNumFilterInput`, `filterNumColumn`).
  - `tests/gui/test_ResultTableNumFilters.py` (15 new test cases).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, totals) and this log.
- **Tests run:**
  1. Windows: `pytest tests/gui/test_ResultTableNumFilters.py` against the previous code (source change stashed) and after the change.
  2. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen`.
  3. Linux (WSL2): the `~/Luck` clone at `1b702d7`, every file changed against `dev_1.2.0` copied in, full `pytest`; the clone was restored afterwards.
- **Results:**
  1. Before: 9 of the 15 new test cases failed (menu texts in both languages, precision of large integers, invalid limits, nulls in top 10, text limits). After: 19 passed.
  2. 488 passed, 3 xfailed, 0 failed.
  3. 486 passed, 2 skipped (`windows_only`), 3 xfailed, 0 failed.
- **Not run yet:** the manual check on Windows, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-022 IMPLEMENTED (automated tests on Windows and Linux; manual check pending).
- **Commit:** `feat(results): show the between, top 10 and average numeric filters` (authorized by the developer).

## 2026-12-07 — LUCK-008 — The Sphinx build imports the modules again

- **Task:** LUCK-008 (PENDING → IMPLEMENTED). New task: LUCK-090 (P3).
- **Branch:** `fix/LUCK-008-sphinx-config`, created from `integration/batch-022-008-054-087-085` (`88dcc64`).
- **Developer authorization:** 2026-12-07, second task of the batch of five (one commit per task, manual check after the five).
- **Work description:** the build was run first: it ended with code 0, but autodoc could not import any of the 27 modules (`No module named 'src'`), because `conf.py` added `../../../src`, outside the repository. `conf.py` now builds the paths from its own location, reads the version from `version.yaml`, uses the offscreen Qt platform and no `_static` folder, and shows the `Methods:` and `Attributes:` docstring sections as plain fields so every object is described once. The `.rst` files were aligned with the current modules (no `src.Update`, `AsyncMetadata` added, `modules` in the index).
- **Behavior changes:** none in the application; the generated documentation now contains the API pages.
- **Files modified:**
  - `docs/source/conf.py`, `docs/source/index.rst`, `docs/source/src.rst`, `docs/source/src.MyPackages.rst`.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, confirmation, implementation, criteria, LUCK-090, totals) and this log.
- **Tests run:**
  1. Windows: `python -m sphinx -b html -q docs/source <folder outside the repository>` before the change (from `docs`) and after it (from `C:\`, to check that the paths do not depend on the working folder), warnings counted by type.
  2. Linux (WSL2): the same build in the `~/Luck` clone with the changed files copied in; the clone was restored afterwards.
  3. Windows: full `pytest` with `QT_QPA_PLATFORM=offscreen` (only documentation files changed).
- **Results:**
  1. Before: 27 `failed to import` warnings, `_static` missing, `modules.rst` not in any table of contents; no module page. After: 0 import errors; 47 `Inline emphasis` warnings, 1 `Block quote` warning, 1 `Unexpected indentation` error, all from the docstrings (registered as LUCK-090); 23 module source pages.
  2. Not run: `No module named sphinx`; Sphinx is not installed in the Linux environment and installing it needs authorization.
  3. 488 passed, 3 xfailed, 0 failed.
- **Not run yet:** the build on Linux (see above); the developer's review of the generated pages, planned after the five tasks of the batch.
- **Pending issues:** LUCK-090 (docstrings that break the reStructuredText).
- **Final status:** LUCK-008 IMPLEMENTED (build checked on Windows; Linux not run; review pending).
- **Commit:** `fix(docs): make the Sphinx build import the application modules` (authorized by the developer).

## 2026-12-07 — LUCK-054 — The ODBC requirements are documented for Windows and Linux

- **Task:** LUCK-054 (PENDING → IMPLEMENTED). New task: LUCK-091 (P3).
- **Branch:** `docs/LUCK-054-odbc-requirements`, created from `integration/batch-022-008-054-087-085` (`0bbcf79`).
- **Developer authorization:** 2026-12-07, third task of the batch of five (one commit per task, manual check after the five).
- **Work description:** new `docs/ODBC_REQUIREMENTS.md` with what LUCK needs to connect (an ODBC driver and a DSN, unixODBC on Linux), how it uses them, the configuration steps on Windows and Linux, the tested configuration and a troubleshooting table; a "Requirements" section in `README.md` links to it. The statements about LUCK were checked against the code (`pyodbc.dataSources()`, `DSN=<name>` with autocommit, the DSN existence check, the `None` menu entry when the list cannot be read). The Linux configuration was read from the WSL2 test environment with the DSN values masked.
- **Behavior changes:** none (documentation).
- **Files modified:**
  - `docs/ODBC_REQUIREMENTS.md` (new), `README.md`.
  - `docs/DEVELOPMENT_ROADMAP.md` (status, implementation, criteria, LUCK-091, totals) and this log.
- **Tests run:** none automated (documentation only). Linux facts checked in WSL2: `odbcinst -j`, `/etc/odbcinst.ini`, the driver folder and its `[Driver]` settings, the key names of `~/.odbc.ini` (values masked) and its mode (600), and the installed packages (`unixodbc` 2.3.12, `clouderaimpalaodbc` 2.9.0.1000).
- **Results:** the document matches the tested environment; the untested cases are marked as such.
- **Not run yet:** the developer's review of the document, planned after the five tasks of the batch.
- **Pending issues:** LUCK-091 (the privacy policy only mentions the Windows Registry).
- **Final status:** LUCK-054 IMPLEMENTED (review pending).
- **Commit:** `docs: document the ODBC requirements on Windows and Linux` (authorized by the developer).

## 2026-12-07 — LUCK-087 — The cell tooltip shows its text in a monospaced font

- **Task:** LUCK-087 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-087-tooltip-monospace`, created from `integration/batch-022-008-054-087-085` (`f8e81b6`).
- **Developer authorization:** 2026-12-07, fourth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** the text of the cell tooltip uses the monospaced font of the system, so the `^` of the SQL errors and other text aligned with spaces keep their columns. The family is set in the HTML of the text, because `MyTooltip.css` sets the font of the `QTextEdit` (the roadmap said that no style sheet did; corrected in the task). The size of the profile is kept, and the window size is computed with the font shown.
- **Behavior changes:** the text of the cell and error tooltip is shown in Courier New on Windows and in the monospaced font of fontconfig on Linux, with the size of the profile. The copied text does not change.
- **Files modified:**
  - `src/MyPackages/MyTooltip.py` (`fixedFamily`, `setText`).
  - `tests/gui/test_MyTooltip.py` (5 new tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - Before the change: the 5 new tests fail (native Windows plugin).
  - `tests/gui/test_MyTooltip.py`: Windows offscreen 11 passed, 2 skipped (no font database in that plugin); Windows with the native plugin (`QT_QPA_PLATFORM=windows`) 13 passed.
  - Full suite: Windows 491 passed, 2 skipped, 3 xfailed; Linux (WSL2) 491 passed, 2 skipped, 3 xfailed (the 2 skipped on Linux are the earlier ones; the width tests ran there).
- **Problem found and solved while testing:** a `skipif` that asked `QFontDatabase` at import time, before the `QApplication` existed, made Qt abort the test process; it was replaced by a fixture.
- **Not run yet:** the manual check on Windows and Linux with a SQL error, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-087 IMPLEMENTED (manual check pending).
- **Commit:** `fix(results): show the cell tooltip text in a monospaced font` (authorized by the developer).

## 2026-12-07 — LUCK-085 — Discarded: the async workers do not hide `QThread.finished`

- **Task:** LUCK-085 (PENDING → DISCARDED).
- **Branch:** `docs/LUCK-085-discard`, created from `integration/batch-022-008-054-087-085` (`d075987`).
- **Developer authorization:** 2026-12-07, option a) "mark LUCK-085 as DISCARDED with this reason".
- **Work description:** when the task was started (fifth task of the batch), the code showed that `AsyncEditor` and `AsyncMetadata` inherit from `QObject` and are moved to their own `QThread`; they never inherited from `QThread` (`git log -S`). Their `finished` signals therefore hide no Qt signal, and `editorThread.finished` and `metadataThread.finished` are intact. `UploadDB`, a real `QThread` subclass, does hide it; it stays in LUCK-019. The task branch had no changes and was deleted.
- **Behavior changes:** none.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, reason, a "Discarded" column in the totals) and this log.
- **Tests run:** none (no code change).
- **Pending issues:** none new.
- **Final status:** LUCK-085 DISCARDED.
- **Commit:** `docs(roadmap): discard LUCK-085, the async workers do not hide QThread.finished` (authorized by the developer).

## 2026-12-07 — LUCK-022 — Manual check on Windows

- **Task:** LUCK-022 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-022-008-054-087-085` (review at `f0abeb6`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer checked the numeric filters by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer with `dsn_impala` test data (values 1, 5, null, 12.5 and 30): the "Between", "Top 10", "Above average" and "Below average" entries of the numeric filter menu, an invalid limit in "Between", and "Restore".
- **Results:** the developer reported that everything works correctly. LUCK closed with exit code 0; no errors in the debug log.
- **Not run:** the manual check on Linux; the developer decided that it is not needed, because the change does not depend on the operating system. The automated suite passed on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-022 VERIFIED.
- **Note:** first recorded together with the other tasks of the batch in one entry; split into one entry per task on 2026-12-07 at the developer's request.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-022, LUCK-008, LUCK-054 and LUCK-087 as verified` (`ad0f7bd`, authorized by the developer).

## 2026-12-07 — LUCK-008 — Review of the generated documentation

- **Task:** LUCK-008 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-022-008-054-087-085` (review at `f0abeb6`).
- **Work description:** the Sphinx pages were built again from the integration branch (`python -m sphinx -b html docs/source <scratch folder>`, run from `C:\`) and reviewed by the developer.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** the build ended with code 0, no import errors, and the same docstring warnings and error already registered in LUCK-090; review of the module pages by the developer.
- **Results:** the developer confirmed the review.
- **Not run:** the build on Linux (Sphinx is not installed in the WSL environment; installing it needs authorization).
- **Pending issues:** LUCK-090.
- **Final status:** LUCK-008 VERIFIED.
- **Note:** first recorded together with the other tasks of the batch in one entry; split into one entry per task on 2026-12-07 at the developer's request.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-022, LUCK-008, LUCK-054 and LUCK-087 as verified` (`ad0f7bd`, authorized by the developer).

## 2026-12-07 — LUCK-054 — Review of the ODBC requirements document

- **Task:** LUCK-054 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-022-008-054-087-085` (review at `f0abeb6`).
- **Work description:** the developer reviewed `docs/ODBC_REQUIREMENTS.md` and the "Requirements" section of `README.md`.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** review of the document by the developer (documentation only).
- **Results:** the developer confirmed the review.
- **Pending issues:** LUCK-091.
- **Final status:** LUCK-054 VERIFIED.
- **Note:** first recorded together with the other tasks of the batch in one entry; split into one entry per task on 2026-12-07 at the developer's request.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-022, LUCK-008, LUCK-054 and LUCK-087 as verified` (`ad0f7bd`, authorized by the developer).

## 2026-12-07 — LUCK-087 — Manual check on Windows

- **Task:** LUCK-087 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-022-008-054-087-085` (review at `f0abeb6`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer checked the cell and error tooltip by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer with `dsn_impala`: the tooltip of a syntax error (`select 'linea 1' char`), its Copy button, and the tooltip of a normal cell.
- **Results:** the developer reported that everything works correctly: the text is shown in a monospaced font and the `^` is under the right word. LUCK closed with exit code 0; no errors in the debug log.
- **Not run:** the manual check on Linux; the developer decided that it is not needed, because the change does not depend on the operating system. The automated tests, including the width measurements, pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-087 VERIFIED.
- **Note:** first recorded together with the other tasks of the batch in one entry; split into one entry per task on 2026-12-07 at the developer's request.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-022, LUCK-008, LUCK-054 and LUCK-087 as verified` (`ad0f7bd`, authorized by the developer).

## 2026-12-07 — LUCK-007 — Isolated test of the real MainWindow

- **Task:** LUCK-007 (PENDING → IMPLEMENTED).
- **Branch:** `test/LUCK-007-mainwindow-isolated`, created from `integration/batch-007-055-056-048-061` (`bf773ce`).
- **Developer authorization:** 2026-12-07, first task of a batch of five (LUCK-007, LUCK-055, LUCK-056, LUCK-048, LUCK-061; one commit per task, manual check after the five).
- **Work description:** the remaining scope of the task, an isolated test of `MainWindow` itself. The window is built with the resources of `src` and a temporary user data folder with a copy of the distributed settings; the ODBC driver manager is mocked with one fake DSN and a connection that fails. The tests check the start, the DSN menu, the connection attempt, the close (threads stopped, session saved in the given folder) and that nothing is written in the user folders redirected by conftest.
- **Behavior changes:** none (tests only).
- **Files modified:**
  - `tests/gui/test_MainWindow.py` (new, 5 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_MainWindow.py`: 5 passed (Windows).
  - Full suite: Windows 496 passed, 2 skipped, 3 xfailed; Linux (WSL2) 496 passed, 2 skipped, 3 xfailed.
  - Real user folders: the full suite was run after a time marker on both systems; no file of `%LOCALAPPDATA%\Luck`, `~/.local/share/Luck` or `~/.config` was created or changed.
- **Results:** the completion criteria are met by the automated runs.
- **Not run yet:** the developer's review of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-007 IMPLEMENTED (review pending).
- **Commit:** `test(main): build the real MainWindow in an isolated test` (authorized by the developer).

## 2026-12-07 — LUCK-055 — The results model reports no children for its cells

- **Task:** LUCK-055 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-055-model-parent-index`, created from `integration/batch-007-055-056-048-061` (`63af26a`).
- **Developer authorization:** 2026-12-07, second task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `PolarsModel.rowCount` and `columnCount` return 0 for a valid parent index, as Qt requires of table models, and the DataFrame size for the root. The docstring of the class says so.
- **Behavior changes:** none visible: `QTableView` only asks for the root counts. Views, proxy models and Qt's model tester now get a consistent table model.
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (`PolarsModel.rowCount`, `columnCount`, class docstring).
  - `tests/gui/test_PolarsModel.py` (2 xfail markers removed, 2 new tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_PolarsModel.py`: 7 passed; without the change, the 2 former xfail tests fail.
  - Full suite: Windows 500 passed, 2 skipped, 1 xfailed; Linux (WSL2) 500 passed, 2 skipped, 1 xfailed.
- **Not run yet:** the manual check that the results table still displays, sorts and filters data, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-055 IMPLEMENTED (manual check pending).
- **Commit:** `fix(results): report no children for the cells of the results model` (authorized by the developer).

## 2026-12-07 — LUCK-056 — The debug message about undefined CSS variables is logged

- **Task:** LUCK-056 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-056-css-debug-message`, created from `integration/batch-007-055-056-048-061` (`6774fae`).
- **Developer authorization:** 2026-12-07, third task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `CssHandler.applyVariables` passes the list of undefined variables as an argument of a message with a `%s` placeholder, sorted so that the message is stable. Before, the message had no placeholder and the logging module printed a "Logging error" traceback at DEBUG level.
- **Behavior changes:** with `--debug`, the debug log shows `Non defined variables: <list>` instead of a logging error. Nothing changes at the default level.
- **Files modified:**
  - `src/MyPackages/CssHandler.py` (`applyVariables`).
  - `tests/unit/test_CssHandler.py` (xfail marker removed, exact message checked, unused `pytest` import removed).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_CssHandler.py`: 5 passed; without the change, the test fails.
  - Full suite: Windows 501 passed, 2 skipped; Linux (WSL2) 501 passed, 2 skipped. No xfail is left in the suite.
- **Results:** the completion criterion is met by the automated runs.
- **Not run yet:** the developer's review of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-056 IMPLEMENTED (review pending).
- **Commit:** `fix(styles): log the undefined CSS variables without a logging error` (authorized by the developer).

## 2026-12-07 — LUCK-048 — Dragged file URLs are converted to local paths

- **Task:** LUCK-048 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-048-file-url-drop`, created from `integration/batch-007-055-056-048-061` (`e815640`).
- **Developer authorization:** 2026-12-07, fourth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** when the dragged data has no URLs, `prepareUrlsDrop` used to cut the text at `file:///`, so `file:///home/u/a.sql` became the relative `home/u/a.sql` on Linux. It now reads one path or file URL per line and converts the URLs with `QUrl.toLocalFile()`, which also decodes `%20` and accepts Windows line breaks.
- **Behavior changes:** dragging text with file URLs (or plain paths) onto the editor area (`.sql`) or the parameter manager (`.sqlp`, `.txt`) opens the files on Linux, and files with spaces on both systems. Files dragged from the file explorer are handled as before.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`prepareUrlsDrop`).
  - `tests/unit/test_prepareUrlsDrop.py` (new, 8 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_prepareUrlsDrop.py`: 8 passed on Windows; without the change, 5 fail.
  - Full suite: Windows 509 passed, 2 skipped; Linux (WSL2) 508 passed, 3 skipped (the new skip is the Windows-only drive URL test).
- **Problem found and solved while testing:** on Linux, Qt converts `file:///C:/...` to `/C:/...`; the drive URL test was marked Windows-only.
- **Not run yet:** the developer's review of the batch (dragging `file:///` text onto LUCK).
- **Pending issues:** none new.
- **Final status:** LUCK-048 IMPLEMENTED (review pending).
- **Commit:** `fix(window): convert dragged file URLs to local paths` (authorized by the developer).

## 2026-12-07 — LUCK-061 — A text change marks the tab that owns the editor

- **Task:** LUCK-061 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-061-unsaved-owner-tab`, created from `integration/batch-007-055-056-048-061` (`18b1c8b`).
- **Developer authorization:** 2026-12-07, fifth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `MyPlainTextEdit.onTextChanged` marked as unsaved the active tab, whatever editor changed. It now marks the tab that owns the editor, found with `findTabDataByEditor` (imported inside the method to avoid a circular import). The session restore and the opening of a file were checked: the result does not change for them.
- **Behavior changes:** a text change in an editor that is not the visible one marks its own tab; the visible tab is not marked. Typing in the visible editor works as before.
- **Files modified:**
  - `src/MyPackages/MyPlainTextEdit.py` (`onTextChanged`).
  - `tests/gui/test_unsavedTabMark.py` (new, 5 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_unsavedTabMark.py`: 5 passed; without the change, 3 fail.
  - Full suite: Windows 514 passed, 2 skipped; Linux (WSL2) 513 passed, 3 skipped.
- **Not run yet:** the manual check of the unsaved icon in the active tab, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-061 IMPLEMENTED (manual check pending).
- **Commit:** `fix(editor): mark as unsaved the tab that owns the changed editor` (authorized by the developer).

## 2026-12-07 — LUCK-048 — Discarded: text drags are refused before the drop

- **Task:** LUCK-048 (IMPLEMENTED → DISCARDED).
- **Branch:** `revert/LUCK-048-text-drop`, created from `integration/batch-007-055-056-048-061` (`b9956c2`).
- **Developer authorization:** 2026-12-07, option "discard the text" after the failed manual check.
- **Work description:** in the batch review on Windows, the developer dragged the text `file:///C:/Users/.../q2.sql` (an existing file) from Notepad onto LUCK; the cursor showed the "not allowed" sign and nothing was opened. The code shows why: `dragEnterEvent` accepts a drag only when it carries URLs, so a text drag is refused before `dropEvent` and the text branch of `prepareUrlsDrop` changed by the task is never reached. This was already the case before the task. The developer chose not to support text drags. The code change of `18b1c8b` was reverted (`window_methods.py` restored from `18b1c8b^`) and its test file removed; the roadmap and log history of the task were kept.
- **Behavior changes:** none compared with `dev_1.2.0`: dragging files from the file explorer opens them as before, and dragging text is still refused.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`prepareUrlsDrop` restored).
  - `tests/unit/test_prepareUrlsDrop.py` (removed).
  - `docs/DEVELOPMENT_ROADMAP.md` (status, reason, totals) and this log.
- **Tests run:** full suite after the revert: Windows 506 passed, 2 skipped; Linux (WSL2) 506 passed, 2 skipped (the 8 tests of the removed file are no longer counted).
- **Pending issues:** none new.
- **Final status:** LUCK-048 DISCARDED.
- **Commit:** `revert(window): discard LUCK-048, text drags are refused before the drop` (authorized by the developer).

## 2026-12-07 — LUCK-007 — Batch review

- **Task:** LUCK-007 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-007-055-056-048-061` (review at `b9956c2`; LUCK-048 was discarded afterwards in `b5a76eb`).
- **Work description:** the task only adds tests; its completion criteria are automated and were met when it was implemented (isolated user folders, no database connection, results recorded for Windows and Linux). The developer reviewed the batch and approved it.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals) and this log.
- **Tests run:** full suite after the LUCK-048 revert: Windows 506 passed, 2 skipped; Linux (WSL2) 506 passed, 2 skipped.
- **Not run:** no manual check; none is defined for this task.
- **Pending issues:** none.
- **Final status:** LUCK-007 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-007, LUCK-055, LUCK-056 and LUCK-061 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-055 — Manual check on Windows

- **Task:** LUCK-055 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-007-055-056-048-061` (review at `b9956c2`; LUCK-048 was discarded afterwards in `b5a76eb`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer ran a query and checked the results table by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer: the results table displays, sorts and filters data. Full suite after the LUCK-048 revert: Windows 506 passed, 2 skipped; Linux (WSL2) 506 passed, 2 skipped.
- **Results:** the developer reported that the check passed.
- **Not run:** the manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-055 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-007, LUCK-055, LUCK-056 and LUCK-061 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-056 — Batch review

- **Task:** LUCK-056 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-007-055-056-048-061` (review at `b9956c2`; LUCK-048 was discarded afterwards in `b5a76eb`).
- **Work description:** the completion criterion is automated (the xfail marker removed and the test passing) and was met when the task was implemented. The developer reviewed the batch and approved it.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals) and this log.
- **Tests run:** full suite after the LUCK-048 revert: Windows 506 passed, 2 skipped; Linux (WSL2) 506 passed, 2 skipped.
- **Not run:** no manual check; none is defined for this task.
- **Pending issues:** none.
- **Final status:** LUCK-056 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-007, LUCK-055, LUCK-056 and LUCK-061 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-061 — Manual check on Windows

- **Task:** LUCK-061 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-007-055-056-048-061` (review at `b9956c2`; LUCK-048 was discarded afterwards in `b5a76eb`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer checked the unsaved icon by hand.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer: typing in the active tab shows the unsaved icon, and saving removes it. Full suite after the LUCK-048 revert: Windows 506 passed, 2 skipped; Linux (WSL2) 506 passed, 2 skipped.
- **Results:** the developer reported that the check passed.
- **Not run:** the manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-061 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-007, LUCK-055, LUCK-056 and LUCK-061 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-076 — Connection errors are written to the recorded log

- **Task:** LUCK-076 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-076-connection-error-log`, created from `integration/batch-076-039-009-018-016` (`ba9f999`).
- **Developer authorization:** 2026-12-07, first task of a batch of five (one commit per task, manual check after the five).
- **Work description:** `AsyncConnectionManager` copied `parent.log_file` when LUCK started (always `None`), so a connection error never reached a log recorded later. The thread now emits the new `conManError(str)` signal with the log entry before `conManFinished(None)`; `MainWindow` connects it to `reportLog`, which writes on the interface thread only while the log is being recorded. The thread keeps no reference to the log file.
- **Behavior changes:** while a log is being recorded, a failed connection adds a `[DSN]: Error in connection: ...` entry. Nothing changes when no log is being recorded, nor for an unknown DSN.
- **Files modified:**
  - `src/MyPackages/AsyncConnectionManager.py` (`conManError`, `run`, docstrings; `log_file` copy removed).
  - `src/MyPackages/MainWindow.py` (connection of `conManError` to `reportLog`).
  - `tests/sql/test_AsyncConnectionManager.py` (the test of the direct write replaced by 4 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/sql/test_AsyncConnectionManager.py`: 6 passed; without the change, the 4 new tests fail.
  - Full suite: Windows 509 passed, 2 skipped; Linux (WSL2) 509 passed, 2 skipped.
- **Not run yet:** the manual check with a DSN that is not available, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-076 IMPLEMENTED (manual check pending).
- **Commit:** `fix(connection): write connection errors to the recorded log from the interface thread` (authorized by the developer).

## 2026-12-07 — LUCK-039 — The hidden message opens without the `%TEMP%/Luck` folder

- **Task:** LUCK-039 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-039-disguise-temp-folder`, created from `integration/batch-076-039-009-018-016` (after LUCK-076).
- **Developer authorization:** 2026-12-07, second task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `disguiseFrame` wrote the hidden message to `%TEMP%/Luck/<rnd>.sql`, a folder nobody creates, so `open()` failed on a fresh system. It now writes it into a new folder of its own made with `tempfile.TemporaryDirectory(prefix='Luck-')` and opens it with `newScriptTab` as before; the folder is removed when the tab is loaded, also if loading fails.
- **Behavior changes:** the message opens on a system without the `%TEMP%/Luck` folder. The tab looks the same (same random `<rnd>.sql` name).
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`disguiseFrame`).
  - `tests/unit/test_disguiseFrame.py` (new, 2 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_disguiseFrame.py`: 2 passed; without the change, both fail.
  - Full suite: Windows 511 passed, 2 skipped; Linux (WSL2) 511 passed, 2 skipped.
- **Not run yet:** the manual check on Windows (Alt + 3 right-clicks on the title icon), planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-039 IMPLEMENTED (manual check pending).
- **Commit:** `fix(window): open the hidden message from a temporary folder of its own` (authorized by the developer).

## 2026-12-07 — LUCK-009 — Language keys used in the code exist in both languages

- **Task:** LUCK-009 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-009-missing-i18n-keys`, created from `integration/batch-076-039-009-018-016` (after LUCK-039).
- **Developer authorization:** 2026-12-07, third task of the batch of five (one commit per task, manual check after the five).
- **Work description:** the key `update-app.title4` existed in both language files misspelled as `tile4`, so the MSIX update dialog had no title; it was renamed. The key `sql.query-file` was only read into `AsyncExecute._queryFile`, which nothing uses; the assignment was removed. A new test checks every literal key used with `i18nNes` against both languages and compares the keys of the two files.
- **Behavior changes:** the MSIX update dialog shows its title ("Microsoft Store Update" / "Actualizacion Microsoft Store"). Nothing else changes.
- **Files modified:**
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`tile4` renamed to `title4`).
  - `src/MyPackages/AsyncExecute.py` (unused `_queryFile` removed).
  - `tests/unit/test_i18nKeys.py` (new, 4 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_i18nKeys.py`: 4 passed; without the change, the 2 key tests fail and list exactly `update-app.title4` and `sql.query-file`.
  - Full suite: Windows 515 passed, 2 skipped; Linux (WSL2) 515 passed, 2 skipped.
- **Not run:** the MSIX dialog itself, which only appears in the packaged MSIX version (see LUCK-041).
- **Pending issues:** none new.
- **Final status:** LUCK-009 IMPLEMENTED (review pending).
- **Commit:** `fix(i18n): fix the misspelled MSIX dialog title key and drop an unused key` (authorized by the developer).

## 2026-12-07 — LUCK-018 — The cell context menu no longer replaces its method

- **Task:** LUCK-018 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-018-cell-menu-name`, created from `integration/batch-076-039-009-018-016` (after LUCK-009).
- **Developer authorization:** 2026-12-07, fourth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `MyResultTable.__init__` connected `customContextMenuRequested` to the `cellMenu` method and then assigned the menu to `self.cellMenu`, replacing the method on the instance; it only worked because the connection already held the bound method. The menu is now `self.cellContextMenu`, and the `cellMenu` method shows it.
- **Behavior changes:** none visible: the same menu with the same actions opens at the same position.
- **Files modified:**
  - `src/MyPackages/MyResultTable.py` (menu attribute renamed, class docstring).
  - `tests/gui/test_ResultTableCellMenu.py` (new, 4 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_ResultTableCellMenu.py`: 4 passed; without the change, the 4 fail.
  - Full suite: Windows 519 passed, 2 skipped; Linux (WSL2) 519 passed, 2 skipped.
- **Not run yet:** the manual check of the cell menu in LUCK, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-018 IMPLEMENTED (manual check pending).
- **Commit:** `fix(results): give the cell context menu a name of its own` (authorized by the developer).

## 2026-12-07 — LUCK-016 — `MyLineNumberArea.sizeHint` uses the editor it keeps

- **Task:** LUCK-016 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-016-line-number-size-hint`, created from `integration/batch-076-039-009-018-016` (after LUCK-018).
- **Developer authorization:** 2026-12-07, fifth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `sizeHint` read `self.editor`, which does not exist (the editor is kept as `codeEditor`), so it would raise `AttributeError` if Qt called it. It now uses `self.codeEditor`.
- **Behavior changes:** none visible; the geometry of the line number area is set by `MyPlainTextEdit`.
- **Files modified:**
  - `src/MyPackages/MyLineNumberArea.py` (`sizeHint`).
  - `tests/unit/test_MyLineNumberArea.py` (new, 1 test).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_MyLineNumberArea.py`: 1 passed; without the change it fails with `AttributeError`.
  - Full suite: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Not run yet:** the manual check that the line numbers look the same, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-016 IMPLEMENTED (manual check pending).
- **Commit:** `fix(editor): use the kept editor in the size hint of the line number area` (authorized by the developer).

## 2026-12-07 — LUCK-076 — Manual check on Windows and Linux

- **Task:** LUCK-076 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-076-039-009-018-016` (review at `bf7e368`).
- **Work description:** LUCK was started from the integration branch on Windows and on Linux (WSL2, X11, a review branch of the test clone, removed afterwards). The developer recorded a log while connecting to `dsn_impala` with the test VM not answering.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer on Windows and on Linux. Full suite at the review commit: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Results:**
  - First try on Windows: the recording ran from 10:21:34 to 10:21:55, and the driver reported the error at 10:22:15 (debug log), after the recording had ended; nothing was written to the log, which is the expected behavior when no log is being recorded.
  - Second try on Windows, waiting for the "not connected" status: the recorded log has the `[DSN]: Error in connection: ('HY000', ...)` entry. Reported by the developer.
  - Linux: the recorded log `Luck Log-2026-12-07 10-32-26.log` has the same entry before the closing block; LUCK closed with exit code 0 ("Luck ended well").
- **Pending issues:** none.
- **Final status:** LUCK-076 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-076, LUCK-039, LUCK-009, LUCK-018 and LUCK-016 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-039 — Manual check on Windows

- **Task:** LUCK-039 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-076-039-009-018-016` (review at `bf7e368`).
- **Work description:** LUCK was started on Windows from the integration branch, on a machine without a `%TEMP%\Luck` folder (checked before the review). The developer opened the hidden message with Alt and three right-clicks on the title icon.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer. Full suite at the review commit: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Results:** the message opened in a new tab without errors. Reported by the developer.
- **Not run:** a manual check on Linux, which the criteria do not require; the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-039 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-076, LUCK-039, LUCK-009, LUCK-018 and LUCK-016 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-009 — Batch review

- **Task:** LUCK-009 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-076-039-009-018-016` (review at `bf7e368`).
- **Work description:** the completion criterion is automated (no missing keys, both languages with the same keys) and was met when the task was implemented. The developer reviewed the batch and approved it.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals) and this log.
- **Tests run:** Full suite at the review commit: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Not run:** the MSIX update dialog, which only appears in the packaged MSIX version (see LUCK-041).
- **Pending issues:** none.
- **Final status:** LUCK-009 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-076, LUCK-039, LUCK-009, LUCK-018 and LUCK-016 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-018 — Manual check on Windows

- **Task:** LUCK-018 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-076-039-009-018-016` (review at `bf7e368`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer ran a query and used the cell context menu.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer. Full suite at the review commit: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Results:** the menu opens at the click position and its four copy actions work. Reported by the developer.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-018 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-076, LUCK-039, LUCK-009, LUCK-018 and LUCK-016 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-016 — Manual check on Windows

- **Task:** LUCK-016 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-076-039-009-018-016` (review at `bf7e368`).
- **Work description:** LUCK was started on Windows from the integration branch; the developer checked the line numbers of the editor.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer. Full suite at the review commit: Windows 520 passed, 2 skipped; Linux (WSL2) 520 passed, 2 skipped.
- **Results:** the line numbers look the same as before. Reported by the developer.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-016 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-076, LUCK-039, LUCK-009, LUCK-018 and LUCK-016 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-092 — A new tab is bound as the current tab once it is registered

- **Task:** LUCK-092 (new, P0 → IMPLEMENTED).
- **Branch:** `fix/LUCK-092-new-tab-binding`, created from `dev_1.2.0` (`dd52232`).
- **Developer authorization:** 2026-12-07, registration as P0 and the proposed solution.
- **Work description:** the developer reported that a query run in a new tab showed no results or status until another tab was selected and the new one selected again. The cause: `newScriptTab` activates the tab before registering it in `tabInfo`, so `bindCurrentTab` keeps the references of the previous tab, and the query runs the text of the previous tab's editor and shows its results there. Commit `136373d` had commented out the calls to `tabChanged`, `findSpecialEntries` and `updatePManager` at the end of `newScriptTab`, which version 1.1.0 made. They are called again after the tab is registered; `findSpecialEntries` receives the editor of the new tab.
- **Behavior changes:** a query run in a new tab executes the text of that tab and shows its results and status there; an opened file shows the parameters of its `.sqlp` companion file. Both as in version 1.1.0.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`newScriptTab`).
  - `tests/gui/test_newScriptTab.py` (new, 4 tests with the real `MainWindow`).
  - `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:**
  - Reproduction before the change with the real `MainWindow`: after `newScriptTab()` the previous editor was still bound; the parameters of a companion file were not shown.
  - `tests/gui/test_newScriptTab.py`: 4 passed; without the change, the 4 fail.
  - Full suite: Windows 524 passed, 2 skipped; Linux (WSL2) 524 passed, 2 skipped.
- **Not run yet:** the manual check on Windows (new tab, file with parameters, session restore).
- **Pending issues:** none new.
- **Final status:** LUCK-092 IMPLEMENTED (manual check pending).
- **Commit:** `fix(tabs): bind a new tab as the current tab once it is registered` (authorized by the developer).

## 2026-12-07 — LUCK-092 — Manual check on Windows

- **Task:** LUCK-092 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-092-new-tab-binding` (review at `46c61a5`).
- **Work description:** LUCK was started on Windows from the task branch. The developer ran a query in a new tab, opened a file with a `.sqlp` companion file, closed LUCK with several tabs and started it again to check the session restore.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check on Windows by the developer. Full suite at the review commit: Windows 524 passed, 2 skipped; Linux (WSL2) 524 passed, 2 skipped.
- **Results:**
  - The query of the new tab ran with its own text and showed its results and status in that tab. Reported by the developer.
  - The parameters of the companion file were shown in the panel. Reported by the developer.
  - The session was restored correctly. Reported by the developer; LUCK closed with exit code 0 ("Luck ended well") and started again without errors in the console or the debug log.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-092 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-092 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-058 — Query navigation skips the `;` inside quotes and comments

- **Task:** LUCK-058 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-058-query-navigation-quotes`, created from `integration/batch-058-027-010-074-006` (`b5f490b`).
- **Developer authorization:** 2026-12-07, first task of a batch of five (one commit per task, manual check after the five).
- **Work description:** "Previous query", "Next query" and "Select up to previous/next query" moved to any `;` with a plain text search, also inside quotes or comments, while the execution ignores those since LUCK-028. The new `findQuerySeparator` selects the separators given by `sqlSeparatorPositions` and moves the cursor as the old search did. The block markers keep the text search.
- **Behavior changes:** the navigation skips a `;` inside quotes or comments, so it stops at the same boundaries as the execution. With texts without quotes or comments it moves exactly as before.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`findQuerySeparator`, `specialFind`, import of `sqlSeparatorPositions`).
  - `tests/gui/test_queryNavigation.py` (new, 17 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_queryNavigation.py`: 17 passed; without the change, 7 fail (the 10 that compare with the old search on plain texts pass in both cases, as intended).
  - Full suite: Windows 541 passed, 2 skipped; Linux (WSL2) 541 passed, 2 skipped.
- **Not run yet:** the manual check of the navigation shortcuts, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-058 IMPLEMENTED (manual check pending).
- **Commit:** `fix(editor): navigate between queries with the separators of the execution` (authorized by the developer).

## 2026-12-07 — LUCK-027 — "Replace all" is a single undo step

- **Task:** LUCK-027 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-027-replace-all-undo`, created from `integration/batch-058-027-010-074-006` (after LUCK-058).
- **Developer authorization:** 2026-12-07, second task of the batch of five (one commit per task, manual check after the five).
- **Work description:** each replacement of `replaceAll` was its own undo step. The loop now runs inside an edit block of the document (`beginEditBlock` / `endEditBlock` in a `finally`), so the whole "Replace all" is undone and redone at once.
- **Behavior changes:** after "Replace all", one Ctrl+Z restores the text as it was before.
- **Files modified:**
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`replaceAll`).
  - `tests/gui/test_replaceAll.py` (new, 4 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/gui/test_replaceAll.py`: 4 passed; without the change, the undo test fails.
  - Full suite: Windows 545 passed, 2 skipped; Linux (WSL2) 545 passed, 2 skipped.
- **Not run yet:** an optional manual check ("Replace all" and Ctrl+Z in LUCK), proposed for the batch review; the completion criterion is the automated test.
- **Pending issues:** none new.
- **Final status:** LUCK-027 IMPLEMENTED (review pending).
- **Commit:** `fix(editor): undo a whole replace all in one step` (authorized by the developer).

## 2026-12-07 — LUCK-010 — The light button no longer depends on the `Clasico` profile existing

- **Task:** LUCK-010 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-010-lighten-frame-profile`, created from `integration/batch-058-027-010-074-006` (after LUCK-027).
- **Developer authorization:** 2026-12-07, third task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `lightenFrame` applied the profile `'Clasico'` written in the code; if it were missing, `styler` would raise `KeyError`. The name is now a module constant, and when the profile is not loaded the session profile is used and a warning is logged. No configuration key was added, because the profiles are read-only application resources.
- **Behavior changes:** none while `Clasico.yaml` is distributed, which a new test checks.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`lightProfileName`, `lightenFrame`).
  - `tests/unit/test_lightenFrame.py` (new, 3 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_lightenFrame.py`: 3 passed; without the change, 2 fail.
  - Full suite: Windows 548 passed, 2 skipped; Linux (WSL2) 548 passed, 2 skipped.
- **Not run yet:** the manual check of the light and dark buttons, planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-010 IMPLEMENTED (manual check pending).
- **Commit:** `fix(styles): fall back to the session profile when the light profile is missing` (authorized by the developer).

## 2026-12-07 — LUCK-074 — A warning shows the release address when no browser can open it

- **Task:** LUCK-074 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-074-release-page-message`, created from `integration/batch-058-027-010-074-006` (after LUCK-010).
- **Developer authorization:** 2026-12-07, fourth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** when the release page of an update could not be opened (for example on Linux without `xdg-open`), Qt only wrote to the console. The new `openReleasePage` checks the value returned by `QDesktopServices.openUrl` and, on failure, shows a warning with the address, selectable to copy it. It is used for the GitHub release page and for the MSIX store page.
- **Behavior changes:** without a browser, the user sees the warning and the address. With a browser, nothing changes.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`openReleasePage`, `startUpdate`).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`update-app.browser-error`).
  - `tests/unit/test_openReleasePage.py` (new, 5 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_openReleasePage.py`: 5 passed; without the change, the 5 fail. `tests/unit/test_Updater.py` and `tests/unit/test_i18nKeys.py` still pass.
  - Full suite: Windows 553 passed, 2 skipped; Linux (WSL2) 553 passed, 2 skipped.
- **Not run yet:** the manual check on Linux without a browser and on Windows, planned after the five tasks of the batch. The local version (1.1.0) is not older than the published one, so the update dialog does not offer the page; the check is planned with a small script that calls `openReleasePage` with a real `QApplication`.
- **Pending issues:** none new.
- **Final status:** LUCK-074 IMPLEMENTED (manual check pending).
- **Commit:** `fix(updater): show the release address when no browser can open it` (authorized by the developer).

## 2026-12-07 — LUCK-006 — No debug `print` calls left in the application package

- **Task:** LUCK-006 (PENDING → IMPLEMENTED).
- **Branch:** `docs/LUCK-006-debug-prints`, created from `integration/batch-058-027-010-074-006` (after LUCK-074).
- **Developer authorization:** 2026-12-07, fifth task of the batch of five (one commit per task, manual check after the five).
- **Work description:** `src/MyPackages` has no `print` calls. `git log -G` shows that the `print(1)` … `print(10)` of `MyPlainTextEdit.mousePressEvent` were never committed (the audit saw them in the working copy before the first commit), and the `print` of the `MainWindow` session restore was removed before LUCK-020. No application code changed. A new test reads the package with `ast` and fails if a `print` call is added.
- **Behavior changes:** none.
- **Files modified:**
  - `tests/unit/test_noDebugPrints.py` (new, 2 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `tests/unit/test_noDebugPrints.py`: 2 passed.
  - Full suite: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Not run yet:** the manual check of the multi-cursor (Ctrl+click), planned after the five tasks of the batch.
- **Pending issues:** none new.
- **Final status:** LUCK-006 IMPLEMENTED (manual check pending).
- **Commit:** `test(quality): keep the application package without print calls` (authorized by the developer).

## 2026-12-07 — LUCK-093 — Registered: damaged or missing style profiles prevent LUCK from starting

- **Task:** LUCK-093 (new, P2, PENDING).
- **Branch:** `docs/LUCK-093-register`, created from `integration/batch-058-027-010-074-006` (`10207f3`).
- **Developer authorization:** 2026-12-07, option a): register the task now and implement it after the review of the current batch, as a separate task.
- **Work description:** while reviewing LUCK-010, the developer asked what happens if no profile can be read. The real `MainWindow` was built over a temporary copy of `src`, one process per case: a missing or unknown session profile, an invalid, empty or incomplete profile file, no profiles and no `profiles` folder all raise an exception while the main window is built, which leaves the user in front of the splash screen. Only a missing `Clasico` profile is handled (LUCK-010). The class-level `dict_profiles` kept the profiles of an earlier window in the same process, which confirms LUCK-001.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** the reproduction described above (scratch tests, not added to the repository).
- **Pending issues:** LUCK-093 itself.
- **Final status:** LUCK-093 PENDING.
- **Commit:** `docs(roadmap): register LUCK-093, damaged style profiles prevent LUCK from starting` (authorized by the developer).

## 2026-12-07 — LUCK-058 — Manual check on Windows

- **Task:** LUCK-058 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-058-027-010-074-006` (review at `a4b4c3d`).
- **Work description:** LUCK was started on Windows from the integration branch; it closed with exit code 0 ("Luck ended well") and without errors in the console or the debug log. The developer used the query navigation with a `;` inside quotes.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer. Full suite at the last code commit of the batch: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Results:** with `select 'a;b' as x; select 2;`, "Next query", "Previous query" and "Select up to previous/next query" skip the `;` inside the quotes; with plain texts the navigation works as before. Reported by the developer.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-058 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-058, LUCK-027, LUCK-010, LUCK-074 and LUCK-006 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-027 — Batch review

- **Task:** LUCK-027 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-058-027-010-074-006` (review at `a4b4c3d`).
- **Work description:** LUCK was started on Windows from the integration branch; it closed with exit code 0 ("Luck ended well") and without errors in the console or the debug log. The developer used "Replace all" with several matches and undid it.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer. Full suite at the last code commit of the batch: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Results:** one Ctrl+Z restored the original text. Reported by the developer. The completion criterion is the automated test.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-027 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-058, LUCK-027, LUCK-010, LUCK-074 and LUCK-006 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-010 — Manual check on Windows

- **Task:** LUCK-010 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-058-027-010-074-006` (review at `a4b4c3d`).
- **Work description:** LUCK was started on Windows from the integration branch; it closed with exit code 0 ("Luck ended well") and without errors in the console or the debug log. The developer used the light and dark buttons of the results.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer. Full suite at the last code commit of the batch: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Results:** both buttons work as before. Reported by the developer. The other damaged or missing profiles are tracked in LUCK-093.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-010 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-058, LUCK-027, LUCK-010, LUCK-074 and LUCK-006 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-074 — Manual check on Windows and Linux

- **Task:** LUCK-074 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-058-027-010-074-006` (review at `a4b4c3d`).
- **Work description:** the local version (1.1.0) is not older than the published one, so the update dialog does not offer the release page. A script in the session scratchpad (not in the repository) called `openReleasePage` with a real `QApplication` and the release address, on Linux (WSL2, X11, a review branch of the test clone, removed afterwards) and on Windows.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer. Full suite at the last code commit of the batch: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Results:** on Linux, without `xdg-open`, Qt reported "Unable to detect a web browser", the warning "Unable to open the release page" was logged, and the message showed the address, which the developer could select; on Windows the page opened in the browser without a message. Reported by the developer.
- **Not run:** the update dialog itself with an older local version.
- **Pending issues:** none.
- **Final status:** LUCK-074 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-058, LUCK-027, LUCK-010, LUCK-074 and LUCK-006 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-006 — Manual check on Windows

- **Task:** LUCK-006 (IMPLEMENTED → VERIFIED).
- **Branch:** `integration/batch-058-027-010-074-006` (review at `a4b4c3d`).
- **Work description:** LUCK was started on Windows from the integration branch; it closed with exit code 0 ("Luck ended well") and without errors in the console or the debug log. The developer used the multi-cursor (Ctrl+click).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** manual check by the developer. Full suite at the last code commit of the batch: Windows 555 passed, 2 skipped; Linux (WSL2) 555 passed, 2 skipped.
- **Results:** the multi-cursor works. Reported by the developer.
- **Not run:** a manual check on Linux; the change does not depend on the operating system and the automated tests pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-006 VERIFIED.
- **Commit:** `docs(roadmap): mark the batch tasks LUCK-058, LUCK-027, LUCK-010, LUCK-074 and LUCK-006 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-093 — Damaged or missing style profiles no longer prevent LUCK from starting

- **Task:** LUCK-093 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-093-damaged-profiles`, created from `dev_1.2.0` (`16ab3ee`).
- **Developer authorization:** 2026-12-07, option a) when the task was registered, and "start LUCK-093 in a branch of its own" after the previous batch was merged.
- **Work description:** the style profiles are loaded one by one (`loadProfiles`): a file that cannot be read, is not valid YAML, is empty or lacks one of the keys the code reads is skipped with a warning, and a missing folder gives no profiles. The session profile is checked before anything is styled: when it cannot be used, `Clasico` (or the first valid profile) is used and the session is corrected. When no profile can be used, the main window is not built: the splash screen shows a message in the session language and LUCK ends with exit code 1, instead of leaving the user in front of the splash screen.
- **Behavior changes:** with damaged or missing profiles LUCK starts with a valid profile, and the damaged ones are not offered in the menu; without any valid profile LUCK shows the message and closes. With the distributed profiles nothing changes. Each window has its own profile dictionary instead of the class-level one.
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py` (`requiredProfileKeys`, `requiredOtherColors`, `defaultProfileName`, `NoValidProfileError`, `isValidProfile`, `loadProfiles`, `chooseProfile`).
  - `src/MyPackages/MainWindow.py` (profile loading and the check of the session profile).
  - `src/MyPackages/MySplashScreen.py` (`showMainWindow`).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`msgs.no-profiles`).
  - `tests/unit/test_styleProfiles.py` (new, 16 tests), `tests/gui/test_damagedProfiles.py` (new, 10 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - The two new files: 26 passed. Without the change they cannot be collected (the new functions do not exist); the failures of each case were reproduced with the real `MainWindow` when the task was registered.
  - Full suite: Windows 581 passed, 2 skipped; Linux (WSL2) 581 passed, 2 skipped.
- **Not run yet:** the manual check on Windows and Linux with a damaged profile in a copy of the application.
- **Pending issues:** none new.
- **Final status:** LUCK-093 IMPLEMENTED (manual check pending).
- **Commit:** `fix(styles): start with a valid profile when style profiles are damaged or missing` (authorized by the developer).

## 2026-12-07 — LUCK-093 — Manual check on Windows and Linux

- **Task:** LUCK-093 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-093-damaged-profiles` (review at `6ff5763`).
- **Work description:** LUCK was started from copies of the branch with damaged profiles and a temporary user folder, so the developer's settings and profiles were not changed: on Windows, a copy of `src` in the session scratchpad with `LOCALAPPDATA` redirected; on Linux (WSL2, X11), a copy made with `git archive` in `~/luck-test/app093` with `XDG_DATA_HOME` redirected.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, criteria, totals) and this log.
- **Tests run:** three manual cases checked by the developer. Full suite at the review commit: Windows 581 passed, 2 skipped; Linux (WSL2) 581 passed, 2 skipped.
- **Results:**
  - Case 1, Windows, empty `Gris oscuro` (session profile): LUCK started with `Clasico`; the debug log has "Style profile 'Gris oscuro' skipped" and "… of the session cannot be used; using 'Clasico'"; the session file was corrected; the profile menu did not offer `Gris oscuro` and changing the profile worked. Exit code 0, "Luck ended well".
  - Case 2, Windows, no profile: the message "LUCK cannot start…" was shown, the splash screen and LUCK closed when it was accepted, exit code 1; the debug log has the critical line "No style profile can be used…" and no connection was attempted.
  - Case 3, Linux, empty `Gris oscuro`: same result as case 1. Exit code 0, "Luck ended well".
- **Not run:** case 2 on Linux; the code path does not depend on the operating system and the automated tests of that case pass on Linux.
- **Pending issues:** none.
- **Final status:** LUCK-093 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-093 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-094 — Registered: a damaged settings file prevents LUCK from starting or silently disables features

- **Task:** LUCK-094 (new, P1, PENDING).
- **Branch:** `docs/LUCK-094-096-register`, created from `dev_1.2.0` (`0f53511`).
- **Developer authorization:** 2026-12-07: register LUCK-094 and LUCK-095 with the proposed priorities, then check whether `JsonHandler` has the same problem and register the similar ones; a new kind of problem needs the developer's confirmation first.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Work description:** after LUCK-093, the developer asked what happens when any `config_*` file is damaged. The real LUCK was started offscreen 24 times, each in a temporary `LOCALAPPDATA` with a copy of `src/Settings` and a fake DSN, with one of the 8 settings files damaged as invalid YAML, empty or missing. A missing file is restored by `prepareEnvironment`; a damaged one is kept, and for `config_app.yaml`, `config_session.yaml` and `config_autocomplete_list.yaml` it stops the start (uncaught exception while the main window is built), while the other files start LUCK without their feature or stop it when empty. The table is in the roadmap entry.
- **Tests run:** the 24 starts described above (scratch script, not added to the repository; no real user data was read or written).
- **Pending issues:** LUCK-094 itself.
- **Final status:** LUCK-094 PENDING.
- **Commit:** `docs(roadmap): register LUCK-094, LUCK-095 and LUCK-096, damaged and non-atomic settings files` (authorized by the developer).

## 2026-12-07 — LUCK-095 — Registered: settings files are not saved atomically

- **Task:** LUCK-095 (new, P2, PENDING).
- **Branch:** `docs/LUCK-094-096-register`, created from `dev_1.2.0` (`0f53511`).
- **Developer authorization:** 2026-12-07: register LUCK-094 and LUCK-095 with the proposed priorities, then check whether `JsonHandler` has the same problem and register the similar ones; a new kind of problem needs the developer's confirmation first.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Work description:** while looking for the cause of LUCK-094, the code review showed that `YamlHandler.save` opens the file with `'w'` before it writes, so an interrupted save leaves an empty or truncated settings file. `SessionHandler.writeAtomically` (LUCK-035) already uses a temporary file and `os.replace` for the session files.
- **Tests run:** none (code review only; no interruption was reproduced).
- **Pending issues:** LUCK-095 itself.
- **Final status:** LUCK-095 PENDING.
- **Commit:** `docs(roadmap): register LUCK-094, LUCK-095 and LUCK-096, damaged and non-atomic settings files` (authorized by the developer).

## 2026-12-07 — LUCK-096 — Registered: `JsonHandler` saves non-atomically and is not used by the application

- **Task:** LUCK-096 (new, P3, PENDING).
- **Branch:** `docs/LUCK-094-096-register`, created from `dev_1.2.0` (`0f53511`).
- **Developer authorization:** 2026-12-07: register LUCK-094 and LUCK-095 with the proposed priorities, then check whether `JsonHandler` has the same problem and register the similar ones; a new kind of problem needs the developer's confirmation first.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Work description:** at the developer's request, `JsonHandler` was checked for the problem of LUCK-095. Its `save` has the same non-atomic write, and `load` and `save` open the file without `encoding='utf-8'`. A search of `src` found no use of `JsonHandler` outside its own file and its unit test. The session files are written by `SessionHandler`, which is atomic. The real LUCK was started offscreen 15 times with a damaged session file (`session.json`, `session_tree.json` or `session_history.arrow`, invalid or empty, plus JSON values of the wrong shape): every invalid or empty file was logged and LUCK started. A `session_tree.json` that is valid JSON but has the wrong shape (`[]`, `null`, `{}`, or a `tree` that is not an object) stops the start; that is a different problem and was not registered, pending the developer's confirmation.
- **Tests run:** the 15 starts described above (scratch script, not added to the repository; no real user data was read or written).
- **Pending issues:** LUCK-096 itself; the `session_tree.json` shape problem, pending confirmation.
- **Final status:** LUCK-096 PENDING.
- **Commit:** `docs(roadmap): register LUCK-094, LUCK-095 and LUCK-096, damaged and non-atomic settings files` (authorized by the developer).

## 2026-12-07 — LUCK-097 — Registered: a session tree file with an unexpected shape prevents LUCK from starting

- **Task:** LUCK-097 (new, P3, PENDING).
- **Branch:** `docs/LUCK-094-096-register`, after the registration of LUCK-094 to LUCK-096 (`3fea822`).
- **Developer authorization:** 2026-12-07: the problem found while checking `JsonHandler` (see the LUCK-096 entry) was confirmed by the developer and registered as P3.
- **Work description:** in the 15 starts of the real LUCK with a damaged session file, a `session_tree.json` that is valid JSON but has the wrong shape (`[]`, `null`, `{}`, or a `tree` that is a list) stopped the start with an `AttributeError` in `MyTreeView.loadData` or `ecosystemTab`. An invalid or empty file is already handled. A `date` that is not valid started LUCK, but the fake DSN never connected, so the likely failure in `downloadTree` was not reproduced.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** the starts described above (scratch script, not added to the repository; no real user data was read or written).
- **Pending issues:** LUCK-097 itself.
- **Final status:** LUCK-097 PENDING.
- **Commit:** `docs(roadmap): register LUCK-097, a session tree file with an unexpected shape prevents LUCK from starting` (authorized by the developer).

## 2026-12-07 — LUCK-094 — Damaged settings files are restored at the start

- **Task:** LUCK-094 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-094-damaged-settings`, created from `dev_1.2.0` (`aeb2a03`).
- **Developer authorization:** 2026-12-07, "start LUCK-094 in a branch of its own".
- **Work description:** at the start, `prepareEnvironment` checks each user YAML settings file that the distribution also has. A file that cannot be read or decoded, is not valid YAML, is empty or is not a dictionary is copied to `Settings/damaged/<name>.<YYYYMMDD-HHMMSS>.yaml` and replaced by the distributed file, with a warning in the debug log. A readable file that lacks top-level keys of the distributed one gets them through the existing merge, keeping the user's values, except the template and assistant files, whose keys are the user's items. Once the main window is open, a warning tells the user which files were restored and where the copies are. The copies go to a subfolder, not next to the file as the roadmap proposed, because the missing files are detected by counting the files of the folder.
- **Behavior changes:**
  - A damaged settings file no longer stops the start or silently disables a feature: it is restored to its default values, the user loses the changes it held, and a copy is kept.
  - At the same version, a file that lacks top-level keys is now completed (before, only on a version change).
  - Three tests of LUCK-037 were adapted: `testAnUnreadableUserFileIsKeptAndTheOthersAreMerged` asserted the old behavior that this task changes (the unreadable file was kept) and is now `testAnUnreadableUserFileIsRestoredAndTheOthersAreMerged`; `testSameVersionChangesNothing` and `testSameVersionCopiesOnlyTheMissingFiles` used a user session of the same version without a key of that version, which is now completed, so they get a complete session (`completeUserSession`) and still check what they checked.
- **Files modified:**
  - `src/Luck.py` (`collectionSettingsFiles`, `damagedSettingsFolder`, `readSettingsFile`, `restoreSettingsFile`, `repairSettingsFiles`; `prepareEnvironment` and `main`).
  - `src/MyPackages/MySplashScreen.py` (`restoredSettings` argument, report after `showMainWindow`).
  - `src/MyPackages/utils/window_methods.py` (`reportRestoredSettings`).
  - `src/i18n/en-US.yaml`, `src/i18n/es-CO.yaml` (`msgs.settings-restored`).
  - `tests/unit/test_prepareEnvironment.py` (26 new tests, 3 adapted), `tests/gui/test_restoredSettings.py` (new, 19 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - The two test files: 56 passed. Against the code without the change (source stashed), every new test fails.
  - The 24 starts of the real LUCK, offscreen, with each of the 8 settings files invalid, empty or missing, in a temporary `LOCALAPPDATA` with a fake DSN: the main window opened in all of them (before the change, 13 of them did not start).
  - Full suite: Windows 626 passed, 2 skipped; Linux (WSL2) 626 passed, 2 skipped.
- **Not run yet:** the manual check on Windows and Linux with a damaged file in an isolated user folder (the message is seen only there).
- **Pending issues:** none new. LUCK-095 (non-atomic saves) remains the likely cause.
- **Final status:** LUCK-094 IMPLEMENTED (manual check pending).
- **Commit:** `fix(settings): restore damaged settings files at the start and tell the user` (authorized by the developer).

## 2026-12-07 — LUCK-094 — Manual check on Windows and Linux

- **Task:** LUCK-094 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-094-damaged-settings` (`a6b0b40`).
- **Developer authorization:** 2026-12-07, "the case 4 worked, mark it as verified", after confirming cases 1 to 3.
- **Work description:** LUCK was started from the branch with a temporary user folder holding a copy of the distributed settings and one damaged file (`LOCALAPPDATA` in the session scratchpad on Windows; `XDG_DATA_HOME` in `~/luck-test` on Linux, with the WSL clone checked out at the branch). The real user settings were not touched. The session DSN was the distributed `dsn_impala` (test VM).
  - Case 1, Windows, empty `config_session.yaml`: the damaged file was copied to `Settings/damaged/config_session.<stamp>.yaml` and restored; the warning listed the file and its copy, selectable; LUCK worked with the distributed session.
  - Case 2, Windows, invalid `config_assistant.yaml`: restored, with the warning; the assistant menu had its actions.
  - Case 3, Windows, `config_app.yaml` truncated after `max-width-tabs`, set to `300px`: no warning; the 5 missing keys were added with their default values and `300px` was kept; the tabs and the font menu worked. The comments of the file were lost when it was rewritten, as with the merge of LUCK-037.
  - Case 4, Linux (WSL2, X11), empty `config_session.yaml`: same result as case 1.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, completion criteria, totals) and this log.
- **Tests run:** the 4 manual cases above, confirmed by the developer; each run ended with exit code 0, and its debug log had no uncaught exception (only the lines of the restored or completed file).
- **Pending issues:** none new.
- **Final status:** LUCK-094 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-094 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-095 — Settings files are saved atomically

- **Task:** LUCK-095 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-095-atomic-settings-save`, created from `dev_1.2.0` (`7d82558`).
- **Developer authorization:** 2026-12-07, "start LUCK-095 in a branch of its own".
- **Work description:** the atomic write of the session files (LUCK-035) was moved to a shared function, `writeAtomically` in the new `MyPackages/utils/file_methods.py`, and `YamlHandler.save` now uses it: the YAML text is built first, written to a temporary file of the same folder, flushed to the disk with `os.fsync`, given the permissions of the previous file, and moved over it with `os.replace`. A failed or interrupted save keeps the previous file and leaves no temporary file. `SessionHandler.writeAtomically` keeps its signature and still creates the folder before it calls the shared function.
- **Behavior changes:**
  - A settings file is no longer emptied when a save fails or is interrupted (a forced close, a power failure, a full disk, a value that cannot be converted).
  - Every atomic write (settings and session files) now flushes the content to the disk before the replacement, and keeps the permissions of the file it replaces. The bytes of a saved settings file are the same as before, including the line endings of each system.
- **Files modified:**
  - `src/MyPackages/utils/file_methods.py` (new, `writeAtomically`).
  - `src/MyPackages/SessionHandler.py` (`writeAtomically` calls the shared function; unused `tempfile` import removed).
  - `src/MyPackages/YamlHandler.py` (`save`).
  - `tests/unit/test_fileMethods.py` (new, 7 tests), `tests/unit/test_YamlHandler.py` (8 new tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - The handler tests (`test_fileMethods.py`, `test_YamlHandler.py`, `test_SessionHandler.py`): 47 passed, 1 skipped on Windows (the permissions test, Linux only). With the previous `YamlHandler.save` and the new shared function, the 2 failure tests of `YamlHandler` fail; the byte comparison passes with both, as expected.
  - 8 starts of the real LUCK, offscreen, each with one settings file missing, in a temporary `LOCALAPPDATA` with a fake DSN: the main window opened in all of them.
  - Full suite: Windows 640 passed, 3 skipped; Linux (WSL2) 641 passed, 2 skipped.
- **Not run:** a real power failure or a forced close in the middle of a save (simulated in the tests).
- **Pending issues:** none new. LUCK-096 (`JsonHandler`) depends on this task.
- **Final status:** LUCK-095 IMPLEMENTED (developer review pending).
- **Commit:** `fix(settings): save the settings files atomically` (authorized by the developer).

## 2026-12-07 — LUCK-095 — Manual check on Windows and Linux

- **Task:** LUCK-095 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-095-atomic-settings-save` (`a748fe8`).
- **Developer authorization:** 2026-12-07, "the case 2 worked, mark it as verified", after confirming case 1.
- **Work description:** LUCK was started from the branch with a temporary user folder holding a copy of the distributed settings (`LOCALAPPDATA` in the session scratchpad on Windows; `XDG_DATA_HOME` in `~/luck-test` on Linux, with the WSL clone checked out at the branch). The real user settings were not touched.
  - Case 1, Windows: the developer changed the language (LUCK restarted itself, as designed), the style profile and the editor font, and wrote text in a tab, then closed LUCK. `config_session.yaml` had the three changes and `session.json` the text; after LUCK was opened again, every change was kept.
  - Case 2, Linux (WSL2, X11), with `config_session.yaml` set to `0640` first: the same changes were saved and kept after LUCK was opened again; `config_session.yaml` was still `0640` after the saves. The new session files are `0600`, as since LUCK-035 (a new file gets the permissions of the temporary file).
  - In both cases no `.tmp` file was left in `Settings` or `Sessions`, every settings file was valid YAML, and the debug logs had no error.
- **Observation (not registered, not confirmed):** on Linux, the restart after the language change did not start a new LUCK: the first process ended well and no second process wrote to the log. The likely cause is the test setup (LUCK was started through a `wsl.exe` command that ends when the first process ends, which can end its children too); `restartApp` was not changed by this task. To be checked from a regular Linux terminal before it is registered.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, completion criteria, totals) and this log.
- **Tests run:** the 2 manual cases above, confirmed by the developer; the saved files, the permissions and the debug logs were checked after each close.
- **Pending issues:** the restart observation above.
- **Final status:** LUCK-095 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-095 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-096 — `JsonHandler` removed

- **Task:** LUCK-096 (PENDING → VERIFIED).
- **Branch:** `refactor/LUCK-096-remove-jsonhandler`, created from `dev_1.2.0` (`ae9a018`).
- **Developer authorization:** 2026-12-07, option (a): "remove JsonHandler and its test, because nothing in the application uses it".
- **Work description:** `JsonHandler` was only imported by its own unit test; the session files, the only JSON files that LUCK writes, are handled by `SessionHandler`, which writes atomically (LUCK-035, LUCK-095). The module, its test and its entry in the Sphinx sources were removed. The earlier log entries and the audits keep their mentions, as history.
- **Behavior changes:** none for the application (the module was not used).
- **Files modified:**
  - `src/MyPackages/JsonHandler.py` (removed).
  - `tests/unit/test_JsonHandler.py` (removed, 3 tests).
  - `docs/source/src.MyPackages.rst` (the `automodule` entry of the module removed).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `git grep JsonHandler`: no reference left in `src`, `tests` or `docs/source`.
  - Full suite: Windows 637 passed, 3 skipped; Linux (WSL2) 638 passed, 2 skipped (3 tests fewer than before, the ones of `JsonHandler`).
  - 8 starts of the real LUCK, offscreen, each with one settings file missing, in a temporary `LOCALAPPDATA` with a fake DSN: the main window opened in all of them.
  - Sphinx build on Windows (Sphinx 9.1.0, HTML, output in the session scratchpad): exit code 0 and no message about `JsonHandler`. The docstring errors and warnings it shows are the ones of LUCK-090; one of them is in the docstring of `AsyncConnectionManager.conManError`, added by LUCK-076, and belongs to the same task.
- **Not run:** the Sphinx build on Linux (Sphinx is not installed there; its installation is pending authorization).
- **Pending issues:** none new.
- **Final status:** LUCK-096 VERIFIED (the completion criteria of option (a) are automated and were run; there is no manual criterion).
- **Commit:** `refactor: remove the unused JsonHandler` (authorized by the developer).

## 2026-12-07 — LUCK-097 — A session tree file of another shape no longer prevents LUCK from starting

- **Task:** LUCK-097 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-097-session-tree-shape`, created from `dev_1.2.0` (`15daf52`).
- **Developer authorization:** 2026-12-07: "I authorize LUCK-097, LUCK-001, LUCK-090 ... We will implement them one by one" (LUCK-023 and LUCK-025 were not authorized).
- **Work description:** `SessionHandler.loadSessionTree` now checks the shape of the tree with the new `checkSessionTree`: an object with a `date` in the form `YYYY-MM-DD` and a `tree` object whose value for each database is an object of tables. A tree of another shape is logged with the load error and treated as missing, as an unreadable file already was, so `downloadTree` downloads it again on the next connection.
- **Behavior changes:** a `session_tree.json` that is valid JSON but has another shape (or a missing or invalid date) no longer stops the start; the tree starts empty and is downloaded again on the next connection. A valid tree loads as before.
- **Files modified:**
  - `src/MyPackages/SessionHandler.py` (`checkSessionTree`, `loadSessionTree`).
  - `tests/unit/test_SessionHandler.py` (13 new tests), `tests/gui/test_sessionTreeShape.py` (new, 6 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - The two test files: 46 passed. Against the previous `SessionHandler`, the 11 unit tests of the wrong shapes fail, and the GUI test fails with `AttributeError: 'list' object has no attribute 'get'` (`MyTreeView.loadData`); when all of them run together the run stops after the first GUI failures, probably because of the windows left half built.
  - The 15 starts of the real LUCK, offscreen, with a damaged session file, in a temporary `LOCALAPPDATA` with a fake DSN: all of them opened the main window, including the 4 shapes that did not start before; the invalid date is now logged when the file is loaded.
  - Full suite: Windows 656 passed, 3 skipped; Linux (WSL2) 657 passed, 2 skipped.
- **Not run yet:** the manual check on Windows and Linux, including the download of the tree on a real connection after a file with an invalid date.
- **Pending issues:** none new.
- **Final status:** LUCK-097 IMPLEMENTED (manual check pending).
- **Commit:** `fix(session): treat a session tree of an unexpected shape as missing` (authorized by the developer).

## 2026-12-07 — LUCK-097 — Manual check on Windows and Linux

- **Task:** LUCK-097 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-097-session-tree-shape` (`51a280e`).
- **Developer authorization:** 2026-12-07, "the case 2 worked, mark it as verified", after confirming case 1.
- **Work description:** LUCK was started from the branch with a temporary user folder holding a copy of the distributed settings and a damaged `session_tree.json` (`LOCALAPPDATA` in the session scratchpad on Windows; `XDG_DATA_HOME` in `~/luck-test` on Linux, with the WSL clone checked out at the branch). The session DSN was the distributed `dsn_impala` (test VM).
  - Case 1, Windows, `{"date": "not-a-date", "tree": {}}`: the load error was logged and LUCK started with an empty tree; on the connection the tree was downloaded again (database `default` with `luck_dogs`, `luck_owners` and `luck_visits`), shown in the ecosystem tab, and saved with a valid shape and the date of the day.
  - Case 2, Linux (WSL2, X11), `[]`: the error `the tree is list` was logged; same result as case 1.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, completion criteria, totals) and this log.
- **Tests run:** the 2 manual cases above, confirmed by the developer; each run ended with exit code 0, its debug log had only the expected load error, and the rewritten tree file was checked.
- **Pending issues:** none new.
- **Final status:** LUCK-097 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-097 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-001 — The mutable state of MainWindow belongs to each window

- **Task:** LUCK-001 (PENDING → IMPLEMENTED).
- **Branch:** `fix/LUCK-001-instance-state`, created from `dev_1.2.0` (`1f94a99`).
- **Developer authorization:** 2026-12-07: "I authorize LUCK-097, LUCK-001, LUCK-090 ... We will implement them one by one", and "then let's continue with LUCK-001" after LUCK-097 was merged.
- **Work description:** the 10 mutable dictionaries that `MainWindow` defined on the class (`tabInfo`, `current_paramsEtl`, `current_result`, `dict_MySearchWidget`, `dict_languages`, `dict_profiles`, `dict_themeSheets`, `dict_styleSheets`, `dict_styledSheets`, `dict_paths`) are now created at the start of `__init__`, with the same names and shapes. Each new tab gets a deep copy of `tabInfoTemplate` through the new `newTabInfo`, used by `newScriptTab`. Before the change, the new tests showed two concrete failures: a second window built in the same process failed while restoring the session, because the class-level `tabInfo` still held the tabs of the first window (`TypeError: 'NoneType' object is not subscriptable`); and `result_data` was one dictionary shared by every new tab and by the template.
- **Behavior changes:** none for the application, which has one window per process. Two windows of the same process (the tests) no longer share their tabs, languages, style sheets or search widgets.
- **Files modified:**
  - `src/MyPackages/MainWindow.py` (instance dictionaries in `__init__`, `newTabInfo`, `import copy`).
  - `src/MyPackages/utils/plain_text_edit_methods.py` (`newScriptTab` uses `newTabInfo`).
  - `tests/gui/test_instanceState.py` (new, 13 tests).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - The new file: 13 passed; against the previous code the 13 fail (the class attributes, the `TypeError` of the second window, the shared `result_data`, and the template changed through a tab).
  - 8 starts of the real LUCK, offscreen, each with one settings file missing, in a temporary `LOCALAPPDATA` with a fake DSN: all of them opened the main window.
  - Full suite: Windows 669 passed, 3 skipped; Linux (WSL2) 670 passed, 2 skipped.
- **Not run yet:** the manual check of opening, editing, saving and restoring a session on Windows and Linux.
- **Pending issues:** none new.
- **Final status:** LUCK-001 IMPLEMENTED (manual check pending).
- **Commit:** `fix(window): keep the mutable state of MainWindow per window and per tab` (authorized by the developer).

## 2026-12-07 — LUCK-001 — Manual check on Windows and Linux

- **Task:** LUCK-001 (IMPLEMENTED → VERIFIED).
- **Branch:** `fix/LUCK-001-instance-state` (`eb47b6a`).
- **Developer authorization:** 2026-12-07, "the case 2 worked, mark it as verified", after confirming case 1.
- **Work description:** LUCK was started from the branch with a temporary user folder holding a copy of the distributed settings (`LOCALAPPDATA` in the session scratchpad on Windows; `XDG_DATA_HOME` in `~/luck-test` on Linux, with the WSL clone checked out at the branch), connected to the test DSN `dsn_impala`.
  - Case 1, Windows: the developer created three tabs (a query on `default.luck_dogs`, run; a query on `default.luck_owners` with `{p1} = 1`, run; a query on `default.luck_visits`, not run), switched between them and closed LUCK. `session.json` held the three tabs, each with its own text, its own parameters (`{}`, `{'{p1}': '1'}`, `{}`) and its own result file (two Arrow files, none for the third tab). After LUCK was opened again, each tab showed its own text, parameters and result.
  - Case 2, Linux (WSL2, X11): the same steps and the same result.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, completion criteria, totals) and this log.
- **Tests run:** the 2 manual cases above, confirmed by the developer; after each close the saved session and the debug log were checked (exit code 0, no errors).
- **Pending issues:** none new.
- **Final status:** LUCK-001 VERIFIED.
- **Commit:** `docs(roadmap): mark LUCK-001 as verified` (authorized by the developer).

## 2026-12-07 — LUCK-090 — The Sphinx build gives no docutils warnings

- **Task:** LUCK-090 (PENDING → VERIFIED).
- **Branch:** `docs/LUCK-090-docstrings`, created from `dev_1.2.0` (`1b5c54d`).
- **Developer authorization:** 2026-12-07: "I authorize LUCK-097, LUCK-001, LUCK-090 ... We will implement them one by one", and "yes, start LUCK-090 in a branch of its own".
- **Work description:** the build on Windows gave 52 docutils messages. Two `autodoc-process-docstring` handlers were added to `docs/source/conf.py`: one removes, before napoleon and `sphinx_autodoc_typehints`, the docstrings of the PyQt6 objects (the inherited docstring of the signals, and `pyqtSlot`/`pyqtSignal` listed by the modules that import them); the other escapes, after napoleon, the `*args`, `**kwargs` and other `*name` parameters written as text in the `Methods:` sections. The wrapped line of one `Signals:` entry was joined in the class docstrings of `AsyncConnectionManager` and `AsyncExecute`. The last warning, without a location, was traced with a debug configuration in the scratchpad that printed the stack of the docutils message: `sphinx_autodoc_typehints` parsed the docstring of `pyqtSlot` before the handler removed it, so that handler runs first.
- **Behavior changes:** none in the application. In the documentation, the PyQt6 objects are listed without the PyQt6 description, and the parameters with asterisks are shown correctly.
- **Files modified:**
  - `docs/source/conf.py` (`starArguments`, `escapeStarArguments`, `removePyQtDocstring`, `escapeDocstringStars`, `setup`).
  - `src/MyPackages/AsyncConnectionManager.py`, `src/MyPackages/AsyncExecute.py` (one docstring line each).
  - `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - Sphinx build on Windows (Sphinx 9.1.0, `-E`, HTML in the session scratchpad): exit code 0, 0 warnings and 0 errors (52 before). The HTML shows no visible escape and keeps the signals.
  - Full suite: Windows 669 passed, 3 skipped; Linux (WSL2) 670 passed, 2 skipped.
- **Not run:** the build on Linux (Sphinx is not installed there; its installation is pending authorization).
- **Pending issues:** none new. Seen and not changed: napoleon splits at the first colon a method of a `Methods:` section written with a type annotation; it gives no warning.
- **Final status:** LUCK-090 VERIFIED (the completion criterion is the build output, which was run; there is no manual criterion).
- **Commit:** `docs(sphinx): build the documentation without docutils warnings` (authorized by the developer).

## 2026-12-07 — LUCK-047 — Scope widened: bundle the fonts with LUCK

- **Task:** LUCK-047 (P3, PENDING).
- **Branch:** `docs/LUCK-047-098-register`.
- **Developer authorization:** 2026-12-07: "Incluyamos fuentes con luck" — Noto Sans and Cascadia Mono, plus the pairs Inter / JetBrains Mono NL and a third pair; filter the font menu to the installed fonts; update the roadmap with this scope.
- **Work description:** the developer asked for the base look of LUCK to be the same at the first start on every operating system. The font usage was reviewed: the defaults are Windows fonts, no font is bundled, and the font menu offers fonts whether or not they are installed. In WSL Ubuntu 24.04, `fc-match` showed that Cascadia Code, Fira Code and Roboto Mono fall back to the proportional DejaVu Sans, which makes the SQL editor proportional; this finding was added to the task. The agreed solution bundles three font pairs under the SIL Open Font License (default Noto Sans / Cascadia Mono; Inter / JetBrains Mono NL; IBM Plex Sans / IBM Plex Mono, proposed as the third pair), loads them at startup and shows only the installed fonts in the menu. The task now depends on LUCK-098 for the location of the fonts folder.
- **Behavior changes:** none (roadmap only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (summary row, task entry) and this log.
- **Tests run:** none (roadmap only). `fc-match` in WSL and a search of the code were used for the evidence.
- **Pending issues:** LUCK-047 itself; the download of the font files needs authorization when the task is implemented.
- **Final status:** LUCK-047 PENDING.
- **Commit:** `docs(roadmap): widen LUCK-047 to bundled fonts and register LUCK-098` (authorized by the developer).

## 2026-12-07 — LUCK-098 — Registered: distributed resources are not organized by type

- **Task:** LUCK-098 (new, P3, PENDING).
- **Branch:** `docs/LUCK-047-098-register`.
- **Developer authorization:** 2026-12-07: the developer asked for a new task to reorganize the paths of the `.ui` files, the license files, the images and the icons, because LUCK-047 adds new kinds of resources.
- **Work description:** the current tree and the places that build resource paths were reviewed: `MainWindow` and seven other classes, `Luck.py`, the `.ui` files (relative `Resources/` paths) and the CSS themes (`--app:resourcesPath`). The Flaticon license PDF in `src/Guis/Resources/` is not referenced by the code. The task records a `src/resources/` layout with one lowercase subfolder per kind of file and one paths module. On 2026-12-07 the developer accepted the recommendation that `styles`, `i18n` and `settings` also move ("me gusta tu recomendacion").
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** LUCK-098 itself; the name of the paths module.
- **Final status:** LUCK-098 PENDING.
- **Commit:** `docs(roadmap): widen LUCK-047 to bundled fonts and register LUCK-098` (authorized by the developer).

## 2026-12-07 — LUCK-098 — Implemented: distributed resources in one `resources` folder

- **Task:** LUCK-098 (P3).
- **Branch:** `refactor/LUCK-098-resources-layout`.
- **Developer authorization:** 2026-12-07: "Sí, empieza LUCK-098 en una rama propia", with the layout agreed earlier (including `styles`, `i18n` and `settings`).
- **Work description:** every distributed file that is not code was moved with `git mv` to `src/resources/` (`ui`, `icons`, `icons/app`, `images`, `licenses`, `styles`, `i18n`, `settings`). The new class `AppPaths` (`src/MyPackages/AppPaths.py`) builds every folder from the application folder; `MainWindow` exposes it as `paths`, replacing `guisPath`, `i18nPath` and `stylesPath`, and the widgets, the splash screen and `Luck.py` use it. The `.ui` files refer to `../icons/`. A `THIRD_PARTY_NOTICES.md` was added next to the Flaticon license. The tests that read distributed files use `AppPaths` instead of building the paths.
- **Behavior changes:** none visible to the user. The `resourcesPath` value passed to the CSS points to the new icons folder.
- **Files modified:** `src/Luck.py`; `src/MyPackages/AppPaths.py` (new), `MainWindow.py`, `MySplashScreen.py`, `AboutWidget.py`, `MySearchWidget.py`, `MyTitleBar.py`, `MyTooltip.py`, `MyTreeView.py`, `UploadDBWidget.py`, `utils/window_methods.py` (docstring); the five `.ui` files; everything under `src/resources/` (moved); `src/resources/licenses/THIRD_PARTY_NOTICES.md` (new); `README.md`; `docs/source/conf.py`; `docs/source/src.MyPackages.rst`; 14 test files (paths through `AppPaths`); `tests/unit/test_AppPaths.py` (new); the roadmap and this log.
- **Tests run:**
  - New `tests/unit/test_AppPaths.py`, 12 tests: the paths are built from the application folder, every folder exists and has a lowercase name, the old folders are gone, every icon of the `.ui` files and of the themes exists, every file named by the code exists, no code builds a path to a distributed folder by hand, and the notices name every license file. The test of the files named by the code found that `MyTitleBar` still looked for `icon.png` in `icons/`; fixed.
  - Full suite: Windows 681 passed, 3 skipped; Linux (WSL, the change applied as a git patch) 682 passed, 2 skipped.
  - Sphinx build on Windows: no warnings; the new module is documented.
- **Pending issues:** manual review with the real LUCK on Windows and Linux; the build configuration of the packaged versions, which is not in the repository, must copy `src/resources`; `src/Examples.sql` was not moved (not used by the code, not in the layout).
- **Final status:** LUCK-098 IMPLEMENTED (not VERIFIED until the manual review).
- **Commit:** `refactor(resources): move the distributed files to one resources folder` (authorized by the developer on 2026-12-07, in a separate commit from the LUCK-099 registration).

## 2026-12-07 — LUCK-099 — Registered: legacy `.sqlfluff` settings file that nothing uses

- **Task:** LUCK-099 (new, P3, PENDING).
- **Branch:** `refactor/LUCK-098-resources-layout`, committed apart from LUCK-098.
- **Developer authorization:** 2026-12-07: "Sí, restáuralo, registra LUCK-099 y abre el caso 3".
- **Work description:** before case 3 of the LUCK-098 review, `git status` showed that `src/resources/settings/.sqlfluff` had been deleted from the working tree; the recycle bin showed it was deleted from that folder at 15:08, during case 1. The developer confirmed that the deletion was intentional ("Lo borré yo. No hace nada y es un archivo heredado"). A code review confirmed that nothing uses it: `sqlfluff` is commented out in `requirements.txt` and not installed, no code opens the file, and the menu action `actionFluffAnalize` is not connected (already part of LUCK-003). The file was restored from the git index so that LUCK-098 stays a pure reorganization, and its removal was registered as a new task.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** LUCK-099 itself, after LUCK-098.
- **Final status:** LUCK-099 PENDING.
- **Commit:** `docs(roadmap): register LUCK-099, a legacy .sqlfluff settings file that nothing uses` (authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-098 — Verified: distributed resources in one `resources` folder

- **Task:** LUCK-098 (P3).
- **Branch:** `refactor/LUCK-098-resources-layout`.
- **Developer authorization:** 2026-12-07: "El caso 3 funcionó, márcala como verificada".
- **Work description:** manual review with the real LUCK and isolated user folders, after the implementation entry above:
  - Case 1: Windows, empty user folder. The settings (including `.sqlfluff`) were created from `resources/settings`; LUCK was restarted once during the review and started again with the same folder. No errors or warnings in the debug log.
  - Case 2: Windows, the user folder of case 1. The user data holds no install paths (checked), so it stands for a user of the previous version. The session was restored; no errors or warnings.
  - Case 3: Linux (WSL2, X11), empty user folder, with the change applied as a git patch on a temporary branch of the WSL clone. No errors or warnings.
  - The developer confirmed the splash screen, the icons, the search widget, the cell tooltip, the About window and the theme change in the three cases.
  - During case 1 the developer deleted `src/resources/settings/.sqlfluff` by hand; it was restored from the git index and its removal was registered as LUCK-099.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals, completion criteria) and this log.
- **Tests run:** the three manual cases above. The automated results are in the implementation entry (Windows 681 passed, 3 skipped; Linux 682 passed, 2 skipped; Sphinx with no warnings).
- **Pending issues:** the packaged build (MSIX, Linux) must copy `src/resources` as `resources`; to be checked when one is available. `src/Examples.sql` was not moved (developer's decision pending).
- **Final status:** LUCK-098 VERIFIED.
- **Commit:** `refactor(resources): move the distributed files to one resources folder` (same commit as the implementation; authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-098 — Follow-up: `Examples.sql` moved to `resources/examples`

- **Task:** LUCK-098 (P3, VERIFIED). Closes the decision that the task left pending.
- **Branch:** `refactor/LUCK-098-examples-file`.
- **Developer authorization:** 2026-12-07: "src/Examples.sql pasa a resources".
- **Work description:** `src/Examples.sql` (the welcome page with examples of comments and syntax) was moved with `git mv` to `src/resources/examples/Examples.sql`. `AppPaths` has a new `examplesDir`, so the layout is still described in one place. No code, document or test referred to the file.
- **Behavior changes:** none (the application does not open the file).
- **Files modified:** `src/resources/examples/Examples.sql` (moved); `src/MyPackages/AppPaths.py`; `tests/unit/test_AppPaths.py` (the old file must be gone; `examples` added to the folder names that only `AppPaths` may use); the roadmap and this log.
- **Tests run:** `tests/unit/test_AppPaths.py`, 13 passed. Full suite: Windows 682 passed, 3 skipped; Linux (WSL, the change applied as a git patch) 683 passed, 2 skipped. No manual review: the file is not opened by the application.
- **Pending issues:** the packaged build must also include `resources/examples` (it copies the whole `src/resources`).
- **Final status:** LUCK-098 VERIFIED.
- **Commit:** `refactor(resources): move Examples.sql to resources/examples` (authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-047 — Implemented: bundled fonts and a font menu with installed fonts only

- **Task:** LUCK-047 (P3).
- **Branch:** `feat/LUCK-047-bundled-fonts`.
- **Developer authorization:** 2026-12-07: "autorizo la descarga de fuentes para LUCK-047" and "empieza LUCK-047"; removal of `*NS-*` from `.gitignore`: "Autorizo su eliminación del gitignore".
- **Work description:** the six font families agreed for the task (Noto Sans, Cascadia Mono, Inter, JetBrains Mono NL, IBM Plex Sans, IBM Plex Mono) were downloaded from their official GitHub releases into an isolated scratch folder, checked (size; SHA-256 where published; SIL OFL 1.1 license) and only their Regular and Bold `.ttf` files and licenses were copied to `src/resources/fonts/`. The new `font_methods` registers them when the main window starts and chooses the fonts of the font menus: bundled first, then the installed fonts of `list_fonts`. The defaults now name Noto Sans and Cascadia Mono. The `.gitignore` pattern `*NS-*` hid three of the six families from git on Windows and was removed with the developer's authorization.
- **Behavior changes:** a new installation starts with Noto Sans (interface and results) and Cascadia Mono (editor and parameters) on every system. The font menus always offer the six bundled fonts, and no longer offer fonts that are not installed. Existing users keep their fonts.
- **Files modified:** `src/resources/fonts/` (new: 12 `.ttf` and 6 `OFL.txt`); `src/MyPackages/utils/font_methods.py` (new); `src/MyPackages/AppPaths.py`; `src/MyPackages/MainWindow.py`; `src/MyPackages/utils/create_menus.py`; `src/MyPackages/utils/plain_text_edit_methods.py`; `src/resources/settings/config_app.yaml` and `config_session.yaml`; `src/resources/ui/MainWindow.ui` and `UploadLZ.ui`; `src/resources/licenses/THIRD_PARTY_NOTICES.md`; `.gitignore`; `tests/unit/test_fontMethods.py` and `tests/gui/test_bundledFonts.py` (new); the roadmap and this log.
- **Tests run:**
  - New tests: `test_fontMethods.py` (10) and `test_bundledFonts.py` (4), all passing on Windows and Linux.
  - Full suite: Windows 698 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 697 passed, 2 skipped. A first Linux run failed in 8 tests because the `.gitignore` pattern had left seven font files out of the patch; it passed after the pattern was removed.
  - Sphinx build on Windows: no warnings.
- **Pending issues:** manual review on Windows and Linux (first start, old user values kept); the packaged builds must include `resources/fonts` (they copy the whole `src/resources`).
- **Final status:** LUCK-047 IMPLEMENTED (not VERIFIED until the manual review).
- **Commit:** `feat(fonts): bundle the fonts and offer only installed fonts in the font menus` (authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-047 — Verified: bundled fonts and a font menu with installed fonts only

- **Task:** LUCK-047 (P3).
- **Branch:** `feat/LUCK-047-bundled-fonts`.
- **Developer authorization:** 2026-12-07: "El caso 3 funcionó, márcala como verificada".
- **Work description:** manual review with the real LUCK and isolated user folders:
  - Case 1: Windows, empty user folder. The six bundled fonts were loaded; the new settings named `9pt 'Noto Sans'`, Cascadia Mono and Noto Sans. On close the fonts were the defaults and the sizes were 10 and 9 (adjusted by the developer). No errors or warnings.
  - Case 2: Windows, the user folder of case 1 with the old values (`9pt 'Segoe UI'`, Consolas 11, Segoe UI 10). LUCK started with them; the interface fonts were kept; the editor and result fonts changed to Cascadia Mono and Noto Sans because the developer chose them in the menu. No errors or warnings.
  - Case 3: Linux (WSL2, X11), empty user folder, with the change applied as a git patch on a temporary branch of the WSL clone. That system has none of Fira Code, Roboto Mono, Cascadia, Consolas, Segoe UI, French Script MT or Javanese Text. The six bundled fonts were loaded; the developer chose IBM Plex Mono for the editor and it was saved. No errors or warnings.
  - The developer confirmed that the fonts, the font menus and the editor looked as expected in the three cases.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals, completion criteria) and this log.
- **Tests run:** the three manual cases above. The automated results are in the implementation entry (Windows 698 passed, 1 skipped; Linux 697 passed, 2 skipped; Sphinx with no warnings).
- **Pending issues:** the packaged builds must include `resources/fonts` (they copy the whole `src/resources`); to be checked when one is available.
- **Final status:** LUCK-047 VERIFIED.
- **Commit:** `feat(fonts): bundle the fonts and offer only installed fonts in the font menus` (same commit as the implementation; authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-099 — Implemented: the legacy `.sqlfluff` settings file is no longer distributed

- **Task:** LUCK-099 (P3).
- **Branch:** `refactor/LUCK-099-remove-sqlfluff`.
- **Developer authorization:** 2026-12-07: "Sí, empieza LUCK-099 en una rama propia", with the decision recorded earlier that the copies in the user folders are left there, neither removed nor modified.
- **Work description:** `src/resources/settings/.sqlfluff` was removed; nothing read it. The comment of `Luck.py` that cited it as an example was updated. The tests of the rule for settings files that are not YAML used a made-up `.sqlfluff`; they now use `example.ini`. Four new tests check that the file is not distributed, that a new user folder is complete without it, and that an existing user copy is kept unchanged.
- **Behavior changes:** a new user folder no longer receives `.sqlfluff`. Existing user folders keep their copy, which nothing reads.
- **Files modified:** `src/resources/settings/.sqlfluff` (removed); `src/Luck.py` (comment); `tests/unit/test_prepareEnvironment.py` (example file renamed, 4 new tests); the roadmap and this log.
- **Tests run:** `tests/unit/test_prepareEnvironment.py`, 41 passed. Full suite: Windows 702 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 701 passed, 2 skipped.
- **Pending issues:** none for the task. The completion criteria are automated and met; a manual start is offered to the developer before marking the task as verified.
- **Final status:** LUCK-099 IMPLEMENTED.
- **Commit:** `refactor(settings): stop distributing the legacy .sqlfluff file` (authorized by the developer on 2026-12-07).

## 2026-12-07 — LUCK-099 — Verified: the legacy `.sqlfluff` settings file is no longer distributed

- **Task:** LUCK-099 (P3).
- **Branch:** `refactor/LUCK-099-remove-sqlfluff`.
- **Developer authorization:** 2026-12-07: "Márcala como verificada, haz el commit, fusiona, sincroniza y borra la rama".
- **Work description:** the three completion criteria of the task are automated and were met in the implementation (no code refers to the file, a new user folder is complete without it, full suite on Windows and Linux). The developer chose to mark the task as verified without the optional manual start that was offered (a real start with a user folder that already holds `.sqlfluff`); the kept user copy is covered by the tests on a version change and on a start of the same version.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, totals) and this log.
- **Tests run:** none beyond those of the implementation entry (Windows 702 passed, 1 skipped; Linux 701 passed, 2 skipped).
- **Pending issues:** none.
- **Final status:** LUCK-099 VERIFIED.
- **Commit:** `refactor(settings): stop distributing the legacy .sqlfluff file` (same commit as the implementation; authorized by the developer on 2026-12-07).

## 2026-12-09 — LUCK-100 to LUCK-104 — Registered: packaging, MSIX, development guide, Linux distribution and continuous integration

- **Tasks:** LUCK-100 (new, P1), LUCK-101 (new, P1), LUCK-102 (new, P3), LUCK-103 (new, P3, decision), LUCK-104 (new, P3); note added to LUCK-053.
- **Branch:** `docs/LUCK-100-104-register`.
- **Developer authorization:** 2026-12-09: the developer asked for the packaging scripts of the separate repository `C:\LucknoFunctional` to be read and for the tasks to be proposed, with their logic rewritten to the best practice for each case instead of copied, and only what adds value brought into this repository. Decisions: compiling or obfuscating the code is discarded; the published build is the one-folder build of `40-Build_ligth.bat`; the MSIX build and its test installation are grouped in one task; the five tasks accepted as proposed.
- **Work description:** the 13 scripts and notes, `old/` and `src_old/` were read without changes. Findings: the build used for the published version still copies the folders that LUCK-098 moved, so it would not start; `*.spec` is ignored by git; the `_internal` handling of `Luck.py` must be agreed with the build; the MSIX manifest is written with `echo`, with a hand-typed version; the test scripts import a self-signed certificate into the trusted root store and leave it there; several scripts and dependencies are obsolete. The git history of both repositories was searched for private keys: none was found.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (five new tasks in 3.11, totals, dependency chains, note in LUCK-053) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** the five tasks.
- **Final status:** LUCK-100 to LUCK-104 PENDING.
- **Commit:** `docs(roadmap): register LUCK-100 to LUCK-104 for packaging, MSIX, guide, Linux and CI` (`84d5f70`, authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-100 — Implemented: PyInstaller build defined in the repository

- **Task:** LUCK-100 (P1).
- **Branch:** `feat/LUCK-100-pyinstaller-build`.
- **Developer authorization:** 2026-12-09: "Sí, empieza LUCK-100 en una rama propia", with the decisions recorded at registration (no compilation or obfuscation; one-folder build as `40-Build_ligth.bat`).
- **Work description:** `packaging/pyinstaller/luck.spec` and `packaging/build.py` define and run the build on Windows and Linux; `build.py` also copies the license and documents and checks the result, and can start the build with a temporary user folder (`--smoke-test`). `Luck.py` finds `resources` through the new `resolveBaseDir()` (`sys._MEIPASS` in the build) instead of stripping `_internal`. Development tools that library hooks brought in are excluded. `--optimize=2` kept after measuring it (2.6 MiB less) and running LUCK and the exports under `python -OO` without errors. `.gitignore` entries of the discarded tools and `*.spec` removed; the root `Luck.py` (Cython launcher) removed. The LUCK-053 note was corrected: `pycryptodome` and `requests` are still used.
- **Behavior changes:** none when LUCK runs from the source code. In the build, the application folder is `_internal` (where `resources` is) instead of the folder of the executable; the log line "Execution path" shows it.
- **Files modified:** `src/Luck.py` (`resolveBaseDir`); `packaging/build.py` and `packaging/pyinstaller/luck.spec` (new); `tests/unit/test_packaging.py` (new, 19 tests); `.gitignore`; `Luck.py` at the root (removed); the roadmap and this log.
- **Tests run:** `tests/unit/test_packaging.py`, 19 passed. Full suite: Windows 721 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 720 passed, 2 skipped. Windows build with `--optimize` 0 (410.9 MiB, 90 s) and 2 (408.3 MiB, 84 s): `checkBuild` without problems. `python -OO` check: LUCK from the source code ran 25 s with an empty user folder and no error in its log; CSV and Excel exports worked.
- **Pending issues:** the built `Luck.exe` cannot be started on the development machine: Smart App Control is enforced and blocks it (Code Integrity events 3033, 3077, 3118); not yet discussed with the developer. Linux build pending: PyInstaller is not installed in WSL (needs authorization).
- **Final status:** LUCK-100 IMPLEMENTED.
- **Commit:** `build(packaging): define the PyInstaller build in the repository` (same commit as the verification; authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-100 — Verified: PyInstaller build defined in the repository

- **Task:** LUCK-100 (P1).
- **Branch:** `feat/LUCK-100-pyinstaller-build`.
- **Developer authorization:** 2026-12-09: "Sí, autorizo instalar PyInstaller en WSL. Para probarlo en windows se puede usar SandBox, lo tengo instalado." and "Funcionó en la Sandbox, márcala como verificada".
- **Work description:** PyInstaller 6.20.0 and pyinstaller-hooks-contrib 2026.5 installed in the WSL environment. Linux build with `build.py --smoke-test`. Windows check in Windows Sandbox: the first attempt was blocked by Smart App Control, which the sandbox inherits from the host; the second sandbox turned it off inside the sandbox only (registry value 0 and `CiTool --refresh`) before starting the build. Fix found while building on Linux: `folderSize` in `build.py` counted the symbolic links of the Linux build twice (823.5 MiB shown, 609 MiB on disk); they are now skipped.
- **Behavior changes:** none beyond the implementation entry.
- **Files modified:** `packaging/build.py` (`folderSize`); the roadmap and this log.
- **Tests run:** Linux (WSL): `build.py --smoke-test`, build complete, LUCK still running after 20 s with a temporary user folder and no error in its log; PyInstaller warns that `libatomic.so.1` (Qt PDF module, not used by LUCK) is missing. Windows: Windows Sandbox with `dist\Luck` mapped read-only, an empty user folder and no network: `Luck.exe` running after 15 s, and the developer checked by hand that LUCK opens with its icons, theme and bundled fonts. `tests/unit/test_packaging.py` after the fix: 19 passed. The full suites of the implementation entry (Windows 721 passed, 1 skipped; Linux 720 passed, 2 skipped) are not affected by the fix.
- **Pending issues:** Smart App Control blocks unsigned builds on Windows 11 machines that have it enabled (the developer's machine included); proposed to the developer as a new task, not yet registered. No visual check of the Linux build.
- **Final status:** LUCK-100 VERIFIED.
- **Commit:** `build(packaging): define the PyInstaller build in the repository` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-105 and LUCK-106 — Registered: code signing and portable zip of the Windows build; packaging priorities updated

- **Tasks:** LUCK-105 (new, P1), LUCK-106 (new, P1); LUCK-101 lowered from P1 to P2; LUCK-104 dependencies updated; notes in LUCK-067 and LUCK-080.
- **Branch:** `docs/LUCK-105-106-register`.
- **Developer authorization:** 2026-12-09: the developer stated that the main distribution channel is now the build outside the Microsoft Store, because of the corporate limitations of the Store, and that the Store stays because it was already started; chose a portable zip as the Windows format; asked whether the zip must be signed; then "Sí, regístralos en una rama propia".
- **Work description:** after LUCK-100, Smart App Control blocked the unsigned build on the developer's machine and in Windows Sandbox. A check of the Windows build found 245 binaries, 99 signed by their makers and 146 unsigned. LUCK-105 covers signing them (provider to be chosen); LUCK-106 covers the zip and its SHA-256. With the Store secondary, the MSIX task (LUCK-101) goes to P2, the continuous integration task (LUCK-104) no longer depends on it, and the pending checks of LUCK-067 and LUCK-080 can use the PyInstaller build in Windows Sandbox instead of the MSIX. The dependency chains of section 5 were updated.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (two new tasks, LUCK-101 priority, LUCK-104 dependencies, notes in LUCK-067 and LUCK-080, totals, dependency chains) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** the two new tasks; the choice of the signing provider (LUCK-105) is the developer's.
- **Final status:** LUCK-105 and LUCK-106 PENDING.
- **Commit:** `docs(roadmap): register LUCK-105 and LUCK-106 for code signing and the portable zip` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-100 — Fixed: the interpreter of the build runs with the optimization of its bytecode

- **Task:** LUCK-100 (P1, VERIFIED), correction.
- **Branch:** `fix/LUCK-100-runtime-optimize`.
- **Developer authorization:** 2026-12-09: "Sí, corrige el spec en una rama propia y borra Luck.spec", after comparing the spec generated by `40-Build_ligth.bat` with `packaging/pyinstaller/luck.spec`.
- **Work description:** the spec of the `.bat` passes `[('O', None, 'OPTION'), ('O', None, 'OPTION')]` to `EXE`, which PyInstaller writes for `--optimize=2` on its command line; `luck.spec` passed `[]`, so the bytecode was optimized but the interpreter ran with `sys.flags.optimize == 0`. New `interpreterOptions(optimize)` in `packaging/build.py` (one `O` option per level, invalid levels rejected), used by the spec. The `Luck.spec` generated by the `.bat` at the repository root (untracked) was deleted. Also found: the build of the `.bat` includes `xlsxwriter` without a hidden import, so the hidden import of `luck.spec` is a guard, not a need.
- **Behavior changes:** in the build, `sys.flags.optimize` is now 2 (as in the build of `40-Build_ligth.bat` and the `python -OO` check of LUCK-100). No change from the source code.
- **Files modified:** `packaging/build.py` (`interpreterOptions`); `packaging/pyinstaller/luck.spec`; `tests/unit/test_packaging.py` (6 new tests); `Luck.spec` at the root (untracked, deleted); the roadmap and this log.
- **Tests run:** `tests/unit/test_packaging.py`, 25 passed. Build of the spec at level 2 into a separate folder: `PKG-00.toc` holds two `('O', None, 'OPTION')` entries, as the build of the `.bat`; the test folder was removed. Full suite: Windows 727 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 726 passed, 2 skipped. Build with `python packaging/build.py` (408.3 MiB, check without problems, two `O` options): the developer opened `dist\Luck\Luck.exe` from the Explorer on the development machine, with Smart App Control enforced, and it was not blocked and worked correctly (2026-12-09). The verdict of Smart App Control for an unsigned build varies from build to build (LUCK-105).
- **Pending issues:** none.
- **Final status:** LUCK-100 VERIFIED (unchanged).
- **Commit:** `fix(packaging): run the build interpreter with the bytecode optimization` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-067 — Verified: saving results to Excel works in the packaged build

- **Task:** LUCK-067 (P1).
- **Branch:** `docs/LUCK-067-080-verification`.
- **Developer authorization:** 2026-12-09: "Prepara la verificación de LUCK-067 y LUCK-080", "Sí, la VM está encendida, abre el caso 1", and the developer's report that the check with `dsn_impala` was successful.
- **Work description:** the last pending criterion, the packaged build, was checked with the Windows PyInstaller build of LUCK-100 (`dist\Luck\Luck.exe`, built with `packaging/build.py`), started with an isolated user folder (`LOCALAPPDATA` set to a temporary folder) so the developer's settings were not touched. The MSIX was not needed: the PyInstaller build is the build of the main channel (LUCK-106).
- **Behavior changes:** none.
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (status, completion criterion, totals) and this log.
- **Tests run:** manual check on Windows: the developer connected to `dsn_impala`, ran a query and saved the results with "Save as" Excel; LUCK did not close. The saved `e1.xlsx` read with pandas: 24 rows × 6 columns (integers, text, dates, decimals), values correct. The debug log of the session shows the bundled fonts loaded and no error of the save.
- **Pending issues:** none.
- **Final status:** LUCK-067 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-067 and confirm LUCK-080 with the packaged build` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-080 — Confirmed: the packaged application does not reopen after a language change

- **Task:** LUCK-080, type changed from To verify to Confirmed (test) and priority raised from P2 to P1.
- **Branch:** `docs/LUCK-067-080-verification`.
- **Developer authorization:** 2026-12-09: "Prepara la verificación de LUCK-067 y LUCK-080" and the developer's report of the manual check.
- **Work description:** checked with the Windows PyInstaller build of LUCK-100 and an isolated user folder. `restartApp` starts `[sys.executable] + sys.argv`; in the build both are the executable, so the new process receives its own path as an argument and `parseArguments` rejects it.
- **Behavior changes:** none (confirmation only; the fix is the implementation of this task).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (type, title, priority, confirmation, totals) and this log.
- **Tests run:** simulation: `Luck.exe "C:\Luck\dist\Luck\Luck.exe"` with a temporary user folder ended at once with exit code 2 and `unrecognized arguments`, without writing its debug log; without the argument it kept running. Manual check by the developer: after a language change LUCK closed and did not open again; the debug log ends with "Luck ended well" and shows no second start, and no `Luck.exe` process was left.
- **Pending issues:** the fix (`[sys.executable] + sys.argv[1:]` when `sys.frozen` is set) and its tests; the priority was raised to P1 by the developer (2026-12-09), because the packaged build is the main distribution channel.
- **Final status:** LUCK-080 PENDING (confirmed).
- **Commit:** `docs(roadmap): verify LUCK-067 and confirm LUCK-080 with the packaged build` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-080 — Implemented: the packaged application restarts without passing itself as an argument

- **Task:** LUCK-080 (P1).
- **Branch:** `fix/LUCK-080-frozen-restart`.
- **Developer authorization:** 2026-12-09: "Sí, empieza LUCK-080 en una rama propia".
- **Work description:** `restartApp` started `[sys.executable] + sys.argv`, which in the PyInstaller build is `Luck.exe Luck.exe`; the new process rejected the extra argument and ended. The new `restartCommand()` of `MainWindow.py` drops `sys.argv[0]` when `sys.frozen` is set and keeps the command from the source code. Five new tests.
- **Behavior changes:** in the packaged build, a language change restarts LUCK instead of closing it; the arguments LUCK received are passed to the new process. No change from the source code.
- **Files modified:** `src/MyPackages/MainWindow.py` (`restartCommand`, `restartApp`); `tests/gui/test_restartApp.py` (5 new tests); the roadmap and this log.
- **Tests run:** `tests/gui/test_restartApp.py`, 8 passed. Full suite: Windows 732 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 731 passed, 2 skipped. Windows build with `packaging/build.py --smoke-test`: complete, and it starts.
- **Pending issues:** manual check with the build: a language change must restart LUCK in the new language.
- **Final status:** LUCK-080 IMPLEMENTED.
- **Commit:** `fix(window): restart the packaged application without passing itself as an argument` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-080 — Verified: the packaged application restarts in the new language

- **Task:** LUCK-080 (P1).
- **Branch:** `fix/LUCK-080-frozen-restart`.
- **Developer authorization:** 2026-12-09: "Sí, no hay otro LUCK abierto, abre el caso", and the developer's confirmation that they changed the language and LUCK reopened in the new language.
- **Work description:** manual check with the Windows build of this branch (`packaging/build.py`), started with an isolated user folder (`LOCALAPPDATA` set to a temporary folder).
- **Behavior changes:** none beyond the implementation entry.
- **Files modified:** the roadmap and this log.
- **Tests run:** the developer changed the language: LUCK closed and reopened in the new language. Debug log: first window initialized at 03:50:33, "Luck ended well" at 03:50:36 (closing tasks of LUCK-072), second start at 03:50:38 with the same user folder, window initialized at 03:50:39; the new `Luck.exe` process kept running. Automated tests as in the implementation entry (Windows 732 passed, 1 skipped; Linux 731 passed, 2 skipped).
- **Pending issues:** none. Linux build not checked by hand (the fix does not depend on the operating system; covered by the tests).
- **Final status:** LUCK-080 VERIFIED.
- **Commit:** `fix(window): restart the packaged application without passing itself as an argument` (authorized by the developer on 2026-12-09).

## 2026-12-09 — LUCK-051 — Implemented: requirement files split by purpose

- **Task:** LUCK-051 (P2), first task of the batch LUCK-051, LUCK-053, LUCK-052, LUCK-040 and LUCK-102.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Implementemos 5 tareas. ¿Cuales recomiendas?" and, for the batch proposed, "Sí, empieza el lote en una rama propia".
- **Work description:** `requirements.txt` now holds only the runtime dependencies; new `requirements-dev.txt`, `requirements-docs.txt` and `requirements-build.txt` include it and add the tests and Qt Designer, Sphinx, and PyInstaller. The tools of the builds discarded in LUCK-100 (Nuitka, PyArmor, Cython and their helpers) were not carried over. No version changed. `tests/README.md` updated. New `tests/unit/test_requirements.py` (8 tests), which also checks that every third-party import of `src` is a runtime dependency.
- **Behavior changes:** none for the application. To prepare a development environment, `requirements-dev.txt` is installed instead of `requirements.txt`.
- **Files modified:** `requirements.txt`; `requirements-dev.txt`, `requirements-docs.txt`, `requirements-build.txt` (new); `tests/README.md`; `tests/unit/test_requirements.py` (new); the roadmap and this log.
- **Tests run:** `tests/unit/test_requirements.py`, 8 passed. Full suite: Windows 740 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 739 passed, 2 skipped.
- **Pending issues:** the clean environment created only from `requirements.txt` (completion criterion): it downloads the packages and needs the developer's authorization; it can be done once for LUCK-051, LUCK-053 and LUCK-052.
- **Final status:** LUCK-051 IMPLEMENTED.
- **Commit:** `build(deps): split the requirement files by purpose` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-053 — Implemented: unused dependencies removed from the runtime requirements

- **Task:** LUCK-053 (P3), second task of the batch LUCK-051, LUCK-053, LUCK-052, LUCK-040 and LUCK-102.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Sí, autorizo los dos puntos" (remove `regex`, `datetime`, `tqdm`, `PyJWT` and `cryptography`, move `openpyxl` to `requirements-dev.txt`, and create temporary clean environments for the checks).
- **Work description:** per-package analysis of the declared dependencies with no direct import (recorded in the roadmap). Five packages with no use were removed from `requirements.txt`; `openpyxl`, used only by the export tests, moved to `requirements-dev.txt`; `numpy` (required by pandas) and `xlsxwriter` (Excel engine of pandas) stay. Four new tests in `tests/unit/test_requirements.py`.
- **Behavior changes:** none for the application. A new environment no longer installs the five removed packages; `cryptography` and the Zope packages will no longer be packed into the build once it is made from a clean environment.
- **Files modified:** `requirements.txt`; `requirements-dev.txt`; `tests/unit/test_requirements.py`; the roadmap and this log.
- **Tests run:** `tests/unit/test_requirements.py`, 12 passed. Full suite: Windows 744 passed, 1 skipped; Linux (WSL, the change applied as a git patch) 743 passed, 2 skipped.
- **Pending issues:** startup and CSV/XLSX export in a clean environment without the removed packages (completion criterion), to be done once after LUCK-052.
- **Final status:** LUCK-053 IMPLEMENTED.
- **Commit:** `build(deps): remove the unused runtime dependencies` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-052 — Implemented: dependency versions pinned to the tested ones

- **Task:** LUCK-052 (P2), third task of the batch LUCK-051, LUCK-053, LUCK-052, LUCK-040 and LUCK-102.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Sí, empieza el lote en una rama propia"; for the clean environments, "Sí, autorizo los dos puntos".
- **Work description:** every requirement of the four requirement files is pinned with `==` to the version installed in `.venv` (the same versions as in the Linux test environment); nothing was upgraded. New test `testEveryVersionIsPinned`. Then the completion criteria of LUCK-051, LUCK-053 and LUCK-052 were checked once: new virtual environments created only from `requirements.txt` with the base Python 3.13.12 (Windows: in a temporary folder; Linux: WSL Ubuntu 24.04, `/tmp`), removed afterwards.
- **Behavior changes:** none for the application. `pip install -r` installs the tested versions instead of the newest ones.
- **Files modified:** `requirements.txt`, `requirements-dev.txt`, `requirements-docs.txt`, `requirements-build.txt`; `tests/unit/test_requirements.py`; the roadmap and this log.
- **Tests run:**
  - Clean environments from `requirements.txt`: only the pinned packages and their indirect dependencies were installed (none of the packages removed in LUCK-053). LUCK started from the source (`offscreen`, temporary user folder): still running after 25 s, debug log up to "Main workspace window initialized successfully", no ERROR or CRITICAL line; Windows and Linux.
  - Same environments after installing `requirements-dev.txt`: full suite Windows 745 passed, 1 skipped (`tests/export` 17 passed); Linux 744 passed, 2 skipped.
  - `.venv`: `tests/unit/test_requirements.py` passed as part of the suites above.
- **Pending issues:** the indirect dependencies are not pinned and the clean environments got newer ones than `.venv` (`python-dateutil` 4.0.0, `urllib3` 2.8.0, `PyQt6_sip` 13.13.1); all tests passed with them. Proposed to the developer as a new task (lock or constraints file); not registered until confirmed.
- **Final status:** LUCK-052 IMPLEMENTED (all completion criteria met; pending the developer's review of the batch). LUCK-051 and LUCK-053: their pending criteria are now met (recorded in the roadmap); they stay IMPLEMENTED until the same review.
- **Commit:** `build(deps): pin the dependency versions to the tested ones` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-107 — Registered: indirect dependency versions are not pinned

- **Task:** LUCK-107 (new, P3).
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Si", to the proposal of registering a task for the indirect dependencies found in the checks of LUCK-052 (registration only, not implemented in this batch).
- **Work description:** the clean environments of LUCK-052 installed newer indirect dependencies than `.venv` (`python-dateutil` 4.0.0, `urllib3` 2.8.0, `PyQt6_sip` 13.13.1, among others). The new task proposes a constraints file with the tested versions. The dependency chains of section 5 were updated.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals, dependency chains) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** the new task.
- **Final status:** LUCK-107 PENDING.
- **Commit:** `docs(roadmap): register LUCK-107 to pin the indirect dependencies` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-040 — Verified: the update flow works in local execution, packaged execution and on Linux

- **Task:** LUCK-040 (P2), fourth task of the batch LUCK-051, LUCK-053, LUCK-052, LUCK-040 and LUCK-102.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Si", to closing the task by verification without code changes; "Sí, no hay otro LUCK abierto, abre el caso 1", and the developer's confirmation of each case.
- **Work description:** LUCK-034 had already removed `UpdateAndExit`, `downloadUpdate` and `Update.py` (the `cmd /k python` call and the `sys.exit()`). The remaining completion criteria were checked: the updater tests, the certificate bundle in the build, and "Check for updates" by hand in three environments, each with an isolated user folder.
- **Behavior changes:** none (verification only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` and this log.
- **Tests run:**
  - `test_Updater.py` and `test_openReleasePage.py`: 15 passed (Windows). Windows build of the branch: `_internal/certifi/cacert.pem` present.
  - Windows from the source: message "Error connecting to Luck repository", the expected report while AVG inspects HTTPS on the developer's machine (LUCK-073).
  - Windows build in Windows Sandbox with networking (Smart App Control turned off only inside the sandbox, because it blocked the new build twice on the developer's machine, LUCK-105): message that the latest version is in use.
  - Linux (WSL2, WSLg X11) from the source with the batch changes: message that the latest version is in use.
  - In every case LUCK kept running after the message and closed with "Luck ended well".
- **Pending issues:** none for this task. The update check still writes nothing to the debug log (part of LUCK-073).
- **Final status:** LUCK-040 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-040 by checking the update flow` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-102 — Implemented: development guide for Windows and Linux

- **Task:** LUCK-102 (P3), fifth task of the batch LUCK-051, LUCK-053, LUCK-052, LUCK-040 and LUCK-102.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Sí, empieza LUCK-102".
- **Work description:** new `docs/DEVELOPMENT.md` with the steps the `.bat` files of the separate repository covered only for Windows (environment, dependencies, run, Qt Designer, documentation), plus tests, packages and testing an unsigned build in Windows Sandbox, for Windows and Linux. The documentation command uses `-W` and no `sphinx-apidoc`; the environment uses the built-in `venv` and never deletes an existing `.venv`. `README.md` links to it. New `tests/unit/test_developmentGuide.py` (15 tests) checks that the files, links and options named by the guide exist.
- **Behavior changes:** none for the application.
- **Files modified:** `docs/DEVELOPMENT.md` (new); `README.md`; `tests/unit/test_developmentGuide.py` (new); the roadmap and this log.
- **Tests run:** `tests/unit/test_developmentGuide.py`, 15 passed. Full suite: Windows 760 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 759 passed, 2 skipped. `python -m sphinx -W -b html docs/source <scratch folder>` on Windows: no warnings.
- **Pending issues:** following the guide from scratch on Windows and Linux (it downloads packages; needs the developer's authorization) and the developer's review.
- **Final status:** LUCK-102 IMPLEMENTED.
- **Commit:** `docs(dev): add the development guide for Windows and Linux` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-102 — Verified: the development guide followed from scratch on Windows and Linux

- **Task:** LUCK-102 (P3).
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Sí, autorizo las descargas y el plan"; review: "Todo se ve bien, apruebo la guía".
- **Work description:** on each system, a new clone of the branch and a new environment, following `docs/DEVELOPMENT.md` step by step: environment, the four requirement files, tests, documentation, build with the smoke test, and LUCK and Qt Designer opened for the developer. Clones and environments removed afterwards.
- **Behavior changes:** none.
- **Files modified:** the roadmap and this log.
- **Tests run:** Windows: 760 passed, 1 skipped; Sphinx `-W` without warnings; build 398.3 MiB, starts. Linux (WSL): 759 passed, 2 skipped; Sphinx `-W` without warnings; build 590.5 MiB, starts. LUCK and Designer checked by the developer on both systems; both LUCK windows closed with "Luck ended well".
- **Pending issues:** none. On WSL `python3.13` is not on the `PATH` of a non-login shell; the guide already gives `~/.local/bin/python3.13`.
- **Final status:** LUCK-102 VERIFIED.
- **Commit:** `docs(dev): add the development guide for Windows and Linux` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-051 — Verified: requirement files split by purpose (batch review)

- **Task:** LUCK-051.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Ya los revisé todo parece bien", to marking LUCK-051, LUCK-053 and LUCK-052 as verified.
- **Work description:** review by the developer of the four requirement files; the runtime file alone started LUCK in the clean environments recorded in LUCK-052. The guide of LUCK-102, followed from scratch on Windows and Linux, also installed every requirement file without errors.
- **Behavior changes:** none beyond the implementation entry.
- **Files modified:** the roadmap and this log.
- **Tests run:** as recorded in the implementation entries (clean environments: Windows 745 passed, 1 skipped; Linux 744 passed, 2 skipped) and in the verification of LUCK-102.
- **Pending issues:** none for this task. The indirect dependencies are covered by LUCK-107.
- **Final status:** LUCK-051 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-051, LUCK-052 and LUCK-053 after the batch review` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-053 — Verified: unused dependencies removed (batch review)

- **Task:** LUCK-053.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Ya los revisé todo parece bien", to marking LUCK-051, LUCK-053 and LUCK-052 as verified.
- **Work description:** review by the developer of the per-package analysis and the requirement files; without the removed packages LUCK started and the CSV/XLSX export tests passed in the clean environments recorded in LUCK-052. The guide of LUCK-102, followed from scratch on Windows and Linux, also installed every requirement file without errors.
- **Behavior changes:** none beyond the implementation entry.
- **Files modified:** the roadmap and this log.
- **Tests run:** as recorded in the implementation entries (clean environments: Windows 745 passed, 1 skipped; Linux 744 passed, 2 skipped) and in the verification of LUCK-102.
- **Pending issues:** none for this task. The indirect dependencies are covered by LUCK-107.
- **Final status:** LUCK-053 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-051, LUCK-052 and LUCK-053 after the batch review` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-052 — Verified: dependency versions pinned (batch review)

- **Task:** LUCK-052.
- **Branch:** `feat/batch-LUCK-051-053-052-040-102`.
- **Developer authorization:** 2026-12-09: "Ya los revisé todo parece bien", to marking LUCK-051, LUCK-053 and LUCK-052 as verified.
- **Work description:** review by the developer of the pinned versions; the clean installation, startup and CSV/XLSX export tests passed on Windows and Linux. The guide of LUCK-102, followed from scratch on Windows and Linux, also installed every requirement file without errors.
- **Behavior changes:** none beyond the implementation entry.
- **Files modified:** the roadmap and this log.
- **Tests run:** as recorded in the implementation entries (clean environments: Windows 745 passed, 1 skipped; Linux 744 passed, 2 skipped) and in the verification of LUCK-102.
- **Pending issues:** none for this task. The indirect dependencies are covered by LUCK-107.
- **Final status:** LUCK-052 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-051, LUCK-052 and LUCK-053 after the batch review` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-000 — Verified: the test suite gives the same result on Linux

- **Task:** LUCK-000 (P2), first task of the batch LUCK-000, LUCK-073, LUCK-107, LUCK-091 and LUCK-084.
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: "Ahun no tengo diseño para --silent. Sustituyamos por 084 e iniciemos", for the batch LUCK-073, LUCK-000, LUCK-107, LUCK-091 and LUCK-084.
- **Work description:** the last completion criterion (the suite on Linux with the same result) was checked formally: both suites ran on commit `508cb49` with JUnit reports, compared test by test. `tests/README.md`: the outdated known limitations (Linux not validated; `MainWindow` importing `winreg`) were replaced by a description of the platform-dependent skips.
- **Behavior changes:** none.
- **Files modified:** `tests/README.md`; the roadmap and this log.
- **Tests run:** Windows 760 passed, 1 skipped; Linux (WSL2) 759 passed, 2 skipped; the same 761 tests, no failure, no `xfail`; differences only in three platform checks (two `windows_only` tests skipped on Linux, one permissions test skipped on Windows). The real user data folders of Linux were unchanged by the run.
- **Pending issues:** none.
- **Final status:** LUCK-000 VERIFIED.
- **Commit:** `docs(tests): verify the test suite on Linux` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-073 — Implemented and verified: the update check uses the certificate store of the operating system

- **Task:** LUCK-073 (P2), second task of the batch LUCK-000, LUCK-073, LUCK-107, LUCK-091 and LUCK-084.
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: the batch ("Sustituyamos por 084 e iniciemos"); the new dependency "Sí, autorizo 0.10.5"; "Sí, no hay otro LUCK abierto, abre el caso 1"; the confirmation of both manual cases.
- **Work description:** with AVG Web/Mail Shield inspecting HTTPS, `requests` (certifi bundle) rejected the certificate of `api.github.com`. `getLatestRelease` now uses a requests session with `SystemTrustAdapter`, which validates with the certificate store of the operating system through `truststore` (also through a proxy); the rest of the process keeps the default behavior. A failed check is written to the debug log with its reason. `truststore==0.10.5` added to `requirements.txt`. Four new tests.
- **Behavior changes:** behind an antivirus or a proxy that inspects HTTPS with a root certificate installed in the system, "Check for updates" reaches GitHub instead of showing a connection error; a failed check leaves its reason in the debug log.
- **Files modified:** `src/MyPackages/Updater.py`; `requirements.txt`; `tests/unit/test_Updater.py`; the roadmap and this log.
- **Tests run:** `test_Updater.py` 15 passed; full suite Windows 764 passed, 1 skipped; Linux 763 passed, 2 skipped. Real request to GitHub with the new code: `v1.0.1` on Windows (AVG active) and Linux. Manual check by the developer on Windows (AVG active) and Linux: message that the latest version is in use, no warning in the logs, "Luck ended well". Windows build: `truststore` packed; smoke test blocked by Smart App Control (LUCK-105).
- **Pending issues:** none for this task. LUCK-075 (optional automatic check) no longer has a pending dependency.
- **Final status:** LUCK-073 VERIFIED.
- **Commit:** `fix(updater): validate the update check with the certificate store of the system` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-107 — Implemented: the indirect dependencies are pinned in a constraints file

- **Task:** LUCK-107 (P3), third task of the batch LUCK-000, LUCK-073, LUCK-107, LUCK-091 and LUCK-084.
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: the batch, and "Las de mi .venv" for the versions to pin.
- **Work description:** new `constraints.txt` with the 36 indirect dependencies of the declared packages (markers of Windows and Linux) pinned to the versions of `.venv`; `requirements.txt` applies it with `-c`, so every requirement file uses it. `packaging` is declared in `requirements-dev.txt`, because the tests import it. `docs/DEVELOPMENT.md` updated. Three new tests check the constraints file and that every installed indirect dependency is listed.
- **Behavior changes:** none for the application. A new environment installs the tested versions of the indirect dependencies instead of the newest ones.
- **Files modified:** `constraints.txt` (new); `requirements.txt`; `requirements-dev.txt`; `docs/DEVELOPMENT.md`; `tests/unit/test_requirements.py`; `tests/unit/test_developmentGuide.py`; the roadmap and this log.
- **Tests run:** `test_requirements.py` 16 passed; `test_developmentGuide.py` 16 passed; full suite Windows 768 passed, 1 skipped; Linux 767 passed, 2 skipped. `pip install --dry-run -r` of the four files in `.venv`: nothing to install.
- **Pending issues:** the clean installation on Windows and Linux (downloads; needs the developer's authorization). The WSL test environment has newer indirect versions than the constraints.
- **Final status:** LUCK-107 IMPLEMENTED.
- **Commit:** `build(deps): pin the indirect dependencies in a constraints file` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-107 — Verified: clean installations get exactly the pinned versions

- **Task:** LUCK-107 (P3).
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: "1. a. Autorizado" (clean environments, downloads) and "1.b. Autorizado" (align the WSL test environment).
- **Work description:** a new clone of the branch and a new environment from `requirements-dev.txt` on Windows and on Linux (WSL), compared with the requirement and constraint files, then LUCK started from the source and the full suite run there; removed afterwards. The WSL test environment `~/Luck/.venv` was aligned with the constraints.
- **Behavior changes:** none.
- **Files modified:** the roadmap and this log.
- **Tests run:** Windows clean environment: 34 distributions, all but pip at the pinned versions, none unpinned; LUCK started; 768 passed, 1 skipped. Linux clean environment: 32 distributions, all but pip pinned and matching; LUCK started; 767 passed, 2 skipped. WSL `.venv`: 11 of 13 indirect dependencies aligned; `setuptools` and `tzdata` stay newer (not needed there).
- **Pending issues:** none.
- **Final status:** LUCK-107 VERIFIED.
- **Commit:** `build(deps): pin the indirect dependencies in a constraints file` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-091 — Verified: the privacy policy describes DSN access on Windows and Linux

- **Task:** LUCK-091 (P3), fourth task of the batch LUCK-000, LUCK-073, LUCK-107, LUCK-091 and LUCK-084.
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: "Autorizo propuestas de redaccion", for the wording of sections 2, 3 and 4 and the date.
- **Work description:** `PRIVACY-POLICY.md` now says that LUCK reads the DSNs through the ODBC driver manager of the operating system (Windows Registry on Windows, unixODBC `odbc.ini` files on Linux), that credential security depends on the local DSN settings of either system, and that the GitHub version only checks the latest version and opens the release page (no download, since LUCK-034). "Last Updated": December 2026. Three new tests guard the wording.
- **Behavior changes:** none for the application; the published policy text changes.
- **Files modified:** `PRIVACY-POLICY.md`; `tests/unit/test_privacyPolicy.py` (new); the roadmap and this log.
- **Tests run:** `test_privacyPolicy.py` 3 passed (3 failed with the previous text); full suite Windows 771 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 770 passed, 2 skipped.
- **Pending issues:** the Microsoft Store listing may show its own copy of the policy; it is updated outside the repository.
- **Final status:** LUCK-091 VERIFIED.
- **Commit:** `docs(privacy): describe DSN access on Windows and Linux and the current update check` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-108 — Registered: the update check shows a connection error when the repository has no release

- **Task:** LUCK-108 (new, P3).
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: "Si", to registering the problem found while implementing LUCK-073 (registration only).
- **Work description:** with an empty list of releases, `checkForUpdate` raises `UnboundLocalError` from its `else` clause; `startUpdate` catches it with a bare `except:` and shows a false connection error, without logging it.
- **Behavior changes:** none (registration only).
- **Files modified:** `docs/DEVELOPMENT_ROADMAP.md` (new task, totals) and this log.
- **Tests run:** none (registration only).
- **Pending issues:** the new task.
- **Final status:** LUCK-108 PENDING.
- **Commit:** `docs(roadmap): register LUCK-108 for the update check without releases` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-084 — Discarded: the SystemError cannot be reached from LUCK and the proposed fix breaks LUCK-081

- **Task:** LUCK-084 (P3), fifth task of the batch LUCK-000, LUCK-073, LUCK-107, LUCK-091 and LUCK-084.
- **Branch:** `feat/batch-LUCK-000-073-107-091-084`.
- **Developer authorization:** 2026-12-09: "Descartar con prueba", after the investigation.
- **Work description:** the error was reproduced in child processes and the contexts were compared: the `SystemError` only happens with a slot connected directly to `QApplication.lastWindowClosed`, which LUCK never uses; the message is still shown and the application ends. Deferring the message with `QTimer.singleShot(0, …)` was tried and reverted, because it lost the message during the close and left the process alive. Two regression tests were added.
- **Behavior changes:** none (no change to the application code).
- **Files modified:** `tests/gui/test_uncaughtExceptions.py` (2 new tests); the roadmap and this log.
- **Tests run:** `test_uncaughtExceptions.py` 14 passed; the new process test fails with the deferred message. Full suite Windows 773 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 772 passed, 2 skipped.
- **Pending issues:** none.
- **Final status:** LUCK-084 DISCARDED.
- **Commit:** `test(app): cover an error from lastWindowClosed and discard LUCK-084` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-026 — Implemented: copy as filter escapes quotes and non-rectangular selections copy only the selected cells

- **Task:** LUCK-026 (P3), first task of the batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Branch:** `feat/batch-LUCK-026-005-023-024-108`.
- **Developer authorization:** 2026-12-09: "Sí, empieza el lote en una rama propia", for the batch recommended by Claude, which proposed empty cells for the cells that were not selected.
- **Work description:** `copyAsFilter` doubled no single quote, so `O'Brien` gave invalid SQL, and the copy functions crossed every selected row with every selected column, so an L-shaped selection copied cells that were not selected. New `selectedCellMask` (only computed for selections that are not a rectangle), an optional mask in `frameToClipboardText` (unselected cells empty), and `sqlStringLiteral` for the text values of `copyAsFilter`, which now only uses the selected cells of each column.
- **Behavior changes:** copying a selection that is not a rectangle leaves empty the cells that were not selected; "Copy as filter" doubles the single quotes and, with such a selection, only uses the selected values. Rectangular selections copy the same text as before.
- **Files modified:** `src/MyPackages/MyResultTable.py`; `tests/gui/test_ResultTableSelection.py`; `tests/unit/test_clipboardCopy.py`; the roadmap and this log.
- **Tests run:** `test_ResultTableSelection.py` 85 passed (12 of the new tests fail with the previous code); `test_clipboardCopy.py` passed; full suite Windows 795 passed, 1 skipped; Linux (WSL) 794 passed, 2 skipped.
- **Pending issues:** the developer's confirmation of the behavior for non-rectangular selections and a manual check of the copies.
- **Final status:** LUCK-026 IMPLEMENTED.
- **Commit:** `fix(results): copy only the selected cells and escape quotes in copy as filter` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-005 — Implemented: silenced exceptions now log or tell the user

- **Task:** LUCK-005 (P3), second task of the batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Branch:** `feat/batch-LUCK-026-005-023-024-108`.
- **Developer authorization:** 2026-12-09: the batch ("Sí, empieza el lote en una rama propia"); the inventory and plan below, "Apruebo el plan tal cual".
- **Inventory (25 `except` blocks of `src` that neither logged, raised, used the exception nor told the user; `ast` scan):**

  | Block | Caught | Decision |
  |---|---|---|
  | `AsynTree.downloadTree` (tables of a database) | `Exception` | Log |
  | `AsynTree.downloadTree` (table statistics) | `Exception` | Justified: the statistics query is no longer run |
  | `MyParamsManager.actionPaste` | `json.JSONDecodeError` | Justified: no JSON in the clipboard (LUCK-024) |
  | `MyResultTable.headerMenuH` | `TypeError` | Justified: `disconnect()` without a connection |
  | `MyResultTable.filterNumColumn` (×2) | `ValueError` | Justified: `showInvalidNumber` tells the user |
  | `MyTreeView.showMenu` (×2) | `TypeError` | Justified: `disconnect()` without a connection |
  | `UploadDBWidget` (×3) | bare | Justified: disabled feature (LUCK-019) |
  | `create_menus.createPMenu` | bare | Log |
  | `execute_methods.toFile_save`, `toFile_excelError` | `PermissionError` | Justified: saved in Downloads, the user is told |
  | `execute_methods.toFile` (open the quick export) | `Exception` | Log and tell the user |
  | `execute_methods.getFullUsername` | `KeyError` | Justified: default name |
  | `file_methods.writeAtomically` | `FileNotFoundError` | Justified: a new file |
  | `plain_text_edit_methods.changeSpacePerTab`, `goToLineBlock` | bare | `ValueError` and tell the user |
  | `plain_text_edit_methods.newScriptTab` | `json.JSONDecodeError` | Log |
  | `results_table_methods.changeFetch` | bare | `ValueError` and tell the user |
  | `tabs_methods.savingChanges` ("Save as") | bare | Log and tell the user |
  | `tabs_methods.unsavedChanges` | `Exception` | Log |
  | `window_methods.prepareFramework` | `Exception` | Log |
  | `window_methods.startUpdate` | bare | Left to LUCK-108 |

  `runSilent` (`Luck.py`) prints its message to the console and is not silent. The `runAssist` block of the evidence no longer exists (LUCK-031).
- **Work description:** the decisions of the table were applied: `logging.warning` with the exception type and message, `showSaveError` (the existing message of "Save", now shared with "Save as"), `showOpenExportError` with the new text `open-file.file-error`, and `warnInvalidNumber` with the new texts `status-bar.invalid-integer` and `status-bar.goto-invalid` (English and Spanish). A cancelled number dialog does nothing. `toFile` also treats a non-zero exit code of `open`/`xdg-open` as a failure. A new test keeps the inventory: a new silent block fails it unless it is justified there.
- **Behavior changes:** a failed "Save as", an exported file that cannot be opened and an invalid number in the fetch limit, spaces per tab or "Go to" now show a message; the other cases only add a warning to the debug log.
- **Files modified:** `src/MyPackages/AsynTree.py`; `src/MyPackages/utils/create_menus.py`, `execute_methods.py`, `plain_text_edit_methods.py`, `results_table_methods.py`, `tabs_methods.py`, `window_methods.py`; `src/resources/i18n/en-US.yaml`, `es-CO.yaml`; `tests/unit/test_silencedExceptions.py` (new); `tests/sql/test_AsynTree.py`; the roadmap and this log.
- **Tests run:** `test_silencedExceptions.py` 20 passed and the new `test_AsynTree.py` test passed (20 of the new tests fail or error with the previous code); full suite Windows 816 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 815 passed, 2 skipped. The log lines of `createPMenu` and `newScriptTab` have no test of their own.
- **Pending issues:** manual check of the new messages (an invalid value in "Go to", the fetch limit and spaces per tab; a failed "Save as").
- **Final status:** LUCK-005 IMPLEMENTED.
- **Commit:** `fix(app): log or report the exceptions that were silenced` (batch of five tasks; commits per task authorized for batches).

## 2026-12-09 — LUCK-023 — Implemented: syntax highlighting of bold parentheses, special words and multi-line comments

- **Task:** LUCK-023 (P3), third task of the batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Branch:** `feat/batch-LUCK-026-005-023-024-108`.
- **Developer authorization:** 2026-12-09, the batch ("Sí, empieza el lote en una rama propia").
- **Work description:**
  - `getParenFormat`: removed the assignment that overwrote `bold` with the error color; balanced parentheses follow the `parenthesis` bold setting (`false` in every bundled profile, so they are no longer bold).
  - `updateSettings`: each word of the syntax lists goes through the new `wordPattern` (escaped with `QRegularExpression.escape`; word boundaries only next to letters, digits or `_`).
  - `config_syntax_list.yaml`: `ROW_NUMBER()` → `ROW_NUMBER`. Before, `()` was an empty group of the pattern and only `ROW_NUMBER` was colored; written literally after the escaping it would only match `ROW_NUMBER()` and would paint its parentheses with the word color. The file is replaced on a version change (LUCK-037).
  - Multi-line `/* */` comments: the rule `Coment2I` (`/\*.*`) is replaced by `Coment2`, kept in the same place of the rule order (after the line comments, before the `--#` blocks), computed by the new `blockCommentRanges` with the block state (1 inside a comment). A `/*` in quotes or after `--` does not open a comment, as in `iterSqlSegments`; that function is not imported because `execute_methods` imports `MyPlainTextEdit`, which imports the highlighter.
- **Behavior changes:** parentheses are no longer bold with the bundled profiles; the lines between `/*` and `*/` are colored as a comment; the code after `*/` on the same line keeps its colors.
- **Known limitation (unchanged):** the `--` rule still colors to the end of the line when `--` appears inside a `/* */` comment that closes later on that line.
- **Files modified:** `src/MyPackages/MySyntaxHighlighter.py`; `src/resources/settings/config_syntax_list.yaml`; `tests/gui/test_syntaxHighlighter.py` (new); the roadmap and this log.
- **Tests run:** `test_syntaxHighlighter.py` 19 passed (15 fail with the previous code); full suite Windows 835 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 834 passed, 2 skipped.
- **Pending issues:** the manual test of the completion criteria (profiles with and without bold, a word with special characters, a multi-line comment).
- **Final status:** LUCK-023 IMPLEMENTED.
- **Commit:** `fix(editor): correct parenthesis bold, escape list words and color multi-line comments` (batch of five tasks).

## 2026-12-09 — LUCK-024 — Verified: parameter paste ignores non-objects and the menu shows "Save"

- **Task:** LUCK-024 (P3), fourth task of the batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Branch:** `feat/batch-LUCK-026-005-023-024-108`.
- **Developer authorization:** 2026-12-09, the batch ("Sí, empieza el lote en una rama propia"); decision on "Save": show it in the menu.
- **Work description:**
  - `MyParamsManager.actionPaste`: JSON that is not an object is ignored, as text that is not JSON already was; before, `[1,2]` raised `TypeError`.
  - `MyParamsManager.createMenu`: "Save" (already created and connected) is added before "Save as".
  - i18n: `tab-paramsManager.save-ass` had the same text as `save`; it is now "Save parameters as" (`en-US`) and "Guardar parámetros como" (`es-CO`).
- **Behavior changes:** the parameter menu has a "Save" entry; the existing entry reads "Save parameters as".
- **Files modified:** `src/MyPackages/MyParamsManager.py`; `src/resources/i18n/en-US.yaml`, `es-CO.yaml`; `tests/gui/test_paramsManagerMenu.py` (new); the roadmap and this log.
- **Tests run:** `test_paramsManagerMenu.py` 10 passed (8 fail with the previous code); full suite Windows 845 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 844 passed, 2 skipped.
- **Final status:** LUCK-024 VERIFIED (its two completion criteria are covered by the tests run).
- **Commit:** `fix(params): ignore pasted JSON that is not an object and show Save in the menu` (batch of five tasks).

## 2026-12-09 — LUCK-108 — Verified: a repository without releases is reported as the latest version

- **Task:** LUCK-108 (P3), fifth task of the batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Branch:** `feat/batch-LUCK-026-005-023-024-108`.
- **Developer authorization:** 2026-12-09, the batch ("Sí, empieza el lote en una rama propia"); decision: show "you use the latest version" and log the reason.
- **Work description:**
  - `Updater.checkForUpdate`: an empty list of releases returns `None` (before, `UnboundLocalError` in the `else` clause) and is logged at INFO level.
  - `window_methods.startUpdate`: `except Exception` with a warning in the debug log instead of the bare `except:`; `None` is treated as "no newer version".
  - `tests/unit/test_silencedExceptions.py`: the `startUpdate` entry of the inventory of justified silent blocks is removed.
- **Behavior changes:** without published releases, "Check for updates" shows "You are using the latest version" instead of "Error connecting to Luck repository"; an unexpected error of the check now leaves its reason in the debug log.
- **Files modified:** `src/MyPackages/Updater.py`; `src/MyPackages/utils/window_methods.py`; `tests/unit/test_Updater.py`; `tests/unit/test_silencedExceptions.py`; the roadmap and this log.
- **Tests run:** `test_Updater.py` 18 passed (the 4 new tests fail with the previous code, the first with `UnboundLocalError`); full suite Windows 849 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 848 passed, 2 skipped.
- **Final status:** LUCK-108 VERIFIED (its completion criteria are tests, run).
- **Commit:** `fix(update): report a repository without releases as the latest version` (batch of five tasks).

## 2026-12-09 — LUCK-026 — Verified: manual check of the copies

- **Task:** LUCK-026 (P3), batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Environment:** Windows, LUCK run with `.venv` from the branch `feat/batch-LUCK-026-005-023-024-108` and an isolated user folder (`LOCALAPPDATA`); test data only.
- **Check:** on the result of a `SELECT` of literal values run on the test DSN (`dsn_impala`, test-only VM; nothing written): an L-shaped selection copied with "Copy value" and "Copy value with header" leaves the cells that were not selected empty; "Copy as filter" gives `name IN ('O''Brien', 'Luck', 'Wolf')` and `AND n = 3` on its own line, and `name = 'O''Brien'` for one cell; a rectangle is copied whole as before. The developer confirmed the behavior ("El caso 1 funcionó").
- **Final status:** LUCK-026 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-026, LUCK-005 and LUCK-023 after the manual checks`.

## 2026-12-09 — LUCK-005 — Verified: manual check of the new messages

- **Task:** LUCK-005 (P3), batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Environment:** Windows, LUCK run with `.venv` from the branch `feat/batch-LUCK-026-005-023-024-108` and an isolated user folder (`LOCALAPPDATA`); test data only.
- **Check:** invalid values in "Set spaces per tab", "Set result limiter" and "Go to line, block" show the new warnings and change nothing; cancelling does nothing; valid values apply without a warning. "Save as" over a read-only file shows the error message, and the debug log of the isolated folder has `Unable to save the script …: PermissionError: [Errno 13] Permission denied`. Confirmed by the developer ("El caso 2 funcionó").
- **Final status:** LUCK-005 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-026, LUCK-005 and LUCK-023 after the manual checks`.

## 2026-12-09 — LUCK-023 — Verified: manual test of the syntax highlighting

- **Task:** LUCK-023 (P3), batch LUCK-026, LUCK-005, LUCK-023, LUCK-024 and LUCK-108.
- **Environment:** Windows, LUCK run with `.venv` from the branch `feat/batch-LUCK-026-005-023-024-108` and an isolated user folder (`LOCALAPPDATA`); test data only.
- **Check:** a test script with the four cases of the completion criteria, with the bundled "Gris oscuro" profile (parentheses without bold) and with a temporary copy of `src` outside the repository whose profile sets the parenthesis bold to `true` (parentheses in bold). The words `A+B` and `C.*` were added only to the syntax list of the isolated folder. Results in the roadmap entry. Confirmed by the developer ("La primera parte funcionó"; "La segunda parte funcionó, los paréntesis salen en negrita").
- **Final status:** LUCK-023 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-026, LUCK-005 and LUCK-023 after the manual checks`.

## 2026-12-09 — LUCK-046 — Implemented: the tray icon is only shown on desktops with a tray

- **Task:** LUCK-046 (P2), first task of the batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Branch:** `feat/batch-LUCK-046-045-017-025-071`.
- **Developer authorization:** 2026-12-09 ("Sí, empieza el lote en una rama propia").
- **Work description:** `MainWindow.__init__` shows the tray icon only when `QSystemTrayIcon.isSystemTrayAvailable()` is true and logs at INFO level when there is no tray. The icon object and its menu are still created, so the rest of the code (`updateTrayIcon`, the close) is unchanged.
- **Probe:** `isSystemTrayAvailable()` is `True` on Windows and `False` on WSLg; on WSLg the D-Bus error comes from `show()` only.
- **Files modified:** `src/MyPackages/MainWindow.py`; `tests/gui/test_systemTray.py` (new); the roadmap and this log.
- **Tests run:** `test_systemTray.py` 3 passed (2 fail with the previous code); full suite Windows 852 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 851 passed, 2 skipped. LUCK run on WSLg for 15 s with the change: no `QDBusTrayIcon` error, the INFO line in the debug log.
- **Pending issues:** manual check on Windows that the tray icon and its menu are shown as before.
- **Final status:** LUCK-046 IMPLEMENTED.
- **Commit:** `fix(tray): show the tray icon only on desktops that have a system tray` (batch of five tasks).

## 2026-12-09 — LUCK-045 — Implemented: the system moves and resizes the frameless windows on Wayland

- **Task:** LUCK-045 (P2), second task of the batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Branch:** `feat/batch-LUCK-046-045-017-025-071`.
- **Developer authorization:** 2026-12-09 ("Sí, empieza el lote en una rama propia").
- **Work description:** new `usesSystemWindowMoves`, `startSystemMove` and `startSystemResize` in `MyTitleBar.py`, used by the title bar drag, the edge press of the main window (`systemResizeEdges` in `window_methods.py`) and the tooltip drag. On Wayland they hand the move or resize to the compositor (`QWindow.startSystemMove` / `startSystemResize`); elsewhere, or when the system refuses, the previous manual `move()` / `setGeometry()` code runs.
- **Technical decision:** the system move is limited to Wayland, where the manual code cannot work, so that the behavior on Windows and X11 stays exactly as it was (for example the geometry saved when the mouse is released, which a system move would not deliver).
- **Files modified:** `src/MyPackages/MyTitleBar.py`, `MyTooltip.py`; `src/MyPackages/utils/window_methods.py`; `tests/gui/test_systemWindowMoves.py` (new); the roadmap and this log.
- **Tests run:** `test_systemWindowMoves.py` 21 passed; full suite Windows 873 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 872 passed, 2 skipped.
- **Pending issues:** manual checks of moving and resizing on Windows, Linux X11 and Linux Wayland (WSLg; a full GNOME or KDE desktop is not available).
- **Final status:** LUCK-045 IMPLEMENTED.
- **Commit:** `fix(window): let the system move and resize the frameless windows on Wayland` (batch of five tasks).

## 2026-12-10 — LUCK-017 — Verified: the dead native event code of the title bar is removed

- **Task:** LUCK-017 (P3), third task of the batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Branch:** `feat/batch-LUCK-046-045-017-025-071`.
- **Developer authorization:** 2026-12-09, the batch; decision on 2026-12-10: remove the dead code.
- **Work description:** `MyTitleBar.nativeEvent` (could never run: Qt does not call it for a child widget without a native window, and it compared `bytes` with a `str`) and `MyTitleBar.event` (only called the base class) removed, with their docstring lines and the unused `QEvent` import. Nothing visible changes: dragging, double-click and the system menu are done by the Qt handlers of the bar.
- **Files modified:** `src/MyPackages/MyTitleBar.py`; `tests/gui/test_titleBarActions.py` (new); the roadmap and this log.
- **Tests run:** `test_titleBarActions.py` 5 passed; full suite Windows 878 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 877 passed, 2 skipped.
- **Final status:** LUCK-017 VERIFIED (decision recorded; the manual test only applied if the code were completed).
- **Commit:** `refactor(titlebar): remove the native event handlers that could never run` (batch of five tasks).

## 2026-12-10 — LUCK-025 — Verified: databases without tables, refreshed table lists and the tree search

- **Task:** LUCK-025 (P3), fourth task of the batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Branch:** `feat/batch-LUCK-046-045-017-025-071`.
- **Developer authorization:** 2026-12-09 ("Sí, empieza el lote en una rama propia").
- **Work description:**
  - `MyTreeView.isDatabaseItem` (new): a database is an item of the first level. `showMenu` and Ctrl+C use it, so a database without tables offers "Refresh".
  - `endUpdateTables`: the table list of the refreshed database is replaced (deleted tables disappear); a failure keeps the previous list.
  - `saveState` / `restoreState`: the expansion is stored by database name, not by indexes of the filtered model.
  - `filterTree('')`: the filter is now removed when the search is cleared. Found while implementing: before, the tree kept showing only the items that matched the last text; recorded in the roadmap entry.
- **Files modified:** `src/MyPackages/MyTreeView.py`; `tests/gui/test_treeViewDatabases.py` (new); the roadmap and this log.
- **Tests run:** `test_treeViewDatabases.py` 12 passed (7 fail with the previous code); full suite Windows 890 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 889 passed, 2 skipped.
- **Final status:** LUCK-025 VERIFIED (its completion criteria are tests, run).
- **Commit:** `fix(tree): tell databases by level, replace refreshed tables and clear the search filter` (batch of five tasks).

## 2026-12-10 — LUCK-071 — Implemented: table assistants in the context menu of the tree

- **Task:** LUCK-071 (P3), fifth task of the batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Branch:** `feat/batch-LUCK-046-045-017-025-071`.
- **Developer authorization:** 2026-12-09, the batch; 2026-12-10: the list of assistants is confirmed. Change of requirement found in the manual check on Windows: the results go to the result table of the ecosystem tab ("deberia mostrarse en la tabla de resultados de ecosystem"); then: remove the warning while a query runs and cut the rows to the fetch limit.
- **Work description:**
  - `MyTreeView`: `treeAssistants`, "Assistant" submenu of the table menu (`fillAssistMenu`), and `runAssistOnTable` / `endAssistOnTable`, which run the assistant in the metadata worker like the DESCRIBE of a clicked table and show the answer in the ecosystem result table, cut to the fetch limit. "Count by ingestion" runs in two steps (DESCRIBE, then count); "Copy columns" copies the names and shows the DESCRIBE.
  - `MyTreeView.ingestionCountQuery` (new module function): the query of "Count by ingestion", shared with `execute_methods.finishAssist`.
  - i18n: new `tab-eco.tree.no-ingestion` in `en-US` and `es-CO`.
  - First implementation replaced before the commit: the assistant queries went to `runQueries` (the last active script tab) and a warning was shown while a query was running; the developer saw the results in the script tab during the manual check and asked for the ecosystem table. `runTreeAssist`, `startAssist` and the text `tab-eco.tree.assist-busy` were removed and `runAssist`, `MainWindow` and `tests/gui/test_asyncMetadata.py` are as before the task.
- **Technical decision:** `treeAssistants` and `ingestionCountQuery` live in `MyTreeView.py` and `execute_methods` imports them; the other way round would import `execute_methods` (which imports the package widgets) from a widget module.
- **Files modified:** `src/MyPackages/MyTreeView.py`; `src/MyPackages/utils/execute_methods.py`; `src/resources/i18n/en-US.yaml`, `es-CO.yaml`; `tests/gui/test_treeAssistants.py` (new); the roadmap and this log.
- **Tests run:** `test_treeAssistants.py` 20 passed; full suite Windows 910 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 909 passed, 2 skipped.
- **Pending issues:** manual check with `dsn_impala` on Windows and Linux.
- **Final status:** LUCK-071 IMPLEMENTED.
- **Commit:** `feat(tree): offer the table assistants in the context menu of a table` (batch of five tasks).

## 2026-12-10 — LUCK-046 — Verified: tray icon on Windows and no tray on Linux

- **Task:** LUCK-046 (P2), batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-046-045-017-025-071` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only.
- **Check:** Windows: the tray icon and its menu are shown as before. Linux (WSLg, Wayland and X11): no icon and no `QDBusTrayIcon` error; the debug log has "The desktop has no system tray". Confirmed by the developer ("El caso 1 funcionó").
- **Final status:** LUCK-046 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-046, LUCK-045 and LUCK-071 after the manual checks`.

## 2026-12-10 — LUCK-045 — Verified: moving and resizing on Windows, Wayland and X11

- **Task:** LUCK-045 (P2), batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-046-045-017-025-071` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only.
- **Check:** Windows: unchanged (move, resize, double-click, system menu, cell content window). Linux Wayland (WSLg): the window and the cell content window can now be moved, and resized from every edge. Linux X11 (WSLg, `QT_QPA_PLATFORM=xcb`): unchanged. Results per environment in the roadmap entry. Confirmed by the developer ("El caso 1 funcionó", "El caso 2 funcionó", "El caso 3 funcionó"). On Wayland Qt printed "Creating a popup with a parent … which does not match the current topmost grabbing popup" when a submenu was opened; it is a Qt Wayland warning about nested menus and nothing failed.
- **Final status:** LUCK-045 VERIFIED (a full GNOME or KDE desktop was not available).
- **Commit:** `docs(roadmap): verify LUCK-046, LUCK-045 and LUCK-071 after the manual checks`.

## 2026-12-10 — LUCK-071 — Verified: table assistants of the tree with `dsn_impala`

- **Task:** LUCK-071 (P3), batch LUCK-046, LUCK-045, LUCK-017, LUCK-025 and LUCK-071.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-046-045-017-025-071` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only.
- **Check:** with `dsn_impala` (test-only VM), on Windows and on Linux (WSLg): the table menu of the tree shows the six assistants; their results appear in the result table of the ecosystem tab, also while a query runs in the editor. The first manual check on Windows found that the results went to the last active script tab; after the change of requirement recorded in the roadmap the check was repeated and passed. Confirmed by the developer ("El caso 1 funcionó", "El caso 2 funcionó").
- **Final status:** LUCK-071 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-046, LUCK-045 and LUCK-071 after the manual checks`.

## 2026-12-10 — LUCK-082 — Implemented: abandon a running query and keep working with a new connection

- **Task:** LUCK-082 (P3), first task of the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, the batch ("Sí, empieza el lote en una rama propia"); the action is in the SQL menu and the tray menu, and a confirmation is asked first.
- **Work description:**
  - "Abandon query" (SQL menu and tray menu, enabled only while a query runs) asks for confirmation and detaches the running executor: it keeps running in the background without changing the window, its tasks are shown as failed, and a new executor and a new connection take its place. Its connections are closed when it ends.
  - Signals of the abandoned executor already queued are ignored by `endAsyncExecute` and `reportData`.
  - The close does not wait for an abandoned query still running.
  - Details in the roadmap entry.
- **Technical decision:** the abandoned `QThread` is never destroyed while it runs: it is kept in `abandonedExecutions` until `QThread.finished`, and at the close LUCK ends with `exitWithoutWaiting` (LUCK-014) instead of waiting for it.
- **Files modified:** `src/MyPackages/AsyncExecute.py`, `MainWindow.py`; `src/MyPackages/utils/execute_methods.py`, `create_menus.py`, `window_methods.py`; `src/resources/i18n/en-US.yaml`, `es-CO.yaml`; `tests/gui/test_abandonQuery.py` (new); `tests/gui/test_closeThreads.py`, `test_restartApp.py`, `test_systemTray.py`; `tests/sql/test_connectionLifecycle.py`; `tests/unit/test_silencedExceptions.py`; the roadmap and this log.
- **Tests run:** `test_abandonQuery.py` 9 passed (three runs); `test_closeThreads.py` 16 passed; full suite Windows 921 passed, 1 skipped; Linux (WSL, the changes applied as a git patch) 920 passed, 2 skipped.
- **Pending issues:** manual check with a long query on `dsn_impala` on Windows and Linux.
- **Final status:** LUCK-082 IMPLEMENTED.
- **Commit:** `feat(sql): abandon a running query and keep working with a new connection` (batch of five tasks).

## 2026-12-10 — LUCK-088 — Implemented: debug log limits set by the user and by an administrator

- **Task:** LUCK-088 (P3), second task of the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, the batch; decisions: a policy file in a system folder (`%ProgramData%\Luck\policy.yaml`, `/etc/luck/policy.yaml`), the settings `log-max-mb` and `log-backup-count` with the proposed defaults and ranges, and no change in the settings window.
- **Work description:**
  - New `AdminPolicy` module: reads the administrator's policy (`locked` and `defaults` sections) and resolves a whole-number setting from the policy, the user's settings and the built-in value.
  - `Luck.setupLogging` reads `config_app.yaml` of the user before the log exists and creates the rotating handler with the resolved limits. It then logs the problems found and the values in effect.
  - New settings in the distributed `config_app.yaml`, and documentation in `docs/DEVELOPMENT.md`.
- **Technical decision:**
  - `log-backup-count` starts at 1, not 0 as proposed. With no older files, `RotatingFileHandler` never rotates, so the log would grow without limit again (LUCK-038).
  - Nothing is logged before `logging.basicConfig`, which would otherwise install a console handler instead of the file.
- **Files modified:**
  - `src/MyPackages/AdminPolicy.py` (new);
  - `src/Luck.py`;
  - `src/resources/settings/config_app.yaml`;
  - `docs/DEVELOPMENT.md`;
  - `tests/unit/test_adminPolicy.py` (new);
  - `tests/unit/test_silencedExceptions.py` (the two `FileNotFoundError` blocks of "no policy" and "first start" are justified);
  - the roadmap and this log.
- **Tests run:**
  - `test_adminPolicy.py` and `test_logRotation.py`: 30 passed.
  - Full suite, Windows: 946 passed, 1 skipped.
  - Full suite, Linux (WSL, the changes applied as a git patch): 945 passed, 2 skipped.
- **Pending issues:** manual check on Windows and Linux. The MSIX check depends on a signed package, which is on hold with LUCK-105.
- **Final status:** LUCK-088 IMPLEMENTED.
- **Commit:** `feat(log): let the user and an administrator set the debug log limits` (batch of five tasks).

## 2026-12-10 — LUCK-075 — Implemented: optional automatic update check at start

- **Task:** LUCK-075 (P3), third task of the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, the batch. The administrator can set or lock the setting with the policy file of LUCK-088.
- **Work description:**
  - New setting `update-check-days`, 0 (disabled) by default.
  - At start, outside the MSIX version, LUCK checks for a newer version at most once every that many days. The check runs in a helper thread and only tells the user when a newer version exists; a failure is only logged.
  - The administrator's policy can lock the setting or give it a default.
  - The "newer version" message of `startUpdate` moved to `askOpenReleasePage`, shared by both checks.
- **Technical decision:**
  - The date of the last check is stored before the request, so an unreachable server does not cause a request at every start.
  - A daemon thread and a Qt signal are used instead of a `QThread`, so the close never waits for the request (as in LUCK-083).
- **Files modified:**
  - `src/MyPackages/utils/window_methods.py`, `MainWindow.py`, `MySplashScreen.py`;
  - `src/resources/settings/config_app.yaml`;
  - `docs/DEVELOPMENT.md`;
  - `tests/unit/test_automaticUpdateCheck.py` (new);
  - `tests/unit/test_silencedExceptions.py` (an unreadable date makes the check due);
  - the roadmap and this log.
- **Tests run:**
  - `test_automaticUpdateCheck.py` together with the update, release page and restored settings tests: 73 passed.
  - Full suite, Windows: 967 passed, 1 skipped.
  - Full suite, Linux (WSL, the changes applied as a git patch): 966 passed, 2 skipped.
- **Pending issues:** manual check on Windows and Linux.
- **Final status:** LUCK-075 IMPLEMENTED.
- **Commit:** `feat(update): add an optional automatic update check at start` (batch of five tasks).

## 2026-12-10 — LUCK-002 — Implemented: explicit tab keys with `objectName()`

- **Task:** LUCK-002 (P3), fourth task of the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, the batch.
- **Work description:**
  - Each script tab and its editor get an object name of their own (`scriptTab<n>`, `scriptEditor<n>`), and the ecosystem tab is named `ecosystemTab`.
  - The 25 places that used the uncalled `objectName` method as the key of `tabInfo` or `dict_MySearchWidget` now call `objectName()`.
  - The tests that used the method as a key were updated.
- **Technical decision:** the counter `num_Stab`, which only grows, gives the names, so the key of a closed tab is never given to a new one.
- **Files modified:**
  - `src/MyPackages/MainWindow.py`, `MyParamsManager.py`, `SessionHandler.py`;
  - `src/MyPackages/utils/ecosystem_methods.py`, `execute_methods.py`, `plain_text_edit_methods.py`, `tabs_methods.py`, `window_methods.py`;
  - `tests/gui/test_tabKeys.py` (new);
  - `tests/gui/test_instanceState.py`, `test_newScriptTab.py`, `test_paramsManagerMenu.py`, `test_replaceAll.py`, `test_unsavedTabMark.py`;
  - `tests/unit/test_SessionHandler.py`;
  - the roadmap and this log.
- **Tests run:**
  - `test_tabKeys.py`: 5 passed.
  - The updated tests: 76 passed.
  - Full suite, Windows: 972 passed, 1 skipped.
  - Full suite, Linux (WSL, the changes applied as a git patch): 971 passed, 2 skipped.
- **Pending issues:** manual check of the tabs, search, close with warning, saving and session restore.
- **Final status:** LUCK-002 IMPLEMENTED.
- **Commit:** `refactor(tabs): give each tab an explicit key and call objectName()` (batch of five tasks).

## 2026-12-10 — LUCK-003 — Implemented: pieces without a feature hidden or removed

- **Task:** LUCK-003 (P3), fifth task of the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, the batch, and a decision per piece.
- **Decision per piece:**
  - `bt_export` and `bt_unlink` (title bar, connected to `print`): hidden and not connected; their code is kept and their features are the new task LUCK-109 ("Ocultar + tarea").
  - AI (`ai_methods.py` empty, AI menu with two actions not connected, `bt_ai` disabled): the button is hidden; the menu and the module are kept ("Ocultar el botón").
  - `SQLAnalyzer.py` (empty, import commented out): removed with its references ("Borrar el archivo").
  - `disguisiFrame` (empty, called twice): removed with its binding and calls; `disguiseFrame` is not changed ("Borrar la función").
- **New task:** LUCK-109 (P3, Incomplete feature), the features of the export and unlink buttons.
- **Files modified:**
  - `src/MyPackages/MyTitleBar.py`, `MainWindow.py`, `__init__.py`;
  - `src/MyPackages/utils/window_methods.py`;
  - `src/MyPackages/SQLAnalyzer.py` (removed);
  - `docs/source/src.MyPackages.rst`;
  - `tests/gui/test_placeholders.py` (new);
  - the roadmap and this log.
- **Tests run:**
  - `test_placeholders.py`: 5 passed.
  - Full suite, Windows: 977 passed, 1 skipped.
  - Full suite, Linux (WSL, the changes applied as a git patch): 976 passed, 2 skipped.
- **Pending issues:** manual start of LUCK to check the title bar.
- **Final status:** LUCK-003 IMPLEMENTED.
- **Commit:** `refactor(ui): hide or remove the pieces that have no feature` (batch of five tasks).

## 2026-12-10 — LUCK-110 — Registered and implemented: the windows with the content of a cell stay in memory

- **Task:** LUCK-110 (P2, new), added to the batch LUCK-082, LUCK-088, LUCK-075, LUCK-002 and LUCK-003.
- **Branch:** `feat/batch-LUCK-082-088-075-002-003`.
- **Developer authorization:** 2026-12-10, "Sí, registra LUCK-110 y arréglala en este lote".
- **How it was found:** the developer asked for 50 abandons in a row to watch the memory (LUCK-082). A diagnostic script, not in the repository, ran the real MainWindow against `dsn_impala`.
  - Each abandon kept about 1.4 MB.
  - Control runs showed that the cause was not the abandon, the driver or the connections: 50 queries that fail with a SQL error kept the same amount and left 50 live error windows.
- **Problem:** every window opened by `MyResultTable.showCellInfo` (the error of a failed query, or the content of a double-clicked cell) was only hidden when it closed, and stayed in memory until LUCK ended.
- **Work description:**
  - `MyTooltip` is destroyed when it closes (`WA_DeleteOnClose`), and stops its timers in `closeEvent`.
  - `showCellInfo` closes the previous window before opening a new one, unless the user pinned it.
- **Technical decision:** a pinned window is kept, as before. An unpinned window is replaced by the new one instead of piling up.
- **Files modified:**
  - `src/MyPackages/MyTooltip.py`, `MyResultTable.py`;
  - `tests/gui/test_cellWindows.py` (new);
  - the roadmap and this log.
- **Tests run:**
  - `test_cellWindows.py`: 4 passed; the 4 fail without the change.
  - With `test_MyTooltip.py` and `test_ResultTableCellMenu.py`: 21 passed.
  - Full suite, Windows: 981 passed, 1 skipped.
  - Full suite, Linux (WSL, the changes applied as a git patch): 980 passed, 2 skipped.
  - Diagnostic script, 50 cycles each:
    - failed queries: at most 2 live windows, about 0.1 MB per cycle, before 1.4 MB;
    - abandons: 1 live window, about 0.15 MB per cycle, before 1.4 MB.
- **Pending issues:** manual check of the error window, the double click on a cell and the pinned window on Windows and Linux.
- **Final status:** LUCK-110 IMPLEMENTED.
- **Commit:** `fix(results): destroy the cell content windows when they close` (batch).

## 2026-12-10 — LUCK-082 — Verified: abandon a running query on Windows and Linux

- **Task:** LUCK-082, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** cases 1 (Windows) and 2 (Linux, WSLg) with `select sleep(30000)`. The confirmation ("No" keeps the query), the abandoned task, the new connection, a new query, the close of the old connection when the abandoned query ended and the close of LUCK with an abandoned query running behaved as expected. Confirmed by the developer ("El caso 1 funcionó", "El caso 2 funcionó"). At the developer's request, 50 abandons in a row were measured with a diagnostic script; the memory kept by each abandon came from the cell windows, registered and fixed as LUCK-110.
- **Final status:** LUCK-082 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-088 — Checked on Windows (local run) and Linux; MSIX pending

- **Task:** LUCK-088, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** case 3 (Windows) with a test policy in `%ProgramData%\Luck\policy.yaml` (written with a UTF-8 BOM, removed afterwards) and case 5 (Linux) with `/etc/luck/policy.yaml` (created and removed by the developer). With `log-max-mb: 1` and `log-backup-count: 2` in the user's settings, `locked: log-backup-count: 4` and `defaults: log-max-mb: 2`, the log showed "Debug log limits: 1 MB per file (user), 4 older files (administrator (locked))" on both systems; without a policy, the default values.
- **Final status:** LUCK-088 stays IMPLEMENTED: the MSIX check depends on a signed package (on hold with LUCK-105).
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-075 — Verified: automatic update check on Windows and Linux

- **Task:** LUCK-075, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** cases 3 (Windows) and 5 (Linux), three starts each. First start: one check, no newer version (latest release v1.0.1), date stored. Second start on the same day: no check. Third start with `update-check-days: 0` locked by the policy and the date removed: no check. Help → Update still works. Confirmed by the developer.
- **Final status:** LUCK-075 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-002 — Verified: tab keys on Windows

- **Task:** LUCK-002, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** case 4 (Windows): tabs with their own results and search, saving to a file, the close with warning, a new tab after a close, and the session restore. Confirmed by the developer ("El caso 4 funcionó"); no error in the log.
- **Final status:** LUCK-002 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-003 — Verified: the title bar without the pieces that have no feature

- **Task:** LUCK-003, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** case 4 (Windows): the AI, export and unlink buttons are not shown and the other buttons work as before; LUCK started without errors in every case of the batch, on Windows and Linux. Confirmed by the developer.
- **Final status:** LUCK-003 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-110 — Verified: cell windows on Windows and Linux

- **Task:** LUCK-110, batch LUCK-082, LUCK-088, LUCK-075, LUCK-002, LUCK-003 and LUCK-110.
- **Environment:** LUCK run with `.venv` from the branch `feat/batch-LUCK-082-088-075-002-003` and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, where the batch changes were applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** case 2 (Linux) and case 4 (Windows): repeated errors show a single window, a pinned window stays and closes with its second click, and the window of a double-clicked cell opens and closes as before. Confirmed by the developer.
- **Final status:** LUCK-110 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-082, LUCK-075, LUCK-002, LUCK-003 and LUCK-110 after the manual checks`.

## 2026-12-10 — LUCK-111 — Copy of the results in an independent window

- **Task:** LUCK-111 (new, registered at the developer's request). Single task: not committed.
- **Change:** the export button of the title bar (hidden since LUCK-003) opens a frameless window with the LUCK title bar, a one-line note (also the window title) and a result table with a copy of what the current tab shows. Later queries do not change it. A status table or a tab without results opens nothing and shows a message. The copies are destroyed when they close and close with LUCK.
- **Files:** new `src/MyPackages/ResultCopyWindow.py`; `src/MyPackages/MainWindow.py`, `src/MyPackages/MyTitleBar.py`, `src/MyPackages/utils/window_methods.py`, `src/resources/i18n/en-US.yaml`, `src/resources/i18n/es-CO.yaml`; tests: new `tests/gui/test_resultCopyWindow.py`, `tests/gui/test_placeholders.py` (the export button is now shown and connected), and the fake windows of `tests/gui/test_closeThreads.py`, `tests/gui/test_restartApp.py` and `tests/sql/test_connectionLifecycle.py` (new `resultCopyWindows` attribute).
- **Tests:** `tests/gui/test_resultCopyWindow.py` 7 passed. Full suite: Windows 988 passed, 1 skipped; Linux (WSL, Ubuntu 24.04) 987 passed, 2 skipped.
- **Roadmap:** LUCK-111 added as IMPLEMENTED (manual check on Windows and Linux pending); LUCK-109 notes that the export button is covered by LUCK-111 and the unlink button is still pending.
- **Final status:** LUCK-111 IMPLEMENTED.

## 2026-12-10 — LUCK-111 — Verified: copy of the results on Windows and Linux

- **Task:** LUCK-111. Single task: not committed.
- **Environment:** LUCK run with `.venv` from `dev_1.2.0` with the uncommitted change, and an isolated user folder (`LOCALAPPDATA` on Windows, `XDG_DATA_HOME` on WSLg, Ubuntu 24.04, where the change was applied as a git patch to the clone and removed afterwards); test data only (`dsn_impala`, test-only VM).
- **Check:** copy the results of a query, write a note (window title), run another query in the tab (the copy keeps its results), copy a filtered or sorted tab, move, resize and maximize the copy, sort, filter, copy and double-click in it, the message for a status table, and close LUCK with copies open. Confirmed by the developer on both systems; LUCK ended with exit code 0 and no error in the log.
- **Final status:** LUCK-111 VERIFIED.

## 2026-12-10 — LUCK-112 — Unlinked results in a second window

- **Task:** LUCK-112 (new, registered at the developer's request). Single task: not committed.
- **Change:** the unlink button of the title bar (hidden since LUCK-003) moves the result table of every tab to a second window with the LUCK style, a copy of the tab bar and the rows and columns of the results; the main window keeps only the code. Choosing a tab in either window chooses it in both; new, closed, renamed and moved tabs are followed; the ecosystem tab shows a message. The expand button of the main window, the collapse and close buttons of the second window and closing LUCK put the tables back in their tabs.
- **Files:** new `src/MyPackages/UnlinkedResultsWindow.py`; `src/MyPackages/MainWindow.py`, `src/MyPackages/MyResultTable.py`, `src/MyPackages/MyTitleBar.py`, `src/MyPackages/utils/window_methods.py`, `src/resources/i18n/en-US.yaml`, `src/resources/i18n/es-CO.yaml`; tests: new `tests/gui/test_unlinkedResults.py`, `tests/gui/test_placeholders.py` (the unlink button is now shown and connected), and the fake windows of `tests/gui/test_closeThreads.py`, `tests/gui/test_restartApp.py` and `tests/sql/test_connectionLifecycle.py` (`relinkResults`).
- **Tests:** `tests/gui/test_unlinkedResults.py` 8 passed. Full suite: Windows 996 passed, 1 skipped; Linux (WSL, Ubuntu 24.04) 995 passed, 2 skipped.
- **Roadmap:** LUCK-112 added as IMPLEMENTED (manual check on Windows and Linux pending); LUCK-109 notes that both buttons now have a feature and can be closed when LUCK-112 is verified.
- **Final status:** LUCK-112 IMPLEMENTED.

## 2026-12-10 — LUCK-113, LUCK-114, LUCK-115, LUCK-116 — Registered

- **Tasks:** four new tasks, registered at the developer's request; nothing implemented.
  - LUCK-113 (🔵 P3, improvement): parameters listed by the length of their name, then alphabetically. The direction of the order is to be confirmed before implementing.
  - LUCK-114 (🔵 P3, developer report): the copy window (LUCK-111) and the unlinked results window (LUCK-112) do not take the style of the main window correctly.
  - LUCK-115 (🔵 P3, improvement): pin button in the copy window, to keep it above the windows of LUCK but not above other applications.
  - LUCK-116 (🟡 P2, developer report): closing the unlinked results window does not bring back the split of the main window. Found in the manual check of LUCK-112, which stays IMPLEMENTED.
- **Roadmap:** the four tasks added as PENDING; totals updated.

## 2026-12-10 — LUCK-113, LUCK-114, LUCK-115 — Details from the developer

- **Tasks:** LUCK-113, LUCK-114 and LUCK-115 (registered today); nothing implemented.
  - LUCK-113: the size is the length of the parameter name, and the shortest names go first.
  - LUCK-114: the title bar and the frames of both windows do not have the background colors they should have.
  - LUCK-115: the pin button goes on the line of the note, at its right end, and keeps the window always above LUCK.
- **Roadmap:** the three entries updated with these details.

## 2026-12-10 — LUCK-117 — Registered

- **Task:** LUCK-117 (🔵 P3, improvement), registered at the developer's request: the unlinked results window (LUCK-112) has every button of the main window, without the menus. Nothing implemented.
- **Roadmap:** the task added as PENDING; totals updated.

## 2026-12-10 — LUCK-116 — The split of the main window comes back after unlinking

- **Task:** LUCK-116, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Cause:** the stack of the unlinked results window hides the tables it does not show, and they came back hidden to their splitters, so they took no space (sizes `[1243, 0]` in every tab, with the three ways of linking again).
- **Change:** `window_methods.py`: new `returnResultToSplitter`, which shows the table after putting it back; used by `relinkResults` and `syncUnlinkedWindow`.
- **Tests:** new `testLinkingAgainBringsBackTheSplitOfEveryTab` in `tests/gui/test_unlinkedResults.py` (fails without the change). Full suite: Windows 997 passed, 1 skipped; Linux (WSL) 996 passed, 2 skipped.
- **Final status:** LUCK-116 IMPLEMENTED (manual check pending, at the end of the batch).

## 2026-12-10 — LUCK-117 — The buttons of the main window in the unlinked results window

- **Task:** LUCK-117, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`); added to the batch by the developer, after LUCK-116.
- **Change:** the title bar of the unlinked results window has every button of the main window (downloads, base setter, light and dark, export, collapse, expand, unlink) without the menus. The buttons call the functions of the main window and show its state, after a click in either window; collapse, expand and unlink link the results again (decision of the developer). They have the shortcuts of the main window.
- **Files:** `src/MyPackages/MyTitleBar.py` (new `buttons` argument, defaults to `menus`), `src/MyPackages/UnlinkedResultsWindow.py`; tests: `tests/gui/test_unlinkedResults.py`.
- **Tests:** 5 new tests. Full suite: Windows 1002 passed, 1 skipped; Linux (WSL) 1001 passed, 2 skipped.
- **Final status:** LUCK-117 IMPLEMENTED (manual check pending, at the end of the batch).

## 2026-12-10 — LUCK-114 — The style of the main window in the copy and unlinked results windows

- **Task:** LUCK-114, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Cause:** the title bar of the new windows was inside the work area `fm_principal`, so the theme rule `#fm_principal QFrame` gave it the background of the work area; the windows had no `centralFrame` nor `fm_bar`.
- **Change:** new `src/MyPackages/utils/window_frames.py` (`buildWindowFrames`) builds the frames of the main window; `ResultCopyWindow.py` and `UnlinkedResultsWindow.py` use it (the unlinked window with the status bar); `MainWindow.py` binds `mouseMoveEvent_fmBarra` to `UnlinkedResultsWindow`.
- **Tests:** new `tests/gui/test_secondaryWindowStyle.py`, 4 tests that fail without the change. Full suite: Windows 1006 passed, 1 skipped; Linux (WSL) 1005 passed, 2 skipped.
- **Final status:** LUCK-114 IMPLEMENTED (manual check pending, at the end of the batch).

## 2026-12-10 — LUCK-115 — Pin button in the copy of results

- **Task:** LUCK-115, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Change:** a checkable pin button at the right end of the line of the note. While it is pinned, the main window is the owner (transient parent) of the copy: the copy stays above the windows of LUCK and other applications can cover both. Unpinned, it has no owner again.
- **Files:** `src/MyPackages/ResultCopyWindow.py`, `src/resources/styles/themes/dark.css`, `src/resources/i18n/en-US.yaml`, `src/resources/i18n/es-CO.yaml`; tests: `tests/gui/test_resultCopyWindow.py`.
- **Tests:** 2 new tests. Full suite: Windows 1008 passed, 1 skipped; Linux (WSL) 1007 passed, 2 skipped. The behavior of the window manager is left to the manual check.
- **Final status:** LUCK-115 IMPLEMENTED (manual check pending, at the end of the batch).

## 2026-12-10 — LUCK-113 — Parameters listed by the length of their name

- **Task:** LUCK-113, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Change:** `plain_text_edit_methods.py`: new `parameterOrder` (length of the name, then alphabetical); `updatePManager` lists the parameters with it, the shortest names first.
- **Tests:** new `tests/gui/test_parameterOrder.py`, 2 tests that fail without the change. Full suite: Windows 1010 passed, 1 skipped; Linux (WSL) 1009 passed, 2 skipped.
- **Final status:** LUCK-113 IMPLEMENTED (manual check pending, at the end of the batch).

## 2026-12-10 — LUCK-115 — Pin button corrected and moved to the title bar

- **Task:** LUCK-115, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Manual check (developer, on another computer):** the pin button did nothing; the developer asked to move it to the title bar.
- **Cause:** Qt applies the transient parent of a window on Windows only when the window is shown; changing it on the shown copy left the native window without owner (checked with `GetWindow(GW_OWNER)`).
- **Change:** `ResultCopyWindow.py`: pinned, the copy becomes a window child of the main window, created again with it as owner, with the same geometry; unpinned, a window without parent again. The button is a `TitleWindowButton` in the title bar, before the window buttons. `dark.css`: the style of the pinned button moved to the title bar.
- **Tests:** the pin test of `tests/gui/test_resultCopyWindow.py` updated. Probe on Windows (not in the repository): owner of the native window is the main window when pinned, none when unpinned. Full suite: Windows 1010 passed, 1 skipped; Linux (WSL) 1009 passed, 2 skipped.
- **Final status:** LUCK-115 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-115 — A pinned copy stays above the window of the unlinked results

- **Task:** LUCK-115, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113 (branch `feat/batch-LUCK-116-114-115-113`).
- **Manual check (developer):** the corrected pin button works with the results linked. With the results unlinked, the copy must stay above the window of the results, where the values are compared.
- **Change:** `ResultCopyWindow.py`: `pinOwner` (the window of the unlinked results when it exists, otherwise the main window) and `followPinOwner`; `window_methods.py`: `followPinOwners`, called by `unlinkResults` and `relinkResults` (before the window of the results closes, so that the copies are not destroyed with it).
- **Tests:** 2 new tests in `tests/gui/test_resultCopyWindow.py`. Probe with the real MainWindow on Windows (not in the repository): the owners are the expected ones in every state. Full suite: Windows 1012 passed, 1 skipped; Linux (WSL) 1011 passed, 2 skipped.
- **Final status:** LUCK-115 IMPLEMENTED (manual check with the results unlinked pending).

## 2026-12-10 — LUCK-118 — The copies of results follow the changes of font, profile and light and dark

- **Task:** LUCK-118 (new, registered at the developer's request and added to the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113; branch `feat/batch-LUCK-116-114-115-113`).
- **Change:** new `window_methods.resultTables` (tables of the central widget and of the open copies of results), used by `applyProfileFormat`, `darkenFrame`, `lightenFrame`, `applyFontSize` and `applyFontResult` instead of the tables of the central widget only. `results_table_methods.py` no longer imports `MyResultTable`.
- **Tests:** 2 new tests in `tests/gui/test_resultCopyWindow.py` that fail without the change; the fake window of `tests/unit/test_lightenFrame.py` updated. Full suite: Windows 1014 passed, 1 skipped; Linux (WSL) 1013 passed, 2 skipped.
- **Final status:** LUCK-118 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-119 — The LUCK icon at the center of the title bar

- **Task:** LUCK-119 (new, reported by the developer and added to the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113; branch `feat/batch-LUCK-116-114-115-113`).
- **Cause:** the icon was in the layout between two equal spacers, centered between the content of each side (17 px from the center in the main window, 72 px in the copy, 197 px in the unlinked results window).
- **Change:** `MyTitleBar.py`: the icon is out of the layout; `centerTitleIcon`, called from `resizeEvent`, places it at the center of the bar and hides it while it would cover a button.
- **Tests:** new `tests/gui/test_titleIconCentered.py`, 6 tests. Full suite: Windows 1020 passed, 1 skipped; Linux (WSL) 1019 passed, 2 skipped.
- **Final status:** LUCK-119 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-120 — The copy of results fits small results

- **Task:** LUCK-120 (new, at the developer's request, added to the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115 and LUCK-113; branch `feat/batch-LUCK-116-114-115-113`).
- **Change:** `ResultCopyWindow.fitToResults`, called by `copyResultsToWindow` after showing the copy: each dimension is reduced to what the results need when they need less than the initial size; larger results keep it; the window keeps its minimum size.
- **Tests:** 3 new tests in `tests/gui/test_resultCopyWindow.py`. Probe on Windows (not in the repository): the sizes and scroll bars are the expected ones for small, tall, wide and large results. Full suite: Windows 1023 passed, 1 skipped; Linux (WSL) 1022 passed, 2 skipped.
- **Final status:** LUCK-120 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-116 — Verified: The split of the main window after linking the results again

- **Task:** LUCK-116, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-116 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-117 — Verified: The buttons of the main window in the unlinked results window

- **Task:** LUCK-117, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-117 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-114 — Verified: The style of the main window in the secondary windows

- **Task:** LUCK-114, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-114 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-115 — Verified: The pin button of the copy of results

- **Task:** LUCK-115, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-115 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-113 — Verified: The order of the parameters

- **Task:** LUCK-113, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-113 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-118 — Verified: The copies of results follow the font, profile and light changes

- **Task:** LUCK-118, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-118 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-119 — Verified: The LUCK icon at the center of the title bar

- **Task:** LUCK-119, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-119 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-120 — Verified: The copy of results fits small results

- **Task:** LUCK-120, batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** manual check by the developer on another computer, with the batch branch: "Todos los cambios realizados en este lote se ven bien". The operating system of that check was not stated.
- **Final status:** LUCK-120 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 after the manual checks`.

## 2026-12-10 — LUCK-112 — Verified: Unlinked results in a second window

- **Task:** LUCK-112, verified with the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** the unlinked results were used through the manual checks of the batch, on another computer; the developer confirmed the verification ("Sí, márcalas"). The first check had found LUCK-116, fixed and verified in the batch.
- **Final status:** LUCK-112 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-112 and LUCK-109`.

## 2026-12-10 — LUCK-109 — Verified: The export and unlink buttons have their features

- **Task:** LUCK-109, verified with the batch LUCK-116, LUCK-117, LUCK-114, LUCK-115, LUCK-113, LUCK-118, LUCK-119 and LUCK-120 (branch `feat/batch-LUCK-116-114-115-113`).
- **Check:** both buttons have their feature (LUCK-111, export; LUCK-112, unlink), with their tests, shown, connected and checked by the developer; the developer confirmed closing the task ("Sí, márcalas").
- **Final status:** LUCK-109 VERIFIED.
- **Commit:** `docs(roadmap): verify LUCK-112 and LUCK-109`.

## 2026-12-10 — LUCK-121 — Context menu of the status table

- **Task:** LUCK-121 (branch `feat/LUCK-121-status-table-menu`), single task, registered and implemented at the developer's request.
- **Decisions of the developer:** rows run again in the same table, in place; a status table of one row shows the data of its query, one of several rows stays a status table. Internal anchors instead of visible identification columns.
- **Change:** `AsyncExecute` runs a queue of rows, with a lock, and gets `requeueTasks`; `execute_methods.py`: `statementStarts`, the `origin` argument of `runQueries` passed by the run actions of the editor, the internal `anchor` column (a `QTextCursor` of the editor kept in `MainWindow.queryAnchors`), `startAsyncExecute`, the rerun, "go to query" and `statusMenu`; `MyResultTable.cellMenu` shows only the status menu for the status table of a tab, no menu for a status table that is not of a tab, and the copy menu for tables of results (the developer clarified that the copy actions are only for tables of results); texts in `en-US` and `es-CO`.
- **Tests:** new `test_statementStarts.py` (15), `test_statusRerun.py` (8), `test_statusTableMenu.py` (15), 3 new tests in `test_ResultTableCellMenu.py`. Full suite: Windows 1064 passed, 1 skipped; Linux (WSL) 1063 passed, 2 skipped.
- **Found:** sorting a status table raises `ColumnNotFoundError` (pre-existing); registered as LUCK-122, not changed.
- **Final status:** LUCK-121 IMPLEMENTED (manual check on Windows and Linux pending). No commit: single task.

## 2026-12-10 — LUCK-121 — Verified: Context menu of the status table

- **Task:** LUCK-121 (branch `feat/LUCK-121-status-table-menu`), single task.
- **Check:** manual check by the developer on Windows (LUCK started from the task branch, after the change that leaves the copy actions only for tables of results): "Todo funcionó en Windows"; and on Linux (WSL, the changes applied to the WSL clone and LUCK started there): "Todo funcionó en Linux". Automated: full suite on Windows 1064 passed, 1 skipped; Linux 1063 passed, 2 skipped.
- **Final status:** LUCK-121 VERIFIED. No commit: single task.

## 2026-12-10 — LUCK-122 — Status tables are not sorted nor filtered

- **Task:** LUCK-122 (branch `feat/LUCK-122-status-table-sort`, from `feat/LUCK-121-status-table-menu` after the commit of LUCK-121, `1e3c639`, authorized by the developer), single task.
- **Decisions of the developer:** status tables are not sorted nor filtered; the copy actions of their header menus stay.
- **Change:** `MyResultTable.sortsAndFilters()`; `headerMenuH` shows only "Copy column" for a status table; `sortByColumn`, `filterNumColumn`, `filterTextColumn` and `restoreTable` do nothing on a status table. The filters and "Restore" failed like the sort (code reading).
- **Tests:** new `tests/gui/test_statusTableSort.py`, 7 tests. Full suite: Windows 1071 passed, 1 skipped; Linux (WSL) 1070 passed, 2 skipped.
- **Final status:** LUCK-122 IMPLEMENTED (manual check on Windows and Linux pending). No commit: single task.

## 2026-12-10 — LUCK-122 — Verified: Status tables are not sorted nor filtered

- **Task:** LUCK-122 (branch `feat/LUCK-122-status-table-sort`), single task.
- **Check:** manual check by the developer on Windows (LUCK started from the task branch): "Todo funcionó en Windows"; and on Linux (WSL, the changes applied to the WSL clone and LUCK started there): "Todo funcionó en Linux". Automated: full suite on Windows 1071 passed, 1 skipped; Linux 1070 passed, 2 skipped.
- **Final status:** LUCK-122 VERIFIED. No commit: single task.

## 2026-12-10 — LUCK-004 — Silent mode runs a .sql file without the window

- **Task:** LUCK-004 (branch `feat/LUCK-004-silent-mode`), single task.
- **Decisions of the developer:** `--dsn` required; rows saved as CSV with `--output <folder>`, discarded without it; `--log <file>` appends the log of each query, only the debug log without it.
- **Change:** new `src/MyPackages/SilentRun.py`; `src/Luck.py`: options `--dsn`, `--output`, `--log`, their validation, `runSilent(args)` and the exit code; console streams for the Windows build; shared helpers `applyParams`, `rowsToFrame`, `formatLogEntry` (`AsyncExecute.py`) and `defaultCsvSeparator` (`execute_methods.py`); text `execution.msgs.msgS`; `docs/DEVELOPMENT.md`.
- **Tests:** new `tests/unit/test_silentRun.py` (35); `test_noDebugPrints.py` and `test_developmentGuide.py` adapted. Full suite: Windows 1107 passed, 1 skipped; Linux (WSL) 1106 passed, 2 skipped. Console runs from the source code on Windows (`dsn_impala`) and Linux (`LUCK_TEST`): success 0, SQL error 1, nonexistent file 2, nonexistent DSN 3. The Windows build was not run (Smart App Control, LUCK-105).
- **Final status:** LUCK-004 IMPLEMENTED (completion criteria run; confirmation of the developer pending). No commit: single task.

## 2026-12-10 — LUCK-004 — Verified: Silent mode

- **Task:** LUCK-004 (branch `feat/LUCK-004-silent-mode`), single task.
- **Check:** the completion criteria were run on 2026-12-10 (console runs from the source code on Windows with `dsn_impala` and on Linux with `LUCK_TEST`: success 0, SQL error 1, nonexistent file 2, nonexistent DSN 3; full suite on Windows 1107 passed, 1 skipped, and Linux 1106 passed, 2 skipped). The developer confirmed the verification without a manual check of their own ("Márcala como verificada"). The Windows build was not run (Smart App Control, LUCK-105).
- **Final status:** LUCK-004 VERIFIED. No commit: single task.

## 2026-12-10 — LUCK-123 — Wiki structure, languages and publishing

- **Task:** LUCK-123, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`). The four tasks were registered at the developer's request: document LUCK in the GitHub wiki, in English and Spanish, for users and developers.
- **Decisions of the developer:** pages in the repository (`docs/wiki`) published by a workflow when they reach the default branch; every page in English and Spanish (exception to the language policy, requested explicitly); screenshots generated automatically (LUCK-126).
- **Change:** `docs/wiki` (`pages.yaml`, `Home.md`, `_Sidebar.md`, `_Footer.md`, `EN-About-this-wiki.md`, `ES-Acerca-de-esta-wiki.md`); new `.github/workflows/wiki.yml`; `README.md`: "Documentation" section.
- **Tests:** new `tests/unit/test_wiki.py`, 16 tests. Full suite: Windows 1123 passed, 1 skipped; Linux (WSL) 1122 passed, 2 skipped. The workflow has not run on GitHub (it runs from `main`); the wiki was not changed.
- **Final status:** LUCK-123 IMPLEMENTED (the run of the workflow pending).

## 2026-12-10 — LUCK-124 — User guide in the wiki

- **Task:** LUCK-124, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Change:** ten user pages in English and Spanish in `docs/wiki` (installation, ODBC data sources, editor and queries, parameters, results, block execution, tabs, sessions and history, settings, silent mode, troubleshooting and privacy), added to `pages.yaml`, `Home.md` and `_Sidebar.md`; the Spanish sentence of `Home.md` about Luck corrected. The behavior described was checked against the code.
- **Tests:** `tests/unit/test_wiki.py` extended (162 test cases): the bold names of the interface against the language files, the keys against `config_shortcut.yaml` and the reserved editor keys, the shortcut of each menu path against `create_menus.py` and `set_shortcuts.py`, the command-line options against `Luck.py`, and the anchors of the links. Each check was shown to fail on an injected error. Full suite: Windows 1269 passed, 1 skipped; Linux (WSL) 1268 passed, 2 skipped.
- **New tasks:** LUCK-127 ("Open in block" writes its headings in Spanish) and LUCK-128 ("Go to line, block" calls the column a block), found while writing the guide.
- **Final status:** LUCK-124 IMPLEMENTED (review by the developer pending).

## 2026-12-10 — LUCK-125 — Developer guide in the wiki

- **Task:** LUCK-125, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Change:** four developer pages in English and Spanish in `docs/wiki` (architecture, development setup and tests, contributing, adding a language or a style profile), added to `pages.yaml`, `Home.md` and `_Sidebar.md`. They link to `docs/DEVELOPMENT.md`, `tests/README.md` and `CLAUDE.md` instead of repeating them. CI is not described (LUCK-104 is not merged yet).
- **Tests:** `tests/unit/test_wiki.py` extended (226 test cases): the paths of the repository named by the pages exist, and the classes and modules named by the developer pages exist in `src`. Each check was shown to fail on an injected error. Full suite: Windows 1333 passed, 1 skipped; Linux (WSL) 1332 passed, 2 skipped.
- **Final status:** LUCK-125 IMPLEMENTED (review by the developer pending).

## 2026-12-10 — LUCK-126 — Screenshots of the user guide

- **Task:** LUCK-126, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Decision of the developer:** one set of captures for each language.
- **Change:** new `tests/manual/wikiScreenshots.py`, which generates the captures with LUCK offscreen, a temporary user folder and a test DSN, read-only; four captures per language in `docs/wiki/images/en` and `docs/wiki/images/es`, generated in WSL with `LUCK_TEST` (fictitious data) and reviewed; shown in the pages of the editor, parameters, results and block execution; `EN-/ES-About-this-wiki` and `tests/README.md` updated; the guide now says that "Run all" asks for confirmation.
- **Tests:** `tests/unit/test_wiki.py`: images by language with the same names, and every image made by the script. Full suite: Windows 1335 passed, 1 skipped; Linux (WSL) 1334 passed, 2 skipped.
- **Final status:** LUCK-126 IMPLEMENTED (review by the developer pending).

## 2026-12-10 — LUCK-124 — Verified: User guide

- **Task:** LUCK-124, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Check:** the developer reviewed the pages and confirmed the verification ("marcala como verificada"). Automated: full suite on Windows 1335 passed, 1 skipped; Linux 1334 passed, 2 skipped.
- **Final status:** LUCK-124 VERIFIED. LUCK-123 stays IMPLEMENTED: its completion criteria need a run of the wiki workflow on GitHub, which happens once the pages reach `main`.

## 2026-12-10 — LUCK-125 — Verified: Developer guide

- **Task:** LUCK-125, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Check:** the developer reviewed the pages and confirmed the verification ("marcala como verificada"). Automated: full suite on Windows 1335 passed, 1 skipped; Linux 1334 passed, 2 skipped.
- **Final status:** LUCK-125 VERIFIED. LUCK-123 stays IMPLEMENTED: its completion criteria need a run of the wiki workflow on GitHub, which happens once the pages reach `main`.

## 2026-12-10 — LUCK-126 — Verified: Screenshots of the user guide

- **Task:** LUCK-126, batch LUCK-123, LUCK-124, LUCK-125 and LUCK-126 (branch `feat/batch-LUCK-123-126`).
- **Check:** the developer reviewed the pages and confirmed the verification ("marcala como verificada"). Automated: full suite on Windows 1335 passed, 1 skipped; Linux 1334 passed, 2 skipped.
- **Final status:** LUCK-126 VERIFIED. LUCK-123 stays IMPLEMENTED: its completion criteria need a run of the wiki workflow on GitHub, which happens once the pages reach `main`.

## 2026-12-10 — LUCK-127 — "Open in block" writes its headings in the language of LUCK

- **Task:** LUCK-127 (branch `feat/LUCK-127-block-heading`), single task.
- **Change:** new text `open-file.block-heading` in `en-US.yaml` and `es-CO.yaml`; `openBlockFiles` (`window_methods.py`) builds the heading of each file with it, keeping the `--#- ` prefix in the code.
- **Tests:** new `tests/unit/test_openBlockFiles.py`, 4 tests (the English case fails without the change). Full suite: Windows 1339 passed, 1 skipped; Linux (WSL) 1338 passed, 2 skipped.
- **Final status:** LUCK-127 IMPLEMENTED (confirmation of the developer pending). No commit: single task.

## 2026-12-10 — LUCK-127 — Verified: "Open in block" headings in the language of LUCK

- **Task:** LUCK-127 (branch `feat/LUCK-127-block-heading`), single task.
- **Check:** manual check by the developer on Windows (LUCK started from the task branch): "Todo funcionó en Windows"; and on Linux (WSL, the changes applied to the WSL clone and LUCK started there): "Todo funcionó en Linux". Automated: full suite on Windows 1339 passed, 1 skipped; Linux 1338 passed, 2 skipped.
- **Final status:** LUCK-127 VERIFIED. No commit: single task.

## 2026-12-10 — LUCK-128 — "Go to line, column" and the cursor position name the column

- **Task:** LUCK-128 (branch `feat/LUCK-128-column-label`), single task.
- **Decisions of the developer:** full word in the menu and the dialog, short form in the status bar ("Ln: 2, Col: 1" / "Lín: 2, Col: 1"); the screenshots of the wiki generated again in this task.
- **Change:** five texts in `en-US.yaml` and `es-CO.yaml` (`go.goto`, `tooltips.sb7`, `status-bar.line-block`, `goto-msg`, `goto-invalid`); `EN-/ES-Editor-and-queries` of the wiki; six captures of `docs/wiki/images` generated again.
- **Tests:** new `tests/unit/test_columnLabels.py`, 12 tests (all fail without the change). Full suite: Windows 1351 passed, 1 skipped; Linux (WSL) 1350 passed, 2 skipped.
- **Final status:** LUCK-128 IMPLEMENTED (confirmation of the developer pending). No commit: single task.

## 2026-12-10 — LUCK-128 — Manual check on Windows

- **Task:** LUCK-128 (branch `feat/LUCK-128-column-label`), single task.
- **Check:** manual check by the developer on Windows (LUCK started from the task branch): "Todo funcionó en Windows". No manual check on Linux, by decision of the developer: only texts changed ("los cambios no son estructurales"); the full suite passed on Linux (1350 passed, 2 skipped).
- **Final status:** LUCK-128 IMPLEMENTED. No commit: single task.

## 2026-12-10 — LUCK-128 — Verified: the column is named as such

- **Task:** LUCK-128 (branch `feat/LUCK-128-column-label`), single task.
- **Check:** manual check by the developer on Windows ("Todo funcionó en Windows"); on Linux, the full suite only (1350 passed, 2 skipped), by decision of the developer, as only texts changed. The developer confirmed the verification ("Márcala como verificada").
- **Final status:** LUCK-128 VERIFIED. No commit: single task.

## 2026-12-10 — LUCK-129 — The Sphinx build no longer writes to the user folder and passes with -W

- **Task:** LUCK-129 (branch `feat/batch-LUCK-129-133`), batch LUCK-129 to LUCK-133, authorized by the developer ("Sí, regístralas e implementa el lote"). LUCK-129 to LUCK-134 were registered in the roadmap in this batch, at the developer's request to review the Sphinx documentation; LUCK-134 is not part of the batch.
- **Change:**
  - `docs/source/conf.py`: only `src` on `sys.path`; `LOCALAPPDATA` and `XDG_DATA_HOME` pointed to a temporary folder, removed at the end of the build, before anything of LUCK is imported.
  - `docs/source/src.rst` and `src.MyPackages.rst`: modules documented as `Luck`, `MyPackages` and `MyPackages.*` instead of `src.*`; `automodule:: src` removed.
  - `src/MyPackages/MySyntaxHighlighter.py`: two docstrings write `/* */`, `/*` and `--` as code, so the reStructuredText no longer breaks.
- **Correction:** the roadmap said that the type hints did not link to the documented objects; they did, through the name search of Sphinx (29 links before and after). Recorded in the roadmap.
- **Tests:** new `tests/unit/test_sphinxDocs.py`, 4 tests; the build test failed with one docstring as before, and the user-folder test failed without the redirection. Full suite: Windows 1355 passed, 1 skipped; Linux (WSL) 1352 passed, 4 skipped (the two build tests, because Sphinx is not installed there).
- **Files modified:** `docs/source/conf.py`, `docs/source/src.rst`, `docs/source/src.MyPackages.rst`; `src/MyPackages/MySyntaxHighlighter.py`; `tests/unit/test_sphinxDocs.py` (new); the roadmap and this log.
- **Final status:** LUCK-129 IMPLEMENTED: the build with `-W` was not run on Linux.

## 2026-12-10 — LUCK-130 — One page for each module in the Sphinx reference

- **Task:** LUCK-130 (branch `feat/batch-LUCK-129-133`), batch LUCK-129 to LUCK-133.
- **Change:**
  - New `docs/source/reference/`: 42 module pages and an index that groups them in seven areas; `index.rst` links to it. `src.rst`, `src.MyPackages.rst` and `modules.rst` removed. The 17 modules that were missing (`AdminPolicy`, `ResultCopyWindow`, `SilentRun`, `UnlinkedResultsWindow` and the 13 of `utils`) are now documented.
  - `docs/source/conf.py`: `skipBoundFunctions` (`autodoc-skip-member`) keeps the functions of `utils` bound to `MainWindow` out of the class; its page lists 31 objects instead of 185.
- **Tests:** `tests/unit/test_sphinxDocs.py`, 3 new tests (7 in all), shown to fail with a page removed and without the handler. Full suite: Windows 1358 passed, 1 skipped; Linux (WSL) 1354 passed, 5 skipped (the three build tests: Sphinx is not installed there).
- **Files modified:** `docs/source/conf.py`, `docs/source/index.rst`; `docs/source/reference/` (new, 43 files); `docs/source/src.rst`, `src.MyPackages.rst`, `modules.rst` (removed); `tests/unit/test_sphinxDocs.py`; the roadmap and this log.
- **Final status:** LUCK-130 IMPLEMENTED (review of the pages by the developer pending).

## 2026-12-10 — LUCK-131 — The Sphinx reference is connected to the rest of the documentation

- **Task:** LUCK-131 (branch `feat/batch-LUCK-129-133`), batch LUCK-129 to LUCK-133.
- **Change:**
  - `docs/source/index.rst`: the text of `sphinx-quickstart` replaced by a presentation of LUCK and of the reference, links to the wiki, the README, `docs/DEVELOPMENT.md`, `docs/ODBC_REQUIREMENTS.md` and `tests/README.md`, and a table of contents with the seven areas.
  - Wiki: `EN-Architecture` and `ES-Arquitectura` link to the section on the code reference; `EN-Development-setup-and-tests` and `ES-Entorno-de-desarrollo-y-pruebas` describe the home page and `docs/source/reference`, and say that a new module needs its page. `docs/DEVELOPMENT.md`, section 7, the same.
- **Tests:** `tests/unit/test_sphinxDocs.py`, 4 new tests (11 in all). Full suite: Windows 1362 passed, 1 skipped; Linux (WSL) 1357 passed, 6 skipped (the four build tests: Sphinx is not installed there).
- **Files modified:** `docs/source/index.rst`; `docs/DEVELOPMENT.md`; `docs/wiki/EN-Architecture.md`, `ES-Arquitectura.md`, `EN-Development-setup-and-tests.md`, `ES-Entorno-de-desarrollo-y-pruebas.md`; `tests/unit/test_sphinxDocs.py`; the roadmap and this log.
- **Final status:** LUCK-131 IMPLEMENTED (review by the developer pending).

## 2026-12-10 — LUCK-132 — Every module has a docstring, and the undocumented count can only go down

- **Task:** LUCK-132 (branch `feat/batch-LUCK-129-133`), batch LUCK-129 to LUCK-133.
- **Change:** a module docstring in the 40 modules of `src` that had none, written from the code (two first drafts were corrected after reading the code: `CssHandler` takes its variables from the `:root` block of the CSS and from the settings, not from a theme; silent mode uses `cleanQ`, `splitSqlStatements` and `defaultCsvSeparator` of `execute_methods`). Only docstrings were added.
- **Tests:** new `tests/unit/test_docstrings.py`, 45 tests (one per module, and the count of classes and functions without a docstring fixed at 260). Without the change, the 40 module tests fail. Full suite: Windows 1406 passed, 1 skipped; Linux (WSL) 1401 passed, 6 skipped.
- **Files modified:** the 40 modules (docstrings only); `tests/unit/test_docstrings.py` (new); the roadmap and this log.
- **Final status:** LUCK-132 IMPLEMENTED (review of the texts by the developer pending).

## 2026-12-10 — LUCK-133 — A workflow publishes the Sphinx reference to GitHub Pages

- **Task:** LUCK-133 (branch `feat/batch-LUCK-129-133`), batch LUCK-129 to LUCK-133.
- **Change:** new `.github/workflows/docs.yml`, which builds the reference with `-W` and publishes it to GitHub Pages when it changes on `main` or by hand; actions pinned to a commit, no secrets, write permission only in the deploy job. `docs/DEVELOPMENT.md` and the development setup pages of the wiki (EN and ES) describe it, with the address https://jlondohi.github.io/Luck/.
- **Tests:** `tests/unit/test_sphinxDocs.py`, 5 new tests (21 in all). Full suite: Windows 1411 passed, 1 skipped; Linux (WSL) 1406 passed, 6 skipped. The workflow was not run: GitHub Pages is not enabled yet, and nothing was published.
- **Files modified:** `.github/workflows/docs.yml` (new); `docs/DEVELOPMENT.md`; `docs/wiki/EN-Development-setup-and-tests.md`, `ES-Entorno-de-desarrollo-y-pruebas.md`; `tests/unit/test_sphinxDocs.py`; the roadmap and this log.
- **Final status:** LUCK-133 IMPLEMENTED (a run on GitHub pending, after the developer enables GitHub Pages and the workflow reaches `main`).

## 2026-12-10 — LUCK-129 to LUCK-133 — The Sphinx build checked on Linux

- **Task:** batch LUCK-129 to LUCK-133 (branch `feat/batch-LUCK-129-133`).
- **Check:** with the authorization of the developer ("Sí, instala requirements-docs.txt en WSL"), `requirements-docs.txt` was installed in the WSL environment (`uv pip install`, Sphinx 9.1.0, sphinx-autodoc-typehints 3.10.3, sphinx-rtd-theme 3.1.0 and their dependencies, with the versions of `constraints.txt`). With the whole batch applied to the WSL clone: full suite 1410 passed, 2 skipped (the usual two); the build tests of `tests/unit/test_sphinxDocs.py`, skipped there until now, passed: the build with `-W` passes on Linux and does not touch the user folder. Windows: 1411 passed, 1 skipped.
- **Files modified:** the roadmap and this log.
- **Final status:** LUCK-129 to LUCK-133 IMPLEMENTED; the review by the developer and, for LUCK-133, a run on GitHub are pending.

## 2026-12-10 — LUCK-129 to LUCK-132 — Verified: the Sphinx reference

- **Task:** batch LUCK-129 to LUCK-133 (branch `feat/batch-LUCK-129-133`).
- **Check:** the developer reviewed the reference built from the branch and confirmed it ("Todo funcionó, márcalas como verificadas"). Automated: full suite on Windows 1411 passed, 1 skipped; Linux (WSL) 1410 passed, 2 skipped, the Sphinx build tests included.
- **LUCK-133:** the developer enabled GitHub Pages with GitHub Actions as the source. Its completion criteria require a run on GitHub that publishes the reference, which can only happen once the workflow is on `main`: it stays IMPLEMENTED.
- **Files modified:** the roadmap and this log.
- **Final status:** LUCK-129, LUCK-130, LUCK-131 and LUCK-132 VERIFIED; LUCK-133 IMPLEMENTED.
- **Task:** LUCK-011, batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`).
- **Decision of the developer:** reverse the shortcuts, as in browsers and editors; a user who changed them keeps them.
- **Change:** `config_shortcut.yaml`: `go.pt` = Ctrl+PgDown, `go.nt` = Ctrl+PgUp. `Luck.py`: `changedDefaults`, `versionTuple` and `applyChangedDefaults`, called by `prepareEnvironment` on a version change: a user who updates from a version before 1.2.0 with both old values gets the new ones. `test_silencedExceptions.py`: inventory updated.
- **Tests:** new `tests/unit/test_tabShortcuts.py`, 10 tests. Full suite: Windows 1033 passed, 1 skipped; Linux (WSL) 1032 passed, 2 skipped.
- **Final status:** LUCK-011 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-019 — The upload to database feature retired

- **Task:** LUCK-019, batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`).
- **Decision of the developer:** retire the feature (explicit authorization).
- **Change:** removed `UploadDBWidget.py`, `UploadLZ.ui` and the icons only it used (`eye.png`, `no-eye.png`, `upload.png`); the SQL menu action, its function, binding and shortcut; the texts (`sql.ufftlz`, `upload-to-db`) and the distributed shortcut `sql.ufftlz`; the commented `sparky_bc` line of `requirements.txt`. Tests updated: `test_requirements.py`, `test_silencedExceptions.py`, `test_AppPaths.py`.
- **Tests:** new test in `tests/gui/test_placeholders.py`. Full suite: Windows 1034 passed, 1 skipped; Linux (WSL) 1033 passed, 2 skipped.
- **Integration with `dev_1.2.0` (2026-12-10):** the branch was rebased on `dev_1.2.0`, which had added a docstring to `UploadDBWidget.py` (LUCK-132) and its page to the code reference (LUCK-130). The page `docs/source/reference/MyPackages.UploadDBWidget.rst` and its line in `reference/index.rst` were removed, and the limit of `tests/unit/test_docstrings.py` lowered from 260 to 244 (the classes and functions of the removed module).
- **Final status:** LUCK-019 IMPLEMENTED (manual check pending).

## 2026-12-10 — LUCK-103 — Linux package: .tar.gz with a menu entry

- **Task:** LUCK-103, batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`).
- **Decision of the developer:** the PyInstaller folder in a `.tar.gz`, with a `.desktop` file, the icon and an optional script that installs the menu entry for the user; system ODBC drivers.
- **Change:** new `packaging/linux/luck.desktop.in` and `packaging/linux/install-desktop-entry.sh`; `packaging/build.py`: `--package` (Linux only), `linuxPackagePath`, `addLinuxDesktopFiles`, `packageLinux`, `checkLinuxPackage`; `docs/DEVELOPMENT.md`: the option and the "Linux package" section.
- **Tests:** `tests/unit/test_packaging.py`, 11 new tests (4 of them only on Linux). Full suite: Windows 1041 passed, 5 skipped; Linux (WSL) 1044 passed, 2 skipped. Package built in WSL (`Luck-1.1.0-linux-x86_64.tar.gz`, 197 MiB), extracted, menu entry installed in a temporary folder, and the extracted LUCK started with an empty user folder without errors in its log. The test DSN `dsn_impala` did not answer that day (Cloudera error 1110 on Windows and WSL); the startup check used a temporary `ODBCINI` mapping it to the SQLite test database.
- **Final status:** LUCK-103 IMPLEMENTED (manual check of the menu entry and of a query in the GUI pending).

## 2026-12-10 — LUCK-104 — Continuous integration with GitHub Actions

- **Task:** LUCK-104, batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`).
- **Decision of the developer:** the suite on Windows and Linux for every push and pull request; unsigned packages as artifacts for `v*` tags; signing when LUCK-105 resumes.
- **Change:** new `.github/workflows/ci.yml` (jobs `tests` and `packages`, read-only permissions, no secret, actions pinned to commits); the Linux package build runs the start check with the default DSN mapped to an empty SQLite database; `docs/DEVELOPMENT.md`: CI section.
- **Tests:** new `tests/unit/test_ciWorkflow.py`, 10 tests. Full suite: Windows 1051 passed, 5 skipped; Linux (WSL) 1054 passed, 2 skipped. The start check with an empty SQLite DSN passed in WSL. The workflow has not run on GitHub yet.
- **Final status:** LUCK-104 IMPLEMENTED (a workflow run on GitHub pending).

## 2026-12-10 — LUCK-011 — Discarded: Ctrl+PgUp already goes to the previous tab

- **Task:** LUCK-011, batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`), during its integration with `dev_1.2.0`.
- **Finding:** the task assumed that Ctrl+PgUp went to the next tab, from the keys of `config_shortcut.yaml` (`go.pt`, text "Next tab", = Ctrl+PgUp). The shortcut of `pt` is given to `actionNextTab`, whose text is "Previous tab" and which calls `goPreviousTab`, and the other way round, so the two crossings cancel out. Checked with the real window (offscreen): with the distributed values, Ctrl+PgUp shows "Previous tab" and goes to the left, Ctrl+PgDown shows "Next tab" and goes to the right. The change of the branch would have reversed them and applied the reversed values to the users who update.
- **Decision of the developer:** "Descartar el cambio": the commit of LUCK-011 (`a0b5184` before the rebase: new values in `config_shortcut.yaml`, `changedDefaults`, `versionTuple` and `applyChangedDefaults` in `Luck.py`, and `tests/unit/test_tabShortcuts.py`) was dropped from the rebase, with its log entry; LUCK-011 is DISCARDED.
- **Change:** new `tests/gui/test_tabShortcuts.py`, 3 tests with the real window, which fail with the values of the dropped commit.
- **Roadmap totals:** while integrating the branch, the totals were recounted from the task table. The P3 "Verified / total" said 69, but discarded tasks are not counted and P3 had 68 tasks that are not discarded; the error was older than this batch. The totals are now counted from the table.
- **Files modified:** `tests/gui/test_tabShortcuts.py` (new); the roadmap and this log.
- **Final status:** LUCK-011 DISCARDED.

## 2026-12-10 — LUCK-019, LUCK-103 — Verified after the integration with dev_1.2.0

- **Task:** batch LUCK-011, LUCK-019, LUCK-103 and LUCK-104 (branch `feat/batch-LUCK-011-019-103-104`).
- **Integration:** the branch was rebased on `dev_1.2.0` and pushed again with `--force-with-lease` (decision of the developer: "Rebase + force push"); the commit of LUCK-011 was dropped (LUCK-011 DISCARDED, see its entry).
- **Check:**
  - LUCK-019: LUCK started from the branch on Windows ("Todo funcionó en Windows") and on Linux, WSL with X11 ("Todo funcionó en Linux"); the SQL menu no longer has the upload option.
  - LUCK-103: with the authorization of the developer, `requirements-build.txt` was checked in the WSL environment (PyInstaller 6.20.0 was already installed; only `setuptools` was set to the version of `constraints.txt`, 82.0.1). Package built again (`build.py --smoke-test --package`, 197.7 MiB, start check passed), extracted, menu entry installed and removed in a temporary `XDG_DATA_HOME`, LUCK started with the command of the entry and a query run by the developer ("Todo funcionó en Linux"). The entry was not seen in the menu of a Linux desktop (WSL has none); the developer marked the task as verified with that limitation.
  - Full suite: Windows 1431 passed, 5 skipped; Linux (WSL) 1434 passed, 2 skipped.
- **LUCK-104:** stays IMPLEMENTED: its completion criteria need a run of the workflow on GitHub with the suite passing on both systems and the packages built (a `v*` tag, or a manual run once the workflow is on `main`).
- **Files modified:** the roadmap and this log.
- **Final status:** LUCK-019 and LUCK-103 VERIFIED; LUCK-104 IMPLEMENTED; LUCK-011 DISCARDED.

## 2026-12-10 — LUCK-134 — Round 1: docstrings of the 12 modules with few missing

- **Task:** LUCK-134 (branch `feat/LUCK-134-docstrings-round-1`), single task, first round; authorized by the developer ("Sí, implementa la primera ronda de LUCK-134").
- **Change:** 41 docstrings for the classes and functions without one in `UnlinkedResultsWindow`, `Updater`, `utils/tabs_methods`, `MainWindow`, `AsyncEditor`, `utils/results_table_methods`, `utils/ecosystem_methods`, `Luck`, `SessionHandler`, `CssHandler`, `utils/create_menus` and `utils/set_shortcuts`, written from the code; no code changed. The limit of `tests/unit/test_docstrings.py` lowered from 244 to 203.
- **Found:** `Updater.checkForUpdate_render` (and `server_url`, set only for it) is never called; registered as LUCK-135, its docstring says so.
- **Tests:** `tests/unit/test_docstrings.py` (the count fell to 203) and `tests/unit/test_sphinxDocs.py` (build with `-W`). Full suite: Windows 1431 passed, 5 skipped; Linux (WSL) 1434 passed, 2 skipped.
- **Files modified:** the 12 modules (docstrings only); `tests/unit/test_docstrings.py`; the roadmap and this log.
- **Final status:** LUCK-134 PENDING (203 left, one module per round); LUCK-135 registered, PENDING. No commit: single task.

## 2026-12-10 — LUCK-135 — The unused update check against a server removed

- **Task:** LUCK-135 (branch `fix/LUCK-135-unused-update-check`), single task.
- **Decision of the developer:** remove the unused check; keep `github_url` in `version.yaml`.
- **Change:** `Updater.py`: `checkForUpdate_render`, `server_url` and the `os` import removed; `window_methods.py`: the two assignments of `updater.server_url` removed. The update check of GitHub (`checkForUpdate`) does not change.
- **Tests:** new `testTheOnlyUpdateCheckIsTheOneOfGitHub` in `tests/unit/test_Updater.py` (fails without the change). Full suite: Windows 1432 passed, 5 skipped; Linux (WSL) 1435 passed, 2 skipped.
- **Files modified:** `src/MyPackages/Updater.py`, `src/MyPackages/utils/window_methods.py`; `tests/unit/test_Updater.py`; the roadmap and this log.
- **Final status:** LUCK-135 IMPLEMENTED (manual check pending). No commit: single task.

## 2026-12-10 — LUCK-135 — Verified: the update check works without the removed code

- **Task:** LUCK-135 (branch `fix/LUCK-135-unused-update-check`), single task.
- **Check:** manual check by the developer on Windows (LUCK started from the task branch, Help > Update): "Todo funcionó en Windows". The developer confirmed the verification ("márcala como verificada"). Automated: full suite on Windows 1432 passed, 5 skipped; Linux (WSL) 1435 passed, 2 skipped.
- **Final status:** LUCK-135 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-134 — Round 2: docstrings of plain_text_edit_methods

- **Task:** LUCK-134 (branch `feat/LUCK-134-docstrings-round-2`), single task, second round; authorized by the developer ("Sí, implementa la segunda ronda de LUCK-134").
- **Change:** 31 docstrings in `src/MyPackages/utils/plain_text_edit_methods.py` (every function, and the nested `adjust_width`), written from the code; no code changed. The limit of `tests/unit/test_docstrings.py` lowered from 203 to 172.
- **Found and registered:**
  - LUCK-136: Replace opens the replacement field in the search window created last, not in the one of the current editor (reproduced with the real window, offscreen); and a selection of several lines becomes the text to find, because Qt separates its lines with U+2029 and the code looks for `\n` (checked with Qt).
  - LUCK-137: the search of characters other than `;` of `specialFind` is never used, and its backward search would not wrap.
  - The docstrings of `searchText`, `replaceText` and `specialFind` describe the behavior as it is and point to these tasks.
- **Tests:** `tests/unit/test_docstrings.py` (172) and `tests/unit/test_sphinxDocs.py` (build with `-W`). Full suite: Windows 1432 passed, 5 skipped; Linux (WSL) 1435 passed, 2 skipped. The two probes of LUCK-136 were temporary scripts, removed afterwards.
- **Files modified:** `src/MyPackages/utils/plain_text_edit_methods.py` (docstrings only); `tests/unit/test_docstrings.py`; the roadmap and this log.
- **Final status:** LUCK-134 PENDING (172 left); LUCK-136 and LUCK-137 registered, PENDING. No commit: single task.

## 2026-12-11 — LUCK-136 — The search window belongs to the current tab

- **Task:** LUCK-136 (branch `fix/LUCK-136-search-window`), single task; authorized by the developer ("Sí, implementa LUCK-136").
- **Problem:** Replace showed its field in the search window created last, not in the one of the current tab; a selection of several lines became the text to find, because the code looked for `\n` and Qt separates the lines of a selection with U+2029.
- **Change (`src/MyPackages/utils/plain_text_edit_methods.py`):** `replaceText` works on the search window of the current editor, from `dict_MySearchWidget`; `searchText` leaves the field empty for a selection with U+2029 or `\n`. The two docstrings describe the new behavior.
- **Tests:** new `tests/gui/test_searchWindow.py`, 3 tests with the real window; the two about the defect fail without the change (checked by running them against the old code). A first version of the Replace test used the Ecosystem tab, which has no editor: it was a mistake of the test, not a defect (`bindCurrentTab` keeps the last editor there, as documented), and the tests now use script tabs only. Full suite: Windows 1435 passed, 5 skipped; Linux (WSL) 1438 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/plain_text_edit_methods.py`; `tests/gui/test_searchWindow.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): Replace opens its field in the search window of the current tab, a selection of two lines leaves the field empty and a selection of one line fills it.
- **Final status:** LUCK-136 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-137 — Go > Previous block wraps to the last heading

- **Task:** LUCK-137 (branch `fix/LUCK-137-previous-block`), single task; authorized by the developer ("Sí, implementa LUCK-137").
- **Correction of the registration:** LUCK-137 was registered during the second round of LUCK-134 as an unused search in `specialFind` (see the entry of that round). Before implementing it, the callers were read again: `create_menus.py` lines 393–394 connect Go > Previous block and Next block to `specialFind` with `'--#-'`, so the search is used. The task was rewritten in the roadmap (title, type, problem, solution), keeping a note of the first version; the wrong sentence of the `specialFind` docstring is corrected here.
- **Problem:** with no `--#-` heading before the cursor, Previous block moved to the start of the document and searched backwards again, so it found nothing (reproduced: the selection stayed at (0, 0)).
- **Change (`src/MyPackages/utils/plain_text_edit_methods.py`):** `specialFind` moves to the end before the second backward search; corrected docstring.
- **Tests:** two new tests in `tests/gui/test_queryNavigation.py` (previous heading; wrap to the last heading), the second fails without the change (checked). Full suite: Windows 1437 passed, 5 skipped; Linux (WSL) 1440 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/plain_text_edit_methods.py`; `tests/gui/test_queryNavigation.py`; the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): with two files opened in a block, Previous block from the start goes to the last heading, Previous and Next block wrap in both directions, and Previous and Next query work as before.
- **Final status:** LUCK-137 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-134 — Round 3: docstrings of MyPlainTextEdit

- **Task:** LUCK-134 (branch `feat/LUCK-134-docstrings-round-3`), single task, third round; authorized by the developer ("Sí, implementa la tercera ronda de LUCK-134").
- **Change:** 34 docstrings in `src/MyPackages/MyPlainTextEdit.py` (every method of the editor), written from the code; no code changed. The limit of `tests/unit/test_docstrings.py` lowered from 172 to 138.
- **Checks before writing:** after the mistake of LUCK-137, the behaviors that looked wrong were tried with the real editor (a temporary probe, removed afterwards) and the callers of `commentSelection` were read. Confirmed and registered:
  - LUCK-138: Ctrl+V with no text in the clipboard raises `IndexError`.
  - LUCK-139: Shift+Tab on selected lines with 8 spaces leaves 3 instead of 4.
  - LUCK-140: the autocompletion list appears one key late, filtered by the previous letters.
  - LUCK-141: reported by the developer during the round: Tab does not complete the word of the list. Confirmed with the real editor (Tab inserts the spaces of a tab and the list stays open); the handling of Tab in `manageAutocomplete` is commented out as not working.
  - The docstrings of `keyPressEvent`, `unindentSelection` and `manageAutocomplete` describe the behavior as it is and point to these tasks (`manageAutocomplete` to LUCK-140 and LUCK-141).
- **Fixes during the round:** a first docstring of `uncommentSelection` used inline literals that end in a space, which Sphinx rejects (caught by `test_sphinxDocs.py`); the one of `commentSelection` named `'#-'` as its argument, and the callers use `'#'`. Both reworded.
- **Tests:** `tests/unit/test_docstrings.py` (138) and `tests/unit/test_sphinxDocs.py` (build with `-W`). Full suite: Windows 1437 passed, 5 skipped; Linux (WSL) 1440 passed, 2 skipped.
- **Files modified:** `src/MyPackages/MyPlainTextEdit.py` (docstrings only); `tests/unit/test_docstrings.py`; the roadmap and this log.
- **Final status:** LUCK-134 PENDING (138 left); LUCK-138, LUCK-139, LUCK-140 and LUCK-141 registered, PENDING. No commit: single task.

## 2026-12-11 — LUCK-142 — Registered: save the session on more events and periodically

- **Task:** LUCK-142, registration only; requested by the developer ("que autoguardar lo haga en más eventos específicos y cada tanto tiempo"), who approved the recommendation and the priority P1.
- **Review of the current save:** the session is saved only when a query is executed, a tab is closed, an ETL is reloaded and the window is closed (`SessionHandler.saveSession` and its callers). Every save writes the results of every tab again to new Arrow files, in the interface thread; the writes are atomic (LUCK-035, LUCK-095).
- **Recommendation registered:** a light save of the text (only the JSON session file) after typing stops, every few minutes when there are changes, and on specific events (new or opened tab, saved file, LUCK losing the focus, end of the user's session or shutdown); the results written only when they change, reusing their files; the interval optionally configurable.
- **Files modified:** the roadmap and this log. No code changed.
- **Final status:** LUCK-142 PENDING (P1).

## 2026-12-11 — LUCK-142 — Session autosave

- **Task:** LUCK-142 (branch `feat/LUCK-142-autosave`), single task; authorized by the developer ("Sí, implementa LUCK-142") with the plan approved: 3 s after typing stops, every 2 minutes, no setting for the interval.
- **Problem:** the session was saved only when a query was executed, a tab closed, an ETL reloaded and the window closed; text typed since then was lost on a forced end. Every save wrote all the results again, so saving more often was not possible as it was.
- **Change:**
  - `src/MyPackages/SessionHandler.py`: a result already written keeps its file (also the results read when loading); a session equal to the last one written is not written again (comparison of the JSON bytes); new `jsonContent`, shared with `writeJson`.
  - `src/MyPackages/MainWindow.py`: the two autosave timers and their constants; the autosave starts after the previous session is restored; attributes documented in the class docstring.
  - `src/MyPackages/utils/window_methods.py`: `startAutosave`, `stopAutosave` (called in `closeEvent` after the last save), `autosaveSession`, `autosaveOnStateChange`.
  - `src/MyPackages/utils/plain_text_edit_methods.py`: each editor restarts the 3-second timer as its text changes; a new or opened tab saves at once.
  - `src/MyPackages/utils/tabs_methods.py`: saving a script saves the session.
- **Found while implementing:** a save during the restore of the previous session would write it half restored and remove the result files of the tabs not restored yet; the autosave starts only after the restore (tested).
- **Tests:** 5 new in `tests/unit/test_SessionHandler.py` and new `tests/gui/test_autosave.py` (10, real window); three unit tests and the 10 window tests fail without the change (checked). Fake windows of three test modules got `stopAutosave`; the close order checked by `test_restartApp.py` includes it. Full suite: Windows 1452 passed, 5 skipped; Linux (WSL) 1455 passed, 2 skipped.
- **Files modified:** the five source files above; `tests/unit/test_SessionHandler.py`, `tests/gui/test_autosave.py` (new), `tests/gui/test_closeThreads.py`, `tests/gui/test_restartApp.py`, `tests/sql/test_connectionLifecycle.py`; the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): the text typed without executing came back after LUCK was ended by force (Task Manager on Windows; `kill -9` on Linux, run by Claude at the developer's request, after checking the process was the LUCK started for the test), typing with a large result did not freeze, and the result was kept after a normal close and start.
- **Final status:** LUCK-142 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-143 — Registered: the text cursor of the editor stops being drawn

- **Task:** LUCK-143, registration only; reported by the developer, who could not reproduce it, and registered at the developer's request as To verify, P2.
- **Report:** after intensive use of an editor, several cursors included, the single cursor is no longer drawn, although clicking and typing still work; the cursors of several cursors are drawn.
- **Investigation:** 13 scenarios tried with the real window (offscreen, a temporary probe that compared the painted cursor area over a blink period, removed afterwards): every way of leaving several cursors, autocompletion while several cursors type, the Insert key and the search window. The cursor was drawn in all of them, except right after closing the autocompletion list with Escape, when no widget had the focus; the popup does not behave there as on a desktop, so it is a lead, not a confirmation. The debug log of the developer has no uncaught exception from the editor.
- **Files modified:** the roadmap and this log. No code changed.
- **Final status:** LUCK-143 PENDING (To verify, P2).

## 2026-12-11 — LUCK-138 — Ctrl+V with no text in the clipboard does nothing

- **Task:** LUCK-138 (branch `fix/LUCK-138-empty-clipboard-paste`), single task; authorized by the developer ("Sí, implementa LUCK-138").
- **Problem:** Ctrl+V in the editor read the last character of the clipboard text to remove a final line feed; with no text (empty clipboard, an image or a file copied) it raised `IndexError`, which LUCK logged and showed to the user, and nothing was pasted.
- **Change (`src/MyPackages/MyPlainTextEdit.py`):** the check uses `endswith('\n')`; with no text Ctrl+V inserts nothing, with one cursor or several. Docstring of `keyPressEvent` updated (a wrong indentation of a first version broke the Sphinx build with `-W` and was fixed before the full suite).
- **Tests:** new `tests/gui/test_editorPaste.py`, 4 tests with the real window; the three about the defect fail without the change (checked). Full suite: Windows 1456 passed, 5 skipped; Linux (WSL) 1459 passed, 2 skipped.
- **Files modified:** `src/MyPackages/MyPlainTextEdit.py`; `tests/gui/test_editorPaste.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): an image copied and Ctrl+V, with one cursor and with several, without an error message and without changing the text; a text that ends in a line feed pasted without it.
- **Final status:** LUCK-138 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-140 — The autocompletion list follows the word being typed

- **Task:** LUCK-140 (branch `fix/LUCK-140-autocomplete-lag`), single task; requested by the developer ("implementemos Luck-140").
- **Problem:** the list was updated before the key was applied, so it appeared at the fourth letter, filtered by the first three, and stayed one letter behind.
- **Change (`src/MyPackages/MyPlainTextEdit.py`):** the body of `keyPressEvent` moved to the new `handleKeyPress`, without changes except the first call to `manageAutocomplete`; `keyPressEvent` handles the key and then updates the list when the key was accepted (ignored shortcuts still go to the window without updating it). Docstrings updated.
- **Tests:** new `tests/gui/test_autocomplete.py`, 4 tests with the real window; three fail without the change (checked). Full suite: Windows 1460 passed, 5 skipped; Linux (WSL) 1463 passed, 2 skipped.
- **Files modified:** `src/MyPackages/MyPlainTextEdit.py`; `tests/gui/test_autocomplete.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): the list appears at the third letter and filters with each letter, a click inserts the item, a space hides the list, and deleting letters down to one or two behaves well. Tab and Enter do not complete: that is LUCK-141 (recorded there).
- **Final status:** LUCK-140 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-141 — Recommendation for the keys of the autocompletion list

- **Task:** LUCK-141, record only; requested by the developer ("registra tus recomendaciones para la implementación").
- **Observation:** during the manual check of LUCK-140 on Windows, the developer confirmed that Tab and Enter do not complete the selected item of the list (Tab indents, Enter makes a new line), while a click does.
- **Recommendation registered:** with the list visible, Tab and Enter insert the selected item and hide the list, and Escape hides it; with the list hidden, Tab and Enter keep their behavior. Enter always making a new line stays as an alternative for the developer to choose when the task is implemented.
- **Files modified:** the roadmap and this log. No code changed.
- **Final status:** LUCK-141 PENDING.

## 2026-12-11 — LUCK-141 — Tab and Enter complete the word of the autocompletion list

- **Task:** LUCK-141 (branch `fix/LUCK-141-autocomplete-keys`), single task; authorized by the developer, who chose that Tab and Enter both complete.
- **Cause:** the completer handles Tab, Enter and Escape only when the editor does not accept them, and the editor always accepted Tab and Enter.
- **Change (`src/MyPackages/MyPlainTextEdit.py`):** with the list open, `keyPressEvent` ignores Tab, Return, Enter, Escape and Shift+Tab (`completerKeys`), so the completer inserts the selected word (Tab, Enter) or closes the list (Escape, Shift+Tab). The commented block of `manageAutocomplete` that tried the same was removed. Docstrings updated.
- **Tests:** 6 new in `tests/gui/test_autocomplete.py` (real window, keys sent to the list); the three of Tab and Enter fail without the change (checked). Full suite: Windows 1466 passed, 5 skipped; Linux (WSL) 1469 passed, 2 skipped.
- **Files modified:** `src/MyPackages/MyPlainTextEdit.py`; `tests/gui/test_autocomplete.py`; the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): Tab and Enter complete the selected word (also after moving the selection), Escape closes the list, Tab and Enter work as before with the list closed, and several cursors work as before.
- **Final status:** LUCK-141 VERIFIED. No commit: single task.

## 2026-12-11 — LUCK-139 — Shift+Tab on selected lines removes one tab

- **Task:** LUCK-139 (branch `fix/LUCK-139-unindent-selection`), single task; authorized by the developer ("implementa 139 con tus recomendaciones").
- **Problem:** Shift+Tab on selected lines removed one character and then up to `tabSpaces` leading spaces more: 8 spaces became 3, and a tab followed by spaces lost both.
- **Change (`src/MyPackages/MyPlainTextEdit.py`, `unindentSelection`):** each line loses a tab character at its start, or else up to `tabSpaces` leading spaces; still one undo step. Docstring updated.
- **Tests:** new `tests/gui/test_unindent.py`, 8 tests with the real window; the two cases of the defect fail without the change (checked). Full suite: Windows 1474 passed, 5 skipped; Linux (WSL) 1477 passed, 2 skipped.
- **Files modified:** `src/MyPackages/MyPlainTextEdit.py`; `tests/gui/test_unindent.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): selected lines with 8 spaces keep 4, with 2 spaces keep none, Ctrl+Z restores them, and one line without a selection is unindented as before.
- **Final status:** LUCK-139 VERIFIED. No commit: single task.


## 2026-12-11 — LUCK-134 — Last rounds: docstrings of execute_methods, MyResultTable and window_methods

- **Task:** LUCK-134 (branch `feat/LUCK-134-docstrings-final-rounds`), single task, the remaining rounds; authorized by the developer ("realiza las rondas restantes de docstrings de LUCK-134").
- **Change:** 138 docstrings, written from the code; no code changed: `src/MyPackages/utils/execute_methods.py` (36), `src/MyPackages/MyResultTable.py` (43) and `src/MyPackages/utils/window_methods.py` (59). The docstring of `reportData` gives the result types as they are (`'status'` or `'result'`). The limit of `tests/unit/test_docstrings.py` lowered from 138 to 0, and its comments say so.
- **Checks before writing:** the behaviors that looked wrong were checked through their callers, or with a probe, before writing them down. Confirmed and registered:
  - LUCK-144: the tooltip of a tab compares the type of its result with `'results'`, which is never set (`'result'` is), so the partial or full result line never shows; its label is Spanish text in the code.
  - LUCK-145: dropping several parameter files and answering No loads the list as one file; `YamlHandler` raises `TypeError` with a list (checked with a probe).
  - The docstrings of `buildTabTooltip` and `dropEventParam` describe the behavior as it is and point to these tasks.
- **Tests:** `tests/unit/test_docstrings.py` (0 left) and `tests/unit/test_sphinxDocs.py` (build with `-W`): 59 passed. Full suite: Windows 1474 passed, 5 skipped; Linux (WSL) 1477 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/execute_methods.py`, `src/MyPackages/MyResultTable.py`, `src/MyPackages/utils/window_methods.py` (docstrings only); `tests/unit/test_docstrings.py`; the roadmap and this log.
- **Final status:** LUCK-134 VERIFIED (its completion criteria are the tests, run on Windows and Linux); LUCK-144 and LUCK-145 registered, PENDING. No commit: single task.


## 2026-12-11 — LUCK-144 — The tooltip of a tab says whether its result is partial or full

- **Task:** LUCK-144 (branch `fix/LUCK-144-tab-tooltip-result`), single task; authorized by the developer ("Sí, implementa LUCK-144").
- **Problem:** `buildTabTooltip` showed the partial or full result line only for the type `'results'`, which is never set (the type of a result is `'result'`), and its label `Resultado:` was Spanish text in the code.
- **Change (`src/MyPackages/utils/window_methods.py`, `buildTabTooltip`):** compares with `'result'` and adds the translated text alone, without a label; no translation key added. Comments listing `'results'` corrected in `src/MyPackages/MainWindow.py` and `src/MyPackages/MyResultTable.py`.
- **Tests:** new `tests/unit/test_tabTooltip.py`, 5 tests; three fail without the change (checked). Full suite: Windows 1479 passed, 5 skipped; Linux (WSL) 1482 passed, 2 skipped.
- **Manual check on Windows, first attempt:** no tooltip appeared after running queries. The tooltips were never rebuilt when a result arrived (only on session restore, new tab, save and the first edit), so a new tab without a file kept an empty one.
- **Correction (authorized by the developer):** `execute_methods.reportData` calls `updateTabTooltips` after loading the result in its tab. Stub `updateTabTooltips` in the fake windows of `tests/gui/test_abandonQuery.py` and `tests/gui/test_statusTableMenu.py`; a sixth test checks the call and fails without the correction (checked). Full suite: Windows 1480 passed, 5 skipped; Linux (WSL) 1483 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/window_methods.py`, `src/MyPackages/utils/execute_methods.py`, `src/MyPackages/MainWindow.py`, `src/MyPackages/MyResultTable.py` (comments only); `tests/unit/test_tabTooltip.py` (new), `tests/gui/test_abandonQuery.py`, `tests/gui/test_statusTableMenu.py`; the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb) after the correction: partial and full result lines after the queries, name, path and saved state first in a tab with a file, no result line for a status table, no untranslated label.
- **Final status:** LUCK-144 VERIFIED. No commit: single task.


## 2026-12-11 — LUCK-145 — Several dropped parameter files are always combined

- **Task:** LUCK-145 (branch `fix/LUCK-145-drop-parameter-files`), single task; authorized by the developer, who chose option A: always combine, without asking ("autorizo opcion A").
- **Problem:** dropping several parameter files asked whether to open them in a single block; answering No loaded the list as one file and failed with `TypeError` (shown by the exception hook, no parameters loaded).
- **Change (`src/MyPackages/utils/window_methods.py`, `dropEventParam`):** several files are combined with `openBlockFilesP` without asking; one file is loaded as before. The texts `openP1` and `openP2` stay in the language files, unused.
- **Tests:** new `tests/gui/test_dropParameterFiles.py`, 2 tests with the real window; the test of several files fails without the change with the `TypeError` (checked). Full suite: Windows 1482 passed, 5 skipped; Linux (WSL) 1485 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/window_methods.py`; `tests/gui/test_dropParameterFiles.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb), dropping on the parameter bar: one `.sqlp` file is loaded without a question, several are combined into a new `combined_params` file without a question, a file of another type does nothing.
- **Final status:** LUCK-145 VERIFIED. No commit: single task.


## 2026-12-11 — LUCK-143 — Reproduced: the drop indicator of the editor stays after a file is dropped on it

- **Task:** LUCK-143, record of the reproduction; no code changed.
- **Report:** the defect happened again to the developer during the manual check of LUCK-145, after dragging two parameter files: a fixed caret that does not blink, moved by Enter typed before it, while the real cursor is not drawn; no error in the debug log.
- **Reproduction (developer, Windows):** dropping a `.sqlp` file on the text of an editor leaves a fixed caret where it was dropped and the cursor is no longer drawn; dropping a `.sql` file on the editor opens it in a new tab and the editor keeps the fixed caret.
- **Cause:** the fixed caret is Qt's drop indicator. The editor's `dragEnterEvent` and `dropEvent` are replaced by the main window's (`plain_text_edit_methods.newScriptTab`), which never call the handlers of Qt, while Qt's `dragMoveEvent` still creates the indicator; only Qt's own drop or leave handling removes it.
- **Recorded in the roadmap:** type changed from To verify to Confirmed (test), the reproduction steps, the cause and an updated recommended solution (an editor `dragMoveEvent` that accepts the files without creating the indicator, and a test with the real window).
- **Files modified:** the roadmap and this log.
- **Final status:** LUCK-143 PENDING, ready to be implemented with authorization.


## 2026-12-11 — LUCK-143 — Files dropped on the editor leave no drop indicator

- **Task:** LUCK-143 (branch `fix/LUCK-143-editor-drop-indicator`), single task; authorized by the developer ("implementemos la tarea 143").
- **Problem:** a file dropped on an editor left Qt's drop indicator (a caret that does not blink) and the text cursor was no longer drawn: Qt's `dragMoveEvent` created the indicator, and only Qt's drop handling, replaced by LUCK's, removed it.
- **Change:** new `window_methods.dragMoveEvent`, which accepts files or links as `dragEnterEvent` does, without Qt's handling; bound as `MainWindow.editorDragMoveEvent` and given to each editor in `plain_text_edit_methods.newScriptTab`. Drops do the same as before.
- **Tests:** new `tests/gui/test_editorDropIndicator.py`, 5 tests with the real window comparing the painted editor before and after a drag: `.sqlp` and `.sql` files dropped, a cancelled file drag, a dragged text (refused, nothing changes) and a control. The two drop tests fail without the change (checked); the cancelled drag and the dragged text were added at the developer's request after reviewing the other drags (text with one cursor or several, completed, failed and cancelled drops), which already behaved well. Full suite: Windows 1487 passed, 5 skipped; Linux (WSL) 1490 passed, 2 skipped.
- **Files modified:** `src/MyPackages/utils/window_methods.py`, `src/MyPackages/utils/plain_text_edit_methods.py`, `src/MyPackages/MainWindow.py`; `tests/gui/test_editorDropIndicator.py` (new); the roadmap and this log.
- **Manual check (2026-12-11):** done by the developer on Windows and on Linux (WSL, xcb): `.sqlp` and `.sql` files dropped on the editor leave no fixed caret (the `.sql` opens in a new tab), a file dragged over the editor to the parameter bar is loaded, and a cancelled file drag and a text dragged inside the editor (with one cursor and after several) leave the cursor normal.
- **Final status:** LUCK-143 VERIFIED. No commit: single task.
