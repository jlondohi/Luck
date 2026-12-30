# SPDX-License-Identifier: GPL-3.0-or-later
"""The YAML highlighting of the settings tabs, with the colors of the style profile.

The highlighter runs on a real ``QTextDocument`` with the bundled "classic" profile; the colors
are read from the formats it leaves in each line.
"""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QPlainTextDocumentLayout

from MyPackages.MySyntaxHighlighter import SettingsHighlighter

resourcesDir = Path(__file__).resolve().parents[2] / 'src' / 'resources'
text = ('# A comment\n'
        'file:\n'
        '  new: Ctrl+N  # trailing\n'
        '- word\n'
        'Count: SELECT COUNT(*) FROM {table}\n'
        'size: 12\n'
        "quoted: 'a # b'\n")


@pytest.fixture
def colors() -> dict:
    with open(resourcesDir / 'styles' / 'profiles' / 'classic.yaml', encoding='utf-8') as file:
        profile = yaml.safe_load(file)
    return {name: value[0].lower() for name, value in profile['other_colors'].items()}


@pytest.fixture
def highlighter(qapp):
    with open(resourcesDir / 'styles' / 'profiles' / 'classic.yaml', encoding='utf-8') as file:
        profile = yaml.safe_load(file)
    context = SimpleNamespace(cfg_session=SimpleNamespace(index={'internal_profile': 'Test'}),
                              dict_profiles={'Test': profile})
    document = QTextDocument()
    document.setDocumentLayout(QPlainTextDocumentLayout(document))
    highlighter = SettingsHighlighter(document, context)
    document.setPlainText(text)
    highlighter.rehighlight()
    highlighter.testDocument = document
    return highlighter


def colorAt(highlighter, line: int, column: int):
    """Return the text color the highlighter left at a position, or None."""
    block = highlighter.testDocument.findBlockByNumber(line)
    for formatRange in block.layout().formats():
        if formatRange.start <= column < formatRange.start + formatRange.length:
            return formatRange.format.foreground().color().name().lower()
    return None


def testTheKeysTakeTheColorOfTheCommands(highlighter, colors):
    assert colorAt(highlighter, 1, 0) == colors['command_format']
    assert colorAt(highlighter, 2, 2) == colors['command_format']
    assert colorAt(highlighter, 1, 4) == colors['operator_format']


def testTheCommentsTakeTheirColorAlsoAfterAValue(highlighter, colors):
    assert colorAt(highlighter, 0, 0) == colors['comment_format']
    assert colorAt(highlighter, 2, 16) == colors['comment_format']
    assert colorAt(highlighter, 2, 8) is None


def testAHashInQuotesIsNotAComment(highlighter, colors):
    assert colorAt(highlighter, 6, 11) == colors['strings']


def testTheParametersNumbersAndDashesHaveTheirColors(highlighter, colors):
    assert colorAt(highlighter, 4, 29) == colors['parameter_format']
    assert colorAt(highlighter, 5, 6) == colors['numbers']
    assert colorAt(highlighter, 3, 0) == colors['operator_format']


def testAnotherProfileChangesTheColors(highlighter):
    profile = dict(highlighter.context.dict_profiles['Test'])
    profile['other_colors'] = dict(profile['other_colors'], command_format=['#123456', False])
    highlighter.context.dict_profiles['Other'] = profile

    highlighter.updateSettings('Other')

    assert colorAt(highlighter, 1, 0) == '#123456'


def testACommentAfterEmojisIsColoredWhole(highlighter, colors):
    """Qt counts an emoji as two characters."""
    highlighter.testDocument.setPlainText(f"a: '{chr(0x1F43A) * 4}' # {chr(0x1F43A)} end")
    highlighter.rehighlight()

    line = highlighter.testDocument.findBlockByNumber(0)
    start = line.text().index('#') + 4
    assert colorAt(highlighter, 0, start) == colorAt(highlighter, 0, line.length() - 2) == colors['comment_format']
    assert colorAt(highlighter, 0, start - 1) != colors['comment_format']
