# LUCK Test Suite

Automated tests for LUCK, based on **pytest**, **pytest-qt** and **coverage.py**.
The suite never needs a real database, network access or the developer's real
user data.

## Requirements

- Python 3.13.12 with the project's virtual environment (`.venv`).
- Test dependencies from `requirements-dev.txt` (it includes the runtime ones of
  `requirements.txt`): `pytest`, `pytest-qt`, `coverage`.
- **Linux only:**
  - unixODBC (for example `sudo apt install unixodbc`). Without it `pyodbc`
    cannot be imported, and every `MyPackages` import fails because
    `MyPackages/__init__.py` imports all modules.
  - Qt runtime libraries for the `offscreen` platform (for example
    `libegl1 libxkbcommon0 libfontconfig1 libdbus-1-3`).

## Running the tests

Run every command from the repository root.

| Action | Windows | Linux |
|---|---|---|
| All tests | `.venv\Scripts\python.exe -m pytest` | `.venv/bin/python -m pytest` |
| One group | `... -m sql` | `... -m sql` |
| Exclude a group | `... -m "not integration"` | `... -m "not integration"` |
| One file | `... tests\unit\test_YamlHandler.py` | `... tests/unit/test_YamlHandler.py` |
| Coverage | `.venv\Scripts\python.exe -m coverage run -m pytest` | `.venv/bin/python -m coverage run -m pytest` |
| Coverage report | `... -m coverage report` or `... -m coverage html` | same |

Qt runs on the `offscreen` platform by default, so no display is needed (this
also works over SSH or in CI). To watch widgets on screen, set
`QT_QPA_PLATFORM` before running pytest (`windows` on Windows, `xcb` or
`wayland` on Linux).

The CI runs the suite under coverage (`.coveragerc`, lines and branches) on
Windows and Linux and keeps each HTML report as an artifact of the run
(`coverage-Windows`, `coverage-Linux`).

A test that runs longer than `hang_timeout` (`pytest.ini`, 120 seconds) is taken
as hung: the stacks of every thread are printed and the run stops with an error,
instead of waiting for the time limit of the CI job. `-o hang_timeout=0` turns
the limit off, for example to debug a test step by step.

## Layout

| Folder | Marker | Content |
|---|---|---|
| `tests/unit/` | `unit` | Pure logic: configuration handlers, SQL preparation, persistence. |
| `tests/sql/` | `sql` | Query execution and connections with a mocked `pyodbc`. |
| `tests/export/` | `export` | CSV and Excel exports written to temporary folders. |
| `tests/gui/` | `gui` | PyQt6 widgets and models driven by pytest-qt. |
| `tests/integration/` | `integration` | Several real components working together. |
| `tests/realdb/` | `realdb` | Queries and the silent mode on a real ODBC driver (an SQLite database); skipped without `LUCK_REALDB_DSN` (see below). |
| `tests/helpers/` | — | Shared test doubles (`fakes.py`). |
| `tests/manual/` | — | Files for manual checks and screenshots; pytest does not run them. `LuckShowcase.sql`: three demo tables and one query per major SQL reading technique (see its header). `wikiScreenshots.py`: the screenshots of the wiki (see its header). `performanceBaseline.py`: times and memory of the paths that the planned optimizations touch, to compare before and after a change (see its header). |

Markers are assigned automatically from the folder (`tests/conftest.py`). The
extra marker `windows_only` skips a test on other platforms.

## Isolation guarantees (`tests/conftest.py`)

Applied automatically to every test:

- `LOCALAPPDATA`, `APPDATA`, `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `HOME` and
  `USERPROFILE` point to a temporary folder.
- `pyodbc.connect`, `pyodbc.dataSources`, `requests` and `os.startfile` raise
  an error unless the test replaces them with a mock. The `realdb` tests keep
  `pyodbc`.

## Tests on a real ODBC database (`tests/realdb/`)

They run only when `LUCK_REALDB_DSN` names the DSN of an SQLite database
(driver `SQLite3`, package `libsqliteodbc` on Debian and Ubuntu), and they
refuse any other database system. They create only temporary tables, which
SQLite drops when the connection closes. The CI job `Real ODBC database`
creates such a DSN on Linux and sets `LUCK_REALDB_REQUIRED=1`, which turns a
missing DSN into a failure. To run them on Linux, with a DSN file of your own:

```
printf '[luck_realdb]\nDriver = SQLite3\nDatabase = /tmp/luck-realdb.db\n' > /tmp/luck-odbc.ini
ODBCINI=/tmp/luck-odbc.ini LUCK_REALDB_DSN=luck_realdb .venv/bin/python -m pytest -m realdb
```

## Writing tests

- Follow the project conventions: English, camelCase names
  (`testCleanQRemovesLineComments`, `fakeMain`), files named
  `test_<Module>.py`. File names must be unique across folders.
- `MainWindow` receives most methods from `MyPackages/utils/*_methods.py`.
  Test those functions by passing a fake `self` built with
  `helpers.fakes.makeFakeMain(...)` (or `makeFakeQtParent(...)` when a Qt
  constructor needs a real `QObject` parent).
- Use `FakeConnection` / `FakeCursor` for database access. Never use real
  DSNs, credentials or data.
- Call `QThread.run()` directly to test worker logic synchronously; code
  executed inside a started `QThread` is not measured by coverage.
- Do not import `src/Luck.py` in tests: importing it creates folders in the
  user data directory.
- **Known defects** are documented with
  `@pytest.mark.xfail(reason='...')`, whose reason describes the defect. `xfail_strict` is enabled, so
  when the defect is fixed the test fails as `XPASS(strict)`: remove the marker
  as part of that task.

## Known limitations

- The suite gives the same result on Windows and Linux. The only
  differences are tests that depend on the platform: `windows_only` tests are
  skipped on Linux, and a few tests skip themselves on the system where their
  check does not apply (for example, file permissions that Windows does not keep).
- `MyPackages/utils/` has no `__init__.py`, so coverage only reports the
  `utils` modules that the tests import; modules never imported are missing
  from the total.
