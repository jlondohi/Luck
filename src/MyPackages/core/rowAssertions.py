# SPDX-License-Identifier: GPL-3.0-or-later
"""
Data-quality assertions written in the comments of a script, without Qt.

A line comment ``--#assert <condition>`` checks the number of rows of the statement that
follows it (or of the statement it is written in). The conditions are ``empty``,
``not empty`` and ``rows <operator> <number>``, with the operators ``=``, ``==``, ``!=``,
``<>``, ``<``, ``<=``, ``>`` and ``>=``; a statement may have several, and all of them must
hold. They are comments, so the database never sees them, and the navigation between
block headings (``--#-``) is not changed.
"""
import operator
import re
from dataclasses import dataclass

from MyPackages.core.sqlText import byteOrderMark, isHintComment, iterSqlSegments

#A line comment that is an assertion; the rest of the line is its condition
assertionComment = re.compile(r'--#assert\b(.*)', re.IGNORECASE | re.DOTALL)
#The conditions
rowsCondition = re.compile(r'rows\s*(==|=|!=|<>|<=|>=|<|>)\s*(\d+)', re.IGNORECASE)
operators = {'==': operator.eq, '=': operator.eq, '!=': operator.ne, '<>': operator.ne,
             '<': operator.lt, '<=': operator.le, '>': operator.gt, '>=': operator.ge}


class AssertionSyntaxError(ValueError):
    """An assertion whose condition is not one of the known forms."""


@dataclass(frozen=True)
class RowAssertion:
    """
    A condition on the number of rows of a statement.

    Attributes:
        text (str): The condition as written (for the messages).
        operatorText (str): The operator, such as '>='.
        value (int): The number of rows it compares with.
    """
    text: str
    operatorText: str
    value: int

    def holds(self, rows: int) -> bool:
        """Return True when a result of `rows` rows meets the condition."""
        return operators[self.operatorText](rows, self.value)


def parseAssertion(condition: str) -> RowAssertion:
    """
    Read the condition of an assertion.

    Args:
        condition (str): The text after ``--#assert``.

    Returns:
        RowAssertion: The condition.

    Raises:
        AssertionSyntaxError: When the condition is not ``empty``, ``not empty`` or
            ``rows <operator> <number>``.
    """
    text = ' '.join(condition.split())
    lowered = text.lower()
    if lowered == 'empty':
        return RowAssertion(text, '==', 0)
    if lowered == 'not empty':
        return RowAssertion(text, '>=', 1)
    match = rowsCondition.fullmatch(text)
    if match:
        return RowAssertion(text, match.group(1), int(match.group(2)))
    raise AssertionSyntaxError(f"Unknown assertion '--#assert {text}': use 'empty', 'not empty' "
                               "or 'rows <operator> <number>'")


def statementAssertions(text: str) -> list[list[RowAssertion]]:
    """
    Return the assertions of each statement of `text`.

    The list has one entry per statement, in the order of ``statementStarts`` (the
    statements that ``splitSqlStatements`` returns for the text without comments). An
    assertion belongs to the statement it is written in, or to the next one that starts;
    one after the last statement belongs to none.

    Args:
        text (str): The SQL text, with its comments.

    Returns:
        list[list[RowAssertion]]: The assertions of each statement (empty lists when none).

    Raises:
        AssertionSyntaxError: When an assertion is not written in a known form.
    """
    statements = []
    pending = []
    started = False
    for kind, chunk in iterSqlSegments(text):
        if kind == 'lineComment' and not isHintComment(kind, chunk):
            match = assertionComment.fullmatch(chunk.rstrip('\r'))
            if match:
                pending.append(parseAssertion(match.group(1)))
        elif kind == 'code':
            for char in chunk:
                if char == ';':
                    if started:
                        statements.append(pending)
                        pending = []
                    started = False
                elif not started and not char.isspace() and char != byteOrderMark:
                    started = True
        elif kind == 'quoted' or isHintComment(kind, chunk):
            #Quotes and optimizer hints are kept without comments: they start a statement
            started = True
    if started:
        statements.append(pending)
    return statements


def failedAssertions(assertions: list[RowAssertion], rows: int) -> list[RowAssertion]:
    """Return the assertions that a result of `rows` rows does not meet."""
    return [assertion for assertion in assertions if not assertion.holds(rows)]
