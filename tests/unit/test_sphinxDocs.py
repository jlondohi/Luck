"""The code reference of LUCK, built by Sphinx from docs/source (LUCK-129).

The reference documents each module with the name the code imports it with
('Luck', 'MyPackages.*'), so every module is imported once and the type hints link
to the documented objects. The build must end without warnings, and it must not
create the folders of LUCK in the user folder of whoever builds it, because
importing Luck.py creates them.

The build needs the packages of requirements-docs.txt: without them the build test
is skipped.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

repoDir = Path(__file__).resolve().parents[2]
docsSourceDir = repoDir / 'docs' / 'source'


def automoduleNames():
    """Names of the modules that the .rst files of the reference document."""
    names = []
    for rstFile in sorted(docsSourceDir.glob('*.rst')):
        names += re.findall(r'^\.\. automodule:: (\S+)', rstFile.read_text(encoding='utf-8'), flags=re.M)
    return names


def testModulesAreDocumentedWithTheirImportNames():
    names = automoduleNames()
    assert names, 'The reference documents no module'
    wrongNames = [name for name in names if name == 'src' or name.startswith('src.')]
    assert wrongNames == [], f'Modules documented with the repository path instead of their import name: {wrongNames}'


def testOnlyTheSrcFolderIsOnThePath():
    confText = (docsSourceDir / 'conf.py').read_text(encoding='utf-8')
    insertedPaths = re.findall(r'sys\.path\.insert\(\s*0\s*,\s*str\((\w+)\)\s*\)', confText)
    assert insertedPaths == ['srcDir']


@pytest.fixture(scope='module')
def docsBuild(tmp_path_factory):
    """Builds the reference with warnings as errors, with a temporary user folder."""
    pytest.importorskip('sphinx', reason='The documentation packages (requirements-docs.txt) are not installed')
    pytest.importorskip('sphinx_rtd_theme', reason='The documentation packages (requirements-docs.txt) are not installed')
    pytest.importorskip('sphinx_autodoc_typehints', reason='The documentation packages (requirements-docs.txt) are not installed')
    userDir = tmp_path_factory.mktemp('user')
    outputDir = tmp_path_factory.mktemp('html')
    environment = dict(os.environ, LOCALAPPDATA=str(userDir), XDG_DATA_HOME=str(userDir), QT_QPA_PLATFORM='offscreen')
    result = subprocess.run(
        [sys.executable, '-m', 'sphinx', '-W', '--keep-going', '-E', '-q', '-b', 'html', str(docsSourceDir), str(outputDir)],
        cwd=str(repoDir), env=environment, capture_output=True, text=True, timeout=600,
    )
    return result, userDir, outputDir


def testTheReferenceBuildsWithoutWarnings(docsBuild):
    result, userDir, outputDir = docsBuild
    assert result.returncode == 0, result.stdout + result.stderr
    assert (outputDir / 'index.html').is_file()


def testTheBuildDoesNotTouchTheUserFolder(docsBuild):
    result, userDir, outputDir = docsBuild
    assert list(userDir.iterdir()) == []
