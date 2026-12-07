"""File helpers shared by the handlers that save the user's data."""
import logging
import os
import stat
import tempfile
from pathlib import Path


#Function to write a file without losing the previous one if the write fails
def writeAtomically(path, writer, *args):
    """
    Writes a file through a temporary file of the same folder that then replaces it
    (LUCK-035, LUCK-095).

    The content is flushed to the disk before the replacement, so an interrupted save
    (a forced close, a power failure, a full disk) leaves either the previous file or
    the new one, never an empty or truncated file. The replaced file keeps its
    permissions. If `writer` fails, the previous file is kept, the temporary file is
    removed and the exception is raised again.

    Args:
        path (str or Path): The file to write. Its folder must exist.
        writer (callable): Receives the open binary file and writes the content.
        *args: Additional arguments (unused).
    """
    path = Path(path)
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    tmpFile = tempfile.NamedTemporaryFile(dir=path.parent, prefix=f'.{path.name}.',
                                          suffix='.tmp', delete=False)
    try:
        with tmpFile:
            writer(tmpFile)
            tmpFile.flush()
            os.fsync(tmpFile.fileno())
        if mode is not None:
            os.chmod(tmpFile.name, mode)
        os.replace(tmpFile.name, path)
    except BaseException:
        try:
            os.remove(tmpFile.name)
        except OSError as exc:
            logging.warning(f'The temporary file {tmpFile.name} was not removed: {exc}')
        raise
