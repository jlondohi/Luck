# SPDX-License-Identifier: GPL-3.0-or-later
"""
Typed parameters of a query, without Qt.

A parameter is written ``{name}`` and its value replaces it as typed. A typed parameter
adds a type and, optionally, a default value: ``{name:type}`` or ``{name:type=default}``.
The value is then checked and written in SQL form:

- ``str``: a text between single quotes, with its quotes doubled (``O'Brien`` gives
  ``'O''Brien'``). Where a backslash is an escape (MySQL, Impala and Hive with native
  queries), both are written with one (``O\\'Brien``, ``C:\\\\temp``). A value with a backslash is
  refused when LUCK does not know how the connection reads it, because it could change the
  query (``core.queryRunner.backslashRule``).
- ``num``: a number, checked and written as typed.
- ``list``: texts separated by commas or line breaks, each one quoted (``'a', 'b'``).
- ``numlist``: numbers separated by commas or line breaks (``1, 2, 3``).
- ``date``: a date ``YYYY-MM-DD``, ``today``, or ``today-N`` / ``today+N`` days, written
  quoted (``'2026-12-13'``).

A typed parameter without a value takes its default. A placeholder that is not written
exactly in this form, such as ``{12:30}`` or ``{name:other}``, is an ordinary parameter:
its value replaces it as typed, as before typed parameters existed.
"""
import re
from dataclasses import dataclass
from datetime import date, timedelta

#A typed parameter: {name:type} or {name:type=default}
typedPattern = re.compile(r'\{\s*([A-Za-z_]\w*)\s*:\s*(str|num|list|numlist|date)\s*(?:=([^\n{}]*))?\}',
                          re.IGNORECASE)
#A number: an optional sign, digits with an optional decimal point, an optional exponent
numberPattern = re.compile(r'[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?')
#A date relative to the day of the run: today, today-N, today+N
relativeDatePattern = re.compile(r'today\s*(?:([+-])\s*(\d+))?', re.IGNORECASE)
#The separators of the items of a list
listSeparator = re.compile(r'[,\n]')


#Words of the DBMS names whose quoted texts may read a backslash as an escape (it depends on the
##connection), and of the ones that read it as any other character
backslashEscapeDbms = ('impala', 'hive', 'spark', 'databricks', 'mysql', 'mariadb')
plainBackslashDbms = ('postgresql', 'sql server', 'oracle', 'sqlite', 'db2', 'access', 'excel')


class ParameterValueError(ValueError):
    """The value of a typed parameter is missing or does not fit its type."""


@dataclass(frozen=True)
class ParameterSpec:
    """
    The type of a typed parameter.

    Attributes:
        name (str): The name of the parameter.
        kind (str): 'str', 'num', 'list', 'numlist' or 'date'.
        default (str | None): The default value, as written; None when it has none.
    """
    name: str
    kind: str
    default: str | None


def parameterSpec(placeholder: str) -> ParameterSpec | None:
    """Return the type of `placeholder` (such as ``'{d:date=today}'``); None for an ordinary one."""
    match = typedPattern.fullmatch(placeholder.strip())
    if not match:
        return None
    default = match.group(3).strip() if match.group(3) is not None else None
    return ParameterSpec(match.group(1), match.group(2).lower(), default)


def parameterName(placeholder: str) -> str:
    """Return the name of a parameter: the name of a typed one, the text between braces otherwise."""
    spec = parameterSpec(placeholder)
    if spec is not None:
        return spec.name
    return placeholder.strip()[1:-1]


def hasDefault(placeholder: str) -> bool:
    """Return True when `placeholder` is a typed parameter with a default value."""
    spec = parameterSpec(placeholder)
    return spec is not None and spec.default is not None


def escapesBackslash(dbms: str) -> bool | None:
    """
    Return whether the quoted texts of the engine `dbms` (the DBMS name of its driver) may read a
    backslash as an escape; None when LUCK does not know the engine. For True, the connection
    says whether it does: the ODBC driver of Impala translates the texts of standard SQL unless
    it is set to send native queries.
    """
    name = (dbms or '').lower()
    if any(word in name for word in backslashEscapeDbms):
        return True
    if any(word in name for word in plainBackslashDbms):
        return False
    return None


def needsQuoteRule(params: dict) -> bool:
    """
    Return whether a typed text of `params`, or its default, has a quote or a backslash: how to
    write it depends on the connection.
    """
    for placeholder, value in (params or {}).items():
        spec = parameterSpec(placeholder)
        if spec is not None and spec.kind in ('str', 'list') and any(
                sign in f'{value}{spec.default}' for sign in ("'", '\\')):
            return True
    return False


def quoteText(text: str, placeholder: str = '', backslash: bool | None = None) -> str:
    """
    Return `text` as an SQL text: between single quotes, with its quotes doubled or, when
    `backslash` is True, with a backslash before its quotes and its backslashes (Impala and
    Hive do not read a doubled quote then).

    Args:
        text (str): The text.
        placeholder (str): Its parameter, for the error.
        backslash (bool | None): Whether the connection reads a backslash as an escape.

    Raises:
        ParameterValueError: When `text` has a backslash and the engine is not known.
    """
    if backslash:
        return "'" + text.replace('\\', '\\\\').replace("'", "\\'") + "'"
    if backslash is None and '\\' in text:
        raise ParameterValueError(f'{placeholder}: the value has a backslash, and LUCK does not know '
                                  'how this database reads it')
    return "'" + text.replace("'", "''") + "'"


def readNumber(text: str, placeholder: str) -> str:
    """Return the number `text`, stripped; raise ParameterValueError when it is not one."""
    text = text.strip()
    if not numberPattern.fullmatch(text):
        raise ParameterValueError(f"{placeholder}: '{text}' is not a number")
    return text


def readDate(text: str, placeholder: str, today: date | None = None) -> date:
    """
    Return the date of `text`: ``YYYY-MM-DD``, ``today``, ``today-N`` or ``today+N``.

    Raises:
        ParameterValueError: When `text` is none of them.
    """
    text = text.strip()
    match = relativeDatePattern.fullmatch(text)
    if match:
        day = today or date.today()
        if match.group(1):
            try:
                days = timedelta(days=int(match.group(2)))
                day = day - days if match.group(1) == '-' else day + days
            except (OverflowError, ValueError) as exc:
                #More days than a date can hold, or more digits than Python reads
                raise ParameterValueError(f'{placeholder}: the date is out of range (years 1 to 9999)') from exc
        return day
    message = f"{placeholder}: '{text}' is not a date (YYYY-MM-DD, today, today-N or today+N)"
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        raise ParameterValueError(message)
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ParameterValueError(message) from exc


def renderValue(placeholder: str, value, today: date | None = None,
                backslash: bool | None = None) -> str:
    """
    Return the text that replaces `placeholder` in a query, for its value `value`.

    An ordinary parameter gives its value as typed. A typed parameter without a value takes
    its default, and its value is checked and written as its type says (see the module).

    Args:
        placeholder (str): The parameter as written in the query, such as ``'{year}'``.
        value: Its value.
        today (date): The day of the run, for the relative dates (the current day when None).
        backslash (bool | None): Whether the engine reads a backslash as an escape in a quoted
            text; None when it is not known (``core.queryRunner.backslashRule``).

    Raises:
        ParameterValueError: When a typed parameter has no value nor default, or its value
            does not fit its type.
    """
    spec = parameterSpec(placeholder)
    if spec is None:
        return str(value)
    text = '' if value is None else str(value)
    if not text.strip():
        if spec.default is None:
            raise ParameterValueError(f'{placeholder}: no value')
        text = spec.default
    if spec.kind == 'str':
        return quoteText(text, placeholder, backslash)
    if spec.kind == 'num':
        return readNumber(text, placeholder)
    if spec.kind == 'date':
        return quoteText(readDate(text, placeholder, today).isoformat())
    items = [item.strip() for item in listSeparator.split(text) if item.strip()]
    if not items:
        raise ParameterValueError(f'{placeholder}: the list has no item')
    if spec.kind == 'numlist':
        return ', '.join(readNumber(item, placeholder) for item in items)
    return ', '.join(quoteText(item, placeholder, backslash) for item in items)


def invalidParameters(params: dict, today: date | None = None, backslash: bool | None = False) -> list[str]:
    """
    Return the messages of the parameters of `params` whose value does not fit their type. The
    backslashes are only checked with the rule of the engine (``backslash``, see
    ``renderValue``), known once it is connected.
    """
    problems = []
    for placeholder, value in params.items():
        try:
            renderValue(placeholder, value, today, backslash)
        except ParameterValueError as exc:
            problems.append(str(exc))
    return problems
