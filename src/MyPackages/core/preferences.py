# SPDX-License-Identifier: GPL-3.0-or-later
"""
The preferences of the user in one file, to keep a copy or to take them to another computer.
Without Qt.

The file has only what the user changed: over the layers that they inherit (LUCK, its default
pack and the ones of the organization, ``core.settingPacks``) for the assistants, templates and
words, and over the distributed settings for the shortcuts and the options. It never has the
data source, the session, the history, the paths of the computer nor the size of the window:
the options are the ones of a closed list.

A file is read and checked as a whole before anything is written. It can complete the
preferences (what the user already changed stays) or replace them. Everything is prepared
first and written after a copy of the settings.
"""
import re
import shutil
from datetime import datetime
from pathlib import Path

import yaml

from MyPackages.YamlHandler import YamlHandler
from MyPackages.core.profileNames import currentProfileName
from MyPackages.core.settingPacks import (appFileName, appOptions, isValidOption, layeredFiles, readInherited,
                                          sessionFileName, wordFiles)
from MyPackages.core.systemLanguage import sessionLanguage, systemLanguageSetting

preferencesKind = 'luck-preferences'
#Version of the format that this LUCK writes and reads
preferencesFormat = 1
#A bigger file is not one of LUCK
maxFileSize = 5 * 1024 * 1024
shortcutFileName = 'config_shortcut.yaml'
#Folder of the copies made before an import, in the Settings folder of the user
copiesFolder = 'before-import'

number = lambda low, high: (lambda value: isinstance(value, int) and not isinstance(value, bool) and low <= value <= high)
flag = lambda value: isinstance(value, bool)
#These two are written in the style sheets, so their form is closed
pixels = lambda value: isinstance(value, str) and re.fullmatch(r'\d{1,4}px', value) is not None
font = lambda value: isinstance(value, str) and re.fullmatch(r"\d{1,2}pt '[\w .-]{1,60}'", value) is not None
orNone = lambda check: (lambda value: value is None or check(value))
#Options of the preferences, with the check of their value
appPreferences = {
    **{name: (lambda value, name=name: isValidOption(name, value)) for name in appOptions},
    'query-queue-limit': orNone(number(1, 100000)), 'truncate-after': orNone(number(1, 1000000)), 'default-pack': flag,
    'single-instance': flag, 'update-check-days': number(0, 365), 'log-max-mb': number(1, 100),
    'log-backup-count': number(1, 20), 'max-param-memory': number(1, 100000), 'max-colored-blocks': number(1, 1000),
    'max-colored-parenthesis': number(1, 1000), 'max-width-tabs': pixels, 'min-width-result-column': pixels,
    'max-width-result-column': pixels, '1st-font': font, '2nd-font': font}
plainName = lambda value: isinstance(value, str) and re.fullmatch(r'[\w .-]{1,60}', value) is not None
fontKeys = {'editor-font': plainName, 'result-font': plainName, 'editor-size': number(4, 72), 'result-size': number(4, 72)}
sessionPreferences = {
    'language': plainName, 'global_theme': lambda value: value in ('dark', 'high-contrast'), 'internal_profile': plainName, 'worldWrap': flag, 'baseSetter': flag,
    'fetch-limit': number(1, 100000000), 'tab-spaces': number(1, 16),
    'prede_font': lambda value: (isinstance(value, dict) and set(value) == set(fontKeys)
                                 and all(check(value[key]) for key, check in fontKeys.items()))}
optionFiles = {appFileName: appPreferences, sessionFileName: sessionPreferences}


class PreferencesError(ValueError):
    """
    A file that cannot be imported.

    Attributes:
        problem (str): 'damaged', 'other' (not a file of preferences) or 'newer'.
    """

    def __init__(self, problem: str, detail: str):
        """Builds the error from its problem and its detail."""
        super().__init__(f'{problem}: {detail}')
        self.problem = problem


#The differences
#---------------
def baseOf(sourceDir: Path, settingsDir: Path, fileName: str) -> dict:
    """What the user has in a settings file before changing it: the inherited or the distributed content."""
    inherited = readInherited(settingsDir)
    distributed = YamlHandler(str(Path(sourceDir) / fileName)).index or {}
    if fileName in layeredFiles:
        content = inherited.get('files', {}).get(fileName)
        return content if isinstance(content, dict) else distributed
    applied = dict(inherited.get('applied') or {}) if fileName == appFileName else {}
    if fileName == sessionFileName:
        given = inherited.get('applied-session') or {}
        applied = {key: given[option] for option, key in (('fetch-limit', 'fetch-limit'),
                                                          ('style-profile', 'internal_profile')) if option in given}
    return {**distributed, **applied}


def textChanges(user: dict, base: dict) -> dict:
    """The assistants or templates added or changed ('changed') and the names removed ('removed')."""
    return {'changed': {key: value for key, value in user.items() if isinstance(value, str) and base.get(key) != value},
            'removed': [key for key in base if key not in user]}


def wordChanges(user: dict, base: dict) -> dict:
    """The words added and removed, by the list where they are."""
    lists = {key: ([word for word in user.get(key) or [] if isinstance(word, str)], base.get(key) or [])
             for key in {**base, **user} if isinstance(user.get(key) or [], list)}
    return {'added': {key: added for key, (mine, theirs) in lists.items()
                      if (added := [word for word in mine if word not in theirs])},
            'removed': {key: removed for key, (mine, theirs) in lists.items()
                        if (removed := [word for word in theirs if word not in mine])}}


def shortcutChanges(user: dict, base: dict) -> dict:
    """The shortcuts that differ, by section; an empty text for the ones removed."""
    changes = {}
    for section, keys in base.items():
        mine = user.get(section)
        if isinstance(keys, dict) and isinstance(mine, dict):
            different = {key: mine[key] or '' for key in keys if key in mine and (mine[key] or '') != (keys[key] or '')
                         and (mine[key] is None or isinstance(mine[key], str))}
            if different:
                changes[section] = different
    return changes


def optionChanges(user: dict, base: dict, checks: dict) -> dict:
    """The options that differ and whose value is valid."""
    return {key: user[key] for key, check in checks.items() if key in user and user[key] != base.get(key) and check(user[key])}


def collectPreferences(sourceDir: Path, settingsDir: Path, luckVersion: str, languages) -> dict:
    """
    Return the preferences of the user, ready to be written: only what they changed.

    Args:
        sourceDir (Path): Distributed settings.
        settingsDir (Path): Settings folder of the user.
        luckVersion (str): Version of this LUCK, for whoever reads the file.
        languages: The codes of the languages of LUCK.
    """
    load = lambda fileName: YamlHandler(str(Path(settingsDir) / fileName)).index or {}
    base = lambda fileName: baseOf(sourceDir, settingsDir, fileName)
    preferences = {'kind': preferencesKind, 'format': preferencesFormat, 'luck': str(luckVersion), 'files': {}}
    for fileName in layeredFiles:
        changes = wordChanges if fileName in wordFiles else textChanges
        preferences['files'][fileName] = changes(load(fileName), base(fileName))
    preferences['shortcuts'] = shortcutChanges(load(shortcutFileName), base(shortcutFileName))
    session = load(sessionFileName)
    #A language that follows the one of the system is not a choice of the user
    _, followed = sessionLanguage(session, languages)
    preferences['options'] = {
        appFileName: optionChanges(load(appFileName), base(appFileName), appPreferences),
        sessionFileName: optionChanges({key: value for key, value in session.items() if key != 'language' or not followed},
                                       base(sessionFileName), sessionPreferences)}
    return preferences


def countPreferences(preferences: dict) -> dict:
    """How many items of each kind the preferences have: what the user reads before importing."""
    texts, words = preferences['files'], preferences['files'][wordFiles[0]]
    count = lambda changes: len(changes['changed']) + len(changes['removed'])
    return {'assistants': count(texts['config_assistant.yaml']), 'templates': count(texts['config_templates.yaml']),
            'words': sum(len(items) for part in words.values() for items in part.values()),
            'shortcuts': sum(len(keys) for keys in preferences['shortcuts'].values()),
            'options': sum(len(options) for options in preferences['options'].values())}


#Reading a file
#--------------
def readPreferences(path: Path) -> dict:
    """
    Read and check a file of preferences as a whole. An option that this LUCK does not know is
    left out; anything else that is not as expected stops the import.

    Raises:
        PreferencesError: When the file cannot be imported.
    """
    try:
        if Path(path).stat().st_size > maxFileSize:
            raise PreferencesError('other', 'the file is too big')
        data = yaml.safe_load(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, UnicodeError, yaml.YAMLError, RecursionError) as exc:
        raise PreferencesError('damaged', str(exc)) from exc
    if not isinstance(data, dict) or data.get('kind') != preferencesKind:
        raise PreferencesError('other', 'it is not a file of preferences of LUCK')
    if not isinstance(data.get('format'), int) or data['format'] > preferencesFormat:
        raise PreferencesError('newer', f"format {data.get('format')}")

    def expect(condition, what: str):
        """Stop at the first thing that is not as expected."""
        if not condition:
            raise PreferencesError('damaged', what)
    isText = lambda value: isinstance(value, str) and value.strip() != ''
    isWords = lambda value: isinstance(value, list) and all(isText(item) for item in value)
    part = lambda holder, key, kind: holder.get(key) if holder.get(key) is not None else kind()
    files, result = part(data, 'files', dict), {'files': {}}
    expect(isinstance(files, dict), 'files')
    for fileName in layeredFiles:
        content = part(files, fileName, dict)
        expect(isinstance(content, dict), fileName)
        if fileName in wordFiles:
            lists = {key: part(content, key, dict) for key in ('added', 'removed')}
            expect(all(isinstance(value, dict) and all(isText(key) and isWords(items) for key, items in value.items())
                       for value in lists.values()), fileName)
            result['files'][fileName] = lists
        else:
            changed, removed = part(content, 'changed', dict), part(content, 'removed', list)
            expect(isinstance(changed, dict) and all(isText(key) and isText(value) for key, value in changed.items())
                   and isWords(removed), fileName)
            result['files'][fileName] = {'changed': changed, 'removed': removed}
    shortcuts = part(data, 'shortcuts', dict)
    expect(isinstance(shortcuts, dict) and all(
        isinstance(keys, dict) and all(isinstance(key, str) and isinstance(value, str) for key, value in keys.items())
        for keys in shortcuts.values()), 'shortcuts')
    options = part(data, 'options', dict)
    expect(isinstance(options, dict), 'options')
    result.update({'shortcuts': shortcuts, 'options': {}})
    for fileName, checks in optionFiles.items():
        values = part(options, fileName, dict)
        expect(isinstance(values, dict), fileName)
        known = {key: value for key, value in values.items() if key in checks}
        for key, value in known.items():
            expect(checks[key](value), f'{key}: {value!r}')
        result['options'][fileName] = known
    return result


#Applying it
#-----------
def mergeTexts(user: dict, base: dict, changes: dict, replace: bool) -> dict:
    """The assistants or templates after an import."""
    if replace:
        result = {key: value for key, value in base.items() if key not in changes['removed']}
        return {**result, **changes['changed']}
    result = dict(user)
    for key, value in changes['changed'].items():
        #One that the user changed or removed is theirs
        if (key in user and user[key] == base.get(key)) or (key not in user and key not in base):
            result[key] = value
    return result


def mergeWords(user: dict, base: dict, changes: dict, replace: bool) -> dict:
    """The words after an import; completing never removes one."""
    result = dict(base if replace else user)
    for key, items in (changes['removed'] if replace else {}).items():
        if isinstance(result.get(key), list):
            result[key] = [word for word in result[key] if word not in items]
    for key, items in changes['added'].items():
        #Only the lists that LUCK has
        if isinstance(result.get(key), list):
            result[key] = result[key] + [word for word in items if word not in result[key]]
    return result


def mergeShortcuts(user: dict, base: dict, changes: dict, replace: bool, problemsOf) -> tuple[dict, list]:
    """
    The shortcuts after an import, and the ones left out because their key is not valid here
    or another action has it.
    """
    copy = lambda content: {section: dict(keys) if isinstance(keys, dict) else keys for section, keys in content.items()}
    result, skipped = copy(base if replace else user), []
    allowed = len(problemsOf(result))
    for section, keys in changes.items():
        for key, value in keys.items():
            if not isinstance(base.get(section), dict) or key not in base[section] or not isinstance(result.get(section), dict):
                continue
            before = result[section].get(key)
            if not replace and (before or '') != (base[section][key] or ''):
                continue
            result[section][key] = value or None
            if len(problemsOf(result)) > allowed:
                result[section][key] = before
                skipped.append(f'{section}.{key}: {value}')
    return result, skipped


def mergeOptions(user: dict, base: dict, changes: dict, checks: dict, replace: bool) -> dict:
    """The options after an import; the ones that are not of the preferences are not touched."""
    result = dict(user)
    if replace:
        result.update({key: base[key] for key in checks if key in base})
    result.update({key: value for key, value in changes.items() if key in base and (replace or user.get(key) == base[key])})
    return result


def applyPreferences(preferences: dict, replace: bool, sourceDir: Path, settingsDir: Path, profiles, languages,
                     problemsOf=lambda shortcuts: []) -> tuple[Path, list]:
    """
    Write the preferences of a file in the settings of the user, after a copy of them.

    Args:
        preferences (dict): What ``readPreferences`` returned.
        replace (bool): Replace what the user changed, instead of completing it.
        sourceDir (Path): Distributed settings.
        settingsDir (Path): Settings folder of the user.
        profiles: The names of the style profiles.
        languages: The codes of the languages of LUCK.
        problemsOf (callable): Receives the shortcuts and returns their problems.

    Returns:
        tuple[Path, list]: The folder of the copy, and the shortcuts that were left out.

    Raises:
        OSError: When a file cannot be written; the previous ones are put back.
    """
    sourceDir, settingsDir = Path(sourceDir), Path(settingsDir)
    user = {fileName: YamlHandler(str(settingsDir / fileName)).index or {}
            for fileName in (*layeredFiles, shortcutFileName, *optionFiles)}
    base = {fileName: baseOf(sourceDir, settingsDir, fileName) for fileName in user}
    new = {}
    for fileName in layeredFiles:
        merge = mergeWords if fileName in wordFiles else mergeTexts
        new[fileName] = merge(user[fileName], base[fileName], preferences['files'][fileName], replace)
    new[shortcutFileName], skipped = mergeShortcuts(user[shortcutFileName], base[shortcutFileName],
                                                    preferences['shortcuts'], replace, problemsOf)
    for fileName, checks in optionFiles.items():
        changes, mine, theirs = dict(preferences['options'][fileName]), user[fileName], base[fileName]
        if fileName == sessionFileName:
            #A profile or a language that this LUCK does not have is left out
            profile = currentProfileName(changes.pop('internal_profile', None), profiles)
            if profile in profiles:
                changes['internal_profile'] = profile
            language = changes.pop('language', None)
            checks = {key: check for key, check in checks.items() if key != 'language'}
            _, followed = sessionLanguage(mine, languages)
            merged = mergeOptions(mine, theirs, changes, checks, replace)
            if language in languages and (replace or followed):
                merged.update({'language': language, systemLanguageSetting: ''})
            new[fileName] = merged
        else:
            new[fileName] = mergeOptions(mine, theirs, changes, checks, replace)
    changed = [fileName for fileName in new if new[fileName] != user[fileName]]
    folder = settingsDir / copiesFolder / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    for fileName in changed:
        if (settingsDir / fileName).is_file():
            shutil.copy2(settingsDir / fileName, folder / fileName)
    for position, fileName in enumerate(changed):
        handler = YamlHandler(str(settingsDir / fileName))
        handler.index = new[fileName]
        if not handler.save():
            for written in changed[:position]:
                shutil.copy2(folder / written, settingsDir / written)
            raise OSError(f'Unable to save {fileName}')
    return folder, skipped
