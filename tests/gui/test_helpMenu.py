# SPDX-License-Identifier: GPL-3.0-or-later
"""The help menu opens the documentation and the page of the problems in the browser."""
import pytest

from MyPackages.utils import window_methods
from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)


@pytest.fixture
def opened(monkeypatch):
    addresses = []
    monkeypatch.setattr(window_methods, 'openWithSystem', lambda target, isUrl=False: addresses.append(target) or True)
    return addresses


@pytest.mark.parametrize('language, page', [
    ('en-US', 'EN-First-steps'), ('es-CO', 'ES-Primeros-pasos'), ('es-ES', 'ES-Primeros-pasos'),
    ('pt-BR', 'EN-First-steps'), (None, 'EN-First-steps')])
def testTheDocumentationOpensInTheLanguageOfLuck(mainWindow, opened, language, page):
    mainWindow.lgg = language

    mainWindow.actionDocumentation.trigger()

    assert opened == [f'https://github.com/jlondohi/Luck/wiki/{page}']


def testAProblemIsReportedInThePublicRepository(mainWindow, opened):
    mainWindow.actionReportProblem.trigger()

    assert opened == ['https://github.com/jlondohi/Luck/issues']


def testThePagesOfTheDocumentationExist(srcPath):
    for page in window_methods.documentationPages.values():
        assert (srcPath.parent / 'docs' / 'wiki' / f'{page}.md').is_file()


def testTheHelpMenuStartsWithTheDocumentation(mainWindow):
    actions = [action for action in mainWindow.menuHelp.actions() if not action.isSeparator()]

    assert actions[:4] == [mainWindow.actionDocumentation, mainWindow.actionReportProblem,
                           mainWindow.actionAbout, mainWindow.actionUpdate]
