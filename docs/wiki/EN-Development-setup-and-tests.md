# Development setup and tests

[Home](Home) · [Español](ES-Entorno-de-desarrollo-y-pruebas)

The [development guide](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) of the repository has every command; this page summarizes it.

## Environment

LUCK uses Python 3.13.12 and PyQt6 6.7.1, on Windows and Linux. Do not change these versions or add dependencies without agreeing it first.

1. Clone the repository and create a virtual environment in `.venv` with Python 3.13.12.
2. Install the dependencies: `requirements-dev.txt` for development and tests (it includes `requirements.txt`), with the versions fixed in `constraints.txt`.
3. On Linux, install unixODBC (`unixodbc` on Debian and Ubuntu), without which `pyodbc` cannot be imported, and the Qt libraries `libxcb-cursor0`, `libxkbcommon-x11-0` and `libegl1`.
4. Run LUCK with `python src/Luck.py`.

To try a change without touching your own settings, point `LOCALAPPDATA` (Windows) or `XDG_DATA_HOME` (Linux) to an empty folder before starting LUCK.

To connect, LUCK needs an ODBC data source (see [ODBC requirements](https://github.com/jlondohi/Luck/blob/main/docs/ODBC_REQUIREMENTS.md)). Use test databases with fictitious data only.

## Tests

```
python -m pytest
```

The suite uses pytest and pytest-qt. Qt runs on the `offscreen` platform, every test gets an empty temporary user folder, and `pyodbc` and the network fail unless a test replaces them: the tests need no database, network or display.

The full suite runs on several cores in about a minute (each process takes about 1 GB of memory), and for a change you can run only the tests it can affect:

```
python -m pytest -n auto --maxprocesses 8 --test-map
python tests/selectTests.py --run
```

The first command also records which code and files each test uses; the second compares your changes with that record. See "Choosing the tests to run" in [tests/README.md](https://github.com/jlondohi/Luck/blob/main/tests/README.md).

| Folder | What it tests |
|---|---|
| `tests/unit/` | Logic without widgets: settings, SQL preparation, sessions, the wiki |
| `tests/sql/` | Running queries and connections, with a fake `pyodbc` |
| `tests/export/` | CSV and Excel files |
| `tests/gui/` | Widgets and models, driven by pytest-qt |
| `tests/integration/` | Several real components together |

The rules for writing tests (names, fake windows and connections, known defects marked as `xfail`) are in [tests/README.md](https://github.com/jlondohi/Luck/blob/main/tests/README.md). Run the suite on Windows and on Linux before every commit; on Windows, WSL is a convenient way to have a Linux to test on.

## Code reference

```
python -m pip install -r requirements-docs.txt
python -m sphinx -W -b html docs/source docs/build/html
```

Open the `index.html` it generates. Its home page links to the rest of the documentation, and `docs/source/reference` has one page for each module of `src`, listed by area in `reference/index.rst`.

The `.rst` files of `docs/source` are edited by hand: do not run `sphinx-apidoc`, which overwrites them. A new module needs its page in `docs/source/reference` and a line in `reference/index.rst`: `tests/unit/test_sphinxDocs.py` fails otherwise.

`.github/workflows/docs.yml` builds the reference the same way and publishes it to GitHub Pages, at https://jlondohi.github.io/Luck/, when it changes on `main`. GitHub Pages must be enabled in the settings of the repository, with "GitHub Actions" as the source.

## Packages

```
python -m pip install -r requirements-build.txt
python packaging/build.py
```

The build writes `dist/Luck`, with `Luck.exe` and `Luck-cli.exe` (the same program with a console, checked with `--help`) on Windows or `Luck` on Linux. `--smoke-test` starts the build with a temporary user folder and checks its log. Build on each system for that system.

## The wiki

The pages of this wiki are in `docs/wiki` and are published by the workflow `.github/workflows/wiki.yml` when they reach `main`. Edit them there, never in the wiki: see [About this wiki](EN-About-this-wiki).

---

[← Architecture](EN-Architecture) · [Home](Home) · [Contributing →](EN-Contributing)
