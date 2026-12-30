# SPDX-License-Identifier: GPL-3.0-or-later
"""
The check of a pack before it is distributed (``--check-pack``, and the build with one),
without Qt. LUCK stops at the first problem of a pack; whoever writes one needs all of them, and
also what LUCK accepts but is probably a mistake (the notes).
"""
import re
from pathlib import Path

import yaml

from MyPackages.core.settingPacks import (PackError, dataSourcesFileName, defaultTreeAssistants, layeredFiles, onlyReads,
                                          packFileName, packKeys, readPackDataSources, readPackLayers, readPackManifest,
                                          readPackSettings)

#Files that a pack can have, and the ones that go with it without being read
packFiles = (packFileName, *layeredFiles, dataSourcesFileName)
ignoredFiles = re.compile(r'(?i)(readme|license|changelog)(\.\w+)?|\..*')
#Something written like a password: a value after its name
secretPattern = re.compile(r'(?i)\b(password|passwd|pwd|contraseña|secret|api[_-]?key)\b\s*[=:]\s*[^\s{]')


def checkPack(folder: Path, luckVersion: str) -> tuple[list[str], list[str], dict]:
    """
    Check the pack of a folder, as a whole.

    Args:
        folder (Path): Folder of the pack. The one of its organization, when it ``extends``
            another, has to be next to it.
        luckVersion (str): Version of this LUCK.

    Returns:
        tuple[list[str], list[str], dict]: The problems, for which LUCK would not use the
        pack; the notes, about what is probably a mistake; and what the pack has: its 'name',
        'version' and the number of items of each kind.
    """
    folder = Path(folder).resolve()
    problems, notes, summary = [], [], {}
    if not (folder / packFileName).is_file():
        return [f'{folder}: it has no {packFileName}'], notes, summary

    def read(function, *arguments):
        """The result of reading a part, or None with its problem added."""
        try:
            return function(*arguments)
        except PackError as exc:
            problems.append(exc.detail)
            return None
    manifest = read(readPackManifest, folder, folder.name, luckVersion)
    files = {name: content for name in layeredFiles if (content := read(readPackSettings, folder, name)) is not None}
    sources = read(readPackDataSources, folder)
    if not problems and manifest.get('extends'):
        read(readPackLayers, folder.parent, folder.name, luckVersion)

    for item in sorted(folder.iterdir()):
        if item.name not in packFiles and not ignoredFiles.fullmatch(item.name):
            notes.append(f'{item.name}: LUCK does not read it')
    for name in packFiles:
        try:
            lines = (folder / name).read_text(encoding='utf-8').splitlines() if (folder / name).is_file() else []
        except (OSError, UnicodeError):
            continue
        notes += [f'{name}:{number}: it looks like a password; a pack must not have any'
                  for number, line in enumerate(lines, start=1) if secretPattern.search(line)]
    if manifest is None:
        return problems, notes, summary
    notes += [f"{packFileName}: LUCK does not know '{key}'" for key in manifest if key not in packKeys]
    assistants = files.get('config_assistant.yaml', {})
    for name in manifest['tree-assistants']:
        if name in assistants and not onlyReads(assistants[name]):
            notes.append(f"{packFileName}: the tree will not offer '{name}': it does not only read")
        elif name not in assistants and name not in defaultTreeAssistants and not manifest.get('extends'):
            notes.append(f"{packFileName}: the tree will not offer '{name}': the pack has no such assistant")
    notes += [f"config_assistant.yaml: the tree will not offer '{name}': it does not only read"
              for name in defaultTreeAssistants if assistants.get(name) and not onlyReads(assistants[name])]
    summary = {'name': manifest['name'], 'version': str(manifest.get('version', '')),
               'assistants': len(assistants), 'templates': len(files.get('config_templates.yaml', {})),
               'words': sum(len(items) for items in files.get('config_autocomplete_list.yaml', {}).values()),
               'data sources': len(sources or {}), 'options': len(manifest['options'])}
    return problems, notes, summary


def bundledPackText(identifier: str) -> str:
    """The content of the file that names the pack of a build (``settingPacks.bundledFileName``)."""
    return yaml.safe_dump({'settings-pack': identifier})
