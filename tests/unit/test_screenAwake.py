# SPDX-License-Identifier: GPL-3.0-or-later
"""Keeping the computer awake: the request of each system and its release, with the system calls replaced.

No test asks the real system: the Windows function and the D-Bus calls are fakes that record
what they receive.
"""
import logging
import textwrap

import pytest

from MyPackages import ScreenAwake as screenAwakeModule
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.ScreenAwake import (DBusInhibitProvider, ScreenAwake, UInt, WindowsAwakeProvider,
                                    defaultProviders, linuxProviders)
from MyPackages.utils.keep_awake_methods import resolveKeepAwakeEnabled

continuousAwake = 0x80000000 | 0x00000001 | 0x00000002


class FakeSetState:
    """``SetThreadExecutionState``: records the flags and returns `answer` (0 = failure)."""

    def __init__(self, answer=0x80000000):
        self.calls = []
        self.answer = answer

    def __call__(self, flags):
        self.calls.append(flags)
        return self.answer


class FakeBus:
    """The D-Bus session bus: the services in `cookies` answer Inhibit with their cookie."""

    def __init__(self, cookies, failRelease=()):
        self.cookies = cookies
        self.failRelease = failRelease
        self.calls = []

    def __call__(self, service, path, interface, method, args):
        self.calls.append((service, method, args))
        if service not in self.cookies:
            return False, [], 'org.freedesktop.DBus.Error.ServiceUnknown: not here'
        if method in ('Inhibit',):
            return True, [self.cookies[service]], ''
        if service in self.failRelease:
            return False, [], 'org.freedesktop.DBus.Error.Failed: refused'
        return True, [], ''


class FakeProvider:
    """A provider that accepts, refuses or fails, and records its calls in `log`."""

    def __init__(self, name, log, accept=True, failAcquire=False, failRelease=False):
        self.name = name
        self.log = log
        self.accept = accept
        self.failAcquire = failAcquire
        self.failRelease = failRelease

    def acquire(self):
        self.log.append(('acquire', self.name))
        if self.failAcquire:
            raise OSError('broken')
        return self.accept

    def release(self):
        self.log.append(('release', self.name))
        if self.failRelease:
            raise OSError('broken')


gnome = 'org.gnome.SessionManager'
screenSaver = 'org.freedesktop.ScreenSaver'
powerManagement = 'org.freedesktop.PowerManagement.Inhibit'


#Windows
def testWindowsIsAskedForTheSystemAndTheDisplayUntilReleased():
    setState = FakeSetState()
    provider = WindowsAwakeProvider(setState)

    assert provider.acquire()
    provider.release()

    assert setState.calls == [continuousAwake, 0x80000000]


def testWindowsRefusingTheRequestIsNotAnAcceptance():
    assert not WindowsAwakeProvider(FakeSetState(answer=0)).acquire()


def testAReleaseThatWindowsRefusesIsAnError():
    with pytest.raises(OSError):
        WindowsAwakeProvider(FakeSetState(answer=0)).release()


#Linux
def testEachLinuxServiceIsAskedAndGivenBackItsCookie():
    bus = FakeBus({gnome: 11, screenSaver: 22, powerManagement: 33})
    awake = ScreenAwake(linuxProviders(bus))

    assert awake.acquire()
    awake.release()

    assert [(service, method) for service, method, _ in bus.calls] == [
        (gnome, 'Inhibit'), (screenSaver, 'Inhibit'), (powerManagement, 'Inhibit'),
        (powerManagement, 'UnInhibit'), (screenSaver, 'UnInhibit'), (gnome, 'Uninhibit')]
    releases = {service: args for service, method, args in bus.calls if method != 'Inhibit'}
    assert releases == {gnome: [11], screenSaver: [22], powerManagement: [33]}
    assert all(isinstance(args[0], UInt) for args in releases.values())


def testGnomeIsAskedNotToSuspendNorMarkTheSessionIdleWithUnsignedNumbers():
    bus = FakeBus({gnome: 1})
    linuxProviders(bus)[0].acquire()

    _, _, args = bus.calls[0]
    assert args[0] == 'LUCK' and isinstance(args[2], str)
    assert isinstance(args[1], UInt) and isinstance(args[3], UInt)
    assert args[3] == 4 | 8


def testOnlyTheServicesOfTheDesktopAreKept():
    bus = FakeBus({screenSaver: 5})
    awake = ScreenAwake(linuxProviders(bus))

    assert awake.acquire()
    assert [provider.name for provider in awake.active] == ['freedesktop screen saver']
    awake.release()
    assert bus.calls[-1] == (screenSaver, 'UnInhibit', [5])


def testADesktopWithoutAnyServiceCannotBeKeptAwake(caplog):
    awake = ScreenAwake(linuxProviders(FakeBus({})))

    with caplog.at_level(logging.WARNING):
        assert not awake.acquire()
    assert not awake.isActive
    assert 'no way to keep this computer awake' in caplog.text


def testAReleaseThatTheServiceRefusesIsAnError():
    provider = linuxProviders(FakeBus({screenSaver: 5}, failRelease=(screenSaver,)))[1]
    provider.acquire()

    with pytest.raises(OSError):
        provider.release()
    assert provider.cookie is None


#The request on every provider
def testItIsAskedOnceWhileHeld():
    log = []
    awake = ScreenAwake([FakeProvider('a', log)])

    assert awake.acquire() and awake.acquire()
    assert log == [('acquire', 'a')]


def testAFailingProviderDoesNotStopTheOthers(caplog):
    log = []
    awake = ScreenAwake([FakeProvider('a', log, failAcquire=True), FakeProvider('b', log),
                         FakeProvider('c', log, accept=False)])

    with caplog.at_level(logging.WARNING):
        assert awake.acquire()
    assert [provider.name for provider in awake.active] == ['b']
    assert 'a failed: broken' in caplog.text


def testEveryRequestIsReleasedEvenWhenOneFails(caplog):
    log = []
    awake = ScreenAwake([FakeProvider('a', log), FakeProvider('b', log, failRelease=True)])
    awake.acquire()

    with caplog.at_level(logging.WARNING):
        awake.release()
    assert log[-2:] == [('release', 'b'), ('release', 'a')]
    assert not awake.isActive
    assert 'b could not be released' in caplog.text


def testReleasingWithoutARequestDoesNothing():
    log = []
    awake = ScreenAwake([FakeProvider('a', log)])

    awake.release()
    assert log == []


def testTheProvidersOfTheSystemAreCreatedAtTheFirstRequest(monkeypatch):
    log = []
    monkeypatch.setattr(screenAwakeModule, 'defaultProviders', lambda: [FakeProvider('system', log)])
    awake = ScreenAwake()

    assert log == []
    assert awake.acquire()
    assert log == [('acquire', 'system')]


def testEachSystemHasItsProviders(monkeypatch):
    monkeypatch.setattr(screenAwakeModule, 'windowsSetState', lambda: FakeSetState())

    assert [type(provider) for provider in defaultProviders('win32')] == [WindowsAwakeProvider]
    assert [provider.service for provider in defaultProviders('linux')] == [gnome, screenSaver, powerManagement]
    assert all(isinstance(provider, DBusInhibitProvider) for provider in defaultProviders('linux'))
    assert defaultProviders('darwin') == []


#The option offered by the settings and the policy
def policyAt(tmp_path, text):
    path = tmp_path / 'policy.yaml'
    path.write_text(textwrap.dedent(text), encoding='utf-8')
    return AdminPolicy(path)


def testTheOptionIsOfferedByDefault(tmp_path):
    assert resolveKeepAwakeEnabled({}, AdminPolicy(tmp_path / 'missing.yaml')) == (True, [])


def testTheUserCanHideTheOption(tmp_path):
    enabled, _ = resolveKeepAwakeEnabled({'keep-awake-enabled': False}, AdminPolicy(tmp_path / 'missing.yaml'))
    assert not enabled


def testTheAdministratorCanLockItOff(tmp_path):
    policy = policyAt(tmp_path, """
        locked:
          keep-awake-enabled: false
        """)
    enabled, _ = resolveKeepAwakeEnabled({'keep-awake-enabled': True}, policy)
    assert not enabled


def testAnInvalidValueIsWarnedAndTheDefaultUsed(tmp_path):
    enabled, problems = resolveKeepAwakeEnabled({'keep-awake-enabled': 'yes'}, AdminPolicy(tmp_path / 'missing.yaml'))
    assert enabled
    assert problems and 'keep-awake-enabled' in problems[0]
