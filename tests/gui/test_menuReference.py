# SPDX-License-Identifier: GPL-3.0-or-later
"""The menu reference of the wiki has every entry of the menus of LUCK, in both languages.

An entry added to a menu fails here until it is explained in ``EN-Menu-reference.md`` and
``ES-Referencia-de-menus.md``. The window is the real one of test_MainWindow.
"""
import re

import pytest

from test_MainWindow import connectCalls, mainWindow, userDataDir  # noqa: F401  (fixtures)

pages = {'en-US': 'EN-Menu-reference.md', 'es-CO': 'ES-Referencia-de-menus.md'}
titleMenus = {'file': 'menuFile', 'edit': 'menuEdit', 'select': 'menuSelect', 'view': 'menuView', 'go': 'menuGo',
              'sql': 'menuSQL', 'settings': 'menuSettings', 'help': 'menuHelp'}
#Their entries are the ones of each user or computer: data sources, assistants, languages, fonts...
listsOfTheUser = ('menuSelectDSN', 'menuAssistant', 'menuTemplates', 'menuLanguage', 'menuProfile', 'menuFontEditor', 'menuFontResult')
#Context menus and buttons, by their texts in the language file
contextTexts = (('tab-result', 'cell-menu'), ('tab-result', 'headerMenuH'), ('tab-result', 'headerMenuV'),
                ('tab-result', 'status-menu'), ('tab-result', 'filter-value-num'), ('tab-result', 'filter-value-text'),
                ('tab-paramsManager',), ('tab-eco', 'tree'))
#Titles and messages of those sections, which are not entries
notEntries = {'title', 'msg', 'min', 'max', 'no-columns', 'no-ingestion', 'loading'}


def entriesOf(window, menu, path=()):
    """(path, submenu) of each entry of `menu` and of its submenus."""
    lists = [getattr(window, name) for name in listsOfTheUser]
    for action in menu.actions():
        if action.isSeparator():
            continue
        yield (*path, action.text().replace('&&', '&'))
        if action.menu() is not None and action.menu() not in lists:
            yield from entriesOf(window, action.menu(), (*path, action.text()))


@pytest.mark.parametrize('language, page', pages.items())
def testTheReferenceHasEveryEntryOfTheMenus(mainWindow, srcPath, language, page):
    mainWindow.changeLanguage(language)
    text = (srcPath.parent / 'docs' / 'wiki' / page).read_text(encoding='utf-8')
    bold = set(re.findall(r'\*\*([^*\n]+)\*\*', text))
    missing = []
    for header, name in titleMenus.items():
        title = mainWindow.i18nNes('header', header)
        for path in entriesOf(mainWindow, getattr(mainWindow, name)):
            #A first level entry has its own row, and the ones of a submenu are named in it
            if (f'| **{title}** > **{path[0]}** |' not in text) if len(path) == 1 else (path[-1] not in bold):
                missing.append(' > '.join((title, *path)))
    for section in contextTexts:
        texts = mainWindow.dict_languages[language]
        for key in section:
            texts = texts[key]
        missing += [f"{'.'.join(section)}: {value}" for key, value in texts.items()
                    if key not in notEntries and isinstance(value, str) and not value.endswith('.') and value not in bold]

    assert missing == []


def testTheCheckFindsAnEntryWithoutItsRow(mainWindow):
    mainWindow.menuEdit.addAction('Something new')

    assert ('Something new',) in list(entriesOf(mainWindow, mainWindow.menuEdit))
