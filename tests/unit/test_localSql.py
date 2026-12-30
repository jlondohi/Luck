# SPDX-License-Identifier: GPL-3.0-or-later
"""SQL over the results already fetched, without Qt: table names, the checked query and its rows."""
import polars as pl
import pytest

from MyPackages.core.localSql import LocalSqlError, localQuery, localTables, runLocalSql, tableName

dogs = pl.DataFrame({'id': [1, 2, 3], 'name': ['Luck', 'Canela', 'Nieve']})
ages = pl.DataFrame({'id': [2, 3, 4], 'age': [5, None, 1]})


@pytest.mark.parametrize('title, expected', [
    ('Script1', 'script1'),
    ('Ñandú (copia)', 'nandu_copia'),
    ('  ventas 2026  ', 'ventas_2026'),
    ('2026 ventas', 't_2026_ventas'),
    ('Select', 't_select'),
    ('***', 'result'),
])
def testATitleBecomesATableName(title, expected):
    assert tableName(title, set()) == expected


def testARepeatedTitleGetsANumber():
    tables = localTables([('Script1', dogs), ('Script1', ages), ('Script1', dogs)])

    assert list(tables) == ['script1', 'script1_2', 'script1_3']
    assert tables['script1_2'] is ages


def testTheResultsAreJoinedByTheirTableNames():
    tables = localTables([('Script1', dogs), ('Copy of Script1', ages)])

    rows = runLocalSql('SELECT d.name, a.age FROM script1 d JOIN copy_of_script1 a ON d.id = a.id ORDER BY d.id', tables)

    assert rows.rows() == [('Canela', 5), ('Nieve', None)]


def testCommentsAndTheFinalSeparatorAreAccepted():
    rows = runLocalSql('-- dogs\nSELECT count(*) AS n FROM script1 /* all */;', {'script1': dogs})

    assert rows.rows() == [(3,)]


def testAQueryWithWithIsRun():
    rows = runLocalSql('WITH old AS (SELECT id FROM t WHERE id > 1) SELECT count(*) AS n FROM old', {'t': dogs})

    assert rows.rows() == [(2,)]


def testALocalFileIsRead(tmp_path):
    path = tmp_path / 'more.csv'
    path.write_text('id,colour\n1,white\n', encoding='utf-8')

    rows = runLocalSql(f"SELECT d.name, f.colour FROM t d JOIN read_csv('{path.as_posix()}') f ON d.id = f.id", {'t': dogs})

    assert rows.rows() == [('Luck', 'white')]


@pytest.mark.parametrize('text, reason, detail', [
    ('', 'no-query', ''),
    ('-- only a comment', 'no-query', ''),
    ('SELECT 1; SELECT 2', 'several', '2'),
    ('DELETE FROM t', 'not-reading', 'DELETE'),
    ('create table x as select 1', 'not-reading', 'CREATE'),
])
def testOnlyOneQueryThatReadsIsAccepted(text, reason, detail):
    with pytest.raises(LocalSqlError) as error:
        localQuery(text)

    assert (error.value.reason, error.value.detail) == (reason, detail)


@pytest.mark.parametrize('text, words', [
    ('SELECT * FROM nothing', 'nothing'),
    ('SELECT nam FROM t', 'nam'),
    ('SELECT * FROM t WHERE', ''),
])
def testAnErrorOfPolarsIsALocalSqlError(text, words):
    with pytest.raises(LocalSqlError) as error:
        runLocalSql(text, {'t': dogs})

    assert error.value.reason == 'failed' and words in error.value.detail and '\n' not in error.value.detail


def testAMissingFileIsALocalSqlError(tmp_path):
    with pytest.raises(LocalSqlError) as error:
        runLocalSql(f"SELECT * FROM read_csv('{(tmp_path / 'none.csv').as_posix()}')", {})

    assert error.value.reason == 'failed'


def testAPanicOfPolarsIsALocalSqlError(monkeypatch):
    def panic(*args, **kwargs):
        raise pl.exceptions.PanicException('a panic of polars')
    monkeypatch.setattr(pl.SQLContext, 'execute', panic)

    with pytest.raises(LocalSqlError, match='a panic of polars'):
        runLocalSql('SELECT 1 AS one', {})


def testEachQueryRunsInANewContextAndTheResultsDoNotChange():
    tables = {'t': dogs}
    runLocalSql('SELECT * FROM t WHERE id = 1', tables)

    assert runLocalSql('SELECT count(*) AS n FROM t', tables).rows() == [(3,)]
    assert dogs.height == 3 and list(tables) == ['t']
