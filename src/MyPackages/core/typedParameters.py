"""
Typed parameters of a query, without Qt.

A parameter is written ``{name}`` and its value replaces it as typed. A typed parameter
adds a type and, optionally, a default value: ``{name:type}`` or ``{name:type=default}``.
The value is then checked and written in SQL form:

- ``str``: a text between single quotes, with its quotes doubled (``O'Brien`` gives
  ``'O''Brien'``).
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


def quoteText(text: str) -> str:
    """Return `text` as an SQL text: between single quotes, with its quotes doubled."""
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
            days = int(match.group(2))
            day = day - timedelta(days=days) if match.group(1) == '-' else day + timedelta(days=days)
        return day
    message = f"{placeholder}: '{text}' is not a date (YYYY-MM-DD, today, today-N or today+N)"
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        raise ParameterValueError(message)
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ParameterValueError(message) from exc


def renderValue(placeholder: str, value, today: date | None = None) -> str:
    """
    Return the text that replaces `placeholder` in a query, for its value `value`.

    An ordinary parameter gives its value as typed. A typed parameter without a value takes
    its default, and its value is checked and written as its type says (see the module).

    Args:
        placeholder (str): The parameter as written in the query, such as ``'{year}'``.
        value: Its value.
        today (date): The day of the run, for the relative dates (the current day when None).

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
        return quoteText(text)
    if spec.kind == 'num':
        return readNumber(text, placeholder)
    if spec.kind == 'date':
        return quoteText(readDate(text, placeholder, today).isoformat())
    items = [item.strip() for item in listSeparator.split(text) if item.strip()]
    if not items:
        raise ParameterValueError(f'{placeholder}: the list has no item')
    if spec.kind == 'numlist':
        return ', '.join(readNumber(item, placeholder) for item in items)
    return ', '.join(quoteText(item) for item in items)


def invalidParameters(params: dict, today: date | None = None) -> list[str]:
    """Return the messages of the parameters of `params` whose value does not fit their type."""
    problems = []
    for placeholder, value in params.items():
        try:
            renderValue(placeholder, value, today)
        except ParameterValueError as exc:
            problems.append(str(exc))
    return problems
