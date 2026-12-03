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
