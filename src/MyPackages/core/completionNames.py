# SPDX-License-Identifier: GPL-3.0-or-later
"""
Names of the data source for the autocompletion of the editor, without Qt.

The words of the autocompletion list (``levelOne`` of ``config_autocomplete_list.yaml``) are
joined with the names that LUCK already knows of the connected source: the databases or
schemas and the tables of the schema tree, and the columns of the tables that were described
or that the current query reads (``tableReferences``). The list is sorted without regard to
case, so that the completer of Qt can search it by halves instead of reading every word on
each key.
"""
import re
from bisect import bisect_left
from typing import NamedTuple

import polars as pl

from MyPackages.core.sqlText import iterSqlSegments

#The tokens of the code of a query: a name in brackets, a word, or one other character
codeToken = re.compile(r'\[[^\]]*\]|[A-Za-z_][\w$]*|\S')
#The words after which a query names a table (INTO: INSERT INTO, MERGE INTO; OVERWRITE:
##INSERT OVERWRITE of Hive and Impala; USING: the source of a MERGE)
tableKeywords = frozenset({'from', 'join', 'update', 'into', 'overwrite', 'using'})
#Words that may follow INTO or OVERWRITE before the table (INSERT INTO TABLE t of Hive)
tableWordAfterInto = frozenset({'table'})
#Words that are never the alias of a table, because they continue the query
notAlias = frozenset({
    'where', 'join', 'inner', 'left', 'right', 'full', 'outer', 'cross', 'natural', 'on', 'using',
    'set', 'group', 'order', 'having', 'limit', 'union', 'except', 'intersect', 'minus', 'values',
    'select', 'with', 'tablesample', 'lateral', 'partition', 'when', 'then', 'window', 'qualify',
    'offset', 'fetch', 'into', 'returning', 'straight_join', 'from', 'as', 'by', 'and', 'or', 'not',
    'default', 'output', 'option', 'for', 'pivot', 'unpivot', 'overwrite', 'table', 'if', 'exists',
    'matched', 'distribute', 'sort', 'cluster', 'top', 'semi', 'anti', 'apply', 'connect', 'start',
})
#Words that end the list of tables of a FROM at their depth of parentheses
fromListEnd = frozenset({
    'where', 'group', 'order', 'having', 'limit', 'union', 'except', 'intersect', 'minus', 'window',
    'qualify', 'set', 'values', 'returning', 'offset', 'fetch', 'select',
})
#Rows of a description that are not columns (the sections of the DESCRIBE of Impala and Hive)
notColumnStart = '#'


class TableReference(NamedTuple):
    """
    A table named by a query: its name in parts (``('table',)``, ``('schema', 'table')`` or
    ``('catalog', 'schema', 'table')``), without quotes or brackets, and its alias or None.
    """
    parts: tuple
    alias: str | None

def sortKey(word: str) -> str:
    """
    Return the key that sorts the words as the completer of Qt compares them, without case.

    Qt compares one character with one character, so a letter whose lowercase form has more
    than one character (``İ``) is kept as it is, and ``ß`` is not expanded as ``casefold``
    would do. Most names are ASCII, whose lowercase form is the same one letter for one.
    """
    if word.isascii():
        return word.lower()
    return ''.join(lower if len(lower := char.lower()) == 1 else char for char in word)

def completionWords(*groups) -> list[str]:
    """
    Join groups of words into one sorted list without repetitions.

    Words that differ only in case are one word: the first spelling found is kept, so the
    words of the user's list come before the names of the source. Values that are not text,
    or that are empty, are left out.

    Args:
        *groups: Iterables of words, in order of preference.

    Returns:
        list[str]: The words, sorted without regard to case.
    """
    words = {}
    for group in groups:
        for word in group or ():
            if isinstance(word, str) and word.strip():
                words.setdefault(sortKey(word), word)
    return [words[key] for key in sorted(words)]

def insertCompletionWords(words: list, keys: list, newWords) -> list[tuple[int, str]]:
    """
    Insert new words into a sorted list of ``completionWords``, in their place, instead of
    building and sorting the whole list again.

    A word whose key (``sortKey``) is already in the list is left out, as
    ``completionWords`` keeps the first spelling found; so the new words must be the last
    group in order of preference. Values that are not text, or that are empty, are left out.

    Args:
        words (list[str]): The sorted words, changed in place.
        keys (list[str]): Their keys, in the same order, changed in place.
        newWords: Iterable of the words to add.

    Returns:
        list[tuple[int, str]]: The position and the word of each insertion, in the order
        they were made (each position counts the words inserted before it).
    """
    inserted = []
    for word in newWords or ():
        if not isinstance(word, str) or not word.strip():
            continue
        key = sortKey(word)
        position = bisect_left(keys, key)
        if position < len(keys) and keys[position] == key:
            continue
        keys.insert(position, key)
        words.insert(position, word)
        inserted.append((position, word))
    return inserted

def treeNames(tree: dict | None) -> list[str]:
    """
    Return the databases (or schemas) and the tables of a schema tree.

    Args:
        tree (dict | None): The session tree (``{'tree': {database: {table: ...}}}``), or
            its ``tree`` part.

    Returns:
        list[str]: The databases followed by their tables, in the order of the tree.
    """
    if not isinstance(tree, dict):
        return []
    containers = tree.get('tree', tree)
    if not isinstance(containers, dict):
        return []
    names = []
    for container, tables in containers.items():
        names.append(container)
        names.extend(tables or ())
    return [name for name in names if isinstance(name, str)]

def columnNames(describe: pl.DataFrame | None) -> list[str]:
    """
    Return the column names of a table description.

    Args:
        describe (pl.DataFrame | None): A description with the column ``name`` (the
            DESCRIBE of Impala and Hive and the ODBC catalog give one), or None.

    Returns:
        list[str]: The names, without the section rows of a DESCRIBE.
    """
    if describe is None or 'name' not in describe.columns:
        return []
    return [name.strip() for name in describe.get_column('name').cast(pl.String).drop_nulls()
            if name.strip() and not name.strip().startswith(notColumnStart)]

def codeTokens(query: str) -> list[tuple[str, str]]:
    """
    Return the tokens of the code of `query`: ('name', text) for a word or a quoted or
    bracketed identifier (without its quotes), and ('symbol', char) for any other character.
    Comments are left out and a string literal is one ('literal', '') token.
    """
    tokens = []
    for kind, chunk in iterSqlSegments(query):
        if kind == 'code':
            for match in codeToken.finditer(chunk):
                text = match.group(0)
                if text.startswith('['):
                    tokens.append(('name', text[1:-1] if text.endswith(']') else text[1:]))
                elif text[0].isalpha() or text[0] == '_':
                    tokens.append(('name', text))
                else:
                    tokens.append(('symbol', text))
        elif kind == 'quoted' and chunk[0] in ('"', '`'):
            tokens.append(('name', chunk[1:-1] if len(chunk) > 1 and chunk[-1] == chunk[0] else chunk[1:]))
        elif kind == 'quoted':
            tokens.append(('literal', ''))
    return tokens

def tableReferences(query: str) -> list[TableReference]:
    """
    Return the tables that `query` names, with their aliases, in the order of the query.

    A table is read after FROM (with the other tables of its list, separated by commas), JOIN,
    UPDATE, INTO (INSERT INTO, MERGE INTO; also INSERT INTO TABLE and INSERT OVERWRITE TABLE)
    and USING (the source of a MERGE; ``JOIN ... USING (column)`` names none). A name has one,
    two or three parts, written plain, in double quotes, in backquotes or in brackets; its
    alias follows, with or without AS. The tables of a subquery are read too; a subquery has
    no name, and comments and string literals are not read.

    Args:
        query (str): The SQL text.

    Returns:
        list[TableReference]: The tables named, repeated when the query names them again.
    """
    tokens = codeTokens(query)
    found = []
    index = 0

    def isSymbol(position, char):
        """Whether the token at `position` is the symbol `char`."""
        return position < len(tokens) and tokens[position] == ('symbol', char)

    def readTable(position):
        """Reads a table and its alias from `position`; returns the next position."""
        if position >= len(tokens) or tokens[position][0] != 'name':
            return position
        parts = [tokens[position][1]]
        position += 1
        while len(parts) < 3 and isSymbol(position, '.') and position + 1 < len(tokens) \
                and tokens[position + 1][0] == 'name':
            parts.append(tokens[position + 1][1])
            position += 2
        alias = None
        if position < len(tokens) and tokens[position][0] == 'name' and tokens[position][1].lower() == 'as':
            position += 1
        if position < len(tokens) and tokens[position][0] == 'name' \
                and tokens[position][1].lower() not in notAlias:
            alias = tokens[position][1]
            position += 1
        found.append(TableReference(tuple(parts), alias))
        return position

    #Depth of parentheses, and the depths where the table list of a FROM is open: there a
    ##comma is followed by another table (or by a subquery, whose tables its FROM reads)
    depth = 0
    fromLists = set()
    while index < len(tokens):
        kind, text = tokens[index]
        word = text.lower() if kind == 'name' else ''
        if kind == 'symbol':
            if text == '(':
                depth += 1
            elif text == ')':
                fromLists = {level for level in fromLists if level < depth}
                depth = max(depth - 1, 0)
            elif text == ',' and depth in fromLists:
                index = readTable(index + 1)
                continue
            elif text == ';':
                fromLists.clear()
            index += 1
            continue
        if word in fromListEnd:
            fromLists.discard(depth)
        if word not in tableKeywords:
            index += 1
            continue
        index += 1
        if word == 'from':
            fromLists.add(depth)
        if word in ('into', 'overwrite') and index < len(tokens) and tokens[index][0] == 'name' \
                and tokens[index][1].lower() in tableWordAfterInto:
            index += 1
        if word == 'using' and isSymbol(index, '('):
            continue
        index = readTable(index)
    return found

def referencedTables(query: str, tree: dict | None) -> list[tuple[str, str]]:
    """
    Return the tables of the schema tree that `query` names (``tableReferences``).

    A name with its database or schema (``db.table``, or ``catalog.db.table``) names one
    table; a name alone names the table of that name in every database of the tree. Case does
    not matter; the names are returned as the tree spells them, in the order of the query and
    without repetitions.

    Args:
        query (str): The SQL text.
        tree (dict | None): The session tree, or its ``tree`` part.

    Returns:
        list[tuple[str, str]]: (database or schema, table) pairs.
    """
    known = knownTables(tree)
    found = []
    for reference in tableReferences(query):
        found.extend(pair for pair in treeTables(reference.parts, known) if pair not in found)
    return found

def knownTables(tree: dict | None) -> dict:
    """
    Return the tables of a schema tree by their name without case: {key: [(database or
    schema, table), ...]}, with the names as the tree spells them.

    Args:
        tree (dict | None): The session tree, or its ``tree`` part.
    """
    known = {}
    containers = tree.get('tree', tree) if isinstance(tree, dict) else None
    if not isinstance(containers, dict):
        return known
    for container, tables in containers.items():
        for table in tables or ():
            if isinstance(container, str) and isinstance(table, str):
                known.setdefault(sortKey(table), []).append((container, table))
    return known

def treeTables(parts, known: dict) -> list[tuple[str, str]]:
    """
    Return the tables of the tree (``knownTables``) that a name in parts names: with its
    database or schema (the part before the table), that one table; alone, the table of that
    name in every database. A three-part name is looked up by its last two parts.

    Args:
        parts (tuple[str, ...]): The name, as ``TableReference.parts``.
        known (dict): The tables of the tree by their name (``knownTables``).
    """
    table = parts[-1]
    if len(parts) > 1:
        return [pair for pair in known.get(sortKey(table), ()) if sortKey(pair[0]) == sortKey(parts[-2])]
    return list(known.get(sortKey(table), []))

def resolveQualifier(query: str, qualifier, tree: dict | None):
    """
    Return what a name written before a dot (``p.``, ``pedidos.``, ``ventas.``,
    ``ventas.pedidos.``) names in `query`, for the list of names after the dot.

    One part is, in this order: the alias of a table of the query, the name of a table of the
    query that the tree knows, or a database or schema of the tree. Two parts are a table of the tree with its
    database or schema. Subqueries and common table expressions are not resolved.

    Args:
        query (str): The query of the cursor.
        qualifier (tuple[str, ...]): The name before the dot, in one or two parts.
        tree (dict | None): The session tree, or its ``tree`` part.

    Returns:
        tuple | None: ('columns', [(database or schema, table), ...]) for a table (more than
        one when the name is in several databases: their columns are joined), ('tables',
        [table, ...]) for a database or schema, or None when the name is not resolved.
    """
    known = knownTables(tree)
    key = sortKey(qualifier[-1])
    if len(qualifier) == 1:
        references = tableReferences(query)
        for reference in references:
            if reference.alias is not None and sortKey(reference.alias) == key:
                pairs = treeTables(reference.parts, known)
                return ('columns', pairs) if pairs else None
        #A table of the query that the tree does not know may be a schema being written
        ##(``from ventas.``): the databases of the tree are looked at next
        for reference in references:
            if sortKey(reference.parts[-1]) == key:
                pairs = treeTables(reference.parts, known)
                if pairs:
                    return 'columns', pairs
        containers = tree.get('tree', tree) if isinstance(tree, dict) else None
        if isinstance(containers, dict):
            for container, tables in containers.items():
                if isinstance(container, str) and sortKey(container) == key:
                    return 'tables', [table for table in tables or () if isinstance(table, str)]
        return None
    pairs = treeTables(tuple(qualifier[-2:]), known)
    return ('columns', pairs) if pairs else None
