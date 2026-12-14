"""
Review of a query with deterministic rules before it runs, without Qt.

The rules read the text of each statement, outside its quotes and comments, and give a
finding for a common mistake. They use no AI and send nothing anywhere:

- ``select-star``: ``SELECT *`` reads every column, also the ones not needed.
- ``dml-without-where``: an ``UPDATE`` or ``DELETE`` without ``WHERE`` changes every row.
- ``join-without-condition``: a ``JOIN`` without ``ON`` or ``USING`` multiplies the rows
  (an explicit ``CROSS JOIN`` or ``NATURAL JOIN`` is not reported).
- ``drop-or-truncate``: ``DROP`` or ``TRUNCATE`` removes a table or its rows.

``dml-without-where`` and ``drop-or-truncate`` are risky: the window asks before it runs
them. A statement whose text the rules cannot read (an unclosed quote, for example) gives
no finding.
"""
import re
from dataclasses import dataclass

from MyPackages.core.sqlText import iterSqlSegments

#The rules, in the order of their findings, and the risky ones
reviewRules = ('select-star', 'dml-without-where', 'join-without-condition', 'drop-or-truncate')
riskyRules = ('dml-without-where', 'drop-or-truncate')
#The rules on by default: SELECT * is so common that it is only checked when chosen
defaultReviewRules = ('dml-without-where', 'join-without-condition', 'drop-or-truncate')

#Words of the text outside quotes and comments
wordPattern = re.compile(r'[A-Za-z_][A-Za-z_0-9]*|\*|[(),;.]')
#Words that end the part of a JOIN where its condition can be
joinEnds = {'join', 'where', 'group', 'order', 'having', 'limit', 'union', 'except', 'intersect',
            'window', 'qualify', 'offset', 'fetch'}


@dataclass(frozen=True)
class ReviewFinding:
    """
    A finding of the review.

    Attributes:
        rule (str): The rule, one of ``reviewRules``.
        statement (int): The number of the statement, from 1.
        risky (bool): The rule is risky: the statement may change or remove data.
    """
    rule: str
    statement: int
    risky: bool


def codeWords(statement: str) -> list[str]:
    """Return the words and signs of `statement` outside quotes and comments, in lower case."""
    words = []
    for kind, chunk in iterSqlSegments(statement):
        if kind == 'code':
            words.extend(word.lower() for word in wordPattern.findall(chunk))
        elif kind == 'quoted':
            #A quoted name or text is one word that no rule looks for
            words.append('\x00')
    return words


def topLevelWords(words: list[str]) -> list[tuple[str, int]]:
    """Return each word with its depth of parentheses (0 outside them)."""
    depth = 0
    result = []
    for word in words:
        if word == '(':
            depth += 1
        result.append((word, depth))
        if word == ')':
            depth = max(depth - 1, 0)
    return result


def selectsStar(words: list[str]) -> bool:
    """Return True when a SELECT (at any depth) lists ``*`` among its columns."""
    for index, word in enumerate(words):
        if word != 'select':
            continue
        position = index + 1
        while position < len(words) and words[position] in ('distinct', 'all'):
            position += 1
        #The columns of the SELECT, up to its FROM
        while position < len(words) and words[position] != 'from':
            if words[position] == '*' and words[position - 1] in ('select', ',', 'distinct', 'all'):
                return True
            position += 1
    return False


def changesEveryRow(words: list[str]) -> bool:
    """Return True when the statement is an UPDATE or a DELETE without WHERE."""
    first = words[0] if words else ''
    if first not in ('update', 'delete'):
        return False
    return 'where' not in [word for word, depth in topLevelWords(words) if depth == 0]


def joinsWithoutCondition(words: list[str]) -> bool:
    """Return True when a JOIN (not CROSS nor NATURAL) has no ON nor USING after it."""
    leveled = topLevelWords(words)
    for index, (word, depth) in enumerate(leveled):
        if word != 'join':
            continue
        before = [previous for previous, _ in leveled[max(index - 3, 0):index]]
        if 'cross' in before or 'natural' in before:
            continue
        found = False
        for nextWord, nextDepth in leveled[index + 1:]:
            if nextDepth < depth or (nextDepth == depth and nextWord in joinEnds | {')', ';'}):
                break
            if nextDepth == depth and nextWord in ('on', 'using'):
                found = True
                break
        if not found:
            return True
    return False


def removesData(words: list[str]) -> bool:
    """Return True when the statement is a DROP or a TRUNCATE."""
    return bool(words) and words[0] in ('drop', 'truncate')


ruleChecks = {'select-star': selectsStar, 'dml-without-where': changesEveryRow,
              'join-without-condition': joinsWithoutCondition, 'drop-or-truncate': removesData}


def reviewStatements(statements: list[str], rules=reviewRules) -> list[ReviewFinding]:
    """
    Review `statements` with `rules`.

    Args:
        statements (list[str]): The statements, without comments, as they will run.
        rules: The rules to apply, a part of ``reviewRules``.

    Returns:
        list[ReviewFinding]: The findings, by statement and then in the order of ``reviewRules``.
    """
    findings = []
    for number, statement in enumerate(statements, start=1):
        words = codeWords(statement)
        for rule in reviewRules:
            if rule in rules and ruleChecks[rule](words):
                findings.append(ReviewFinding(rule, number, rule in riskyRules))
    return findings
