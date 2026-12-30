# SPDX-License-Identifier: GPL-3.0-or-later
"""
The connections of the window, one per data source (DSN), without Qt.

Each script tab runs its queries on its own DSN; the tabs on the same DSN share its
connection. The registry keeps, for each DSN, the open connection and whether an attempt to
open one is in progress. It opens and closes nothing: the window asks the connection thread
for a connection, keeps here the one it receives, and closes the ones it takes out.
"""


class ConnectionRegistry:
    """
    The open connection of each DSN, and the DSNs being connected.

    Attributes:
        connections (dict): The open connection of each DSN.
        connecting (set): The DSNs whose connection is being opened.
    """

    def __init__(self):
        """Starts without connections."""
        self.connections = {}
        self.connecting = set()

    def connection(self, dsn):
        """Return the open connection of `dsn`, or None."""
        if dsn is None:
            return None
        return self.connections.get(dsn)

    def put(self, dsn, conn):
        """
        Keep `conn` as the connection of `dsn`, which is no longer being connected.

        Returns:
            The connection it replaces, to be closed by the caller; None when there was none or
            it is the same.
        """
        self.connecting.discard(dsn)
        previous = self.connections.get(dsn)
        self.connections[dsn] = conn
        return previous if previous is not conn else None

    def take(self, dsn):
        """Take the connection of `dsn` out of the registry and return it (None when it has none)."""
        self.connecting.discard(dsn)
        return self.connections.pop(dsn, None)

    def takeConnection(self, conn) -> list:
        """
        Take `conn` out of the registry, whatever its DSN.

        Returns:
            list[str]: The DSNs it was the connection of.
        """
        dsns = [dsn for dsn, kept in self.connections.items() if kept is conn]
        for dsn in dsns:
            del self.connections[dsn]
        return dsns

    def unused(self, inUse) -> list:
        """Return the DSNs with a connection that are not in `inUse`, in order."""
        return sorted(dsn for dsn in self.connections if dsn not in inUse)

    def takeAll(self) -> list:
        """Take every connection out of the registry and return them."""
        connections = list(self.connections.values())
        self.connections.clear()
        self.connecting.clear()
        return connections
