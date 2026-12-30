# SPDX-License-Identifier: GPL-3.0-or-later
"""The check of a pack before it is distributed (``--check-pack``) and the build with packs."""
import importlib.util
import re
import sys
from pathlib import Path

import pytest
import yaml

from MyPackages import SilentRun
from MyPackages.AppPaths import AppPaths
from MyPackages.core.packCheck import checkPack
from MyPackages.core.settingPacks import bundledFileName, bundledPack, readPackLayers

repoDir = Path(__file__).resolve().parents[2]


@pytest.fixture
def packs(tmp_path):
    """The packs of the guide of the wiki, as somebody copies them."""
    root = tmp_path / 'packs'
    page = (repoDir / 'docs' / 'wiki' / 'EN-Writing-a-pack.md').read_text(encoding='utf-8')
    for name, text in re.findall(r'```yaml\n# packs/(\S+)\n(.*?)```', page, re.S):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding='utf-8')
    return root


def change(path, text):
    path.write_text(text, encoding='utf-8')


#The check
#---------
def testThePacksOfTheGuideAreRight(packs):
    assert checkPack(packs / 'acme', '1.3.0') == ([], [], {
        'name': 'Acme', 'version': '1.0.0', 'assistants': 1, 'templates': 1, 'words': 2, 'data sources': 1, 'options': 3})
    assert checkPack(packs / 'acme-finance', '1.3.0')[:2] == ([], [])
    spanish = (repoDir / 'docs' / 'wiki' / 'ES-Escribir-un-paquete.md').read_text(encoding='utf-8')
    english = (repoDir / 'docs' / 'wiki' / 'EN-Writing-a-pack.md').read_text(encoding='utf-8')
    assert re.findall(r'```yaml\n.*?```', spanish, re.S) == re.findall(r'```yaml\n.*?```', english, re.S)


def testTheDefaultPackHasNoProblemsNorNotes(srcPath):
    assert checkPack(AppPaths(srcPath).settingPacksDir / 'default', '1.2.0')[:2] == ([], [])


def testEveryProblemIsSaidAtOnce(packs):
    pack = packs / 'acme'
    change(pack / 'pack.yaml', 'id: acme\nname: Acme\nformat: 1\noptions: {history-rows: 0}\n')
    change(pack / 'config_assistant.yaml', 'Bad: 3\n')
    change(pack / 'data-sources.yaml', 'dsn_warehouse: {confirm-change: true}\n')
    problems, _, _ = checkPack(pack, '1.3.0')
    assert len(problems) == 3
    assert all(any(text in problem for problem in problems) for text in ('history-rows', "'Bad'", 'confirm-change'))


@pytest.mark.parametrize('spoil, problem', [
    (lambda packs: (packs / 'acme-finance' / 'pack.yaml').unlink(), 'has no pack.yaml'),
    (lambda packs: (packs / 'acme' / 'pack.yaml').unlink(), 'acme'),
    (lambda packs: change(packs / 'acme-finance' / 'pack.yaml', 'id: acme-finance\nname: F\nformat: 9'), 'format 9')])
def testAPackThatLuckWouldNotUseIsAProblem(packs, spoil, problem):
    spoil(packs)
    [found] = checkPack(packs / 'acme-finance', '1.3.0')[0]
    assert problem in found


def testWhatIsProbablyAMistakeIsANote(packs):
    pack = packs / 'acme'
    text = (pack / 'pack.yaml').read_text(encoding='utf-8')
    change(pack / 'pack.yaml', text.replace('- Sales by month', '- Sales by month\n- Missing') + 'tree-asistants: []\n')
    change(pack / 'config_assistant.yaml', "Sales by month: DROP TABLE {table}\nCount: DELETE FROM {table}\n"
                                           "Login: SELECT 1 -- password = hunter2\n")
    change(pack / 'notes.xlsx', '')
    change(pack / 'README.md', '')
    problems, notes, _ = checkPack(pack, '1.3.0')
    assert problems == [] and len(notes) == 6
    assert all(any(text in note for note in notes) for text in (
        'notes.xlsx', 'config_assistant.yaml:3', 'tree-asistants', "'Missing'", "'Sales by month'", "'Count'"))


def testTheCommandLineSaysTheResult(packs, capsys):
    assert SilentRun.reportPackCheck(packs / 'acme', '1.3.0') == 0
    assert capsys.readouterr().out.splitlines() == [
        'Acme 1.0.0', 'assistants: 1, templates: 1, words: 2, data sources: 1, options: 3', 'LUCK can use the pack.']
    change(packs / 'acme' / 'pack.yaml', 'id: other')
    assert SilentRun.reportPackCheck(packs / 'acme', '1.3.0') == 2
    assert 'LUCK cannot use the pack.' in capsys.readouterr().err


#The build with packs
#--------------------
@pytest.fixture
def luckBuild():
    spec = importlib.util.spec_from_file_location('luckBuildPacks', repoDir / 'packaging' / 'build.py')
    module = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    spec.loader.exec_module(module)
    yield module
    sys.path[:] = path


def testABuildBringsThePacksAndUsesTheLastOne(luckBuild, packs, tmp_path):
    folders = [packs / 'acme', packs / 'acme-finance']
    (packs / 'acme' / 'notes.txt').write_text('internal', encoding='utf-8')
    target = tmp_path / 'resources' / 'packs'
    target.mkdir(parents=True)
    assert luckBuild.packProblems(folders) == []
    luckBuild.includePacks(folders, target)
    assert bundledPack(target) == 'acme-finance'
    assert [pack['id'] for pack in readPackLayers(target, 'acme-finance', '1.3.0')] == ['acme', 'acme-finance']
    assert not (target / 'acme' / 'notes.txt').exists()


def testABuildWithoutPacksIsTheUsualOne(luckBuild, tmp_path):
    assert luckBuild.packProblems([]) == []
    luckBuild.includePacks([], tmp_path)
    assert list(tmp_path.iterdir()) == [] and bundledPack(tmp_path) == ''


@pytest.mark.parametrize('names, problem', [
    (['acme-finance'], "needs the pack 'acme'"), (['acme', 'acme'], 'different names'), (['missing'], 'not a folder')])
def testWrongPacksStopTheBuildBeforeItStarts(luckBuild, packs, names, problem):
    [found] = luckBuild.packProblems([packs / name for name in names])
    assert problem in found


@pytest.mark.parametrize('content', ['settings-pack: ../acme', 'settings-pack: 3', '- a', 'x: ['])
def testAWrongNameInTheBuildIsNoPack(tmp_path, content):
    (tmp_path / bundledFileName).write_text(content, encoding='utf-8')
    assert bundledPack(tmp_path) == ''


def testTheAdministratorIsOverThePackOfTheBuild(packs, tmp_path, monkeypatch, srcPath):
    import importlib
    import shutil
    Luck = importlib.import_module('Luck')
    base = tmp_path / 'app'
    for name in ('settings', 'packs'):
        shutil.copytree(AppPaths(srcPath).resourcesDir / name, base / 'resources' / name)
    shutil.copytree(packs / 'acme', base / 'resources' / 'packs' / 'acme')
    (base / 'resources' / 'packs' / bundledFileName).write_text('settings-pack: acme', encoding='utf-8')
    settings = tmp_path / 'user'
    settings.mkdir()
    policy = tmp_path / 'system' / 'policy.yaml'
    policy.parent.mkdir()
    monkeypatch.setattr(Luck, 'baseDir', base)
    monkeypatch.setattr(Luck, 'settingsDir', settings)
    monkeypatch.setattr('MyPackages.AdminPolicy.policyFilePath', lambda: policy)
    used = lambda: yaml.safe_load((settings / 'inherited.yaml').read_text(encoding='utf-8'))['pack']
    Luck.prepareEnvironment()
    assert used() == 'acme'
    policy.write_text("locked: {settings-pack: ''}", encoding='utf-8')
    Luck.prepareEnvironment()
    assert used() == ''
