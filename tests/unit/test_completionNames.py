# SPDX-License-Identifier: GPL-3.0-or-later
"""The names of the data source for the autocompletion: words, tree, columns and tables of a query."""
import polars as pl
import pytest

import random

from MyPackages.core.completionNames import (completionWords, insertCompletionWords, treeNames, columnNames,
    referencedTables, sortKey, tableReferences, resolveQualifier)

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


def names(query):
    return [(reference.parts, reference.alias) for reference in tableReferences(query)]


@pytest.mark.parametrize('query, expected', [
    ('select * from a', [(('a',), None)]),
    ('select * from a, b', [(('a',), None), (('b',), None)]),
    ('select * from db.a x, db.b as y, c where 1=1', [(('db', 'a'), 'x'), (('db', 'b'), 'y'), (('c',), None)]),
    ('update ventas.pedidos set total = 0', [(('ventas', 'pedidos'), None)]),
    ('update pedidos p set p.total = 0', [(('pedidos',), 'p')]),
    ('insert into ventas.pedidos (id) values (1)', [(('ventas', 'pedidos'), None)]),
    ('insert into table ventas.pedidos select * from ventas.tmp', [(('ventas', 'pedidos'), None), (('ventas', 'tmp'), None)]),
    ('insert overwrite table ventas.pedidos select 1', [(('ventas', 'pedidos'), None)]),
    ('merge into ventas.pedidos t using ventas.nuevos s on t.id = s.id', [(('ventas', 'pedidos'), 't'), (('ventas', 'nuevos'), 's')]),
    ('delete from ventas.pedidos where id = 1', [(('ventas', 'pedidos'), None)]),
    ('select * from cat.ventas.pedidos p', [(('cat', 'ventas', 'pedidos'), 'p')]),
    ('select * from [dbo].[mis pedidos] m', [(('dbo', 'mis pedidos'), 'm')]),
    ('select * from "ventas"."pedidos" join `public`.`perros` d on 1=1', [(('ventas', 'pedidos'), None), (('public', 'perros'), 'd')]),
    ('select * from a join b using (id)', [(('a',), None), (('b',), None)]),
    ('select * from a left join b on a.id = b.id inner join c on 1=1', [(('a',), None), (('b',), None), (('c',), None)]),
    ('select * from (select * from a) t, b', [(('a',), None), (('b',), None)]),
    ("select 'from a' from b -- join c\n /* from d */", [(('b',), None)]),
    ('select * from a where x in (select y from b)', [(('a',), None), (('b',), None)]),
    ('SELECT * FROM A GROUP BY 1', [(('A',), None)]),
    ('select (select max(x) from a), y, z from b, c', [(('a',), None), (('b',), None), (('c',), None)]),
    ('select * from a, (select 1 from b) s, c where f(x, y)', [(('a',), None), (('b',), None), (('c',), None)]),
    ('select * from a; select x, y from b', [(('a',), None), (('b',), None)]),
    ('select * from', []),
    ('', []),
])
def testTheTableReferencesOfAQuery(query, expected):
    assert names(query) == expected


@pytest.mark.parametrize('query, expected', [
    ('select * from ventas.pedidos, ventas.clientes', [('ventas', 'pedidos'), ('ventas', 'clientes')]),
    ('update ventas.pedidos set total = 0', [('ventas', 'pedidos')]),
    ('insert into perros values (1)', [('public', 'perros')]),
    ('merge into ventas.pedidos t using public.perros s on 1=1', [('ventas', 'pedidos'), ('public', 'perros')]),
    ('select * from cat.ventas.pedidos', [('ventas', 'pedidos')]),
    ('select * from [ventas].[pedidos]', [('ventas', 'pedidos')]),
])
def testTheNewFormsNameTablesOfTheTree(query, expected):
    assert referencedTables(query, tree) == expected


@pytest.mark.parametrize('query, qualifier, expected', [
    ('select p. from ventas.pedidos p', ('p',), ('columns', [('ventas', 'pedidos')])),
    ('select P. from ventas.pedidos as p', ('P',), ('columns', [('ventas', 'pedidos')])),
    ('select pedidos. from ventas.pedidos', ('pedidos',), ('columns', [('ventas', 'pedidos')])),
    ('select c. from clientes c', ('c',), ('columns', [('ventas', 'clientes'), ('public', 'clientes')])),
    ('select ventas. from x', ('ventas',), ('tables', ['clientes', 'pedidos', 'Resumen'])),
    ('select * from ventas.', ('ventas',), ('tables', ['clientes', 'pedidos', 'Resumen'])),
    ('select ventas.pedidos. from x', ('ventas', 'pedidos'), ('columns', [('ventas', 'pedidos')])),
    ('select ventas. from public.perros ventas', ('ventas',), ('columns', [('public', 'perros')])),
    ('select x. from ventas.pedidos p', ('x',), None),
    ('select d. from otra.tabla d', ('d',), None),
    ('select otra.tabla. from x', ('otra', 'tabla'), None),
    ('select vacia. from x', ('vacia',), ('tables', [])),
])
def testTheNameBeforeADotIsResolvedInTheQuery(query, qualifier, expected):
    assert resolveQualifier(query, qualifier, tree) == expected


def testWithoutATreeNoNameIsResolved():
    assert resolveQualifier('select p. from ventas.pedidos p', ('p',), None) is None


def testWithoutATreeAQueryNamesNoTables():
    assert referencedTables('select * from perros', None) == []
    assert referencedTables('select * from perros', {'tree': 'x'}) == []


def testInsertingNewWordsGivesTheListOfAWholeBuild():
    random.seed(3)
    letters = 'abcABC_é1'
    group = lambda size: [''.join(random.choices(letters, k=random.randint(1, 4))) for _ in range(size)]
    base, *more = [group(60) for _ in range(5)]
    for added in range(1, len(more) + 1):
        words = completionWords(base, *more[:added - 1])
        keys = [sortKey(word) for word in words]
        insertCompletionWords(words, keys, more[added - 1])
        assert words == completionWords(base, *more[:added])
        assert keys == [sortKey(word) for word in words]


def testInsertingReportsEachPositionAndLeavesOutKnownAndEmptyWords():
    words = ['alfa', 'Gamma']
    keys = [sortKey(word) for word in words]

    inserted = insertCompletionWords(words, keys, ['beta', 'GAMMA', '', None, 'zeta', 'alfa', 'Aa'])

    assert inserted == [(1, 'beta'), (3, 'zeta'), (0, 'Aa')]
    assert words == ['Aa', 'alfa', 'beta', 'Gamma', 'zeta']
