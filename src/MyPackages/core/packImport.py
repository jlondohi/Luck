# SPDX-License-Identifier: GPL-3.0-or-later
"""
The packs that a user imports from a ``.zip`` file, without an administrator. Without Qt.

They are kept in the folder ``Packs`` of the user, apart from the ones of the administrator,
which always win. Only the text files that a pack can have are taken from the file, each one
to a folder named with the identifier of its pack, so nothing of a wrong file reaches another
place. A pack is checked as a whole before it replaces the one that the user had.
"""
import logging
import shutil
import tempfile
import zipfile
import zlib
from pathlib import Path, PurePosixPath

import yaml

from MyPackages.core.packCheck import checkPack, packFiles
from MyPackages.core.settingPacks import PackError, defaultPackName, isValidIdentifier, packFileName, readPackLayers

#Folder of the imported packs, in the one of the user
userPacksFolder = 'Packs'
#A bigger file is not one of packs, which are small texts
maxPackSize = 5 * 1024 * 1024
maxFiles = 500


def readPackArchive(path: Path) -> dict[str, dict[str, bytes]]:
    """
    Read the packs of a ``.zip`` file, without writing anything.

    Args:
        path (Path): The file: one folder for each pack, or the files of a single one.

    Returns:
        dict: {identifier: {file: content}}, only with the files that a pack can have.

    Raises:
        PackError: When the file cannot be read or has no pack.
    """
    folders = {}
    try:
        with zipfile.ZipFile(path) as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            wanted = [item for item in members if PurePosixPath(item.filename.replace('\\', '/')).name in packFiles]
            if len(members) > maxFiles or sum(item.file_size for item in wanted) > maxPackSize:
                raise PackError('damaged', f'{Path(path).name}: it is too big for a file of packs')
            for item in wanted:
                place = PurePosixPath(item.filename.replace('\\', '/'))
                with archive.open(item) as file:
                    #The size of the entry could be false: never more than the limit
                    content = file.read(maxPackSize + 1)
                if len(content) > maxPackSize:
                    raise PackError('damaged', f'{Path(path).name}: it is too big for a file of packs')
                folders.setdefault(str(place.parent), {})[place.name] = content
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error) as exc:
        raise PackError('damaged', f'{Path(path).name}: {exc}') from exc
    packs = {}
    for files in folders.values():
        if packFileName not in files:
            continue
        try:
            manifest = yaml.safe_load(files[packFileName].decode('utf-8-sig'))
        except (UnicodeError, yaml.YAMLError) as exc:
            raise PackError('damaged', f'{packFileName}: {exc}') from exc
        identifier = manifest.get('id') if isinstance(manifest, dict) else None
        if not isValidIdentifier(identifier) or identifier == defaultPackName or identifier in packs:
            raise PackError('damaged', f"{packFileName}: the 'id' {identifier!r} is not valid or is repeated")
        packs[identifier] = files
    if not packs:
        raise PackError('missing', f'{Path(path).name}: it has no {packFileName}')
    return packs


def importPacks(packs: dict, userDir: Path, otherDirs: list[Path], luckVersion: str) -> dict[str, dict]:
    """
    Check the packs of a file and put them in the folder of the user, in place of the ones with
    the same identifier.

    Args:
        packs (dict): What ``readPackArchive`` returned.
        userDir (Path): Folder of the imported packs; created if missing.
        otherDirs (list[Path]): Folders where the pack of an organization can already be.
        luckVersion (str): Version of this LUCK.

    Returns:
        dict[str, dict]: What each pack has (``checkPack``), by its identifier.

    Raises:
        PackError: When LUCK could not use one of them: nothing is changed.
        OSError: When they cannot be written.
    """
    userDir = Path(userDir)
    userDir.mkdir(parents=True, exist_ok=True)
    #In the same folder, so that they are moved and not copied; its name is not one of a pack
    with tempfile.TemporaryDirectory(prefix='.import-', dir=userDir) as name:
        work = Path(name)
        for identifier, files in packs.items():
            (work / identifier).mkdir()
            for fileName, content in files.items():
                (work / identifier / fileName).write_bytes(content)
        for identifier in packs:
            readPackLayers([work, userDir, *otherDirs], identifier, luckVersion)
        summaries = {identifier: checkPack(work / identifier, luckVersion)[2] for identifier in packs}
        replaced = work / 'replaced'
        replaced.mkdir()
        moved = []
        try:
            for identifier in packs:
                if (userDir / identifier).exists():
                    (userDir / identifier).rename(replaced / identifier)
                moved.append(identifier)
                (work / identifier).rename(userDir / identifier)
        except OSError:
            #The previous ones go back: this folder is deleted at the end
            for identifier in moved:
                if (replaced / identifier).exists():
                    shutil.rmtree(userDir / identifier, ignore_errors=True)
                    (replaced / identifier).rename(userDir / identifier)
            raise
    return summaries


def removePack(userDir: Path, identifier: str) -> bool:
    """Delete a pack that the user imported; False when it is not one of theirs."""
    folder = Path(userDir) / identifier
    if not isValidIdentifier(identifier) or not (folder / packFileName).is_file():
        return False
    shutil.rmtree(folder)
    return True


def availablePacks(packsDirs: list[Path], luckVersion: str) -> dict[str, str]:
    """
    Return the packs that a user can choose, with the name to show (``Acme — Finance``).

    Args:
        packsDirs (list[Path]): Folders of packs, the most trusted one first.
        luckVersion (str): Version of this LUCK.
    """
    found = {}
    for folder in packsDirs:
        for item in sorted(Path(folder).iterdir()) if Path(folder).is_dir() else ():
            if item.name in found or item.name == defaultPackName or not (item / packFileName).is_file():
                continue
            try:
                found[item.name] = ' — '.join(pack['name'] for pack in readPackLayers(packsDirs, item.name, luckVersion))
            except PackError as exc:
                logging.warning(f'The pack {item.name} is not offered: {exc.detail}')
    return dict(sorted(found.items(), key=lambda entry: entry[1].casefold()))
