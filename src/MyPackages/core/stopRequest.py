# SPDX-License-Identifier: GPL-3.0-or-later
"""
The request to stop a silent run made by the program that started it, without Qt.

On Linux another program can send SIGINT; Windows has nothing like it for a process without a
console. With ``--stop-on-stdin``, a thread reads the standard input (``listenForStop``) and
the line ``stop`` asks the run to stop (``StopRequest``): the statement that runs is cancelled in
the driver, and no other one starts.
"""
import logging
import os
import sys
import threading
import time

#The line that asks the run to stop, ended with LF or CR LF
stopLine = b'stop'
#Longest line kept while its end does not arrive, in bytes: a longer one is not the request
longestLine = 1024
#Seconds between two cancels of the same statement: one sent just before the statement starts
##has no effect in the driver
cancelInterval = 0.5


class StopRequest:
    """
    Whether the run was asked to stop, and the cursor of the statement that runs, so that the
    request can cancel it from another thread.

    Attributes:
        requested (threading.Event): Set by the first request; later ones change nothing.
        cursor: The cursor of the running statement; None between two of them.
        lock (threading.Lock): Held while a cancel is sent, so that the cursor is not closed nor
            used again meanwhile.
    """

    def __init__(self):
        """Starts without a request and without a statement."""
        self.requested = threading.Event()
        self.cursor = None
        self.lock = threading.Lock()

    def begin(self, cursor) -> bool:
        """
        Tell that a statement is about to run on `cursor`.

        Returns:
            bool: False when the run was asked to stop: the statement must not run.
        """
        with self.lock:
            self.cursor = cursor
        if not self.requested.is_set():
            return True
        self.end()
        return False

    def end(self) -> bool:
        """Tell that the statement ended, waiting for a cancel being sent. Return whether the run was asked to stop."""
        with self.lock:
            self.cursor = None
        return self.requested.is_set()

    def request(self) -> None:
        """Ask the run to stop: cancel the statement that runs until it ends. Called from another thread."""
        if self.requested.is_set():
            return
        self.requested.set()
        logging.info('Silent mode: the program that started the run asked it to stop')
        while self.cancel():
            time.sleep(cancelInterval)

    def cancel(self) -> bool:
        """Send a cancel for the statement that runs. Return False when there is none."""
        with self.lock:
            if self.cursor is None:
                return False
            try:
                self.cursor.cancel()
            except Exception as exc:
                logging.warning(f'Silent mode: the query could not be cancelled: {type(exc).__name__}: {exc}')
            return True


def readStopLine(read) -> bool:
    """
    Read until the line ``stop`` arrives or the input ends.

    Args:
        read (callable): Returns the next bytes, empty at the end of the input.

    Returns:
        bool: True when the line arrived; False when the input ended without it.
    """
    pending = b''
    while True:
        data = read()
        if not data:
            return False
        *lines, pending = (pending + data).split(b'\n')
        if any(line.rstrip(b'\r') == stopLine for line in lines):
            return True
        pending = pending[-longestLine:]


def listenForStop(stop: StopRequest, stream=None) -> threading.Thread | None:
    """
    Read the standard input in a thread, and give the request to `stop` when it arrives. The end
    of the input without it changes nothing, and the thread never keeps the process alive.

    The bytes are read from the descriptor, not from ``sys.stdin``: Python ends with an error
    when a thread still holds the lock of that object.

    Args:
        stop (StopRequest): Receives the request.
        stream: The input; ``sys.stdin`` when None.

    Returns:
        threading.Thread | None: The thread; None when there is no input to read.
    """
    stream = sys.stdin if stream is None else stream
    try:
        descriptor = stream.fileno()
    except (AttributeError, OSError, ValueError):
        logging.warning('Silent mode: there is no standard input: the run cannot be asked to stop')
        return None

    def listen():
        """Wait for the request."""
        try:
            arrived = readStopLine(lambda: os.read(descriptor, longestLine))
        except OSError as exc:
            logging.warning(f'Silent mode: the standard input cannot be read: {exc}')
            return
        if arrived:
            stop.request()

    thread = threading.Thread(target=listen, name='LuckStopRequest', daemon=True)
    thread.start()
    return thread
