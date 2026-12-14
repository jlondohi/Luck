"""Names renamed in English, with their former names kept as deprecated aliases.

``showAcercaDe`` became ``showAbout``, ``firstConexionSignal`` became ``firstConnectionSignal``
and the module and class ``AsynTree`` became ``AsyncTree``: the former names still work until a
later version removes them. The language keys ``wating``, ``analize-query1`` and
``analize-query2`` became ``waiting``, ``analyze-query1`` and ``analyze-query2``; a language file
written before (a custom one) still shows its texts.
"""
import copy
import importlib

import pytest
import yaml

from MyPackages.AsyncTree import AsyncTree
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import window_methods
from MyPackages.utils.window_methods import adoptRenamedLanguageKeys, renamedLanguageKeys


def testTheFormerTreeModuleGivesTheNewClass():
    formerModule = importlib.import_module('MyPackages.AsynTree')
    from MyPackages import AsynTree

    assert formerModule.AsynTree is AsyncTree
    assert AsynTree is AsyncTree
    assert 'Deprecated' in formerModule.__doc__


def testTheFormerAboutMethodIsTheNewOne():
    assert MainWindow.showAcercaDe is MainWindow.showAbout is window_methods.showAbout
    assert not hasattr(window_methods, 'showAcercaDe')


def testTheFormerSignalIsTheNewOne(qapp):
    #A connection made through either name receives the emissions of the other
    assert MainWindow.firstConexionSignal is MainWindow.firstConnectionSignal


def keyValue(texts, path):
    for key in path:
        texts = texts[key]
    return texts


@pytest.fixture
def bundledEnglish(srcPath):
    with open(srcPath / 'resources' / 'i18n' / 'en-US.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)


def withFormerKeys(texts):
    """A copy of a language file as it was written before the rename."""
    texts = copy.deepcopy(texts)
    for newPath, oldPath in renamedLanguageKeys:
        section = keyValue(texts, newPath[:-1])
        section[oldPath[-1]] = section.pop(newPath[-1])
    return texts


def testTheBundledLanguageFilesUseOnlyTheNewKeys(srcPath):
    for name in ('en-US.yaml', 'es-CO.yaml'):
        with open(srcPath / 'resources' / 'i18n' / name, encoding='utf-8') as file:
            texts = yaml.safe_load(file)
        for newPath, oldPath in renamedLanguageKeys:
            assert keyValue(texts, newPath)
            assert oldPath[-1] not in keyValue(texts, oldPath[:-1])
        assert adoptRenamedLanguageKeys(texts) == []


def testALanguageFileWithTheFormerKeysStillShowsItsTexts(bundledEnglish, tmp_path):
    path = tmp_path / 'xx-XX.yaml'
    path.write_text(yaml.safe_dump(withFormerKeys(bundledEnglish), allow_unicode=True), encoding='utf-8')
    language = YamlHandler(str(path))

    adopted = adoptRenamedLanguageKeys(language.index)

    assert adopted == ['execution.status.waiting', 'ai.analyze-query1', 'ai.analyze-query2']
    assert language.getNested('execution', 'status', 'waiting') == 'Waiting'
    assert language.getNested('ai', 'analyze-query1') == 'Analyze query with AI'
    assert 'wating' in yaml.safe_load(path.read_text(encoding='utf-8'))['execution']['status']


def testANewKeyIsNotReplacedByItsFormerOne(bundledEnglish):
    texts = copy.deepcopy(bundledEnglish)
    texts['execution']['status']['wating'] = 'Former text'

    assert adoptRenamedLanguageKeys(texts) == []
    assert texts['execution']['status']['waiting'] == 'Waiting'


@pytest.mark.parametrize('texts', [{}, {'ai': None}, {'execution': {'status': 'not a dict'}}])
def testAFileWithoutTheKeysIsLeftAsItIs(texts):
    before = copy.deepcopy(texts)

    assert adoptRenamedLanguageKeys(texts) == []
    assert texts == before
