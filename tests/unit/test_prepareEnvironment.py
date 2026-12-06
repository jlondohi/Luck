"""User settings on a version change (LUCK-037).

``prepareEnvironment`` used to overwrite every user settings file with the
distributed one when the version changed. Now the user's files are merged
(their values kept, new keys added), the application files are replaced and a
backup is made first. Every test uses temporary folders: the real user settings
are never touched.
"""
import logging
import shutil

import importlib

import pytest
import yaml


@pytest.fixture
def Luck():
    """The Luck module, imported after the user folders were isolated by conftest:
    importing it creates the user folders."""
    return importlib.import_module('Luck')


def writeYaml(path, data):
    path.write_text(yaml.dump(data, sort_keys=False, allow_unicode=True), encoding='utf-8')


def readYaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


@pytest.fixture
def folders(Luck, tmp_path, monkeypatch):
    """A distributed Settings folder (version 1.2.0) and an empty user Settings folder."""
    baseDir = tmp_path / 'install'
    srcSettings = baseDir / 'Settings'
    userSettings = tmp_path / 'user' / 'Settings'
    srcSettings.mkdir(parents=True)
    userSettings.mkdir(parents=True)
    monkeypatch.setattr(Luck, 'baseDir', baseDir)
    monkeypatch.setattr(Luck, 'settingsDir', userSettings)

    writeYaml(srcSettings / 'version.yaml', {'version': '1.2.0', 'checksum': None})
    writeYaml(srcSettings / 'config_session.yaml', {
        'language': 'en-US', 'prede_dsn': 'dsn_default', 'fetch-limit': 10000,
        'prede_geo': [0.1, 0.1, 0.6, 0.7], 'eco': {'width': 200, 'newOption': True},
        'newSessionKey': 'default'})
    writeYaml(srcSettings / 'config_shortcut.yaml', {'file': {'open': 'Ctrl+O', 'save': 'Ctrl+S'}})
    writeYaml(srcSettings / 'config_syntax_list.yaml', {'command_format': ['SELECT', 'FROM', 'QUALIFY']})
    writeYaml(srcSettings / 'config_autocomplete_list.yaml', {'levelOne': ['SELECT count(*) FROM ']})
    (srcSettings / '.sqlfluff').write_text('[sqlfluff]\ndialect = hive\n', encoding='utf-8')
    return srcSettings, userSettings


def installUserVersion(userSettings, version='1.1.0'):
    """User settings of an older version, with custom values."""
    writeYaml(userSettings / 'version.yaml', {'version': version, 'checksum': None})
    writeYaml(userSettings / 'config_session.yaml', {
        'language': 'es-CO', 'prede_dsn': 'dsn_impala', 'fetch-limit': 500,
        'prede_geo': [0.2, 0.2, 0.5, 0.5], 'eco': {'width': 320}, 'userOnlyKey': 'kept'})
    writeYaml(userSettings / 'config_shortcut.yaml', {'file': {'open': 'Ctrl+Shift+O'}})
    writeYaml(userSettings / 'config_syntax_list.yaml', {'command_format': ['SELECT', 'FROM']})
    writeYaml(userSettings / 'config_autocomplete_list.yaml', {'levelOne': ['my_table', 'my_column']})
    (userSettings / '.sqlfluff').write_text('[sqlfluff]\ndialect = ansi\n', encoding='utf-8')


def testVersionChangeKeepsTheUserValuesAndAddsTheNewKeys(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)

    Luck.prepareEnvironment()

    session = readYaml(userSettings / 'config_session.yaml')
    assert session['language'] == 'es-CO'
    assert session['prede_dsn'] == 'dsn_impala'
    assert session['fetch-limit'] == 500
    assert session['prede_geo'] == [0.2, 0.2, 0.5, 0.5]           #lists keep the user's value
    assert session['eco'] == {'width': 320, 'newOption': True}     #nested keys are merged
    assert session['newSessionKey'] == 'default'                   #new key added
    assert session['userOnlyKey'] == 'kept'                        #removed keys are kept
    assert readYaml(userSettings / 'config_shortcut.yaml') == {'file': {'open': 'Ctrl+Shift+O', 'save': 'Ctrl+S'}}
    assert readYaml(userSettings / 'config_autocomplete_list.yaml') == {'levelOne': ['my_table', 'my_column']}


def testVersionChangeReplacesTheApplicationFiles(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'version.yaml')['version'] == '1.2.0'
    assert readYaml(userSettings / 'config_syntax_list.yaml') == {'command_format': ['SELECT', 'FROM', 'QUALIFY']}


def testVersionChangeReplacesTheFilesThatAreNotYaml(Luck, folders, caplog):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)

    with caplog.at_level(logging.ERROR):
        Luck.prepareEnvironment()

    assert (userSettings / '.sqlfluff').read_bytes() == (srcSettings / '.sqlfluff').read_bytes()
    assert 'Unable to merge' not in caplog.text


def testVersionChangeBacksUpTheUserSettingsFirst(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)
    before = {f.name: f.read_bytes() for f in userSettings.iterdir()}

    Luck.prepareEnvironment()

    backupDir = userSettings / 'backup-1.1.0'
    assert {f.name: f.read_bytes() for f in backupDir.iterdir()} == before


def testAFileWithoutNewKeysKeepsItsComments(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)
    commented = "#My shortcuts\nfile:\n    open: Ctrl+Shift+O #custom\n    save: Ctrl+S\n"
    (userSettings / 'config_shortcut.yaml').write_text(commented, encoding='utf-8')

    Luck.prepareEnvironment()

    assert (userSettings / 'config_shortcut.yaml').read_text(encoding='utf-8') == commented


def testAnUnreadableUserFileIsKeptAndTheOthersAreMerged(Luck, folders, caplog):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)
    broken = 'file: [unclosed\n'
    (userSettings / 'config_shortcut.yaml').write_text(broken, encoding='utf-8')

    with caplog.at_level(logging.ERROR):
        Luck.prepareEnvironment()

    assert (userSettings / 'config_shortcut.yaml').read_text(encoding='utf-8') == broken
    assert 'Unable to merge config_shortcut.yaml' in caplog.text
    assert readYaml(userSettings / 'config_session.yaml')['newSessionKey'] == 'default'


def testSameVersionChangesNothing(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    before = {f.name: f.read_bytes() for f in userSettings.iterdir()}

    Luck.prepareEnvironment()

    assert {f.name: f.read_bytes() for f in userSettings.iterdir()} == before
    assert not (userSettings / 'backup-1.2.0').exists()


def testSameVersionCopiesOnlyTheMissingFiles(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    (userSettings / 'config_autocomplete_list.yaml').unlink()
    session = (userSettings / 'config_session.yaml').read_bytes()

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_autocomplete_list.yaml') == {'levelOne': ['SELECT count(*) FROM ']}
    assert (userSettings / 'config_session.yaml').read_bytes() == session


def testFirstInstallationCopiesEverythingWithoutBackup(Luck, folders):
    srcSettings, userSettings = folders

    Luck.prepareEnvironment()

    assert {f.name for f in userSettings.iterdir()} == {f.name for f in srcSettings.iterdir()}
    assert not any(f.is_dir() for f in userSettings.iterdir())


def testAChangedStructureTakesTheDistributedValue(Luck):
    assert Luck.mergeSettings({'eco': None}, {'eco': {'width': 200}}) == {'eco': {'width': 200}}
    assert Luck.mergeSettings(None, {'a': 1}) == {'a': 1}
    assert Luck.mergeSettings({'a': [1]}, {'a': [2], 'b': 3}) == {'a': [1], 'b': 3}


def testRealSettingsOfAnOlderVersionAreKept(Luck, srcPath, tmp_path, monkeypatch):
    """With the real distributed files, an older user copy that already has every key is not rewritten."""
    userSettings = tmp_path / 'Settings'
    shutil.copytree(srcPath / 'Settings', userSettings)
    writeYaml(userSettings / 'version.yaml', {'version': '0.0.1'})
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', userSettings)
    before = {f.name: f.read_bytes() for f in userSettings.iterdir() if f.name != 'version.yaml'}

    Luck.prepareEnvironment()

    assert {name: (userSettings / name).read_bytes() for name in before} == before
    assert (userSettings / 'version.yaml').read_bytes() == (srcPath / 'Settings' / 'version.yaml').read_bytes()
