"""Query history independent of the language (LUCK-077).

The history used to be saved with the column names and type values of the
language in use, so after a language change ``processHistory`` raised
``ShapeError`` inside a Qt slot and LUCK closed. Now it is stored with internal
names and translated only when shown. The real language files are used; the
session file is written in the isolated user folder of ``conftest``.
"""
import logging
import os
from pathlib import Path
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.AppPaths import AppPaths
from MyPackages.SessionHandler import SessionHandler
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import execute_methods
from helpers.fakes import FakeConfig, makeFakeMain

#History saved by the previous versions, in each language
englishHistory = pl.DataFrame({'Type': ['Single', 'Block'], 'Time': ['2026-12-05 10:00:00', '2026-12-05 09:00:00'],
                               'Query': ['SELECT 1', 'SELECT 2; SELECT 3'], 'Parameters': ['{}', '{}']})
spanishHistory = pl.DataFrame({'Tipo': ['Unitario'], 'Hora': ['2026-12-05 11:00:00'],
                               'Consulta': ['SELECT 4'], 'Parámetros': ['{}']})


@pytest.fixture
def languages(srcPath):
    return {path.stem: YamlHandler(str(path)).index for path in AppPaths(srcPath).i18nDir.glob('*.yaml')}


@pytest.fixture
def makeWindow(languages):
    """Fake MainWindow in `language`, with a real SessionHandler holding `saved` (or nothing)."""
    def build(language, saved=None):
        userDataDir = Path(os.environ['LOCALAPPDATA']) / 'Luck'
        (userDataDir / 'Sessions').mkdir(parents=True, exist_ok=True)
        parent = makeFakeMain(version=FakeConfig({'version': '1.2.0'}), UserDataDir=userDataDir)
        if isinstance(saved, pl.DataFrame):
            #Saved as LUCK does it (saveSessionHistory without arguments)
            handler = SessionHandler(parent)
            handler.history = saved
            handler.saveSessionHistory()
        texts = YamlHandler()
        texts.index = languages[language]
        window = makeFakeMain(dict_languages=languages, i18nNes=texts.getNested,
                              actualSession=SessionHandler(parent), hitoricResult=MagicMock())
        if saved is not None and not isinstance(saved, pl.DataFrame):
            #The history file only holds DataFrames since LUCK-035: any other value can
            ##only be in memory
            window.actualSession.history = saved
            window.actualSession.sessionHistoryExists = True
        for name in ('normalizeHistory', 'historyForDisplay'):
            if hasattr(execute_methods, name):
                setattr(window, name, getattr(execute_methods, name).__get__(window))
        return window
    return build


def shown(window) -> pl.DataFrame:
    return window.hitoricResult.loadData.call_args.args[0]


@pytest.mark.parametrize('saved, language', [(englishHistory, 'es-CO'), (spanishHistory, 'en-US')])
def testAHistoryOfAnotherLanguageIsExtended(makeWindow, saved, language):
    window = makeWindow(language, saved)

    execute_methods.processHistory(window, 'SELECT 9', {})

    history = window.actualSession.history
    assert history.columns == ['type', 'time', 'query', 'params']
    assert history['query'].to_list() == ['SELECT 9'] + saved[saved.columns[2]].to_list()
    assert set(history['type'].to_list()) <= {'single', 'block'}


def testTheHistoryIsSavedWithInternalNamesAndShownTranslated(makeWindow):
    window = makeWindow('es-CO', englishHistory)

    execute_methods.processHistory(window, 'SELECT 9; SELECT 10', {})

    reloaded = SessionHandler(window.actualSession.parent).history
    assert reloaded.columns == ['type', 'time', 'query', 'params']
    assert reloaded['type'].to_list() == ['block', 'single', 'block']
    view = shown(window)
    assert view.columns == ['Tipo', 'Hora', 'Consulta', 'Parámetros']
    assert view['Tipo'].to_list() == ['Bloque', 'Unitario', 'Bloque']


def testANewHistoryIsCreated(makeWindow):
    window = makeWindow('en-US')

    execute_methods.processHistory(window, 'SELECT 1', {'{x}': '1'})

    assert window.actualSession.history.rows() == [('single', window.actualSession.history['time'][0], 'SELECT 1', "{'{x}': '1'}")]
    assert shown(window).columns == ['Type', 'Time', 'Query', 'Parameters']


def testTheHistoryKeepsAtMostOneHundredRows(makeWindow):
    old = pl.DataFrame({'Type': ['Single'] * 100, 'Time': ['t'] * 100, 'Query': [f'q{i}' for i in range(100)],
                        'Parameters': ['{}'] * 100})
    window = makeWindow('es-CO', old)

    execute_methods.processHistory(window, 'SELECT 9', {})

    assert window.actualSession.history.height == 100
    assert window.actualSession.history['query'][0] == 'SELECT 9'


@pytest.mark.parametrize('saved', [pl.DataFrame({'a': ['1'], 'b': ['2']}), ['not', 'a', 'dataframe']])
def testAnUnexpectedHistoryIsRestartedWithoutStoppingTheExecution(makeWindow, saved, caplog):
    window = makeWindow('en-US', saved)

    with caplog.at_level(logging.WARNING):
        execute_methods.processHistory(window, 'SELECT 1', {})

    assert window.actualSession.history['query'].to_list() == ['SELECT 1']
    assert 'query history' in caplog.text


def testTheLoadedHistoryIsShownInTheCurrentLanguage(makeWindow):
    window = makeWindow('en-US', spanishHistory)

    history = window.normalizeHistory(window.actualSession.history)
    view = window.historyForDisplay(history)

    assert view.columns == ['Type', 'Time', 'Query', 'Parameters']
    assert view['Type'].to_list() == ['Single']
