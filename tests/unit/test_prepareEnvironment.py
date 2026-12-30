# SPDX-License-Identifier: GPL-3.0-or-later
"""User settings on a version change and damaged user settings.

``prepareEnvironment`` used to overwrite every user settings file with the
distributed one when the version changed. Now the user's files are merged
(their values kept, new keys added), the application files are replaced and a
backup is made first. A user file that cannot be read, is empty or is not a
dictionary is copied to ``Settings/damaged`` and replaced by the distributed one,
and the top-level keys that a readable file lacks are added. Every test uses
temporary folders: the real user settings are never touched.
"""
import logging
import shutil

import importlib

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.core.settingPacks import inheritedFileName, layeredFiles, readInherited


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
    srcSettings = AppPaths(baseDir).settingsDir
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
    (srcSettings / 'example.ini').write_text('[example]\nvalue = distributed\n', encoding='utf-8')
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
    (userSettings / 'example.ini').write_text('[example]\nvalue = user\n', encoding='utf-8')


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

    assert (userSettings / 'example.ini').read_bytes() == (srcSettings / 'example.ini').read_bytes()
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


def testAnUnreadableUserFileIsRestoredAndTheOthersAreMerged(Luck, folders, caplog):
    """Before damaged files were restored, the unreadable file was kept, and LUCK could not start with it."""
    srcSettings, userSettings = folders
    installUserVersion(userSettings)
    broken = 'file: [unclosed\n'
    (userSettings / 'config_shortcut.yaml').write_text(broken, encoding='utf-8')

    with caplog.at_level(logging.ERROR):
        restored = Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_shortcut.yaml') == readYaml(srcSettings / 'config_shortcut.yaml')
    assert [name for name, damagedCopy in restored] == ['config_shortcut.yaml']
    assert restored[0][1].read_text(encoding='utf-8') == broken
    assert 'Unable to merge' not in caplog.text
    assert readYaml(userSettings / 'config_session.yaml')['newSessionKey'] == 'default'


def completeUserSession(userSettings):
    """The user session of the same version has every top-level key of that version."""
    session = readYaml(userSettings / 'config_session.yaml')
    session['newSessionKey'] = 'mine'
    writeYaml(userSettings / 'config_session.yaml', session)


def testSameVersionChangesNothing(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    before = {f.name: f.read_bytes() for f in userSettings.iterdir()}

    Luck.prepareEnvironment()

    after = {f.name: f.read_bytes() for f in userSettings.iterdir()}
    #The record of what the settings inherit is the only new file
    assert after.pop(inheritedFileName)
    assert after == before
    assert not (userSettings / 'backup-1.2.0').exists()


def testSameVersionCopiesOnlyTheMissingFiles(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    (userSettings / 'config_autocomplete_list.yaml').unlink()
    session = (userSettings / 'config_session.yaml').read_bytes()

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_autocomplete_list.yaml') == {'levelOne': ['SELECT count(*) FROM ']}
    assert (userSettings / 'config_session.yaml').read_bytes() == session


def testFirstInstallationCopiesEverythingWithoutBackup(Luck, folders):
    srcSettings, userSettings = folders

    Luck.prepareEnvironment()

    assert {f.name for f in userSettings.iterdir()} == {f.name for f in srcSettings.iterdir()} | {inheritedFileName}
    assert not any(f.is_dir() for f in userSettings.iterdir())


def testAChangedStructureTakesTheDistributedValue(Luck):
    assert Luck.mergeSettings({'eco': None}, {'eco': {'width': 200}}) == {'eco': {'width': 200}}
    assert Luck.mergeSettings(None, {'a': 1}) == {'a': 1}
    assert Luck.mergeSettings({'a': [1]}, {'a': [2], 'b': 3}) == {'a': [1], 'b': 3}


def testRealSettingsOfAnOlderVersionAreKept(Luck, srcPath, tmp_path, monkeypatch):
    """With the real distributed files, an older user copy that already has every key is not rewritten."""
    userSettings = tmp_path / 'Settings'
    shutil.copytree(AppPaths(srcPath).settingsDir, userSettings)
    writeYaml(userSettings / 'version.yaml', {'version': '0.0.1'})
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', userSettings)
    before = {f.name: f.read_bytes() for f in userSettings.iterdir() if f.name != 'version.yaml'}

    Luck.prepareEnvironment()

    #The files with layers also get the items of the default pack
    kept = set(before) - set(layeredFiles)
    assert {name: (userSettings / name).read_bytes() for name in kept} == {name: before[name] for name in kept}
    for name in layeredFiles:
        assert readYaml(userSettings / name) == readInherited(userSettings)['files'][name]
    assert (userSettings / 'version.yaml').read_bytes() == (AppPaths(srcPath).settingsDir / 'version.yaml').read_bytes()


#Damaged user settings
#--------------------------------
damagedContents = {
    'invalidYaml': b'language: [unclosed\n  : :',
    'empty': b'',
    'notADictionary': b'- just\n- a list\n',
    'notUtf8': b'language: \xff\xfe\x00broken\n',
}


@pytest.mark.parametrize('how', damagedContents)
def testADamagedFileIsCopiedAndRestored(Luck, folders, caplog, how):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    (userSettings / 'config_session.yaml').write_bytes(damagedContents[how])
    shortcuts = (userSettings / 'config_shortcut.yaml').read_bytes()

    with caplog.at_level(logging.WARNING):
        restored = Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_session.yaml') == readYaml(srcSettings / 'config_session.yaml')
    [(name, damagedCopy)] = restored
    assert name == 'config_session.yaml'
    assert damagedCopy.parent == userSettings / 'damaged'
    assert damagedCopy.name.startswith('config_session.') and damagedCopy.suffix == '.yaml'
    assert damagedCopy.read_bytes() == damagedContents[how]
    assert 'config_session.yaml was restored' in caplog.text
    #The other files are not changed
    assert (userSettings / 'config_shortcut.yaml').read_bytes() == shortcuts


def testWithoutDamagedFilesNothingIsReported(Luck, folders, monkeypatch):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)

    assert Luck.prepareEnvironment() == []
    assert not (userSettings / 'damaged').exists()
    #Without a distributed Settings folder there is nothing to check
    monkeypatch.setattr(Luck, 'baseDir', Luck.baseDir / 'missing')
    assert Luck.prepareEnvironment() == []


def testADamagedVersionFileStillCountsAsAVersionChange(Luck, folders):
    srcSettings, userSettings = folders
    installUserVersion(userSettings)
    (userSettings / 'version.yaml').write_text('', encoding='utf-8')

    restored = Luck.prepareEnvironment()

    assert [name for name, damagedCopy in restored] == ['version.yaml']
    assert readYaml(userSettings / 'version.yaml')['version'] == '1.2.0'
    #The merge of the version change still ran, after the backup
    assert readYaml(userSettings / 'config_session.yaml')['newSessionKey'] == 'default'
    assert (userSettings / 'backup-unknown').is_dir()


def testTheDamagedFolderDoesNotHideAMissingFile(Luck, folders):
    """The missing files are detected by counting files: the copies are in a subfolder."""
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    (userSettings / 'config_shortcut.yaml').write_text('', encoding='utf-8')
    (userSettings / 'config_autocomplete_list.yaml').unlink()

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_autocomplete_list.yaml') == {'levelOne': ['SELECT count(*) FROM ']}
    assert readYaml(userSettings / 'config_shortcut.yaml') == readYaml(srcSettings / 'config_shortcut.yaml')


def testATruncatedFileGetsTheMissingKeysAndKeepsTheUserValues(Luck, folders, caplog):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    (userSettings / 'config_session.yaml').write_text('language: es-CO\nprede_dsn: dsn_mine\n', encoding='utf-8')

    with caplog.at_level(logging.WARNING):
        restored = Luck.prepareEnvironment()

    session = readYaml(userSettings / 'config_session.yaml')
    assert session['language'] == 'es-CO' and session['prede_dsn'] == 'dsn_mine'
    assert session['fetch-limit'] == 10000 and session['newSessionKey'] == 'default'
    assert restored == []
    assert 'config_session.yaml lacked the keys' in caplog.text


def testACollectionFileIsNotCompleted(Luck, folders):
    """The keys of the templates and the assistant are items of the user: a removed one stays removed."""
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    writeYaml(srcSettings / 'config_templates.yaml', {'Select from': 'SELECT *', 'Row number': 'ROW_NUMBER()'})
    writeYaml(userSettings / 'config_templates.yaml', {'My template': 'SELECT 1'})

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_templates.yaml') == {'My template': 'SELECT 1'}


def testADamagedFileIsKeptWhenItsCopyFails(Luck, folders, monkeypatch, caplog):
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version='1.2.0')
    completeUserSession(userSettings)
    (userSettings / 'config_shortcut.yaml').write_text('', encoding='utf-8')
    copy2 = shutil.copy2

    def failingCopy(source, destination, *args, **kwargs):
        if 'damaged' in str(destination):
            raise PermissionError('denied in the test')
        return copy2(source, destination, *args, **kwargs)

    monkeypatch.setattr(Luck.shutil, 'copy2', failingCopy)
    with caplog.at_level(logging.ERROR):
        restored = Luck.prepareEnvironment()

    assert restored == []
    assert (userSettings / 'config_shortcut.yaml').read_text(encoding='utf-8') == ''
    assert 'was not restored, its copy failed' in caplog.text


@pytest.mark.parametrize('fileName', ['config_app.yaml', 'config_session.yaml', 'config_autocomplete_list.yaml',
                                      'config_assistant.yaml', 'config_syntax_list.yaml', 'config_templates.yaml',
                                      'config_shortcut.yaml', 'version.yaml'])
@pytest.mark.parametrize('how', ['invalidYaml', 'empty'])
def testEveryRealSettingsFileIsRestored(Luck, srcPath, tmp_path, monkeypatch, fileName, how):
    userSettings = tmp_path / 'Settings'
    shutil.copytree(AppPaths(srcPath).settingsDir, userSettings)
    (userSettings / fileName).write_bytes(damagedContents[how])
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', userSettings)

    restored = Luck.prepareEnvironment()

    assert [name for name, damagedCopy in restored] == [fileName]
    if fileName in layeredFiles:
        #The distributed file with the items of the default pack
        assert readYaml(userSettings / fileName) == readInherited(userSettings)['files'][fileName]
    else:
        assert (userSettings / fileName).read_bytes() == (AppPaths(srcPath).settingsDir / fileName).read_bytes()


def testTheDistributedSettingsHaveNoSqlfluffFile(srcPath):
    """The legacy linter settings file, which nothing read, is no longer distributed."""
    assert '.sqlfluff' not in [item.name for item in AppPaths(srcPath).settingsDir.iterdir()]


def testANewUserFolderIsCompleteWithTheRealSettings(Luck, srcPath, tmp_path, monkeypatch):
    userSettings = tmp_path / 'Settings'
    userSettings.mkdir()
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', userSettings)

    assert Luck.prepareEnvironment() == []

    distributed = sorted(item.name for item in AppPaths(srcPath).settingsDir.iterdir() if item.is_file())
    assert sorted(item.name for item in userSettings.iterdir()) == sorted(distributed + [inheritedFileName])


@pytest.mark.parametrize('version', ['1.1.0', '1.2.0'])
def testTheUserCopyOfSqlfluffIsKeptAsItIs(Luck, folders, version):
    """The copy left in the user folder by earlier versions is neither removed nor changed."""
    srcSettings, userSettings = folders
    installUserVersion(userSettings, version=version)
    completeUserSession(userSettings)
    userCopy = userSettings / '.sqlfluff'
    userCopy.write_bytes(b'[sqlfluff]\r\ndialect = hive\r\n')

    Luck.prepareEnvironment()

    assert userCopy.read_bytes() == b'[sqlfluff]\r\ndialect = hive\r\n'


def testAMissingFileIsCopiedAlthoughTheFolderHasOtherFiles(Luck, folders):
    """The files were counted, so any other file in the folder hid the missing one."""
    srcSettings, userSettings = folders
    Luck.prepareEnvironment()
    (userSettings / 'config_shortcut.yaml').unlink()
    (userSettings / 'notes.txt').write_text('of the user', encoding='utf-8')

    Luck.prepareEnvironment()

    assert readYaml(userSettings / 'config_shortcut.yaml') == readYaml(srcSettings / 'config_shortcut.yaml')
    assert (userSettings / 'notes.txt').read_text(encoding='utf-8') == 'of the user'
