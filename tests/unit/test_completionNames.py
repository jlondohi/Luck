"""The names of the data source for the autocompletion: words, tree, columns and tables of a query."""
import polars as pl
import pytest

from MyPackages.core.completionNames import (completionWords, treeNames, columnNames,
    referencedTables, codeWithoutLiterals, sortKey)

tree = {'date': '2026-12-17', 'tree': {
    'ventas': {'clientes': [None, None], 'pedidos': [None, None], 'Resumen': [None, None]},
    'public': {'perros': [None, None], 'clientes': [None, None]},
    'vacia': {},
}}


def testTheWordsAreSortedWithoutCaseAndWithoutRepetitions():
    words = completionWords(['SELECT count(*) FROM ', 'zeta'], ['Ventas', 'ventas', 'alfa'], ['ZETA', 'Beta'])

    assert words == ['alfa', 'Beta', 'SELECT count(*) FROM ', 'Ventas', 'zeta']


def testTheFirstSpellingOfAWordIsKept():
    assert completionWords(['my_Table'], ['MY_TABLE', 'my_table']) == ['my_Table']


def testValuesThatAreNotWordsAreLeftOut():
    assert completionWords(['ok', '', '   ', None, 3], None, ()) == ['ok']


@pytest.mark.parametrize('word, key', [
    ('ABC', 'abc'), ('Straße', 'straße'), ('İzmir', 'İzmir'), ('Ñandú', 'ñandú'), ('a_B1', 'a_b1'),
])
def testTheSortKeyLowersOneCharacterAtATime(word, key):
    assert sortKey(word) == key


def testTheTreeGivesItsDatabasesAndTables():
    assert treeNames(tree) == ['ventas', 'clientes', 'pedidos', 'Resumen', 'public', 'perros', 'clientes', 'vacia']
    assert treeNames(tree['tree']) == treeNames(tree)


@pytest.mark.parametrize('value', [None, [], 'text', {'tree': None}, {'tree': ['a']}])
def testATreeThatIsNotOneGivesNoNames(value):
    assert treeNames(value) == []


def testTheColumnsOfADescriptionLeaveOutItsSections():
    describe = pl.DataFrame({
        'name': ['id', 'nombre', '', None, '# Partition Information', '# col_name', 'year '],
        'type': ['int', 'string', '', None, '', 'data_type', 'int'],
    })

    assert columnNames(describe) == ['id', 'nombre', 'year']


@pytest.mark.parametrize('describe', [None, pl.DataFrame({'status': ['failed']}), pl.DataFrame({'name': []})])
def testADescriptionWithoutColumnsGivesNoNames(describe):
    assert columnNames(describe) == []


def testTheCodeLosesItsCommentsAndLiteralsAndKeepsItsQuotedNames():
    code = codeWithoutLiterals("select 'from x' -- join y\nfrom \"ventas\".`pedidos` /* join z */")

    assert 'x' not in code and 'y' not in code and 'z' not in code
    assert 'ventas.pedidos' in code


@pytest.mark.parametrize('query, expected', [
    ('select * from ventas.pedidos', [('ventas', 'pedidos')]),
    ('SELECT * FROM VENTAS . PEDIDOS p JOIN ventas.Clientes c ON 1=1', [('ventas', 'pedidos'), ('ventas', 'clientes')]),
    ('select * from perros', [('public', 'perros')]),
    ('select * from clientes', [('ventas', 'clientes'), ('public', 'clientes')]),
    ('select * from public.clientes', [('public', 'clientes')]),
    ('select * from resumen r left join resumen s on 1=1', [('ventas', 'Resumen')]),
    ('select * from "ventas"."pedidos"', [('ventas', 'pedidos')]),
    ('select * from otra.pedidos', []),
    ('select * from desconocida', []),
    ("select 'from perros' from dual -- join pedidos", []),
    ('select * from (select * from ventas.pedidos) t', [('ventas', 'pedidos')]),
    ('', []),
])
def testTheTablesOfAQueryAreThoseOfTheTree(query, expected):
    assert referencedTables(query, tree) == expected


def testWithoutATreeAQueryNamesNoTables():
    assert referencedTables('select * from perros', None) == []
    assert referencedTables('select * from perros', {'tree': 'x'}) == []
