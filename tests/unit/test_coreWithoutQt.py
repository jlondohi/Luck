# SPDX-License-Identifier: GPL-3.0-or-later
"""The silent mode and the core of LUCK run without Qt.

``MyPackages.core`` holds the SQL text and the rows of a result, shared by the window and
the silent mode, without Qt. The package ``MyPackages`` loads its classes only when they are
asked for, and ``Luck.py`` loads the interface only when the window starts, so ``--silent``
needs no display and no Qt libraries. Each check runs in a new process, since the test
process has already loaded PyQt6.
"""
import subprocess
import sys

#Python code that makes any import of PyQt6 fail, as on a system without the Qt libraries
blockQt = "import sys; sys.modules['PyQt6'] = None; "


def runPython(code, srcPath, *args):
    return subprocess.run([sys.executable, '-c', code, *args], cwd=srcPath,
                          capture_output=True, text=True, timeout=120)


def testTheSilentModeAndTheCoreLoadNoQtModule(srcPath):
    code = ("import sys; sys.path.insert(0, '.'); "
            "import MyPackages.SilentRun, MyPackages.core.sqlText, MyPackages.core.queryRows, "
            "MyPackages.core.queryRunner, MyPackages.core.metadataCatalog, MyPackages.core.resultProfile, "
            "MyPackages.core.rowAssertions, MyPackages.core.typedParameters, "
            "MyPackages.core.resultCompare, MyPackages.core.queryReview, MyPackages.core.localSql, "
            "MyPackages.core.completionNames, MyPackages.core.queryPlan, MyPackages.core.numberText, "
            "MyPackages.core.settingsCheck, MyPackages.core.settingPacks, MyPackages.core.profileNames, MyPackages.core.systemLanguage, MyPackages.core.preferences, MyPackages.core.packCheck, MyPackages.core.packImport, MyPackages.core.scheduledRuns, MyPackages.core.scheduledRunLog; "
            "print(sorted(name for name in sys.modules if name.startswith('PyQt6')))")
    result = runPython(code, srcPath)

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == '[]'


def testTheListsOfAFileDoNotLoadTheModulesOfTheRows(srcPath, tmp_path):
    """They are the slowest to load, and an editor asks for the lists often."""
    (tmp_path / 'a.sql').write_text('SELECT {a};', encoding='utf-8')
    code = ("import sys; sys.path.insert(0, '.'); from MyPackages import SilentRun; "
            "codes = SilentRun.listStatements(sys.argv[1]), SilentRun.listParameters(sys.argv[1]); "
            "print(codes, [name for name in ('polars', 'xlsxwriter', 'PyQt6') if name in sys.modules], file=sys.stderr)")
    result = runPython(code, srcPath, str(tmp_path / 'a.sql'))

    assert result.returncode == 0, result.stderr
    assert result.stderr.strip() == '(0, 0) []'


def testThePackageStillGivesItsClassesWhenAskedFor(srcPath):
    code = ("import sys; sys.path.insert(0, '.'); import MyPackages; "
            "loaded = 'PyQt6.QtWidgets' in sys.modules; "
            "from MyPackages import YamlHandler, MyFlowLayout; "
            "print(loaded, YamlHandler.__name__, MyFlowLayout.__module__)")
    result = runPython(code, srcPath)

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ['False', 'YamlHandler', 'MyPackages.MyParamsManager']


def testAClassOfThePackageIsTheClassAlsoAfterItsModuleWasImported(srcPath):
    #Python makes each imported module an attribute of its package: the class is kept
    code = ("import sys; sys.path.insert(0, '.'); import MyPackages.SessionHandler; "
            "from MyPackages import SessionHandler; import MyPackages; "
            "print(isinstance(SessionHandler, type), MyPackages.SessionHandler is SessionHandler, "
            "type(sys.modules['MyPackages.SessionHandler']).__name__)")
    result = runPython(code, srcPath)

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ['True', 'True', 'module']


def testAnUnknownNameOfThePackageIsAnAttributeError(srcPath):
    code = ("import sys; sys.path.insert(0, '.'); import MyPackages\n"
            "try:\n    MyPackages.NoSuchClass\nexcept AttributeError as exc:\n    print(exc)")
    result = runPython(code, srcPath)

    assert result.returncode == 0, result.stderr
    assert "has no attribute 'NoSuchClass'" in result.stdout


def testTheSilentModeRunsWhenQtCannotBeLoaded(srcPath, tmp_path, isolatedUserDirs):
    #The DSN does not exist: the file is read and the run stops at the connection (exit code 3)
    script = tmp_path / 'query.sql'
    script.write_text('SELECT 1;', encoding='utf-8')
    code = blockQt + ("import runpy; sys.argv = ['Luck.py'] + sys.argv[1:]; "
                      "runpy.run_path('Luck.py', run_name='__main__')")
    result = runPython(code, srcPath, '--silent', '--path', str(script), '--dsn', 'LUCK_NO_SUCH_DSN')

    assert 'PyQt6' not in result.stderr, result.stderr
    assert result.returncode == 3, result.stderr


def testTheWindowStillNeedsQt(srcPath, isolatedUserDirs):
    #Without --silent, Luck.py loads the interface: with Qt blocked it fails at that point
    code = blockQt + "sys.path.insert(0, '.'); import Luck; Luck.loadInterface()"
    result = runPython(code, srcPath)

    assert result.returncode != 0
    assert 'PyQt6' in result.stderr
