# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for MyPackages.CssHandler (CSS variable substitution)."""
import logging

from MyPackages.CssHandler import CssHandler

sampleCss = """:root {
    --main-color: #112233;
    --font-size: --app:fontSize;
}
QWidget { color: var(--main-color); font-size: var(--font-size); }
QLabel { background: var(--undefined-color); }
"""


def writeCss(folder):
    path = folder / 'theme.css'
    path.write_text(sampleCss, encoding='utf-8')
    return path


def testRootBlockIsRemovedFromContent(tmp_path):
    handler = CssHandler(str(writeCss(tmp_path)), fontSize='12px')

    assert ':root' not in handler.content
    assert ':root' in handler.fullContent


def testVariablesAndUserArgumentsAreApplied(tmp_path):
    handler = CssHandler(str(writeCss(tmp_path)), fontSize='12px')

    assert handler.variables == {'--main-color': '#112233', '--font-size': '12px'}
    assert 'color: #112233' in handler.rendered
    assert 'font-size: 12px' in handler.rendered


def testUndefinedVariablesAreKeptUnchanged(tmp_path):
    handler = CssHandler(str(writeCss(tmp_path)), fontSize='12px')

    assert 'var(--undefined-color)' in handler.rendered


def testUndefinedVariablesAreLoggedAtDebugLevel(tmp_path, caplog):
    """The message had no placeholder for the list, a logging error."""
    caplog.set_level(logging.DEBUG)

    CssHandler(str(writeCss(tmp_path)), fontSize='12px')

    messages = [record.getMessage() for record in caplog.records]
    assert 'Non defined variables: --undefined-color' in messages


def testMissingFileLeavesEmptyContent(tmp_path):
    handler = CssHandler(str(tmp_path / 'missing.css'))

    assert handler.rendered == ''
    assert handler.load() is False
