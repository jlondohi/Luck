# SPDX-License-Identifier: GPL-3.0-or-later
"""
One LUCK per user: a second start hands its files to the LUCK that is running and ends.

The running LUCK listens on a local socket (a named pipe on Windows, a socket file on
Linux) whose name comes from the user's data folder, so each user, and each data folder,
has its own. The socket only accepts connections of the same user
(``QLocalServer.SocketOption.UserAccessOption``). A second start connects to it, sends the
absolute paths of its files as one line of JSON (``{"files": [...]}``) and ends; the
running LUCK opens them and comes to the front. Without a running LUCK the connection
fails at once and the start goes on as usual.
"""
import getpass
import hashlib
import json
import logging
from pathlib import Path

from PyQt6.QtCore import QObject
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

#Time a second start waits for the running LUCK, in milliseconds
handoffTimeoutMs = 1500
#Largest message accepted from another start, in bytes
maxMessageBytes = 1024 * 1024
#Setting that turns the single instance off
singleInstanceSetting = 'single-instance'


def instanceName(userDataDir) -> str:
    """Return the name of the local socket of the user's data folder ``userDataDir``."""
    try:
        user = getpass.getuser()
    except (KeyError, OSError) as exc:
        logging.info(f'The name of the user is not known ({exc}): the data folder names the instance')
        user = ''
    folder = str(Path(userDataDir).resolve()).lower()
    digest = hashlib.sha256(f'{user}\n{folder}'.encode('utf-8')).hexdigest()[:24]
    return f'luck-{digest}'


def encodeFiles(files: list[str]) -> bytes:
    """Return the message that hands `files` to the running LUCK."""
    return (json.dumps({'files': [str(file) for file in files]}) + '\n').encode('utf-8')


def decodeFiles(data: bytes) -> list[str] | None:
    """Return the files of a message of another start; None when it is not a valid message."""
    try:
        message = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        logging.warning(f'A message of another start of LUCK is ignored: {exc}')
        return None
    files = message.get('files') if isinstance(message, dict) else None
    if not isinstance(files, list) or not all(isinstance(file, str) for file in files):
        logging.warning('A message of another start of LUCK is ignored: it has no list of files')
        return None
    return files


def sendToRunning(name: str, files: list[str], timeoutMs: int = handoffTimeoutMs) -> bool:
    """
    Hand `files` to the LUCK that listens on ``name``.

    Returns:
        bool: True when a running LUCK received them; False when none is running (or it did
        not answer), so this start must open its own window.
    """
    socket = QLocalSocket()
    socket.connectToServer(name)
    if not socket.waitForConnected(timeoutMs):
        return False
    socket.write(encodeFiles(files))
    sent = socket.waitForBytesWritten(timeoutMs)
    socket.disconnectFromServer()
    if socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
        socket.waitForDisconnected(timeoutMs)
    return sent


class InstanceServer(QObject):
    """
    The local socket of the running LUCK, which receives the files of later starts.

    The files received before a receiver is set (while the main window is being built) are
    kept and given to it when it is set.

    Attributes:
        server (QLocalServer): The local socket.
        pending (list[str]): Files received before the receiver was set.
        receiver (callable | None): Called with the list of files of each later start.
    """

    def __init__(self, parent=None):
        """Builds the server, not yet listening (``start``)."""
        super().__init__(parent)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.acceptConnections)
        self.pending = []
        self.receiver = None
        self.buffers = {}

    def start(self, name: str) -> bool:
        """
        Listen on ``name``. A socket left by a LUCK that ended without closing it (Linux)
        is removed first, since no LUCK answered on it.

        Returns:
            bool: Whether it listens.
        """
        if self.server.listen(name):
            return True
        QLocalServer.removeServer(name)
        if self.server.listen(name):
            return True
        logging.warning(f'Other starts of LUCK cannot hand their files to this one: '
                        f'{self.server.errorString()}')
        return False

    def setReceiver(self, receiver) -> None:
        """Give the files of later starts to ``receiver``, and the ones already received."""
        self.receiver = receiver
        if self.pending:
            files, self.pending = self.pending, []
            receiver(files)

    def acceptConnections(self, *args) -> None:
        """Read the message of each new connection of another start."""
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            self.buffers[socket] = b''
            socket.readyRead.connect(lambda socket=socket: self.readMessage(socket))
            socket.disconnected.connect(lambda socket=socket: self.forget(socket))
            if socket.bytesAvailable():
                self.readMessage(socket)

    def readMessage(self, socket) -> None:
        """Add the data of ``socket`` and, at the end of its line, give its files."""
        data = self.buffers.get(socket, b'') + bytes(socket.readAll())
        if len(data) > maxMessageBytes:
            logging.warning('A message of another start of LUCK is too long and is ignored')
            socket.abort()
            return
        if b'\n' not in data:
            self.buffers[socket] = data
            return
        self.buffers[socket] = b''
        files = decodeFiles(data.split(b'\n', 1)[0])
        if files is None:
            return
        if self.receiver is None:
            self.pending.extend(files)
        else:
            self.receiver(files)

    def forget(self, socket) -> None:
        """Release a connection that ended."""
        self.buffers.pop(socket, None)
        socket.deleteLater()

    def close(self) -> None:
        """Stop listening."""
        self.server.close()
