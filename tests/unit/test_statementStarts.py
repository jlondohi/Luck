# SPDX-License-Identifier: GPL-3.0-or-later
"""Place where each query starts in the editor text.

"Go to query" of the status table puts the editor cursor where the query of a row
starts. The queries that run are the statements of the text without comments, so
``statementStarts`` must give one place per statement, in the same order, and each
place must be the first character of the query, not a comment or a space before it.
"""
import pytest

from MyPackages.utils import execute_methods
from MyPackages.core.sqlText import splitSqlStatements, statementStarts


def runStatements(text):
    """The statements that runQueries receives for `text`."""
    return splitSqlStatements(execute_methods.cleanQ(None, text))


@pytest.mark.parametrize('text, expected', [
    ('SELECT 1', [0]),
    ('SELECT 1;\nSELECT 2;', [0, 10]),
    ('  \n  SELECT 1', [5]),
    ('-- note\nSELECT 1;', [8]),
    ('/* a; b */ SELECT 1', [11]),
    ("SELECT ';' AS x;SELECT 2", [0, 16]),
    ("'text' AS x", [0]),
    ('SELECT 1;;  ;\n-- only a comment;\nSELECT 2', [0, 33]),
    ('', []),
    ('-- nothing to run', []),
])
def testEachStatementStartsAtItsFirstCharacter(text, expected):
    assert statementStarts(text) == expected


@pytest.mark.parametrize('text', [
    'SELECT 1;\nSELECT 2;\n\nSELECT 3',
    "-- head\nSELECT 'a;b' AS x; /* ; */ SELECT \"c;\" FROM t; -- end;\n",
    'SELECT 1; -- c1\n-- c2;\n/* only; a comment */;\nUPDATE t SET a = `x;y`',
    'SELECT 1 /* open comment',
    "SELECT 'unterminated; quote",
])
def testThereIsOnePlacePerStatementThatRuns(text):
    starts = statementStarts(text)
    statements = runStatements(text)

    assert len(starts) == len(statements)
    for start, statement in zip(starts, statements):
        #The query starts with the same word as the statement that runs
        assert text[start:start + 6] == statement[:6]
