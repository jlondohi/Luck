# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller definition of the LUCK build, for Windows and Linux.

Run it through ``packaging/build.py``, which cleans, builds, copies the documents and
checks the result. Directly::

    python -m PyInstaller --noconfirm --clean packaging/pyinstaller/luck.spec -- --optimize 2

One-folder build: the executable and, next to it, the ``_internal`` folder with Python,
the libraries and ``resources``. On Windows a second executable, ``Luck-cli.exe``, is the
same program with a console, for the command line; both share the ``_internal`` folder. ``Luck.py`` finds ``resources`` there through
``sys._MEIPASS``. UPX is not used.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

parser = argparse.ArgumentParser(prog='luck.spec')
parser.add_argument('--optimize', type=int, choices=(0, 1, 2), default=0)
specArgs = parser.parse_args()

#Shared values and helpers of packaging/build.py
moduleSpec = importlib.util.spec_from_file_location('luckBuild', Path(SPECPATH).parent / 'build.py')
luckBuild = importlib.util.module_from_spec(moduleSpec)
moduleSpec.loader.exec_module(luckBuild)

srcDir = luckBuild.srcDir
isWindows = sys.platform == 'win32'

developmentPackages = ['sphinx', 'alabaster', 'babel', 'docutils', 'pytest', '_pytest', 'pytestqt',
                       'Cython', 'pyximport', 'IPython', 'matplotlib', 'tkinter']
#Libraries that polars can use but LUCK does not (the Excel files are written with
##xlsxwriter): left out even when they are installed where LUCK is built
unusedLibraries = ['pandas', 'pyarrow', 'numpy']

#MyPackages must be importable to list its modules
sys.path.insert(0, str(srcDir))

a = Analysis(
    [str(srcDir / 'Luck.py')],
    pathex=[str(srcDir)],
    binaries=[],
    #Every distributed file that is not code, in _internal/resources
    datas=[(str(luckBuild.resourcesDir), luckBuild.resourcesDir.name)],
    #Every module of MyPackages, and xlsxwriter, which writes the Excel files
    ##(ResultExport.writeExcel)
    hiddenimports=collect_submodules('MyPackages') + ['xlsxwriter'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    #Development tools of the environment (documentation, tests, compilers, notebooks)
    ##and unused libraries that library hooks would otherwise bring in; LUCK never imports them
    excludes=developmentPackages + unusedLibraries,
    noarchive=False,
    optimize=specArgs.optimize,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    #The interpreter runs with the optimization of the bytecode (python -O / -OO)
    luckBuild.interpreterOptions(specArgs.optimize),
    exclude_binaries=True,
    name=luckBuild.appName,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    contents_directory=luckBuild.contentsFolder,
    icon=str(srcDir / 'resources' / 'icons' / 'app' / 'icon0.ico') if isWindows else None,
    version=luckBuild.windowsVersionInfo(luckBuild.readVersion()) if isWindows else None,
)
executables = [exe]
if isWindows:
    #The same program with a console: the messages of the command line (silent mode, DSN
    ##commands) are shown in it. It shares the libraries and resources of the folder
    executables.append(EXE(
        pyz,
        a.scripts,
        luckBuild.interpreterOptions(specArgs.optimize),
        exclude_binaries=True,
        name=luckBuild.consoleAppName,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=True,
        disable_windowed_traceback=False,
        contents_directory=luckBuild.contentsFolder,
        icon=str(srcDir / 'resources' / 'icons' / 'app' / 'icon0.ico'),
        version=luckBuild.windowsVersionInfo(luckBuild.readVersion(), luckBuild.consoleAppName),
    ))
coll = COLLECT(
    *executables,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=luckBuild.appName,
)
