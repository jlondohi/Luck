# SPDX-License-Identifier: GPL-3.0-or-later
"""
The SQL text, without Qt: scanning aware of quotes and comments, splitting into statements,
cleaning before the execution, the parameters and the query log, and the fingerprint that
tells whether the text of a tab is still the saved one.

The window (``MyPackages.utils.execute_methods``, ``MyPackages.AsyncExecute``) and the silent
mode (``MyPackages.SilentRun``) use these functions, so both prepare and log the statements the
same way. The modules of the window import them again, so their names still work there.
"""
import hashlib
import locale
import logging
import re
from bisect import bisect_left, bisect_right

from MyPackages.core.typedParameters import renderValue

#============================================================
#SQL text scanning (aware of quoted text and comments)
#============================================================
#These helpers are plain functions (not bound to MainWindow). They let the
#query preparation remove comments and split statements without altering
#anything written inside quotes:
#  - '...' and "..." literals, with doubled quotes ('it''s') or backslash
#    escapes ('it\'s');
#  - `...` identifiers, with doubled backticks;
#  - -- line comments and /* */ block comments.

#Line separators that must reach the database as '\n'. QTextCursor.selectedText()
#returns U+2029 (paragraph separator) instead of '\n'.
sqlLineBreaks = (('\r\n', '\n'), ('\r', '\n'), ('\u2029', '\n'), ('\u2028', '\n'))

#Invisible mark that some editors write at the start of a UTF-8 file; cleanQ removes it
##outside quotes
byteOrderMark = '\ufeff'

def normalizeLineBreaks(text: str) -> str:
    """Convert every line separator variant into '\\n'."""
    for old, new in sqlLineBreaks:
        text = text.replace(old, new)
    return text

def findQuotedEnd(text: str, start: int) -> int:
    """Return the index just after the quoted section that starts at `start`.

    An unterminated quote extends to the end of the text.
    """
    quote = text[start]
    index = start + 1
    length = len(text)
    while index < length:
        char = text[index]
        #Backslash escapes apply to string literals, not to `identifiers`
        if char == '\\' and quote != '`':
            index += 2
            continue
        if char == quote:
            #A doubled quote is an escaped quote, not the end
            if index + 1 < length and text[index + 1] == quote:
                index += 2
                continue
            return index + 1
        index += 1
    return length

def iterSqlSegments(text: str):
    """Yield (kind, chunk) pairs that cover `text` in order.

    kind is 'code', 'quoted', 'lineComment' or 'blockComment'. A line comment
    does not include its final '\\n'.
    """
    length = len(text)
    index = 0
    codeStart = 0
    while index < length:
        char = text[index]
        if char in ('\'', '"', '`'):
            kind = 'quoted'
            end = findQuotedEnd(text, index)
        elif text.startswith('--', index):
            kind = 'lineComment'
            end = text.find('\n', index)
            end = length if end == -1 else end
        elif text.startswith('/*', index):
            end = text.find('*/', index + 2)
            #An unclosed /* is left in the SQL as code, so the database
            #reports the syntax error instead of the text being ignored
            if end == -1:
                index += 2
                continue
            kind = 'blockComment'
            end += 2
        else:
            index += 1
            continue
        if codeStart < index:
            yield 'code', text[codeStart:index]
        yield kind, text[index:end]
        index = codeStart = end
    if codeStart < length:
        yield 'code', text[codeStart:]

def isHintComment(kind: str, chunk: str) -> bool:
    """Return True when the comment `chunk` is an optimizer hint, which must reach the database.

    Impala, Hive and Spark read hints from comments whose text starts with '+', after
    optional spaces: ``/*+ BROADCAST(t) */``, ``/* +SHUFFLE */``, ``--+NOSHUFFLE``,
    ``-- +NOSHUFFLE``.
    """
    if kind not in ('lineComment', 'blockComment'):
        return False
    return chunk[2:].lstrip(' \t').startswith('+')

def sqlSeparatorPositions(text: str) -> list:
    """Return the positions of the ';' that separate statements in `text`.

    Semicolons inside quotes or comments are ignored.
    """
    positions = []
    offset = 0
    for kind, chunk in iterSqlSegments(text):
        if kind == 'code':
            positions += [offset + i for i, char in enumerate(chunk) if char == ';']
        offset += len(chunk)
    return positions

def statementRanges(text: str, positions) -> list[tuple[int, int]]:
    """Return the range of `text` that the cursor at each of `positions` chooses, as the window runs it (F9).

    Each one goes from the ';' before the cursor to the first one at or after it, without them; from the
    start or to the end of the text when there is none. A cursor just before a ';' is in the
    statement that it ends. The range can have only spaces and comments.
    """
    separators = sqlSeparatorPositions(text)
    bounds = [-1, *separators, len(text)]
    places = [bisect_left(separators, position) for position in positions]
    return [(bounds[place] + 1, bounds[place + 1]) for place in places]

def utf16Length(text: str) -> int:
    """Return the length of `text` in UTF-16 units, as Qt and other editors count it: an emoji has two."""
    return len(text.encode('utf-16-le', 'surrogatepass')) // 2

def indexFromUtf16(text: str, position: int) -> int:
    """Return the index in `text` of a `position` counted in UTF-16 units, such as the one of a cursor of Qt."""
    return len(text.encode('utf-16-le', 'surrogatepass')[:2 * position].decode('utf-16-le', 'surrogatepass'))

def utf16Positions(text: str, indexes) -> list[int]:
    """Return the position of each of `indexes` of `text` counted in UTF-16 units, as a cursor of Qt needs it."""
    #Without characters of two units, which is the usual case, both are the same
    if utf16Length(text) == len(text):
        return list(indexes)
    wide = [index for index, char in enumerate(text) if char > '\uffff']
    return [index + bisect_left(wide, index) for index in indexes]

def linePositions(text: str, indexes) -> list[dict]:
    """
    Return the line and the column of each of `indexes` of `text`, both from 1; the columns are
    counted in UTF-16 units (``utf16Length``).
    """
    starts = [0] + [index + 1 for index, char in enumerate(text) if char == '\n']
    positions = []
    for index in indexes:
        line = bisect_right(starts, index)
        positions.append({'line': line, 'column': utf16Length(text[starts[line - 1]:index]) + 1})
    return positions

def splitSqlStatements(text: str) -> list:
    """Split `text` into statements at the ';' outside quotes and comments.

    Each statement is stripped; empty statements are discarded.
    """
    bounds = [-1] + sqlSeparatorPositions(text) + [len(text)]
    statements = (text[start + 1:end].strip() for start, end in zip(bounds, bounds[1:]))
    return [statement for statement in statements if statement]

def statementStarts(text: str) -> list:
    """Return the position in `text` where each statement starts.

    The position is the first character of the statement that is not a space or
    part of a comment. Statements made only of spaces and comments are skipped, so
    the positions match, one by one, the statements that splitSqlStatements returns
    for the text without comments (cleanQ).
    """
    starts = []
    current = None
    offset = 0
    for kind, chunk in iterSqlSegments(text):
        if kind == 'code':
            for index, char in enumerate(chunk):
                if char == ';':
                    if current is not None:
                        starts.append(current)
                    current = None
                elif current is None and not char.isspace() and char != byteOrderMark:
                    current = offset + index
        elif (kind == 'quoted' or isHintComment(kind, chunk)) and current is None:
            #Quotes and optimizer hints are kept by cleanQ: they start a statement
            current = offset
        offset += len(chunk)
    if current is not None:
        starts.append(current)
    return starts

def textFingerprint(text: str) -> str:
    """
    Return a short fingerprint of `text`: its length and a hash of it, so that a text can be
    compared with the saved one without keeping a copy (``'length:hash'``; the length is
    compared first).

    Args:
        text (str): The text of an editor.
    """
    digest = hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()[:32]
    return f'{len(text)}:{digest}'

def sameText(fingerprint: str | None, text: str) -> bool | None:
    """
    Return whether `text` is the text of `fingerprint` (``textFingerprint``), or None when
    the fingerprint is unknown. The lengths are compared before the text is hashed.

    Args:
        fingerprint (str | None): The fingerprint of the saved text.
        text (str): The current text.
    """
    if not fingerprint:
        return None
    length = fingerprint.split(':', 1)[0]
    if length != str(len(text)):
        return False
    return textFingerprint(text) == fingerprint

def defaultCsvSeparator() -> str:
    """
    Separator of the CSV files saved without asking: ';' where the decimal point is a comma.

    On Linux the language of the session may not be installed (over SSH, in a container):
    the comma is used then, instead of failing after the query ran.
    """
    try:
        locale.setlocale(locale.LC_ALL, '')
    except locale.Error as exc:
        logging.warning(f'The language of the system is not available ({exc}): CSV files use commas')
        return ','
    return ',' if locale.localeconv()['decimal_point'] == '.' else ';'

def cleanSql(queries: str) -> str:
    """
    Return `queries` without comments, ready to execute: line comments are removed, a block
    comment becomes a space (so the words around it stay apart), line breaks become ``\\n`` and
    the text is stripped. A byte order mark (U+FEFF) outside quotes is removed. Optimizer hints
    (comments whose text starts with ``+``, such as ``/* +SHUFFLE */`` or ``-- +NOSHUFFLE``) are
    kept as they are, so that the database reads them.

    Args:
        queries (str): The SQL text.

    Returns:
        str: The cleaned text.
    """
    #Line breaks from a selection (U+2029) or from other systems become '\n'
    queries = normalizeLineBreaks(queries)
    cleaned = []
    for kind, chunk in iterSqlSegments(queries):
        if isHintComment(kind, chunk):
            #Optimizer hints change the plan of the query: they reach the database
            cleaned.append(chunk)
        elif kind == 'blockComment':
            #A space keeps the surrounding words apart: a/*x*/FROM -> a FROM
            cleaned.append(' ')
        elif kind == 'code':
            #A byte order mark (U+FEFF) is never SQL: one at the start of a file or of a
            ##text kept in a session would reach the database and break the statement
            cleaned.append(chunk.replace(byteOrderMark, ''))
        elif kind != 'lineComment':
            cleaned.append(chunk)
    #Generating output
    return ''.join(cleaned).strip()

def applyParams(query: str, params: dict, today=None, backslash: bool | None = None) -> str:
    """
    Return `query` with each parameter of `params` replaced by its value. The keys are
    the parameters as written in the query ('{year}'); parameters without a value in
    `params` are left as they are. A typed parameter ('{region:str}', '{d:date=today}')
    is written as its type says (``core.typedParameters.renderValue``).

    Args:
        today (date): The day of the run, for the relative dates (the current day when None).
        backslash (bool | None): Whether the engine reads a backslash as an escape in a quoted
            text (``core.queryRunner.backslashRule``); None when it is not known.

    Raises:
        ParameterValueError: When the value of a typed parameter does not fit its type.
    """
    if not params:
        return query
    #Compile a regular expression that detects all params to replace
    pattern = re.compile('|'.join(map(re.escape, params.keys())))
    return pattern.sub(lambda match: renderValue(match.group(0), params[match.group(0)], today, backslash), query)

def formatLogFields(labels: dict, query: str, status: str, error: str, delta: str, failed: str,
                    kind: str = '') -> str:
    """
    Return the fields of a query in a log: the text, its kind when it is given, its status, its
    error when it failed and its time. The log of a scheduled run uses them too.

    Args:
        labels (dict): Translated labels: 'query', 'type', 'status', 'error' and 'time'.
        failed (str): The translated status of a failed query; its entry includes the error.
        kind (str): How the query ran; without it, its field is left out.
    """
    query = '    ' + query.replace('\n', '\n    ')
    error = '    ' + str(error).replace('\n', '\n    ')
    fields = f'  [{labels["query"].upper()}]: \n{query}'
    if kind:
        fields += f'\n  [{labels["type"].upper()}]: {kind}'
    fields += f'\n  [{labels["status"].upper()}]: {status}'
    if status == failed:
        fields += f'\n  [{labels["error"].upper()}]:\n{error}'
    return fields + f'\n  [{labels["time"].upper()}]: {delta}'

def formatLogEntry(labels: dict, timestamp: str, query: str, kind: str, status: str,
                   error: str, delta: str, failed: str) -> str:
    """
    Return the entry of the query log for one query (the log recorded from the window,
    and the one of the silent mode).

    Args:
        labels (dict): Translated labels: 'query', 'type', 'status', 'error' and 'time'.
        failed (str): The translated status of a failed query; its entry includes the error.
    """
    return f'\n[{timestamp}]\n' + formatLogFields(labels, query, status, error, delta, failed, kind)
