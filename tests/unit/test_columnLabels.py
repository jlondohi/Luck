# SPDX-License-Identifier: GPL-3.0-or-later
"""The texts of "Go to line, column" and of the cursor position name the column.

The second number of the dialog (`goToLineBlock`) and of the status bar is the column
of the cursor; "block" names the parts of a script marked with --#- and the execution
of several queries. The keys keep their names (line-block, goto...); only the texts changed.
"""
import pytest
import yaml

from MyPackages.AppPaths import AppPaths

#(section, key) of every text about the line and the column
columnTexts = [('go', 'goto'), ('tooltips', 'sb7'), ('status-bar', 'line-block'),
               ('status-bar', 'goto-msg'), ('status-bar', 'goto-invalid')]
columnWords = {'en-US': ('column', 'col'), 'es-CO': ('columna', 'col')}


def loadLanguage(srcPath, language):
    with open(AppPaths(srcPath).i18nDir / f'{language}.yaml', encoding='utf-8') as file:
        return yaml.safe_load(file)


@pytest.mark.parametrize('language', sorted(columnWords))
@pytest.mark.parametrize('section, key', columnTexts)
def testTheTextsNameTheColumnNotABlock(srcPath, language, section, key):
    text = str(loadLanguage(srcPath, language)[section][key]).lower()

    assert 'block' not in text and 'bloque' not in text
    assert any(word in text for word in columnWords[language])


@pytest.mark.parametrize('language', sorted(columnWords))
def testTheStatusBarHasTheLineAndTheColumn(srcPath, language):
    """MainWindow and MyPlainTextEdit unpack the two labels: _line, _block = ..."""
    labels = loadLanguage(srcPath, language)['status-bar']['line-block']

    assert isinstance(labels, list) and len(labels) == 2
    assert labels[1] == 'Col'
