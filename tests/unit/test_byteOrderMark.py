# SPDX-License-Identifier: GPL-3.0-or-later
"""A UTF-8 byte order mark never reaches the database.

Many Windows editors (and PowerShell 5.1) start a UTF-8 file with a byte order mark.
Read with the 'utf-8' codec, it became an invisible U+FEFF before the first statement,
and the database refused it (Impala: "Syntax error ... Unexpected character").
"""
import codecs

import pytest

from MyPackages import SilentRun
from MyPackages.utils import execute_methods
from MyPackages.utils.file_methods import readScript
from helpers.fakes import FakeConnection, FakeCursor, makeFakeMain

bom = '﻿'


def cleanQ(sql):
    return execute_methods.cleanQ(makeFakeMain(), sql)


def writeWithBom(path, text):
    path.write_bytes(codecs.BOM_UTF8 + text.replace('\n', '\r\n').encode('utf-8'))
    return path


def testAScriptWithABomIsReadWithoutIt(tmp_path):
    script = writeWithBom(tmp_path / 'q.sql', 'SELECT ñ\nFROM t')

    assert readScript(script) == 'SELECT ñ\nFROM t'


def testAScriptWithoutABomIsReadAsBefore(tmp_path):
    script = tmp_path / 'q.sql'
    script.write_text('SELECT 1', encoding='utf-8')

    assert readScript(script) == 'SELECT 1'


@pytest.mark.parametrize('text, expected', [
    (f'{bom}SELECT 1', 'SELECT 1'),
    (f'SELECT 1;\n{bom}SELECT 2', 'SELECT 1;\nSELECT 2'),
    (f"SELECT '{bom}' AS mark", f"SELECT '{bom}' AS mark"),     #inside quotes it is data
])
def testCleanQRemovesTheMarkOutsideQuotes(text, expected):
    assert cleanQ(text) == expected


def testTheStatementOfAMarkStartsAfterIt():
    text = f'{bom}SELECT 1'

    assert execute_methods.statementStarts(text) == [1]


def testTheSilentModeRunsAFileWithABom(tmp_path):
    script = writeWithBom(tmp_path / 'q.sql', 'SELECT 1 AS n;\nSELECT 2 AS n;')
    cursor = FakeCursor(columns=['n'], rows=[(1,)])

    code = SilentRun.runSilent(script, 'LUCK_TEST', connect=lambda *a, **k: FakeConnection(cursor))

    assert code == SilentRun.exitOk
    assert cursor.executed == ['SELECT 1 AS n', 'SELECT 2 AS n']
