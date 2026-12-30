# SPDX-License-Identifier: GPL-3.0-or-later
"""
Options used to open the ODBC connections of LUCK.

The login timeout (``login-timeout`` in ``config_app.yaml``) limits how long a connection
attempt waits for the data source. ``0``, the built-in value, keeps the driver's own wait,
as LUCK always did. An administrator can lock it or set its default for every user in the
policy file (see ``AdminPolicy``). This module imports no Qt, so the silent mode uses it too.

The limit is given to the driver (the ``timeout`` argument of ``pyodbc.connect``), and LUCK
also waits for the attempt itself (``openConnection``): some drivers ignore the login
timeout of ODBC (the Cloudera driver for Impala waited about 21 s with any value).
"""
import logging
import threading

import pyodbc

from MyPackages.AdminPolicy import AdminPolicy

loginTimeoutSetting = 'login-timeout'
#Seconds; 0 means no limit of LUCK
loginTimeoutRange = (0, 3600)
loginTimeoutDefault = 0


def resolveLoginTimeout(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[int, str, list]:
    """
    Return the login timeout in effect, its source and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``; None when there is none.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[int, str, list[str]]: Seconds (0 = no limit), the source ('administrator
        (locked)', 'user', 'administrator (default)' or 'default') and the warnings of the
        policy and of invalid values, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    seconds, source = policy.resolveInt(loginTimeoutSetting, userSettings, loginTimeoutDefault,
                                        *loginTimeoutRange)
    return seconds, source, list(policy.warnings)


def describeLoginTimeout(seconds: int, source: str) -> str:
    """Return the line written to the debug log with the login timeout in effect."""
    value = 'no limit' if seconds == 0 else f'{seconds} s'
    return f'Login timeout of the connections: {value} ({source})'


def connectArgs(loginTimeout: int = 0) -> dict:
    """
    Return the keyword arguments of ``pyodbc.connect`` for a connection of LUCK.

    The ``timeout`` argument (the login timeout of the driver) is only given when the
    limit is not 0, so that without a limit the call is the same as before.

    Args:
        loginTimeout (int): Seconds; 0 means no limit.
    """
    arguments = {'autocommit': True}
    if loginTimeout:
        arguments['timeout'] = int(loginTimeout)
    return arguments


class LoginTimeoutError(pyodbc.OperationalError):
    """The data source did not answer within the login timeout (SQLSTATE HYT00)."""


def openConnection(connectionString: str, loginTimeout: int = 0, connect=None):
    """
    Open a connection of LUCK, giving up after `loginTimeout` seconds.

    Without a limit, ``connect`` is called directly, as before. With a limit, it runs in a
    helper thread (pyodbc releases the interpreter while the driver connects) and the
    caller waits at most that long; an attempt that answers later is closed when it ends.

    Args:
        connectionString (str): The connection string, such as ``DSN=MY_DSN``.
        loginTimeout (int): Seconds; 0 means no limit.
        connect: The function that opens the connection; ``pyodbc.connect`` when None.

    Returns:
        The connection.

    Raises:
        LoginTimeoutError: The attempt did not end within the limit.
        Exception: The error of the driver, as ``connect`` raised it.
    """
    connect = connect or pyodbc.connect
    arguments = connectArgs(loginTimeout)
    if not loginTimeout:
        return connect(connectionString, **arguments)
    outcome = {}
    lock = threading.Lock()

    def attempt():
        """Run the attempt in the helper thread and keep its outcome; close a late connection."""
        try:
            conn = connect(connectionString, **arguments)
        except Exception as exc:
            with lock:
                outcome['error'] = exc
                late = outcome.get('abandoned', False)
            if late:
                logging.debug(f'A connection attempt that exceeded the login timeout failed later: {exc}')
            return
        with lock:
            outcome['conn'] = conn
            late = outcome.get('abandoned', False)
        if late:
            #Nobody waits for it any more: it is closed instead of being left open
            try:
                conn.close()
            except Exception as exc:
                logging.debug(f'A late connection could not be closed: {exc}')

    worker = threading.Thread(target=attempt, name='LuckLoginAttempt', daemon=True)
    worker.start()
    worker.join(loginTimeout)
    with lock:
        if 'conn' in outcome:
            return outcome['conn']
        if 'error' in outcome:
            raise outcome['error']
        outcome['abandoned'] = True
    raise LoginTimeoutError('HYT00', f'[HYT00] The data source did not answer within the login '
                                     f'timeout of {loginTimeout} s')
