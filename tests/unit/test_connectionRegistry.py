# SPDX-License-Identifier: GPL-3.0-or-later
"""The registry of the connections of the window: one connection per DSN, without Qt."""
from MyPackages.core.connectionRegistry import ConnectionRegistry


def testEachDsnKeepsItsOwnConnection():
    registry = ConnectionRegistry()
    first, second = object(), object()

    registry.put('DSN_A', first)
    registry.put('DSN_B', second)

    assert registry.connection('DSN_A') is first and registry.connection('DSN_B') is second
    assert registry.connection('DSN_C') is None and registry.connection(None) is None


def testPuttingAConnectionReturnsTheOneItReplacesAndEndsTheAttempt():
    registry = ConnectionRegistry()
    old, new = object(), object()
    registry.put('DSN_A', old)
    registry.connecting.add('DSN_A')

    assert registry.put('DSN_A', new) is old
    assert registry.put('DSN_A', new) is None       #the same connection replaces nothing
    assert 'DSN_A' not in registry.connecting


def testTheUnusedDsnsAreTheOnesWithAConnectionOutsideTheDsnsInUse():
    registry = ConnectionRegistry()
    for dsn in ('DSN_C', 'DSN_A', 'DSN_B'):
        registry.put(dsn, object())

    assert registry.unused({'DSN_B'}) == ['DSN_A', 'DSN_C']


def testAConnectionIsTakenOutByItsDsnOrByItself():
    registry = ConnectionRegistry()
    shared, other = object(), object()
    registry.put('DSN_A', shared)
    registry.put('DSN_B', other)
    registry.connecting.add('DSN_B')

    assert registry.take('DSN_B') is other and 'DSN_B' not in registry.connecting
    assert registry.take('DSN_B') is None
    assert registry.takeConnection(shared) == ['DSN_A']
    assert registry.connections == {}


def testTakingAllEmptiesTheRegistry():
    registry = ConnectionRegistry()
    first, second = object(), object()
    registry.put('DSN_A', first)
    registry.put('DSN_B', second)
    registry.connecting.add('DSN_C')

    assert registry.takeAll() == [first, second]
    assert registry.connections == {} and registry.connecting == set()
