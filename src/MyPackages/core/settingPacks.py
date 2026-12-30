# SPDX-License-Identifier: GPL-3.0-or-later
"""
The packs of an organization and of its areas, and their layers over the user's settings.

A pack is a folder with a ``pack.yaml`` and up to three files with the names and the shape
of the settings files of the user: assistants, templates and autocompletion words. A fourth
one, ``data-sources.yaml``, says the name and the color of the data sources, and in which ones
LUCK asks before changing data; only the packs have it, so a user cannot turn it off. Its
``pack.yaml`` can also give the date columns of the tables (``date-columns``) and the first
value of some options (``options``), which the user can change. A pack only has data: LUCK runs nothing of a pack by itself. The administrator puts it in the folder of
the packs and names it in the policy file (``settings-pack``). The pack of an area
``extends`` the one of its organization.

LUCK brings one pack of its own, ``default``, with the items for tables with ingestion dates.
It is active unless the user or the administrator turns it off (``default-pack``) or its
folder is not in the distribution.

Each layer completes or replaces the previous one: LUCK, its default pack, organization,
area, user. The files
of the user stay complete, so that they can be read and edited as always. Beside them,
``inherited.yaml`` keeps what the layers under the user had the last time. The comparison
of both tells what the user added, changed or removed, which is kept, and what they left as
it was, which follows the packs and LUCK (``mergeInherited``).
"""
import logging
import os
import re
from pathlib import Path

import yaml

from MyPackages.YamlHandler import YamlHandler
from MyPackages.core.profileNames import currentProfileName
from MyPackages.core.queryReview import reviewRules

#Settings files with layers: the assistants and the templates (name: text) and the words
layeredFiles = ('config_assistant.yaml', 'config_templates.yaml', 'config_autocomplete_list.yaml')
wordFiles = ('config_autocomplete_list.yaml',)
#What the layers under the user had the last time, in the Settings folder of the user
inheritedFileName = 'inherited.yaml'
packFileName = 'pack.yaml'
#Keys of pack.yaml
packKeys = ('id', 'name', 'version', 'format', 'luck-min', 'extends', 'tree-assistants', 'date-columns', 'options',
            'help')
#File that names the pack that a build brings, in the folder of the distributed packs
bundledFileName = 'bundled.yaml'
#What a pack says of the data sources: {DSN: {name, color, confirm-changes}}
dataSourcesFileName = 'data-sources.yaml'
#Whether LUCK asks before running a query that may change data there
confirmChangesKey = 'confirm-changes'
#Version of the format of pack.yaml that this LUCK reads
packFormat = 1
#Setting of the policy file with the identifier of the pack
packSetting = 'settings-pack'
#Pack distributed with LUCK, and the setting that turns it off
defaultPackName = 'default'
defaultPackSetting = 'default-pack'
#Assistants offered in the context menu of a table of the tree: the ones whose results
##have few columns and that do not change the table (a design decision)
defaultTreeAssistants = ('Count', 'Count by ingestion', 'Copy columns'
    , 'Describe', 'Show create table')
#Assistant that counts the rows by the date columns, and the columns when no pack gives them
dateCountAssistant = 'Count by ingestion'
defaultDateColumns = ('ingestion_year', 'ingestion_month', 'ingestion_day')
#Options that a pack can give, with their smallest and largest value, True for the ones that
##are true or false, or the texts of a list. The others are of each user or computer
appOptions = {'query-review-rules': reviewRules, 'query-review-confirm': True, 'login-timeout': (0, 3600),
              'query-queue-limit': (1, 100000), 'history-rows': (1, 10000), 'schedule-enabled': True,
              'schedule-max-attempts': (1, 10), 'keep-awake-enabled': True, 'moon-chase-enabled': True,
              'tree-update-in': (1, 3650)}
#The ones of the session settings, by the name they have there
sessionOptions = {'fetch-limit': ('fetch-limit', (1, 100000000)), 'style-profile': ('internal_profile', str)}
appFileName, sessionFileName = 'config_app.yaml', 'config_session.yaml'
#Words that start a query that only reads, the only ones a pack can give to the tree
treeQueryWords = ('select', 'show', 'describe', 'explain')


class PackError(ValueError):
    """
    A pack that cannot be used.

    Attributes:
        problem (str): 'missing', 'damaged' or 'newer' (made for a newer LUCK).
        detail (str): What is wrong, for the debug log and the user.
    """

    def __init__(self, problem: str, detail: str):
        """Builds the error from its problem and its detail."""
        super().__init__(f'{problem}: {detail}')
        self.problem = problem
        self.detail = detail


#Reading the packs
#-----------------
def readMapping(path: Path) -> dict:
    """The content of a YAML file of a pack; ``PackError`` when it is not a dictionary."""
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise PackError('damaged', f'{path}: {exc}') from exc
    if not isinstance(data, dict):
        raise PackError('damaged', f'{path}: it is not a dictionary')
    return data


def versionNumbers(version) -> tuple:
    """The numbers of a version text, to compare it: '1.3.0' gives (1, 3, 0)."""
    numbers = [int(number) for number in re.findall(r'\d+', str(version))[:3]]
    return tuple(numbers + [0] * (3 - len(numbers)))


def checkPackFile(path: Path, data: dict):
    """
    Check the shape of a settings file of a pack; ``PackError`` when it is wrong. The value
    of an assistant or a template may be empty: it removes the one of the previous layers.
    """
    for name, value in data.items():
        if path.name in wordFiles:
            valid = isinstance(value, list) and all(isinstance(word, str) and word.strip() for word in value)
        else:
            valid = isinstance(name, str) and (value is None or (isinstance(value, str) and value.strip() != ''))
        if not valid:
            raise PackError('damaged', f"{path}: the value of '{name}' is not valid")


def checkDataSources(path: Path, data: dict):
    """
    Check ``data-sources.yaml``; ``PackError`` when it is wrong. An unknown key is an error
    too: a mistake in ``confirm-changes`` must not go unnoticed.
    """
    checks = {'name': lambda value: isinstance(value, str) and value.strip() != '',
              'color': lambda value: isinstance(value, str) and re.fullmatch(r'#[0-9A-Fa-f]{6}', value),
              confirmChangesKey: lambda value: isinstance(value, bool)}
    for dsn, values in data.items():
        if not isinstance(dsn, str) or not isinstance(values, dict):
            raise PackError('damaged', f"{path}: '{dsn}' is not a data source with its values")
        for key, value in values.items():
            if key not in checks or not checks[key](value):
                hint = ' (write it between quotes, as "#EB5757")' if key == 'color' else ''
                raise PackError('damaged', f"{path}: the value '{key}' of '{dsn}' is not valid{hint}")


def isValidOption(name, value) -> bool:
    """Return True when a pack can give `value` to the option `name`."""
    rule = appOptions.get(name) if name in appOptions else sessionOptions.get(name, (None, None))[1]
    if rule is True:
        return isinstance(value, bool)
    if rule is str:
        return isinstance(value, str) and value.strip() != ''
    if rule is reviewRules:
        return isinstance(value, list) and all(isinstance(item, str) and item in reviewRules for item in value)
    #bool is a subclass of int
    return (isinstance(rule, tuple) and isinstance(value, int) and not isinstance(value, bool)
            and rule[0] <= value <= rule[1])


def checkPackValues(path: Path, pack: dict):
    """Check the date columns and the options of ``pack.yaml``; ``PackError`` when they are wrong."""
    columns = pack['date-columns']
    #They are written in a query: only plain names
    if not isinstance(columns, list) or not all(
            isinstance(column, str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', column) for column in columns):
        raise PackError('damaged', f"{path}: 'date-columns' is not a list of names of columns")
    if not isinstance(pack['options'], dict):
        raise PackError('damaged', f"{path}: 'options' is not a dictionary")
    for name, value in pack['options'].items():
        if not isValidOption(name, value):
            raise PackError('damaged', f"{path}: the option '{name}' cannot have the value {value!r}")


def checkPackHelp(path: Path, content):
    """
    Check the help of ``pack.yaml``: a ``contact`` text and ``links``, each one with its
    ``name`` and its ``url``; ``PackError`` when it is wrong. Only ``https`` links: another kind
    could open a program or a file of the computer.
    """
    isText = lambda value, longest: isinstance(value, str) and 0 < len(value.strip()) <= longest
    links = content.get('links') or [] if isinstance(content, dict) else None
    valid = (isinstance(links, list) and len(links) <= 10 and set(content) <= {'contact', 'links'}
             and (content.get('contact') is None or isText(content['contact'], 1000))
             and all(isinstance(link, dict) and set(link) == {'name', 'url'} and isText(link['name'], 60)
                     and isText(link['url'], 2000) and re.fullmatch(r'https://[^\s/][^\s]*', link['url']) for link in links))
    if not valid:
        raise PackError('damaged', f"{path}: 'help' is not valid: a 'contact' text and 'links' with 'name' and "
                                   f"'url', which starts with https://")


def readPackManifest(folder: Path, identifier: str, luckVersion: str) -> dict:
    """Read and check the ``pack.yaml`` of a folder; ``PackError`` when it cannot be used."""
    path = folder / packFileName
    pack = readMapping(path)
    if not isinstance(pack.get('format'), int) or pack['format'] < 1:
        raise PackError('damaged', f"{path}: 'format' is not a number")
    #Before anything else: the rest of a newer format may be different
    if pack['format'] > packFormat or versionNumbers(pack.get('luck-min', '')) > versionNumbers(luckVersion):
        raise PackError('newer', f"{identifier}: format {pack['format']}, LUCK {pack.get('luck-min', '')}")
    if pack.get('id') != identifier:
        raise PackError('damaged', f"{path}: its 'id' is not the name of its folder")
    if not isinstance(pack.get('name'), str) or not pack['name'].strip():
        raise PackError('damaged', f"{path}: it has no 'name'")
    names = pack.get('tree-assistants') or []
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise PackError('damaged', f"{path}: 'tree-assistants' is not a list of texts")
    pack['tree-assistants'] = names
    pack['date-columns'] = pack.get('date-columns') or []
    pack['options'] = pack.get('options') or {}
    checkPackValues(path, pack)
    pack['help'] = pack.get('help') or {}
    checkPackHelp(path, pack['help'])
    return pack


def readPackSettings(folder: Path, name: str) -> dict | None:
    """Read and check a settings file of a pack; None when the pack does not have it."""
    if not (folder / name).is_file():
        return None
    data = readMapping(folder / name)
    checkPackFile(folder / name, data)
    return data


def readPackDataSources(folder: Path) -> dict:
    """Read and check the ``data-sources.yaml`` of a pack; empty when the pack does not have it."""
    if not (folder / dataSourcesFileName).is_file():
        return {}
    data = readMapping(folder / dataSourcesFileName)
    checkDataSources(folder / dataSourcesFileName, data)
    return data


def packFolder(packsDirs, identifier: str) -> Path:
    """
    Return the folder of a pack, in the first of `packsDirs` that has it.

    Args:
        packsDirs (Path | list[Path]): Folders of packs, the most trusted one first.
        identifier (str): Name of the folder of the pack, which is its ``id``.
    """
    #The identifier is the name of a folder: it can never lead to another place
    if not isValidIdentifier(identifier):
        raise PackError('damaged', f'{identifier!r} is not an identifier (lowercase letters, numbers and hyphens)')
    folders = [Path(item) / identifier for item in (packsDirs if isinstance(packsDirs, (list, tuple)) else [packsDirs])]
    for folder in folders:
        if (folder / packFileName).is_file():
            return folder
    raise PackError('missing', ', '.join(str(folder / packFileName) for folder in folders))


def isValidIdentifier(identifier) -> bool:
    """Return True for lowercase letters, numbers and hyphens, the name of the folder of a pack."""
    return isinstance(identifier, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', identifier) is not None


def readPack(packsDirs, identifier: str, luckVersion: str) -> dict:
    """
    Read and check one pack.

    Args:
        packsDirs (Path | list[Path]): Folders of packs, the most trusted one first.
        identifier (str): Name of the folder of the pack, which is its ``id``.
        luckVersion (str): Version of this LUCK.

    Returns:
        dict: The content of ``pack.yaml``, with the ones of its settings files in 'files'
        and the one of ``data-sources.yaml`` in 'data-sources'.

    Raises:
        PackError: When the pack is missing, is damaged or needs a newer LUCK.
    """
    folder = packFolder(packsDirs, identifier)
    pack = readPackManifest(folder, identifier, luckVersion)
    pack['files'] = {name: data for name in layeredFiles if (data := readPackSettings(folder, name)) is not None}
    pack['data-sources'] = readPackDataSources(folder)
    return pack


def readPackLayers(packsDirs, identifier: str, luckVersion: str) -> list[dict]:
    """
    Read the pack `identifier` and, when it is the one of an area, the one of its
    organization before it. ``PackError`` when one of them cannot be used.
    """
    pack = readPack(packsDirs, identifier, luckVersion)
    if not pack.get('extends'):
        return [pack]
    organization = readPack(packsDirs, pack['extends'], luckVersion)
    if organization.get('extends'):
        raise PackError('damaged', f"{identifier}: '{organization['id']}' extends another pack; "
                                   f"there are only two levels, organization and area")
    return [organization, pack]


def choosePack(policy, userSettings: dict | None, systemDir: Path, userDir: Path, bundledDir: Path) -> tuple:
    """
    Return the pack to use, the folders where it can be and who chose it.

    The one that the administrator locked wins; then the one of the user, the one that the
    administrator proposes and the one of the build. A pack chosen by the administrator is
    never read from the folder of the user, who could write another one with its name.

    Args:
        policy (AdminPolicy): The policy of the administrator.
        userSettings (dict | None): The user's ``config_app.yaml``.
        systemDir (Path): Folder of the packs of the administrator.
        userDir (Path): Folder of the packs that the user imported.
        bundledDir (Path): Folder of the packs distributed with LUCK.

    Returns:
        tuple[str, list[Path], str]: The identifier (empty for none), the folders, the most
        trusted one first, and the source (see ``AdminPolicy.resolveInt``).
    """
    identifier, source = policy.resolveValue(packSetting, userSettings, bundledPack(bundledDir),
                                             lambda value: isinstance(value, str), 'a text')
    folders = [systemDir, bundledDir] if source != 'user' else [systemDir, userDir, bundledDir]
    return identifier, [Path(folder) for folder in folders], source


def bundledPack(bundledDir: Path) -> str:
    """The pack that a build brings for an organization (``build.py --pack``); empty without one."""
    path = Path(bundledDir) / bundledFileName
    if not path.is_file():
        return ''
    try:
        identifier = readMapping(path).get(packSetting)
    except PackError as exc:
        logging.warning(f'The pack of this build cannot be known: {exc.detail}')
        return ''
    return identifier if isValidIdentifier(identifier) else ''


#The layers
#----------
def layerOver(lower: dict, upper: dict) -> dict:
    """
    The items of `lower` completed or replaced by the ones of `upper`: the words are added,
    a text replaces the one with the same name, and an empty text removes it.
    """
    result = dict(lower)
    for name, value in upper.items():
        if isinstance(value, list) and isinstance(result.get(name), list):
            result[name] = result[name] + [word for word in value if word not in result[name]]
        elif value is None:
            result.pop(name, None)
        else:
            result[name] = value
    return result


def mergeInherited(user, base, new):
    """
    Bring the new inherited settings to the ones of the user.

    Args:
        user: Current settings of the user, complete: a dictionary or a list of words.
        base: What the user had inherited the last time.
        new: What the user inherits now.

    Returns:
        The settings of the user: what they added or changed stays, what they removed does
        not come back, and what they left as it was follows `new`.
    """
    if isinstance(user, list) and isinstance(new, list):
        base = base if isinstance(base, list) else []
        kept = [word for word in user if word in new or word not in base]
        return kept + [word for word in new if word not in user and word not in base]
    if not (isinstance(user, dict) and isinstance(base, dict) and isinstance(new, dict)):
        return user
    result = {}
    for name, value in user.items():
        if name in base and isinstance(value, list) and isinstance(new.get(name), list):
            result[name] = mergeInherited(value, base[name], new[name])
        elif name not in base or value != base[name]:
            result[name] = value
        elif name in new:
            result[name] = new[name]
    result.update({name: value for name, value in new.items() if name not in user and name not in base})
    return result


def onlyReads(text) -> bool:
    """Return True when an assistant is a single query that starts as one that only reads."""
    text = text.strip().rstrip('; \n') if isinstance(text, str) else ''
    return text != '' and ';' not in text and text.split(None, 1)[0].lower() in treeQueryWords


def treeAssistantsOf(packs: list[dict]) -> list[str]:
    """
    The assistants of the menu of the tree with `packs`: the ones of LUCK and the ones they
    add. One that a pack writes with something else than a single reading query is left out,
    because the tree runs it at once, without the review of the editor.
    """
    names, texts = list(defaultTreeAssistants), {}
    for pack in packs:
        names += [name for name in pack['tree-assistants'] if name not in names]
        texts.update(pack['files'].get('config_assistant.yaml', {}))
    allowed = []
    for name in names:
        if not onlyReads(texts.get(name) or 'SELECT'):
            logging.warning(f"The assistant '{name}' of the pack is not offered in the tree: it does not only read")
            continue
        allowed.append(name)
    return allowed


def helpOf(packs: list[dict]) -> dict:
    """The help of `packs`: the contact of the last level that has one, and the links of all of them."""
    contacts = [pack['help']['contact'].strip() for pack in packs if pack['help'].get('contact')]
    links = {link['url']: link for pack in packs for link in pack['help'].get('links') or []}
    return {'contact': contacts[-1] if contacts else '', 'links': list(links.values())}


def dataSourcesOf(packs: list[dict]) -> dict:
    """
    What `packs` say of the data sources, by the name of the DSN in lower case (ODBC does not
    tell the cases apart). An area changes only the values it writes, so it cannot remove the
    confirmation of its organization by leaving it out.
    """
    sources = {}
    for pack in packs:
        for dsn, values in pack['data-sources'].items():
            sources[dsn.lower()] = {**sources.get(dsn.lower(), {}), **values}
    return sources


def inheritedSettings(window) -> dict:
    """What the settings of `window` inherit from the packs (its ``AppContext``); empty without it."""
    state = getattr(getattr(window, 'appContext', None), 'inheritedSettings', None)
    return state if isinstance(state, dict) else {}


def dataSource(state: dict | None, dsn: str | None) -> dict:
    """
    What the packs say of `dsn`: 'name', 'color' and 'confirm-changes', the ones they give.

    Args:
        state (dict | None): What the user inherits (``readInherited``).
        dsn (str | None): The name of the DSN.
    """
    sources = state.get('data-sources') if isinstance(state, dict) else None
    values = sources.get(dsn.lower()) if isinstance(sources, dict) and isinstance(dsn, str) else None
    return values if isinstance(values, dict) else {}


def dataSourceLabel(state: dict | None, dsn: str) -> str:
    """The name of `dsn` for the user: the one of the packs with the DSN, or the DSN alone."""
    name = dataSource(state, dsn).get('name')
    return f'{name} ({dsn})' if name else dsn


def hasRepeatedName(state: dict | None, dsn: str) -> bool:
    """
    Return True when the name that the packs give to `dsn` is also the one of another data source,
    whatever its letter case: the name alone would not tell them apart.
    """
    name = dataSource(state, dsn).get('name')
    if not name:
        return False
    others = {key: values for key, values in state['data-sources'].items() if key != dsn.lower()}
    names = {key.casefold() for key in others} | {str(values.get('name') or '').casefold()
                                                  for values in others.values() if isinstance(values, dict)}
    return name.casefold() in names


#The date columns
#----------------
def dateColumnsOf(packs: list[dict]) -> list[str]:
    """The date columns of `packs`, the ones of the last level that has them; empty without them."""
    return next((pack['date-columns'] for pack in reversed(packs) if pack['date-columns']), [])


def dateColumns(state: dict | None) -> list[str]:
    """The date columns of the tables, from the packs (``readInherited``) or the ones of LUCK."""
    columns = state.get('date-columns') if isinstance(state, dict) else None
    return list(columns) if isinstance(columns, list) and columns else list(defaultDateColumns)


def dateCountQuery(names: list[str], table: str, columns=defaultDateColumns) -> str | None:
    """
    The query that counts the rows of `table` by its date columns, the latest first.

    Args:
        names (list[str]): The columns of the table.
        table (str): The table ('database.table'), or '{table}' for an assistant.
        columns: The date columns to look for, from the longest period to the shortest.

    Returns:
        str | None: The query; None when the table has none of the columns.
    """
    #The letter case of a name is the one of the table
    present = {name.lower(): name for name in names}
    found = [present[column.lower()] for column in columns if column.lower() in present]
    if not found:
        return None
    numbers = [str(number) for number in range(1, len(found) + 1)]
    return (f"SELECT {', '.join(found)}, COUNT(1) FROM {table} GROUP BY {', '.join(numbers)} "
            f"ORDER BY {', '.join(number + ' DESC' for number in numbers)}")


#The options
#-----------
def syncOptions(sourceDir: Path, settingsDir: Path, options: dict, applied: dict,
                profilesDir: Path | None = None) -> dict:
    """
    Give the options of the packs to a settings file: an option that the user left with the
    value it had follows the packs, or the value of LUCK without them; one that they
    changed stays.

    Args:
        sourceDir (Path): Distributed settings.
        settingsDir (Path): Settings folder of the user.
        options (dict): The options of the packs, already checked, and the values proposed by the
            administrator.
        applied (dict): The values given the last time.
        profilesDir (Path | None): Folder of the style profiles, for the options of the session
            settings; None for the ones of ``config_app.yaml``.

    Returns:
        dict: The values given now, for the next time.
    """
    session = profilesDir is not None
    fileName = sessionFileName if session else appFileName
    distributed = YamlHandler(str(Path(sourceDir) / fileName)).index
    handler = YamlHandler(str(Path(settingsDir) / fileName))
    if not isinstance(distributed, dict) or not isinstance(handler.index, dict) or not handler.index:
        return applied
    given, changed = {}, False
    #The administrator can propose more options than a pack; one given before can go back
    names = {name: key for name, (key, _) in sessionOptions.items()} if session \
        else {name: name for name in dict.fromkeys((*appOptions, *options, *applied))}
    for name, key in names.items():
        if key not in distributed or key not in handler.index:
            continue
        given[name] = options.get(name, distributed[key])
        current, before = handler.index[key], applied.get(name, distributed[key])
        if name == 'style-profile':
            #By the names in the folder: Windows would find a file written with other letters
            profiles = {item.stem for item in Path(profilesDir).glob('*.yaml')}
            current, before = currentProfileName(current, profiles), currentProfileName(before, profiles)
            given[name] = currentProfileName(given[name], profiles)
            if given[name] not in profiles:
                logging.warning(f"The style profile '{given[name]}' of the pack does not exist")
                given[name] = distributed[key]
        wanted = given[name] if current == before else current
        if handler.index[key] != wanted:
            handler.index[key] = wanted
            changed = True
    #When it cannot be saved, the next start tries again with the values of before
    return applied if changed and not handler.save() else given


def syncSessionOptions(sourceDir: Path, settingsDir: Path, profilesDir: Path):
    """
    Give the options of the packs to the session settings (``config_session.yaml``). Apart
    from ``syncSettings``, because an open window writes this file with the values it read:
    it is only called by the start that opens the window.
    """
    state = readInherited(settingsDir)
    if not state:
        return
    applied = state.get('applied-session') or {}
    given = syncOptions(sourceDir, settingsDir, state.get('options') or {}, applied, profilesDir)
    if given != applied:
        writeInherited(settingsDir, {**state, 'applied-session': given})


#The settings of the user
#------------------------
def readInherited(settingsDir: Path) -> dict:
    """
    What the user inherited the last time (``inherited.yaml``): 'pack' (identifier), 'name',
    'tree-assistants', 'data-sources', 'date-columns', 'help', 'options', 'applied', 'applied-session', 'problem', 'detail', 'told' and 'files'. Empty when there is none or
    it cannot be read.
    """
    path = Path(settingsDir) / inheritedFileName
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        logging.warning(f'{path} cannot be read; the settings of the user are kept: {exc}')
        return {}
    if not isinstance(data, dict) or not isinstance(data.get('files'), dict):
        return {}
    return data


def writeInherited(settingsDir: Path, state: dict) -> bool:
    """Write ``inherited.yaml``; False, with the reason in the debug log, when it fails."""
    handler = YamlHandler()
    handler.yaml_path = os.path.join(str(settingsDir), inheritedFileName)
    handler.index = state
    return handler.save()


def hasDefaultPack(bundledDir: Path | None) -> bool:
    """Return True when the distribution has the default pack; a build can leave it out."""
    return bundledDir is not None and (Path(bundledDir) / defaultPackName / packFileName).is_file()


def syncSettings(sourceDir: Path, settingsDir: Path, packsDirs, identifier: str | None, luckVersion: str,
                 fresh=(), versionChanged: bool = False, bundledDir: Path | None = None,
                 proposals: dict | None = None) -> dict:
    """
    Bring what LUCK and the packs have now to the settings files of the user.

    A pack that cannot be used changes nothing: the user keeps the last one that worked.
    The files of the user are written before ``inherited.yaml``, so an interrupted start
    is completed by the next one.

    Args:
        sourceDir (Path): Distributed settings.
        settingsDir (Path): Settings folder of the user.
        packsDirs (Path | list[Path]): Folders of packs, the most trusted one first.
        identifier (str | None): The pack of this computer; None when it has none.
        luckVersion (str): Version of this LUCK.
        fresh (iterable): Files just copied from the distributed ones: nothing of them was
            changed or removed by the user.
        versionChanged (bool): Whether the settings come from another version of LUCK.
        bundledDir (Path | None): Folder of the packs distributed with LUCK, to use its
            default pack; None when it is turned off.
        proposals (dict | None): Options proposed by the administrator, already checked, over the
            ones of the packs.

    Returns:
        dict: The content of ``inherited.yaml`` now.

    Raises:
        PackError: When the default pack is damaged: nothing is changed.
    """
    sourceDir, settingsDir = Path(sourceDir), Path(settingsDir)
    previous = readInherited(settingsDir)
    packs, problem, detail = [], '', ''
    if identifier:
        try:
            packs = readPackLayers(packsDirs, identifier, luckVersion)
        except PackError as exc:
            problem, detail = exc.problem, exc.detail
            logging.warning(f'The pack {identifier} cannot be used ({problem}): {detail}')
    told = bool(previous.get('told')) and (previous.get('problem'), previous.get('detail')) == (problem, detail)
    if problem and previous.get('pack'):
        state = {**previous, 'problem': problem, 'detail': detail, 'told': told}
        if state != previous:
            writeInherited(settingsDir, state)
        return state

    #The default pack goes under the ones of the organization, which are the ones named
    layers = ([readPack(bundledDir, defaultPackName, luckVersion)] if hasDefaultPack(bundledDir) else []) + packs
    state = {'pack': packs[-1]['id'] if packs else '',
             'name': ' — '.join(pack['name'] for pack in packs),
             'version': str(packs[-1].get('version', '')) if packs else '',
             'tree-assistants': treeAssistantsOf(layers),
             'data-sources': dataSourcesOf(layers),
             'date-columns': dateColumnsOf(layers),
             'help': helpOf(packs),
             'options': {name: value for pack in layers for name, value in pack['options'].items()},
             'applied-session': {} if sessionFileName in fresh else previous.get('applied-session') or {},
             'problem': problem, 'detail': detail, 'told': told, 'files': {}}
    state['applied'] = syncOptions(sourceDir, settingsDir, {**state['options'], **(proposals or {})},
                                   {} if appFileName in fresh else previous.get('applied') or {})
    for name in layeredFiles:
        distributed = YamlHandler(str(sourceDir / name)).index
        handler = YamlHandler(str(settingsDir / name))
        if not isinstance(distributed, dict) or not distributed or not isinstance(handler.index, dict):
            continue
        new = distributed
        for pack in layers:
            new = layerOver(new, pack['files'].get(name, {}))
        if name == 'config_assistant.yaml' and state['date-columns'] and dateCountAssistant not in new:
            #The date columns are enough to have the assistant that uses them
            new = {**new, dateCountAssistant: dateCountQuery(state['date-columns'], '{table}', state['date-columns'])}
        base = previous.get('files', {}).get(name)
        if name in fresh:
            #A copy of the distributed file: only what the packs add or change is missing
            base = distributed
        elif not isinstance(base, dict):
            #The first time: a missing item is new when LUCK was updated; otherwise the
            ##user removed it
            base = {key: value for key, value in distributed.items() if key in handler.index} \
                if versionChanged else distributed
        merged = mergeInherited(handler.index, base, new)
        if merged != handler.index:
            handler.index = merged
            if not handler.save():
                #The old base is kept, so that the next start tries again
                new = previous.get('files', {}).get(name)
        if new is not None:
            state['files'][name] = new
    if state != previous:
        writeInherited(settingsDir, state)
    return state


def restoreInherited(settingsDir: Path, name: str) -> bool:
    """
    Write in the settings file `name` of the user what they inherit from the packs, once
    the distributed file was put back.

    Returns:
        bool: True when the file was written; False when no pack changes it.

    Raises:
        OSError: When the file cannot be written.
    """
    state = readInherited(settingsDir)
    inherited = state.get('files', {}).get(name)
    if not isinstance(inherited, dict):
        return False
    handler = YamlHandler(str(Path(settingsDir) / name))
    if handler.index == inherited:
        return False
    handler.index = inherited
    if not handler.save():
        raise OSError(f'Unable to save {name}')
    return True


def markProblemTold(settingsDir: Path):
    """Remember that the user knows the problem of the pack, to say it only once."""
    state = readInherited(settingsDir)
    if state:
        writeInherited(settingsDir, {**state, 'told': True})
