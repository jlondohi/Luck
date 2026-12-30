# SPDX-License-Identifier: GPL-3.0-or-later
"""Each action of the menus reaches its slot with the connection, in the real window."""
import pytest

from test_MainWindow import userDataDir  # noqa: F401  (fixture)
from test_dsnPerTab import driver, keptConnections, window  # noqa: F401  (fixtures)


def choose(menu, text):
    [action] = [action for action in menu.actions() if text in (action.text(), action.data())]
    action.trigger()


@pytest.mark.parametrize('menu, key', [('menuFontEditor', 'editor-font'), ('menuFontResult', 'result-font')])
def testAFontIsApplied(window, menu, key):
    choose(getattr(window, menu), 'IBM Plex Mono')

    assert window.cfg_session.index['prede_font'][key] == 'IBM Plex Mono'
    font = window.current_etlEditor.document().defaultFont() if key == 'editor-font' else window.current_result.font()
    assert font.family() == 'IBM Plex Mono'


def testALanguageAndAProfileAreApplied(window):
    choose(window.menuLanguage, 'es-CO')
    choose(window.menuProfile, 'Monokai')

    assert window.i18nNes('file', 'reload') == 'Recargar'
    assert window.cfg_session.index['internal_profile'] == 'monokai'


def testATemplateIsInserted(window):
    name, text = next(iter(window.list_tmplts.index.items()))

    choose(window.menuTemplates, name)

    assert window.current_etlEditor.toPlainText() == text.replace('\r\n', '\n')


def testAnAssistantRunsItsQuery(window, monkeypatch):
    queries = []
    monkeypatch.setattr(window, 'runQueries', queries.append)
    monkeypatch.setattr(window, 'identifyTable', lambda: 'db.dogs')
    window.list_assist.index['Mine'] = 'SELECT 1 FROM {table}'
    from MyPackages.utils.create_menus import fillAssistantMenus
    fillAssistantMenus(window)

    choose(window.menuAssistant, 'Mine')

    assert queries == ['SELECT 1 FROM db.dogs']
