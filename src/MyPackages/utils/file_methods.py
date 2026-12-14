"""File helpers shared by the handlers that save the user's data."""
import logging
import os
import stat
import tempfile
from pathlib import Path


#Encoding of the scripts: UTF-8, without the byte order mark that some editors write
scriptEncoding = 'utf-8-sig'

#Function to read the text of a script
def readScript(path, *args) -> str:
    """
    Returns the text of the script file `path`, read as UTF-8. The byte order mark that some
    editors write at the start of a UTF-8 file (Windows editors, PowerShell) is left out: it
    would reach the database as an invisible character and break the first statement.

    Args:
        path (str or Path): The script file.

    Returns:
        str: The text, with its line breaks as '\\n'.

    Raises:
        OSError, UnicodeDecodeError: When the file cannot be read.
    """
    with open(path, 'r', encoding=scriptEncoding) as file:
        return file.read()

#Function to write a file without losing the previous one if the write fails
def writeAtomically(path, writer, *args):
    """
    Writes a file through a temporary file of the same folder that then replaces it.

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
