"""
Names of the data source for the autocompletion of the editor, without Qt.

The words of the autocompletion list (``levelOne`` of ``config_autocomplete_list.yaml``) are
joined with the names that LUCK already knows of the connected source: the databases or
schemas and the tables of the schema tree, and the columns of the tables that were described
or that the current query reads. The list is sorted without regard to case, so that the
completer of Qt can search it by halves instead of reading every word on each key.
"""
import re

import polars as pl

from MyPackages.core.sqlText import iterSqlSegments

#The tables that a query reads: the name after FROM or JOIN, optionally with its database
##or schema (``db.table``); the quotes of an identifier are removed before the search
tableReference = re.compile(
    r'\b(?:from|join)\s+([A-Za-z_][\w$]*)(?:\s*\.\s*([A-Za-z_][\w$]*))?', re.IGNORECASE)
#Rows of a description that are not columns (the sections of the DESCRIBE of Impala and Hive)
notColumnStart = '#'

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

def codeWithoutLiterals(query: str) -> str:
    """
    Return `query` without its comments and string literals, and with its quoted
    identifiers (``"name"``, ```name```) unquoted, so that a search sees only the code.
    """
    parts = []
    for kind, chunk in iterSqlSegments(query):
        if kind == 'code':
            parts.append(chunk)
        elif kind == 'quoted' and chunk[0] in ('"', '`'):
            parts.append(chunk[1:-1] if len(chunk) > 1 and chunk[-1] == chunk[0] else chunk[1:])
        else:
            parts.append(' ')
    return ''.join(parts)

def referencedTables(query: str, tree: dict | None) -> list[tuple[str, str]]:
    """
    Return the tables of the schema tree that `query` reads after FROM or JOIN.

    A name with its database or schema (``db.table``) names one table; a name alone names the
    table of that name in every database of the tree. Case does not matter; the names are
    returned as the tree spells them, in the order of the query and without repetitions.

    Args:
        query (str): The SQL text.
        tree (dict | None): The session tree, or its ``tree`` part.

    Returns:
        list[tuple[str, str]]: (database or schema, table) pairs.
    """
    if not isinstance(tree, dict):
        return []
    containers = tree.get('tree', tree)
    if not isinstance(containers, dict):
        return []
    #Tables of the tree by their name without case, with their spelling
    known = {}
    for container, tables in containers.items():
        for table in tables or ():
            if isinstance(container, str) and isinstance(table, str):
                known.setdefault(sortKey(table), []).append((container, table))
    found = []
    for match in tableReference.finditer(codeWithoutLiterals(query)):
        first, second = match.group(1), match.group(2)
        if second:
            candidates = [pair for pair in known.get(sortKey(second), ())
                          if sortKey(pair[0]) == sortKey(first)]
        else:
            candidates = known.get(sortKey(first), [])
        found.extend(pair for pair in candidates if pair not in found)
    return found
