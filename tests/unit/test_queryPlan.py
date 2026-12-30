# SPDX-License-Identifier: GPL-3.0-or-later
"""The execution plan: the statement explained, the EXPLAIN of each database, the lines and the Impala warnings.

The sample plans were read from real databases (Impala 2.x, PostgreSQL 16, SQLite 3) with
fictitious data; the partitioned scan is written after the format of Impala.
"""
import polars as pl
import pytest

from MyPackages.core import queryPlan
from MyPackages.core.queryPlan import (PlanError, QueryPlan, planQuery, explainStatement, planLines,
    impalaWarnings, planWarnings, readPlan)
from MyPackages.core.typedParameters import ParameterValueError

impalaCount = """Max Per-Host Resource Reservation: Memory=8.00KB Threads=3
Per-Host Resource Estimates: Memory=68MB
WARNING: The following tables are missing relevant table and/or column statistics.
default.luck_dogs

PLAN-ROOT SINK
|
03:AGGREGATE [FINALIZE]
|  output: count:merge(*)
|  row-size=8B cardinality=1
|
02:EXCHANGE [UNPARTITIONED]
|
01:AGGREGATE
|  output: count(*)
|  row-size=8B cardinality=1
|
00:SCAN HDFS [default.luck_dogs]
   partitions=1/1 files=2 size=954B
   row-size=0B cardinality=unavailable""".split('\n')

impalaJoin = """Max Per-Host Resource Reservation: Memory=150.02MB Threads=8
Per-Host Resource Estimates: Memory=4.40GB
WARNING: The following tables are missing relevant table and/or column statistics.
default.luck_dogs, default.luck_owners, default.luck_visits

PLAN-ROOT SINK
|
11:MERGING-EXCHANGE [UNPARTITIONED]
|  order by: count(*) DESC
|
04:HASH JOIN [INNER JOIN, BROADCAST]
|  hash predicates: d.dog_id = v.dog_id
|  runtime filters: RF000 <- v.dog_id
|  row-size=27B cardinality=unavailable
|
|--08:EXCHANGE [BROADCAST]
|  |
|  02:SCAN HDFS [default.luck_visits v]
|     partitions=1/1 files=2 size=1.88KB
|     row-size=4B cardinality=unavailable
|
03:HASH JOIN [INNER JOIN, BROADCAST]
|  hash predicates: d.owner_id = o.owner_id
|
|--07:EXCHANGE [BROADCAST]
|  |
|  01:SCAN HDFS [default.luck_owners o]
|     partitions=1/1 files=2 size=570B
|     row-size=15B cardinality=unavailable
|
00:SCAN HDFS [default.luck_dogs d]
   partitions=1/1 files=2 size=954B
   runtime filters: RF000 -> d.dog_id, RF002 -> d.owner_id
   row-size=8B cardinality=unavailable""".split('\n')

impalaPartitioned = """PLAN-ROOT SINK
|
02:EXCHANGE [UNPARTITIONED]
|
|--03:SCAN HDFS [staging.sales_day s]
|     partition predicates: s.year = 2026
|     partitions=12/365 files=12 size=1.20GB
|
00:SCAN HDFS [staging.sales v]
   partitions=730/730 files=1460 size=88.10GB
   row-size=40B cardinality=1.20G""".split('\n')


@pytest.mark.parametrize('text, statement', [
    ('select 1', 'select 1'),
    ('  select 1 ;  ', 'select 1'),
    ('-- note\nselect * /* x */ from t;', 'select *   from t'),
    ('select /* +SHUFFLE */ * from t', 'select /* +SHUFFLE */ * from t'),
    ('insert into t select * from s', 'insert into t select * from s'),
])
def testTheStatementIsTheQueryWithoutComments(text, statement):
    assert ' '.join(planQuery(text).split()) == ' '.join(statement.split())


@pytest.mark.parametrize('text, reason, detail', [
    ('', 'no-query', ''),
    ('   ;  -- nothing', 'no-query', ''),
    (None, 'no-query', ''),
    ('select 1; select 2', 'several', ''),
    ('select 1; delete from t', 'several', ''),
    ('EXPLAIN select 1', 'explain', 'EXPLAIN'),
    ('explain analyze delete from t', 'explain', 'explain'),
    ('/* c */ explain select 1', 'explain', 'explain'),
])
def testSomeQueriesAreNotExplained(text, reason, detail):
    with pytest.raises(PlanError) as error:
        planQuery(text)
    assert (error.value.reason, error.value.detail) == (reason, detail)


@pytest.mark.parametrize('dbms, statement', [
    ('Impala', 'EXPLAIN select 1'),
    ('Apache Hive', 'EXPLAIN select 1'),
    ('PostgreSQL', 'EXPLAIN select 1'),
    ('MySQL', 'EXPLAIN select 1'),
    ('MariaDB', 'EXPLAIN select 1'),
    ('SQLite', 'EXPLAIN QUERY PLAN select 1'),
    ('Microsoft SQL Server', None),
    ('Oracle', None),
    ('ACCESS', None),
    ('EXCEL', None),
    ('', None),
    (None, None),
])
def testEachDatabaseHasItsExplain(dbms, statement):
    assert explainStatement(dbms, 'select 1') == statement


def testAPlanOfOneColumnGivesOneLinePerRowAndPerLineBreak():
    postgres = pl.DataFrame({'QUERY PLAN': ['HashAggregate  (cost=56.84..59.34 rows=200 width=130)',
                                           '  ->  Seq Scan on pedidos p  (cost=0.00..24.50 rows=1450 width=20)']})
    assert planLines(postgres) == ['HashAggregate  (cost=56.84..59.34 rows=200 width=130)',
                                   '  ->  Seq Scan on pedidos p  (cost=0.00..24.50 rows=1450 width=20)']
    assert planLines(pl.DataFrame({'plan': ['a\nb', None, 'c']})) == ['a', 'b', '', 'c']


def testTheStepsOfSqliteAreATree():
    steps = pl.DataFrame({'id': [3, 5, 7, 9], 'parent': [0, 0, 5, 0], 'notused': [0, 0, 0, 0],
                          'detail': ['SCAN a', 'CORRELATED SCALAR SUBQUERY 1', 'SEARCH b USING INDEX i (x=?)', 'USE TEMP B-TREE FOR ORDER BY']})

    assert planLines(steps) == ['SCAN a', 'CORRELATED SCALAR SUBQUERY 1', '   `--SEARCH b USING INDEX i (x=?)',
                                'USE TEMP B-TREE FOR ORDER BY']


def testAPlanOfSeveralColumnsIsAnAlignedTable():
    mysql = pl.DataFrame({'id': [1, 1], 'table': ['p', 'customers'], 'type': ['ALL', None]})

    assert planLines(mysql) == ['id | table     | type', '---+-----------+-----', '1  | p         | ALL', '1  | customers |']


def testTheImpalaWarningsOfARealCount():
    assert impalaWarnings(impalaCount) == [('missing-stats', ('default.luck_dogs',))]


def testTheImpalaWarningsOfARealJoin():
    assert impalaWarnings(impalaJoin) == [
        ('missing-stats', ('default.luck_dogs',)), ('missing-stats', ('default.luck_owners',)),
        ('missing-stats', ('default.luck_visits',)), ('broadcast', ('08',)), ('broadcast', ('07',))]


def testAScanOfEveryPartitionIsAWarningAndAFilteredOneIsNot():
    assert impalaWarnings(impalaPartitioned) == [('all-partitions', ('00', 'staging.sales', '730'))]


def testOnlyImpalaPlansHaveWarnings():
    assert planWarnings('Impala', impalaJoin) == impalaWarnings(impalaJoin)
    assert planWarnings('PostgreSQL', impalaJoin) == []
    assert planWarnings(None, impalaJoin) == []


class PlanConnection:
    """A connection whose DBMS name is given; ``pl.read_database`` is replaced in the tests."""

    def __init__(self, dbms):
        self.dbms = dbms

    def getinfo(self, infoType):
        return self.dbms


def testThePlanIsReadWithTheExplainOfTheDatabase(monkeypatch):
    statements = []
    monkeypatch.setattr(queryPlan.pl, 'read_database',
                        lambda statement, conn: statements.append(statement) or pl.DataFrame({'Explain String': impalaCount}))

    plan = readPlan(PlanConnection('Impala'), 'select count(*) from default.luck_dogs;')

    assert statements == ['EXPLAIN select count(*) from default.luck_dogs']
    assert plan == QueryPlan('Impala', impalaCount)


def testADatabaseWithoutExplainRunsNothing(monkeypatch):
    monkeypatch.setattr(queryPlan.pl, 'read_database', lambda *args: pytest.fail('a statement was run'))

    assert readPlan(PlanConnection('Microsoft SQL Server'), 'select 1') == QueryPlan('Microsoft SQL Server', None)


def testARefusedQueryRunsNothing(monkeypatch):
    monkeypatch.setattr(queryPlan.pl, 'read_database', lambda *args: pytest.fail('a statement was run'))

    with pytest.raises(PlanError):
        readPlan(PlanConnection('PostgreSQL'), 'select 1; drop table t')


def testTheParametersAreWrittenWithTheirValues(monkeypatch):
    statements = []
    monkeypatch.setattr(queryPlan.pl, 'read_database',
                        lambda statement, conn: statements.append(statement) or pl.DataFrame({'plan': ['x']}))

    readPlan(PlanConnection('SQLite'), 'select * from t where kg > {kg} and breed = {b:str}',
             {'{kg}': '20', '{b:str}': 'Husky'})

    assert statements == ["EXPLAIN QUERY PLAN select * from t where kg > 20 and breed = 'Husky'"]


@pytest.mark.parametrize('value', ['1; drop table t', '1;\ndelete from t'])
def testAValueCannotAddAStatement(monkeypatch, value):
    """Only the first one would be explained: the database would run the others."""
    monkeypatch.setattr(queryPlan.pl, 'read_database', lambda *args: pytest.fail('a statement was run'))

    with pytest.raises(PlanError):
        readPlan(PlanConnection('PostgreSQL'), 'select * from t where id = {id}', {'{id}': value})


def testAValueThatDoesNotFitItsTypeRunsNothing(monkeypatch):
    monkeypatch.setattr(queryPlan.pl, 'read_database', lambda *args: pytest.fail('a statement was run'))

    with pytest.raises(ParameterValueError):
        readPlan(PlanConnection('SQLite'), 'select {n:num}', {'{n:num}': 'dog'})
