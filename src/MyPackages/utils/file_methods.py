# SPDX-License-Identifier: GPL-3.0-or-later
"""File helpers shared by the handlers that save the user's data, without Qt."""
import json
import logging
import os
import stat
import sys
import tempfile
from pathlib import Path

import yaml


#Function to tell whether LUCK runs from its Linux package
def bundledOnLinux(*args) -> bool:
    """
    Returns True when LUCK runs from its PyInstaller package on Linux. There the bootloader
    puts the bundled libraries in ``LD_LIBRARY_PATH`` and the Qt hook points
    ``QT_PLUGIN_PATH`` to the bundled plugins, and the programs that LUCK starts inherit
    them (see ``externalProgramEnvironment``).
    """
    return bool(getattr(sys, 'frozen', False)) and sys.platform.startswith('linux')

#Function to give the external programs the environment of the system
def externalProgramEnvironment(environ=None, bundleDir=None, *args) -> dict:
    """
    Returns the environment for a program of the system started by LUCK (the file manager,
    the application of an exported file, the browser).

    In the Linux package the environment of LUCK points to its own libraries: a program of
    the system that loads them (an older GLib, the Qt plugins of LUCK) can fail, as Nautilus
    does on Ubuntu 26.04. So ``LD_LIBRARY_PATH`` gets back the value that the bootloader of
    PyInstaller kept in ``LD_LIBRARY_PATH_ORIG`` (or is removed when there was none), and
    every other variable loses the paths inside the package, being removed when nothing is
    left. Outside the Linux package the environment is returned unchanged.

    Args:
        environ (dict, optional): The environment; that of the process by default.
        bundleDir (str, optional): The folder of the package (``sys._MEIPASS``); taken from
            the running package by default, and None outside it.

    Returns:
        dict: A copy of the environment, ready for ``subprocess`` or ``QProcess``.
    """
    environment = dict(os.environ if environ is None else environ)
    if bundleDir is None:
        if not bundledOnLinux():
            return environment
        bundleDir = getattr(sys, '_MEIPASS', '')
    if not bundleDir:
        return environment
    original = environment.pop('LD_LIBRARY_PATH_ORIG', None)
    if original is not None:
        environment['LD_LIBRARY_PATH'] = original
    else:
        environment.pop('LD_LIBRARY_PATH', None)
    for name, value in list(environment.items()):
        if name == 'LD_LIBRARY_PATH' or bundleDir not in value:
            continue
        kept = [part for part in value.split(os.pathsep) if part and not part.startswith(bundleDir)]
        if kept:
            environment[name] = os.pathsep.join(kept)
        else:
            del environment[name]
    return environment


#Function to keep the bundled GLib away from the GIO modules of the system
def isolateBundledGio(environ=None, bundleDir=None, *args) -> bool:
    """
    In the Linux package, points ``GIO_MODULE_DIR`` to a folder inside the package, so
    that the bundled GLib loads no GIO module of the system.

    The package bundles the GLib of the system where it was built. Without this, Qt makes
    it load the modules of ``/usr/lib/.../gio/modules``; on a newer distribution the module
    of ``gvfs`` is built for a newer GLib, fails to load and writes a warning at every start
    (``undefined symbol: g_variant_builder_init_static`` on Ubuntu 26.04). LUCK only loses
    the network places of GNOME in its own file dialogs. The programs that LUCK starts do
    not get the variable (``externalProgramEnvironment`` removes the paths inside the
    package), so the file manager keeps its modules. A value set by the user is kept.

    Args:
        environ (dict, optional): The environment to change; that of the process by default.
        bundleDir (str, optional): The folder of the package (``sys._MEIPASS``); taken from
            the running package by default, and None outside it.

    Returns:
        bool: True when the variable was set.
    """
    environment = os.environ if environ is None else environ
    if bundleDir is None:
        if not bundledOnLinux():
            return False
        bundleDir = getattr(sys, '_MEIPASS', '')
    if not bundleDir or 'GIO_MODULE_DIR' in environment:
        return False
    #A folder that the package does not have: GLib finds no module there
    environment['GIO_MODULE_DIR'] = os.path.join(bundleDir, 'gio-modules')
    return True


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
    return decodeScript(Path(path).read_bytes())

#Function to read the text of a script from its bytes
def decodeScript(data: bytes, *args) -> str:
    """
    Returns the text of the bytes of a script, as ``readScript`` does: for who needs to know that
    the bytes are the ones expected.

    Raises:
        UnicodeDecodeError: When they are not UTF-8.
    """
    return data.decode(scriptEncoding).replace('\r\n', '\n').replace('\r', '\n')

#Function to read the text of a parameter file
def parseParameters(text: str, *args):
    """
    Returns the content of the text of a parameter file: YAML, or a JSON object, which another
    program can write without a YAML library.

    A JSON object is read as JSON, because the YAML reader changes or refuses some of its texts
    (an emoji written as ``\\ud83d\\ude00``, a control character, tabs before a line). Its numbers
    keep the digits as they are written.

    Args:
        text (str): The text.

    Returns:
        object: What it holds: a dictionary in a valid parameter file, None when it is empty.

    Raises:
        yaml.YAMLError: When it is neither.
    """
    if text.lstrip().startswith('{'):
        try:
            return json.loads(text, parse_int=str, parse_float=str)
        except ValueError:
            #A YAML mapping between braces, such as {year: 2026}
            logging.debug('The parameter file between braces is not JSON: it is read as YAML')
    return yaml.safe_load(text)

#Function to read a parameter file
def readParameterFile(path, *args) -> dict:
    """
    Returns the parameters of the parameter file `path` (YAML or a JSON object, in UTF-8), with their values; an
    empty file has none.

    Args:
        path (str or Path): The parameter file.

    Raises:
        OSError: When the file cannot be read.
        ValueError: When it is not UTF-8 (UnicodeDecodeError), is not valid YAML or does not
            hold parameters with their values.
    """
    try:
        data = parseParameters(readScript(path))
    except yaml.YAMLError as exc:
        raise ValueError(f'invalid YAML: {exc}') from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f'it holds {type(data).__name__}, not parameters with their values')
    return data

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

#Function to put the distributed settings back in the user folder
def restoreDistributedSettings(sourceDir, userDir, *args) -> list:
    """
    Replaces the settings files of the user by the distributed ones: every file of
    `sourceDir` is copied over the file of the same name in `userDir`, through a temporary
    file (``writeAtomically``), so a failed copy leaves the previous file. Nothing is merged
    or backed up, and the files of `userDir` that are not distributed are kept.

    Args:
        sourceDir (str or Path): The distributed settings (``AppPaths.settingsDir``).
        userDir (str or Path): The ``Settings`` folder of the user; created if missing.

    Returns:
        list[str]: The names of the files copied, in order.

    Raises:
        OSError: When a file cannot be read or written; the files copied before stay copied.
    """
    sourceDir, userDir = Path(sourceDir), Path(userDir)
    copied = []
    for source in sorted(sourceDir.iterdir()):
        if not source.is_file():
            continue
        copyDistributedFile(sourceDir, userDir, source.name)
        copied.append(source.name)
    return copied

#Function to put one distributed settings file back in the user folder
def copyDistributedFile(sourceDir, userDir, name, *args):
    """
    Replaces the settings file `name` of the user by the distributed one, through a temporary
    file (``writeAtomically``), so a failed copy leaves the previous file.

    Args:
        sourceDir (str or Path): The distributed settings (``AppPaths.settingsDir``).
        userDir (str or Path): The ``Settings`` folder of the user; created if missing.
        name (str): The name of the file.

    Raises:
        OSError: When the file cannot be read or written.
    """
    content = (Path(sourceDir) / name).read_bytes()
    userDir = Path(userDir)
    userDir.mkdir(parents=True, exist_ok=True)
    writeAtomically(userDir / name, lambda file: file.write(content))
