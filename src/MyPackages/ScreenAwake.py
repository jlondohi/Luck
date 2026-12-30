# SPDX-License-Identifier: GPL-3.0-or-later
"""
Keeping the computer awake while LUCK asks for it.

The request goes to the operating system and is independent of any window or animation:

- Windows: ``SetThreadExecutionState`` with ``ES_CONTINUOUS | ES_SYSTEM_REQUIRED |
  ES_DISPLAY_REQUIRED`` keeps the system from sleeping and the display from turning off.
  The state belongs to the thread that set it, so the request and its release are made
  from the interface thread, and the system drops it when LUCK ends.
- Linux: the desktop is asked over the D-Bus session bus. Each desktop offers its own
  service, so every known one is tried and those that answer are kept: the session manager
  of GNOME (``org.gnome.SessionManager``, idle and suspend), the freedesktop screen saver
  (``org.freedesktop.ScreenSaver``, KDE, Xfce and others) and the freedesktop power
  management (``org.freedesktop.PowerManagement.Inhibit``, sleep). A desktop without any
  of them cannot be kept awake, and ``acquire`` says so.

Neither system lets a program override a lock that the user starts, the lock of a screen
saver or of a company policy, or a forced shutdown or suspend: this module does not try.
"""
import logging
import sys
from typing import Callable

appName = 'LUCK'
inhibitReason = 'LUCK keeps the computer awake at the request of the user'

#SetThreadExecutionState flags (winbase.h)
esContinuous = 0x80000000
esSystemRequired = 0x00000001
esDisplayRequired = 0x00000002

#Flags of org.gnome.SessionManager.Inhibit: 4 = suspend, 8 = idle (the session is not marked idle)
gnomeInhibitFlags = 4 | 8


class AwakeProvider:
    """A way to keep the computer awake: ``acquire`` asks for it, ``release`` gives it back."""

    name = 'provider'

    def acquire(self) -> bool:
        """Ask the system to stay awake; return True when it accepted."""
        raise NotImplementedError

    def release(self):
        """Give back the request made by ``acquire``."""
        raise NotImplementedError


class WindowsAwakeProvider(AwakeProvider):
    """
    Keeps Windows awake with ``SetThreadExecutionState``.

    Attributes:
        setState (Callable[[int], int]): The function of the system; it returns the previous
            state, or 0 when it fails.
    """

    name = 'Windows execution state'

    def __init__(self, setState: Callable[[int], int] | None = None):
        """
        Args:
            setState (Callable[[int], int] | None): The function to call; that of
                ``kernel32`` when None.
        """
        self.setState = setState if setState is not None else windowsSetState()

    def acquire(self) -> bool:
        """Ask Windows not to sleep nor turn the display off until ``release``."""
        return self.setState(esContinuous | esSystemRequired | esDisplayRequired) != 0

    def release(self):
        """Clear the request: Windows sleeps again as its settings say."""
        if self.setState(esContinuous) == 0:
            raise OSError('SetThreadExecutionState did not clear the request')


def windowsSetState() -> Callable[[int], int]:
    """Return ``SetThreadExecutionState`` of ``kernel32`` with its types."""
    import ctypes
    function = ctypes.windll.kernel32.SetThreadExecutionState
    function.argtypes = [ctypes.c_uint]
    function.restype = ctypes.c_uint
    return function


class DBusInhibitProvider(AwakeProvider):
    """
    Keeps a Linux desktop awake through one D-Bus inhibition service of the session bus.

    The service answers ``inhibitMethod`` with a cookie that ``releaseMethod`` gives back.

    Attributes:
        name (str): Name of the service, for the debug log.
        service (str): D-Bus service.
        path (str): Object path.
        interface (str): Interface of the methods.
        inhibitArgs (list): Arguments of ``inhibitMethod``, with ``uint32`` values marked by
            ``UInt``.
        callMethod (Callable): Calls a method; returns ``(ok, values, error)``.
        cookie (int | None): The cookie of the request, while it is held.
    """

    def __init__(self, name: str, service: str, path: str, interface: str, inhibitArgs: list,
                 inhibitMethod: str = 'Inhibit', releaseMethod: str = 'UnInhibit',
                 callMethod: Callable | None = None):
        """
        Args:
            name (str): Name of the service, for the debug log.
            service (str): D-Bus service.
            path (str): Object path.
            interface (str): Interface of the methods.
            inhibitArgs (list): Arguments of ``inhibitMethod``.
            inhibitMethod (str): Method that asks to stay awake.
            releaseMethod (str): Method that gives the cookie back.
            callMethod (Callable | None): Calls a method; the session bus of QtDBus when None.
        """
        self.name = name
        self.service = service
        self.path = path
        self.interface = interface
        self.inhibitArgs = inhibitArgs
        self.inhibitMethod = inhibitMethod
        self.releaseMethod = releaseMethod
        self.callMethod = callMethod if callMethod is not None else callSessionBus
        self.cookie = None

    def acquire(self) -> bool:
        """Ask the service to keep the desktop awake; False when it is missing or refuses."""
        ok, values, error = self.callMethod(self.service, self.path, self.interface, self.inhibitMethod,
                                            self.inhibitArgs)
        if not ok or not values:
            logging.info(f"Keep awake: {self.name} is not available ({error or 'no answer'})")
            return False
        self.cookie = int(values[0])
        return True

    def release(self):
        """Give the cookie back to the service."""
        if self.cookie is None:
            return
        cookie, self.cookie = self.cookie, None
        ok, _, error = self.callMethod(self.service, self.path, self.interface, self.releaseMethod,
                                       [UInt(cookie)])
        if not ok:
            raise OSError(f'{self.name} did not release the request: {error}')


class UInt(int):
    """An argument sent over D-Bus as ``uint32`` (a Python int is sent as ``int32``)."""


def callSessionBus(service: str, path: str, interface: str, method: str, args: list) -> tuple[bool, list, str]:
    """
    Call a method of the D-Bus session bus and wait for its answer.

    Args:
        service (str): D-Bus service.
        path (str): Object path.
        interface (str): Interface of the method.
        method (str): Method name.
        args (list): Arguments; ``UInt`` values are sent as ``uint32``.

    Returns:
        tuple[bool, list, str]: Whether it answered without error, the values of the answer
        and the error, if any.
    """
    from PyQt6.QtCore import QMetaType
    from PyQt6.QtDBus import QDBusArgument, QDBusConnection, QDBusMessage
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        return False, [], 'no D-Bus session bus'
    message = QDBusMessage.createMethodCall(service, path, interface, method)
    message.setArguments([QDBusArgument(int(arg), QMetaType.Type.UInt.value) if isinstance(arg, UInt) else arg
                          for arg in args])
    reply = bus.call(message)
    if reply.type() == QDBusMessage.MessageType.ErrorMessage:
        return False, [], f'{reply.errorName()}: {reply.errorMessage()}'
    return True, list(reply.arguments()), ''


def linuxProviders(callMethod: Callable | None = None) -> list[AwakeProvider]:
    """
    The D-Bus services tried on Linux, in order.

    Args:
        callMethod (Callable | None): Calls a method; the session bus of QtDBus when None.

    Returns:
        list[AwakeProvider]: One provider per service.
    """
    return [
        DBusInhibitProvider('GNOME session manager', 'org.gnome.SessionManager', '/org/gnome/SessionManager',
                            'org.gnome.SessionManager', [appName, UInt(0), inhibitReason, UInt(gnomeInhibitFlags)],
                            releaseMethod='Uninhibit', callMethod=callMethod),
        DBusInhibitProvider('freedesktop screen saver', 'org.freedesktop.ScreenSaver', '/org/freedesktop/ScreenSaver',
                            'org.freedesktop.ScreenSaver', [appName, inhibitReason], callMethod=callMethod),
        DBusInhibitProvider('freedesktop power management', 'org.freedesktop.PowerManagement.Inhibit',
                            '/org/freedesktop/PowerManagement/Inhibit', 'org.freedesktop.PowerManagement.Inhibit',
                            [appName, inhibitReason], callMethod=callMethod),
    ]


def defaultProviders(platform: str | None = None) -> list[AwakeProvider]:
    """
    The providers of this system.

    Args:
        platform (str | None): ``sys.platform`` value; that of this system when None.

    Returns:
        list[AwakeProvider]: The providers to try; empty on a system without one.
    """
    platform = platform or sys.platform
    if platform == 'win32':
        return [WindowsAwakeProvider()]
    if platform.startswith('linux'):
        return linuxProviders()
    return []


class ScreenAwake:
    """
    Holds the request to keep the computer awake, on every provider of the system that accepts it.

    Attributes:
        providers (list[AwakeProvider]): The providers tried by ``acquire``.
        active (list[AwakeProvider]): Those that accepted, until ``release``.
    """

    def __init__(self, providers: list[AwakeProvider] | None = None):
        """
        Args:
            providers (list[AwakeProvider] | None): The providers to try; those of this
                system when None, created at the first ``acquire``.
        """
        self.providers = providers
        self.active = []

    @property
    def isActive(self) -> bool:
        """True while at least one provider holds the request."""
        return bool(self.active)

    def acquire(self) -> bool:
        """
        Ask every provider to keep the computer awake. Asking again while it is held does nothing.

        Returns:
            bool: True when at least one provider accepted.
        """
        if self.active:
            return True
        if self.providers is None:
            self.providers = defaultProviders()
        for provider in self.providers:
            try:
                accepted = provider.acquire()
            except Exception as e:
                logging.warning(f"Keep awake: {provider.name} failed: {e}")
                continue
            if accepted:
                self.active.append(provider)
        if self.active:
            logging.info('Keep awake on: ' + ', '.join(provider.name for provider in self.active))
        else:
            logging.warning('Keep awake: no way to keep this computer awake was accepted')
        return self.isActive

    def release(self):
        """Give back every request held. A provider that fails is logged and the others are still released."""
        if not self.active:
            return
        for provider in reversed(self.active):
            try:
                provider.release()
            except Exception as e:
                logging.warning(f"Keep awake: {provider.name} could not be released: {e}")
        self.active = []
        logging.info('Keep awake off')
