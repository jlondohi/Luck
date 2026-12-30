# SPDX-License-Identifier: GPL-3.0-or-later
"""Requirement files of LUCK.

``requirements.txt`` holds only what the application needs to run; the tools to
develop, document and build LUCK are in ``requirements-dev.txt``,
``requirements-docs.txt`` and ``requirements-build.txt``, which include it. These tests
read the files and the imports of ``src`` without installing anything.
"""
import ast
import importlib.metadata
import re
import sys
from pathlib import Path

import pytest

repoDir = Path(__file__).resolve().parents[2]
runtimeFile = repoDir / 'requirements.txt'
constraintsFile = repoDir / 'constraints.txt'
toolFiles = {name: repoDir / name for name in ('requirements-dev.txt', 'requirements-docs.txt',
                                                'requirements-build.txt')}

#Tools that must never be runtime dependencies
toolPackages = {'pytest', 'pytest-qt', 'pytest-xdist', 'coverage', 'qt6-applications', 'sphinx', 'sphinx-autodoc-typehints',
                'sphinx-rtd-theme', 'pyinstaller', 'pyinstaller-hooks-contrib', 'nuitka', 'pyarmor', 'cython',
                'ordered-set', 'zstandard'}
#Modules imported by src that are not installed on purpose: features that are disabled.
##None since UploadDBWidget, which imported one, was retired
disabledFeatureModules = set()
#Packages removed because nothing imports them
unusedPackages = {'regex', 'datetime', 'tqdm', 'pyjwt', 'cryptography'}
#Runtime dependencies that src does not import, with the reason they are needed
indirectDependencies = {
    'tzdata': 'zoneinfo reads the time zones from it on Windows, which has no data of its own',
}
#Packages that LUCK no longer needs: polars writes the results and xlsxwriter the Excel files
removedPackages = {'pandas', 'pyarrow', 'numpy'}


def normalize(name):
    """Normalized name of a distribution (PEP 503)."""
    return re.sub(r'[-_.]+', '-', name).lower()


def readRequirements(path):
    """Return the included files and the {name: line} requirements of a requirement file."""
    includes, requirements = [], {}
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        if line.startswith('-r '):
            includes.append(line[3:].strip())
            continue
        if line.startswith('-c '):
            #The constraints file is checked by its own tests
            continue
        name = normalize(re.match(r'[A-Za-z0-9_.\-]+', line).group(0))
        assert name not in requirements, f'{name} is declared twice in {path.name}'
        requirements[name] = line
    return includes, requirements


def localModules(*folders):
    """Names of the modules and packages written in the given folders."""
    return {path.stem if path.suffix == '.py' else path.name
            for folder in folders for path in folder.rglob('*')
            if (path.suffix == '.py' or path.is_dir()) and '__pycache__' not in path.parts}


def thirdPartyImports(srcDir):
    """Top-level modules imported by the code of a folder that are not standard or of LUCK."""
    modules = set()
    for path in srcDir.rglob('*.py'):
        if '__pycache__' in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module.split('.')[0])
    return {module for module in modules
            if module not in sys.stdlib_module_names and module not in localModules(srcDir, srcDir.parent / 'src')}


def testEveryRequirementFileExists():
    assert runtimeFile.is_file()
    for path in toolFiles.values():
        assert path.is_file(), path.name


def testTheRuntimeFileHasNoTools():
    includes, requirements = readRequirements(runtimeFile)

    assert includes == []
    assert not toolPackages & set(requirements), toolPackages & set(requirements)


@pytest.mark.parametrize('name', sorted(toolFiles))
def testEachToolFileIncludesTheRuntimeFile(name):
    includes, requirements = readRequirements(toolFiles[name])

    assert includes == ['requirements.txt']
    #A tool file does not declare again a runtime dependency
    assert not set(requirements) & set(readRequirements(runtimeFile)[1])


def testPyInstallerIsDeclaredOnce():
    files = [runtimeFile, *toolFiles.values()]
    declarations = [path.name for path in files if 'pyinstaller' in readRequirements(path)[1]]

    assert declarations == ['requirements-build.txt']


def testTheDiscardedBuildToolsAreNotDeclared():
    #Design decision: no compilation or obfuscation of the code
    for path in [runtimeFile, *toolFiles.values()]:
        declared = set(readRequirements(path)[1])
        assert not {'nuitka', 'pyarmor', 'cython', 'ordered-set', 'zstandard'} & declared, path.name


def testEveryThirdPartyImportOfSrcIsARuntimeDependency(srcPath):
    declared = set(readRequirements(runtimeFile)[1])
    distributions = importlib.metadata.packages_distributions()
    missing = []
    for module in sorted(thirdPartyImports(srcPath) - disabledFeatureModules):
        names = {normalize(name) for name in distributions.get(module, [])}
        if not names & declared:
            missing.append(f'{module} ({", ".join(sorted(names)) or "not installed"})')

    assert missing == []


def testEveryVersionIsPinned():
    #The versions tested are installed, never a newer one by surprise
    for path in [runtimeFile, *toolFiles.values()]:
        unpinned = [line for line in readRequirements(path)[1].values()
                    if not re.fullmatch(r'[A-Za-z0-9_.\-]+==[0-9][0-9A-Za-z.]*', line)]
        assert unpinned == [], path.name


def testThePackagesWithNoUseAreNotDeclared():
    for path in [runtimeFile, *toolFiles.values()]:
        declared = set(readRequirements(path)[1])
        assert not unusedPackages & declared, path.name


def testEveryRuntimeDependencyIsUsed(srcPath):
    distributions = importlib.metadata.packages_distributions()
    imported = {normalize(name) for module in thirdPartyImports(srcPath)
                for name in distributions.get(module, [])}
    unused = set(readRequirements(runtimeFile)[1]) - imported - set(indirectDependencies)

    assert unused == set()


def testPandasAndPyarrowAreNeitherDeclaredNorImported(srcPath):
    declared = set(readRequirements(runtimeFile)[1]) | set(readRequirements(constraintsFile)[1])
    distributions = importlib.metadata.packages_distributions()
    imported = {normalize(name) for module in thirdPartyImports(srcPath)
                for name in distributions.get(module, [module])}

    assert removedPackages & declared == set()
    assert removedPackages & imported == set()
    assert 'to_pandas' not in ''.join(path.read_text(encoding='utf-8') for path in srcPath.rglob('*.py'))


def testEveryThirdPartyImportOfTheTestsIsADevelopmentDependency():
    declared = set(readRequirements(runtimeFile)[1]) | set(readRequirements(toolFiles['requirements-dev.txt'])[1])
    distributions = importlib.metadata.packages_distributions()
    missing = []
    for module in sorted(thirdPartyImports(repoDir / 'tests')):
        names = {normalize(name) for name in distributions.get(module, [])}
        if not names & declared:
            missing.append(f'{module} ({", ".join(sorted(names)) or "not installed"})')

    assert missing == []


def declaredPackages():
    """Every package declared by the four requirement files."""
    declared = set()
    for path in [runtimeFile, *toolFiles.values()]:
        declared |= set(readRequirements(path)[1])
    return declared


def testTheRuntimeFileAppliesTheConstraints():
    #Every tool file includes the runtime file, so they all apply the constraints
    lines = [line.strip() for line in runtimeFile.read_text(encoding='utf-8').splitlines()]

    assert '-c constraints.txt' in lines
    assert constraintsFile.is_file()


def testEveryConstraintIsPinnedAndIsNotADeclaredPackage():
    includes, constraints = readRequirements(constraintsFile)

    assert includes == []
    assert constraints
    assert [line for line in constraints.values() if not re.fullmatch(r'[A-Za-z0-9_.\-]+==[0-9][0-9A-Za-z.]*', line)] == []
    assert not set(constraints) & declaredPackages()


def testEveryInstalledIndirectDependencyIsConstrained():
    #Walk the requirements of the installed declared packages (markers of this system)
    from packaging.requirements import Requirement
    constrained = set(readRequirements(constraintsFile)[1])
    declared = declaredPackages()
    installed = {normalize(dist.metadata['Name']): dist for dist in importlib.metadata.distributions()}
    seen, pending, missing = set(), [name for name in declared if name in installed], set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        for text in installed[name].requires or []:
            requirement = Requirement(text)
            if requirement.marker is not None and not requirement.marker.evaluate({'extra': ''}):
                continue
            dependency = normalize(requirement.name)
            if dependency not in declared and dependency not in constrained:
                missing.add(f'{dependency} (needed by {name})')
            if dependency in installed:
                pending.append(dependency)

    assert sorted(missing) == []
