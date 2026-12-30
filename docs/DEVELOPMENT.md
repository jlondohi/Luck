# LUCK Development Guide

How to prepare a development environment for LUCK on Windows and Linux, run the
application, edit its windows, run the tests, build the documentation and build
the packages. Run every command from the repository root.

The project uses **Python 3.13.12** and **PyQt6 6.7.1**. Do not upgrade Python or
any dependency without the maintainer's authorization.

## 1. Prerequisites

### Windows

- Python 3.13.12 (64-bit) from [python.org](https://www.python.org/downloads/),
  installed with the Python launcher (`py`). Check it with `py -0p`: a `-V:3.13`
  line must appear.
- To connect to databases: an ODBC driver and a DSN (see
  [ODBC requirements](ODBC_REQUIREMENTS.md)). The application and the tests start
  without them.

### Linux

- Python 3.13.12. Distributions often ship another version (Ubuntu 24.04 ships
  3.12). One way to get it without changing the system Python is
  [uv](https://docs.astral.sh/uv/): `uv python install 3.13.12`, which places a
  `python3.13` executable in `~/.local/bin`. Any other source of Python 3.13.12
  works too.
- System packages (names for Debian and Ubuntu; installing them needs `sudo`):
  - `unixodbc`: without it `pyodbc` cannot be imported and LUCK does not start.
  - `libxcb-cursor0`, `libxkbcommon-x11-0` and `libegl1`: Qt libraries for the
    windows (X11) and for the `offscreen` platform used by the tests.
- To connect to databases: an ODBC driver and a DSN (see
  [ODBC requirements](ODBC_REQUIREMENTS.md)).

## 2. Virtual environment

Create the environment in `.venv`, at the repository root (Git ignores it).

| Windows | Linux |
|---|---|
| `py -3.13 -m venv .venv` | `python3.13 -m venv .venv` (or `~/.local/bin/python3.13 -m venv .venv`) |

`python -m venv` is part of Python: nothing has to be installed in the global
Python. If a `.venv` already exists, `venv` keeps it; delete it yourself first only
when you want a new one.

The commands below call the interpreter of the environment directly, so the
environment does not need to be activated:

| Windows | Linux |
|---|---|
| `.venv\Scripts\python.exe` | `.venv/bin/python` |

In the rest of this guide, `python` means that interpreter.

## 3. Dependencies

The dependencies are split by purpose. Each tool file includes the runtime file.

| File | Content | Install it to |
|---|---|---|
| `requirements.txt` | What LUCK needs to run | Run LUCK only |
| `requirements-dev.txt` | Tests (pytest, pytest-qt, pytest-xdist, coverage, openpyxl) and Qt Designer | Develop LUCK (the usual choice) |
| `requirements-docs.txt` | Sphinx and its extensions | Build the documentation |
| `requirements-build.txt` | PyInstaller | Build the packages |

```
python -m pip install -r requirements-dev.txt
```

Every version is pinned with `==` to the one tested on Windows and Linux. The
indirect dependencies (the packages the declared ones bring) are pinned in
`constraints.txt`, which `requirements.txt` applies with `-c`, so the commands above
use it without any extra option. Change a version only on purpose, with the
maintainer's authorization, and then run the tests and a build. When a new
requirement brings new indirect dependencies, add them to `constraints.txt` with
the tested version; `tests/unit/test_requirements.py` fails until they are listed.

## 4. Running LUCK

```
python src/Luck.py
```

Options (`python src/Luck.py --help`):

| Option | Effect |
|---|---|
| `<file.sql> ...` | Open these files in tabs; with `single-instance` on (the default), a LUCK already running for the same user and data folder opens them and the new start ends |
| `-d`, `--debug` | Detailed log |
| `-s`, `--silent` | Run a `.sql` file without the window (see below) |
| `-p`, `--path <file.sql>` | SQL file to run (with `--silent`) |
| `--dsn <name>` | ODBC data source to run it on (required with `--silent`) |
| `-j`, `--params <json>` | Query parameters as a JSON object (with `--silent`) |
| `-o`, `--output <folder>` | Save each query that returns rows as a CSV file there (with `--silent`) |
| `-l`, `--log <file>` | Append the log of each query to this file (with `--silent`) |
| `--params-file <file.sqlp>` | Take the parameter values from a parameter file; `--params` replaces them (with `--silent`) |
| `--format csv\|parquet\|ndjson` | Format of the files saved in `--output` (with `--silent`) |
| `--limit <N>` | Most rows of each query saved in `--output`, from 1 (with `--silent`) |
| `--stop-on-stdin` | Stop the run when the line `stop` arrives through the standard input (with `--silent`) |
| `--summary <file.json>` | Write the result of each statement as JSON (`schemaVersion` 1; with `--silent`) |
| `--statements <N,N>` | Run only the statements with these numbers (with `--silent` or `--list-params`) |
| `--expect-sha256 <hash>` | Run nothing when the file does not have this SHA-256 (with `--silent` or `--list-params`) |
| `--list-params <file.sql>` | Write the parameters of the file as JSON, without connecting nor running it (alone or with `--params-file`, `--statements` and `--expect-sha256`) |
| `--list-statements <file.sql>` | Write the statements of the file as JSON, with their places and their review, without connecting nor running them (alone or with `--dsn`) |
| `--list-dsn` | List the ODBC data sources and their drivers, without the window |
| `--check-dsn <name>` | Connect to a data source and disconnect: exit code 0 or 3, without the window |
| `--check-pack <folder>` | Check the pack of an organization: exit code 0 or 2, without the window |
| `--check-policy [file]` | Check a policy file and say what it sets: exit code 0 or 2, without the window |

### Silent mode

```
python src/Luck.py --silent --path load.sql --dsn MY_DSN --params "{\"year\": 2026}" --output exports --log load.log
```

The statements of the file run in order, as "Run all" does in the window: comments
are removed, the statements are split at the `;` outside quotes and comments, and
the run stops at the first statement that fails. In `--params`, a key `year`
replaces `{year}` in the queries, and the key `region` also fills a typed
parameter `{region:str}` (`MyPackages.core.typedParameters`: `str`, `num`, `list`,
`numlist` and `date`, with an optional default as in `{since:date=today-7}`). As in
the window, a parameter without a value, or a typed value that does not fit its type,
runs nothing (exit code 2); in a console, LUCK first asks for the values that are missing. With `--output`, each query that returns rows is saved as
`<file name>-<number>.csv` (the folder is created when missing; the separator is
`;` where the decimal point is a comma); without it, the rows are discarded. With
`--log`, the entry of each query is appended to the file, in the format and the
language of the query log recorded from the window. Each query is also written to
the debug log, without its text, and to the console. A comment `--#assert empty`,
`--#assert not empty` or `--#assert rows >= N` checks the rows of the statement
that follows it (`MyPackages.core.rowAssertions`), as in the window.

| Exit code | Meaning |
|---|---|
| 0 | Every statement ran |
| 1 | A statement failed (or its rows could not be saved); the following ones did not run |
| 2 | Invalid arguments, file, parameters, output folder or log file |
| 3 | The DSN could not be connected |
| 4 | The rows of a statement did not meet its `--#assert` comments; the following ones did not run |
| 130 | Stopped with Ctrl+C, or by request with `--stop-on-stdin` |

On Windows, `Luck-cli.exe` is the same program with a console: it shows the
messages, and `%ERRORLEVEL%` or `$LASTEXITCODE` gives its exit code. `Luck.exe` has
no console and shows nothing: read its exit code with `start /wait Luck.exe --silent ...`
and `echo %ERRORLEVEL%` in `cmd`, or `(Start-Process Luck.exe -ArgumentList ... -Wait
-PassThru).ExitCode` in PowerShell, and the details in `--log` or the debug log.

LUCK keeps its settings, sessions and logs in the user folder:

| Windows | Linux |
|---|---|
| `%LOCALAPPDATA%\Luck` | `$XDG_DATA_HOME/Luck` (by default `~/.local/share/Luck`) |

The debug log is `Luck\Logs\Luck-Debug.log` inside that folder. It is rotated when
it reaches `log-max-mb` (5 MB by default, 1–100) and `log-backup-count` older files are
kept (3 by default, 1–20), two settings of `Settings/config_app.yaml`. The values in
effect are written to the log at start.

`update-check-days` (0 by default, up to 365) enables an automatic update check at
start, at most once every that many days; 0 disables it. LUCK only tells the user when
a newer version exists and never downloads it. The Microsoft Store version does not
use it.

`login-timeout` (0 by default, up to 3600 seconds) limits how long every connection
attempt waits for the data source: the connection of the queries, the ones of the
database tree and of the metadata, and the one of the silent mode. 0 leaves the wait to
the ODBC driver, as before. The value in effect and its source are written to the log
at start.

`history-rows` (100 by default, 1–10000) is the number of rows the query history of
the Ecosystem tab keeps.

An administrator can set some settings for every user of a machine in a policy file that users
cannot write: `%ProgramData%\Luck\policy.yaml` on Windows, `/etc/luck/policy.yaml` on
Linux. The [administrator guide](https://github.com/jlondohi/Luck/wiki/EN-Administrator-guide)
explains it. `src/resources/admin/policy.yaml` has every setting with the value of LUCK, and the
packages have it in their `admin` folder.

In the code, `MyPackages/core/policyOptions.py` has the list of those settings, with their
values and their limits, and writes that file. `MyPackages.AdminPolicy.AdminPolicy` resolves a
setting from what the user cannot change, the user's settings, what the administrator proposes and
the built-in value, in this order, and returns the value with its source. Each type of setting has its method, which skips an invalid value with a
warning: `resolveInt` (a whole number in a range), `resolveBool` (YAML `true` or `false` only) and
`resolveList` (a list of texts, optionally limited to some values; an empty list is a valid
value). A new setting that an administrator may set uses one of them and is added to that list;
then write the file again:

```
python -c "import sys; sys.path.insert(0, 'src'); from MyPackages.core.policyOptions import policyText; open('src/resources/admin/policy.yaml', 'w', encoding='utf-8', newline='\n').write(policyText())"
```

To try a change without touching your own settings, point the variable to an
empty folder:

| Windows (PowerShell) | Linux |
|---|---|
| `$env:LOCALAPPDATA = "$env:TEMP\luck-try"; python src/Luck.py` | `XDG_DATA_HOME=/tmp/luck-try python src/Luck.py` |

In PowerShell the variable stays set until that window is closed; on Linux it only
applies to that command.

## 5. Editing the windows (Qt Designer)

The windows are described in the `.ui` files of `src/resources/ui` and loaded when
LUCK starts (`uic.loadUi`), so there is no step to convert them to Python: save the
file in Designer and start LUCK again.

Qt Designer comes with `requirements-dev.txt` (package `qt6-applications`):

| Windows | Linux |
|---|---|
| `.venv\Lib\site-packages\qt6_applications\Qt\bin\designer.exe` | `.venv/lib/python3.13/site-packages/qt6_applications/Qt/bin/designer` |

Pass the `.ui` file as an argument, or open it from Designer.

## 6. Tests

```
python -m pytest
```

The tests use the `offscreen` Qt platform and an isolated temporary user folder;
they need no database, network or display. Groups, coverage and the rules for
writing tests are in [tests/README.md](../tests/README.md).

The full suite runs on several cores with pytest-xdist (about a minute instead of
five on Windows):

```
python -m pytest -n auto --maxprocesses 8 --test-map
```

Each process takes about 1 GB of memory: lower `--maxprocesses` on a computer with
less than 16 GB. `--test-map` also records which code and files each test uses, so
that for a change only the tests it can affect are run:

```
python tests/selectTests.py --run
```

See "Choosing the tests to run" in [tests/README.md](../tests/README.md), and the
tiers of section 9.

## 7. Documentation (Sphinx)

```
python -m pip install -r requirements-docs.txt
python -m sphinx -W -b html docs/source docs/build/html
```

Open `docs/build/html/index.html`. `-W` turns warnings into errors, so the build
stops on a broken reference. Git ignores `docs/build`.

The home page (`docs/source/index.rst`) presents LUCK and links to the wiki, this
guide and the other documents of the repository. `docs/source/reference` has one
page for each module of `src`, listed by area in `reference/index.rst`; the areas
are those of the architecture page of the wiki. The build imports the modules with
the names the code uses (`Luck`, `MyPackages.*`) and points the user folder to a
temporary folder, so it never touches your own LUCK folder.

The `.rst` files of `docs/source` are kept in the repository and edited by hand.
Do not run `sphinx-apidoc`: it overwrites them. A new module needs its page in
`docs/source/reference` and a line in `reference/index.rst`:
`tests/unit/test_sphinxDocs.py` fails otherwise.

`.github/workflows/docs.yml` builds the reference the same way, with `-W`, and
publishes it to GitHub Pages (https://jlondohi.github.io/Luck/) when the reference,
the code or the dependencies change on `main`, or when it is run by hand from the
Actions tab. GitHub Pages must be enabled in the settings of the repository, with
"GitHub Actions" as the source.

## 8. Packages (PyInstaller)

```
python -m pip install -r requirements-build.txt
python packaging/build.py
```

| Option | Effect |
|---|---|
| `--optimize {0,1,2}` | Bytecode optimization level (default 2) |
| `--smoke-test` | After the build, start LUCK with a temporary user folder and without a window, and check its log |
| `--package` | Linux only: also build the `.tar.gz` package (see below) |
| `--pack <folder>` | Include the pack of an organization, checked first, which LUCK uses at once; repeat it for the pack of an area, the last one |
| `--without-default-pack` | Leave the default pack of assistants, templates and words out of the build |

The build cleans and writes `dist/Luck` (`Luck.exe` on Windows, `Luck` on Linux,
with its libraries and resources in `_internal`) and uses `build/` as its work
folder; Git ignores both. On Windows the folder also has `Luck-cli.exe`, the same
program with a console for the command line; the check of the build runs it to
print its help and expects the options of LUCK in it. The specification is
`packaging/pyinstaller/luck.spec`. The build also writes the folder `licenses`, with the
licenses of Python, of the packages of `requirements.txt` and, on Debian and Ubuntu, of the
libraries of the system that it brings: a new dependency needs its line in `bundledPackages`, in
`packaging/build.py`, and a test fails without it. Build on each system for that system: a
Windows build cannot be made on Linux, or the other way round.

`python packaging/manual.py` writes the user manual as PDF in both languages, in `dist`, from the
pages for users of the wiki; the workflow of a version tag attaches it to the release.

On Linux the build removes the request of an executable stack from the libraries
that have it (the Python library of some interpreters, such as those installed by
`uv`): glibc 2.41 and later (Ubuntu 25.04 and later, Debian 13, Fedora 42) refuse to
load such a library, and LUCK would not start. The build then fails if a library
still asks for it, also on a system with an older glibc where it would start.

### Microsoft Store package

On Windows, after the build, `python packaging/store.py` writes `dist/Luck-<version>-store.msix`:
the build with the manifest of `packaging/windows/AppxManifest.xml` and the logos, drawn from the
icon in every size. It is not signed, because the Store signs it. The tools of the Windows SDK are
downloaded the first time, with their version and SHA-256 fixed in the script.

To try LUCK as an installed package, turn on the developer mode of Windows and run
`python packaging/store.py --install-test`; `python packaging/store.py --remove-test` uninstalls
it. It has its own name and identity, and needs no certificate. Two things change inside a package:

- When `%LOCALAPPDATA%\Luck` does not exist, Windows keeps the user data in the folder of the
  package, and deletes it when the package is uninstalled. When it exists, it is used.
- The command line is started with the name `Luck-cli` (`Luck-cli-test` in the test package).

### Linux package

On Linux, `python packaging/build.py --smoke-test --package` also writes
`dist/Luck-<version>-linux-<machine>.tar.gz`. It holds one folder,
`Luck`, with the build, the icon `luck.png`, the menu entry template
`luck.desktop.in` and the script `install-desktop-entry.sh`; their sources are in
`packaging/linux`. To use it:

```
tar -xzf Luck-<version>-linux-x86_64.tar.gz
Luck/Luck                          # run it without installing
Luck/install-desktop-entry.sh      # optional: add LUCK to the applications menu
```

The script writes only `~/.local/share/applications/luck.desktop` (or the
`applications` folder of `XDG_DATA_HOME`), pointing to the extracted folder: run it
again after moving the folder, and `./install-desktop-entry.sh --uninstall` removes
the entry. No administrator rights are needed. The package uses the ODBC driver
manager and drivers of the system (`unixodbc` and the driver of each database),
and the Qt libraries listed in the prerequisites.

### Testing an unsigned Windows build

The build is not code-signed yet. Where Smart App Control is enforced,
Windows may block `Luck.exe` ("An Application Control policy has blocked this
file"); the decision changes from one build to another. A blocked build can be
tested in [Windows Sandbox](https://learn.microsoft.com/windows/security/application-security/application-isolation/windows-sandbox/),
a disposable copy of Windows that is erased when it is closed:

1. Create a `.wsb` file that maps the build folder read-only, for example:

   ```xml
   <Configuration>
     <MappedFolders>
       <MappedFolder>
         <HostFolder>C:\path\to\Luck\dist\Luck</HostFolder>
         <SandboxFolder>C:\Luck</SandboxFolder>
         <ReadOnly>true</ReadOnly>
       </MappedFolder>
     </MappedFolders>
   </Configuration>
   ```

   Add `<Networking>Disable</Networking>` when the test needs no network.
2. Open the `.wsb` file. The sandbox inherits Smart App Control from the host. To
   turn it off **inside the sandbox only**, run in an administrator command
   prompt of the sandbox:

   ```
   reg add HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy /v VerifiedAndReputablePolicyState /t REG_DWORD /d 0 /f
   CiTool.exe --refresh
   ```

   Never run these commands on your own computer.
3. Start `C:\Luck\Luck.exe` in the sandbox and test it; for the command line, run
   `C:\Luck\Luck-cli.exe --help` in a command prompt of the sandbox. Close the sandbox
   when you finish.

### Continuous integration (GitHub Actions)

`.github/workflows/ci.yml` runs the test suite on Windows and Linux
for a pull request into `main` and for each push to `main` (the commit merged).
Pushes to the release and hotfix branches do not run it: their pull request into
`main` does, once for each push while it is open. To check a branch before its
pull request, start the workflow by hand from the Actions tab ("Run workflow") and
choose the branch; a pull request opened as a draft is another way.
For a version tag (`v*`), or when the workflow is started by hand,
it also builds the packages and keeps them as artifacts of the run:
`Luck-windows-x64-unsigned` (the `dist/Luck` folder) and `Luck-linux-x86_64`
(the `.tar.gz`). They are not signed. The
Linux build runs the start check with its default DSN mapped to an empty SQLite
database:

```
python packaging/build.py --smoke-test --package
```

The Windows runner has no ODBC driver for such a database, so the Windows build is
only checked file by file. The workflow uses no secret, and its actions are pinned
to the commit of their release.

For a version tag, a last job drafts the GitHub release. It checks that the tag is
the version of `src/resources/settings/version.yaml`, attaches the Windows folder
compressed as `Luck-<version>-windows-x64-unsigned.zip` (with a `Luck` folder
inside), the Linux package and `SHA256SUMS.txt`, and takes the notes from
`docs/releases/<version>.md`. Write that file before the tag:
`tests/unit/test_ciWorkflow.py` fails without the notes of the version of
`version.yaml`. The release stays a draft until the maintainer reviews it and
publishes it on GitHub; users and the update check of LUCK only see published
releases. This job is the only one that may write to the repository, with the
token of the run.

## 9. Before committing

- Run the tests in tiers (section 6): the tests chosen
  for the change (`python tests/selectTests.py --run`); the full suite, in parallel,
  when the selector asks for it, at the end of a batch of tasks and before pushing
  the release branch; on Linux the same tier when the change depends on the
  operating system (paths, ODBC, windows and display, fonts, packaging). After a
  failure, run the failed tests again (`python -m pytest --lf`) and then the tier once. When the
  change affects them, also the documentation (section 7) and a build (section 8).
  The CI workflow runs the full suite on both systems for the pull request into
  `main`: check that it passed before merging it.
- Follow the [contributing page](wiki/EN-Contributing.md): English for files, code
  and commit messages, the project's camelCase names, and Conventional Commits.
