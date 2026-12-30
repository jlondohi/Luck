# SPDX-License-Identifier: GPL-3.0-or-later
"""The packs of an organization and its areas: how they are read, and their layers under the user.

The packs, the distributed settings and the settings of the user are temporary folders.
"""
import importlib

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.core import settingPacks
from MyPackages.core.settingPacks import (PackError, dataSource, dataSourceLabel, dateColumns, dateCountQuery, defaultTreeAssistants, layerOver, mergeInherited, readInherited,
                                          readPackLayers, restoreInherited, syncSettings, treeAssistantsOf)

assistants, templates, words = settingPacks.layeredFiles


def writeYaml(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.dump(data, sort_keys=False, allow_unicode=True), encoding='utf-8')


def readYaml(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def writePack(packsDir, identifier, files=None, **values):
    writeYaml(packsDir / identifier / 'pack.yaml',
              {'id': identifier, 'name': identifier.title(), 'version': '1.0', 'format': 1, **values})
    for name, data in (files or {}).items():
        writeYaml(packsDir / identifier / name, data)


class Computer:
    """The folders of one computer, and the start of LUCK in it."""

    def __init__(self, root):
        self.source, self.settings, self.packs = root / 'source', root / 'user' / 'Settings', root / 'packs'
        writeYaml(self.source / assistants, {'Count': 'SELECT COUNT(*) FROM {table}', 'Describe': 'DESCRIBE {table}'})
        writeYaml(self.source / templates, {'Select from': 'SELECT * FROM'})
        writeYaml(self.source / words, {'dotLevel': [], 'levelOne': ['staging', 'reporting']})
        for name in settingPacks.layeredFiles:
            writeYaml(self.settings / name, readYaml(self.source / name))

    def start(self, pack=None, **options):
        return syncSettings(self.source, self.settings, self.packs, pack, '1.3.0', **options)

    def user(self, name):
        return readYaml(self.settings / name)


@pytest.fixture
def computer(tmp_path):
    return Computer(tmp_path)


@pytest.fixture
def acme(computer):
    """An organization with one area, already used once by this computer."""
    writePack(computer.packs, 'acme', {assistants: {'Sales': 'SELECT * FROM sales', 'Count': 'SELECT COUNT(1) FROM {table}'},
                                       words: {'levelOne': ['acme_dw']}}, name='Acme')
    writePack(computer.packs, 'acme-finance', {assistants: {'Ledger': 'SELECT * FROM ledger', 'Sales': 'SELECT 1'}},
              name='Finance', extends='acme', version='2.0')
    computer.start('acme-finance')
    return computer


#The order of the layers
#-----------------------
def testTheAreaIsOverTheOrganizationAndItOverLuck(acme):
    assert acme.user(assistants) == {'Count': 'SELECT COUNT(1) FROM {table}', 'Describe': 'DESCRIBE {table}',
                                     'Sales': 'SELECT 1', 'Ledger': 'SELECT * FROM ledger'}
    assert acme.user(words) == {'dotLevel': [], 'levelOne': ['staging', 'reporting', 'acme_dw']}
    assert acme.user(templates) == {'Select from': 'SELECT * FROM'}


def testAnEmptyTextRemovesTheOneOfThePreviousLayers():
    assert layerOver({'a': '1', 'b': '2'}, {'a': None, 'c': None}) == {'b': '2'}


def testTheUserIsOverThePacks(acme):
    mine = acme.user(assistants)
    mine.update({'Sales': 'MINE', 'My own': 'SELECT 2'})
    del mine['Ledger']
    writeYaml(acme.settings / assistants, mine)
    writePack(acme.packs, 'acme-finance', {assistants: {'Ledger': 'SELECT 3', 'Sales': 'SELECT 4', 'New': 'SELECT 5'}},
              extends='acme')

    acme.start('acme-finance')

    #Changed, added and removed by the user: kept. New in the pack: added
    assert acme.user(assistants) == {'Count': 'SELECT COUNT(1) FROM {table}', 'Describe': 'DESCRIBE {table}',
                                     'Sales': 'MINE', 'My own': 'SELECT 2', 'New': 'SELECT 5'}


#Updates
#-------
def testAnUpdateReachesWhatTheUserDidNotChange(acme):
    writePack(acme.packs, 'acme', {assistants: {'Count': 'SELECT COUNT(2) FROM {table}'}, words: {'levelOne': ['acme_lake']}})
    acme.start('acme-finance')
    assert acme.user(assistants)['Count'] == 'SELECT COUNT(2) FROM {table}'
    assert acme.user(words)['levelOne'] == ['staging', 'reporting', 'acme_lake']


def testAComputerWithoutThePackAnymoreGoesBackToLuck(acme):
    mine = acme.user(words)
    mine['levelOne'].insert(0, 'my_table')
    writeYaml(acme.settings / words, mine)
    state = acme.start(None)
    assert acme.user(assistants) == readYaml(acme.source / assistants)
    assert acme.user(words)['levelOne'] == ['my_table', 'staging', 'reporting']
    assert (state['pack'], state['name']) == ('', '')


def testARemovedItemStaysRemovedInEveryLaterStart(acme):
    mine = acme.user(assistants)
    del mine['Ledger']
    writeYaml(acme.settings / assistants, mine)
    for _ in range(3):
        acme.start('acme-finance')
    assert 'Ledger' not in acme.user(assistants)


def testAStartWithoutChangesWritesNothing(acme, monkeypatch):
    monkeypatch.setattr(settingPacks.YamlHandler, 'save', lambda self: pytest.fail('written'))
    acme.start('acme-finance')


def testAnInterruptedStartIsCompletedByTheNextOne(computer, monkeypatch):
    writePack(computer.packs, 'acme', {assistants: {'Sales': 'SELECT 1'}})
    monkeypatch.setattr(settingPacks, 'writeInherited', lambda *args: False)
    computer.start('acme')
    monkeypatch.undo()
    computer.start('acme')
    writePack(computer.packs, 'acme', {assistants: {'Sales': 'SELECT 2'}})
    computer.start('acme')
    assert computer.user(assistants)['Sales'] == 'SELECT 2'


def testAFileThatCannotBeSavedIsTriedAgain(computer, monkeypatch):
    writePack(computer.packs, 'acme', {assistants: {'Sales': 'SELECT 1'}})
    save = settingPacks.YamlHandler.save
    monkeypatch.setattr(settingPacks.YamlHandler, 'save',
                        lambda self: False if self.yaml_path.endswith(assistants) else save(self))
    computer.start('acme')
    monkeypatch.undo()
    computer.start('acme')
    assert computer.user(assistants)['Sales'] == 'SELECT 1'


#The first time
#--------------
def testTheFirstTimeWhatTheUserHadIsTheirs(computer):
    writeYaml(computer.settings / assistants, {'Count': 'MY COUNT', 'Old item': 'SELECT 9'})
    writeYaml(computer.settings / words, {'levelOne': ['my_table']})
    writePack(computer.packs, 'acme', {assistants: {'Count': 'PACK', 'Sales': 'SELECT 1'}, words: {'levelOne': ['acme_dw']}})
    computer.start('acme')
    #'Describe' was removed by the user; only the items of the pack are new
    assert computer.user(assistants) == {'Count': 'MY COUNT', 'Old item': 'SELECT 9', 'Sales': 'SELECT 1'}
    assert computer.user(words) == {'levelOne': ['my_table', 'acme_dw']}


def testTheFirstTimeAfterAnUpdateOfLuckItsNewItemsAreAdded(computer):
    writeYaml(computer.settings / assistants, {'Count': 'MY COUNT'})
    computer.start(None, versionChanged=True)
    assert computer.user(assistants) == {'Count': 'MY COUNT', 'Describe': 'DESCRIBE {table}'}


def testAFileJustCopiedGetsThePackAgain(acme):
    writeYaml(acme.settings / assistants, readYaml(acme.source / assistants))
    acme.start('acme-finance', fresh={assistants})
    assert set(acme.user(assistants)) == {'Count', 'Describe', 'Sales', 'Ledger'}


def testRestoringAFilePutsBackThePackToo(acme):
    writeYaml(acme.settings / assistants, readYaml(acme.source / assistants))
    assert restoreInherited(acme.settings, assistants) is True
    assert acme.user(assistants)['Ledger'] == 'SELECT * FROM ledger'
    acme.start(None)
    assert restoreInherited(acme.settings, assistants) is False


@pytest.mark.parametrize('user, base, new', [('text', {}, {}), ({'a': '1'}, None, {'a': '2'})])
def testAnUnexpectedShapeKeepsTheUser(user, base, new):
    assert mergeInherited(user, base, new) == user


#A pack that cannot be used
#--------------------------
@pytest.mark.parametrize('spoil, problem', [
    (lambda folder: (folder / 'pack.yaml').unlink(), 'missing'),
    (lambda folder: (folder / 'pack.yaml').write_text('id: [', encoding='utf-8'), 'damaged'),
    (lambda folder: (folder / assistants).write_text('- a list', encoding='utf-8'), 'damaged'),
    (lambda folder: writeYaml(folder / words, {'levelOne': [1]}), 'damaged'),
    (lambda folder: writePack(folder.parent, 'acme', id='other'), 'damaged'),
    (lambda folder: writePack(folder.parent, 'acme', name=''), 'damaged'),
    (lambda folder: writePack(folder.parent, 'acme', format='1'), 'damaged'),
    (lambda folder: writePack(folder.parent, 'acme', format=2, name=None), 'newer'),
    (lambda folder: writePack(folder.parent, 'acme', **{'luck-min': '1.10.0'}), 'newer'),
    (lambda folder: writePack(folder.parent, 'acme', **{'tree-assistants': 'Sales'}), 'damaged'),
    (lambda folder: writePack(folder.parent, 'acme', extends='acme'), 'damaged')])
def testAPackThatCannotBeUsedChangesNothingAndIsSaid(acme, caplog, spoil, problem):
    before = {name: acme.user(name) for name in settingPacks.layeredFiles}
    files = readInherited(acme.settings)['files']
    spoil(acme.packs / 'acme')
    state = acme.start('acme-finance')
    assert {name: acme.user(name) for name in settingPacks.layeredFiles} == before
    assert (state['problem'], state['files'], state['told']) == (problem, files, False)
    assert 'cannot be used' in caplog.text


def testAProblemIsToldOnceAndGoesAwayWhenItIsCorrected(acme):
    packFile = acme.packs / 'acme' / 'pack.yaml'
    good = packFile.read_bytes()
    packFile.unlink()
    acme.start('acme-finance')
    settingPacks.markProblemTold(acme.settings)
    assert acme.start('acme-finance')['told'] is True
    packFile.write_bytes(good)
    state = acme.start('acme-finance')
    assert (state['problem'], state['told']) == ('', False)


def testWithoutAPreviousPackTheOneOfLuckStillArrives(computer):
    writeYaml(computer.source / assistants, {**readYaml(computer.source / assistants), 'New': 'SELECT 1'})
    writeYaml(computer.settings / assistants, {'Count': 'MINE'})
    state = computer.start('acme', versionChanged=True)
    assert state['problem'] == 'missing'
    assert computer.user(assistants)['New'] == 'SELECT 1'


@pytest.mark.parametrize('identifier', ['../acme', 'C:/acme', 'Acme', '', 7, 'a/b'])
def testAnIdentifierNeverLeadsToAnotherFolder(tmp_path, identifier):
    with pytest.raises(PackError) as error:
        readPackLayers(tmp_path, identifier, '1.3.0')
    assert error.value.problem == 'damaged'


#The menu of the tree
#--------------------
def testAPackAddsAssistantsToTheTreeWhenTheyOnlyRead(caplog):
    pack = {'tree-assistants': ['Sales', 'Clean', 'Two'], 'files': {assistants: {
        'Sales': 'select * FROM sales;', 'Clean': 'DROP TABLE {table}', 'Two': 'SELECT 1; DELETE FROM a',
        'Count': 'TRUNCATE TABLE {table}'}}}
    assert treeAssistantsOf([pack]) == [name for name in defaultTreeAssistants if name != 'Count'] + ['Sales']
    assert caplog.text.count('is not offered') == 3


#The data sources
#----------------
def testAnAreaCompletesTheDataSourcesOfItsOrganization(computer):
    writePack(computer.packs, 'acme', {'data-sources.yaml': {
        'DW_Pro': {'name': 'Warehouse', 'color': '#EB5757', 'confirm-changes': True}}})
    writePack(computer.packs, 'acme-finance', {'data-sources.yaml': {
        'dw_pro': {'name': 'Finance warehouse'}, 'dw_test': {'color': '#6FCF97'}}}, extends='acme')
    state = computer.start('acme-finance')
    assert readInherited(computer.settings) == state
    #The name of a DSN has no letter case, and the confirmation is not lost
    assert dataSource(state, 'dw_PRO') == {'name': 'Finance warehouse', 'color': '#EB5757', 'confirm-changes': True}
    assert dataSourceLabel(state, 'DW_Pro') == 'Finance warehouse (DW_Pro)'
    assert dataSourceLabel(state, 'dw_test') == 'dw_test'
    assert (dataSource(state, 'other'), dataSource({}, 'dw_pro'), dataSource(state, None)) == ({}, {}, {})


@pytest.mark.parametrize('values', [{'confirm-change': True}, {'confirm-changes': 'yes'}, {'color': 'red'}, {'color': None},
                                    {'name': ' '}, 'confirm-changes'])
def testAMistakeInTheDataSourcesIsNotIgnored(computer, values):
    writePack(computer.packs, 'acme', {'data-sources.yaml': {'dw': values}})
    assert computer.start('acme')['problem'] == 'damaged'


#The date columns
#----------------
def testTheDateColumnsOfTheLastLevelAreUsed(computer):
    writePack(computer.packs, 'acme', **{'date-columns': ['load_year', 'load_month']})
    writePack(computer.packs, 'acme-finance', extends='acme', **{'date-columns': ['closing_date']})
    writePack(computer.packs, 'acme-sales', extends='acme')
    assert dateColumns(computer.start('acme-sales')) == ['load_year', 'load_month']
    #The assistant that uses them comes with them
    assert computer.user(assistants)['Count by ingestion'] == (
        'SELECT load_year, load_month, COUNT(1) FROM {table} GROUP BY 1, 2 ORDER BY 1 DESC, 2 DESC')
    assert dateColumns(computer.start('acme-finance')) == ['closing_date']
    assert dateColumns(computer.start(None)) == ['ingestion_year', 'ingestion_month', 'ingestion_day']
    assert 'Count by ingestion' not in computer.user(assistants)


def testTheCountUsesTheColumnsThatTheTableHasAsItWritesThem():
    assert dateCountQuery(['ID', 'LOAD_MONTH', 'Load_Year'], 'a.b', ['load_year', 'load_month', 'load_day']) == (
        'SELECT Load_Year, LOAD_MONTH, COUNT(1) FROM a.b GROUP BY 1, 2 ORDER BY 1 DESC, 2 DESC')
    assert dateCountQuery(['id'], 'a.b', ['load_year']) is None


#The options
#-----------
@pytest.fixture
def options(computer):
    """A computer with the real settings files that have options, and one profile more."""
    computer.profiles = computer.source.parent / 'styles' / 'profiles'
    computer.profiles.mkdir(parents=True)
    for name in ('dark-gray', 'monokai'):
        (computer.profiles / f'{name}.yaml').write_text('', encoding='utf-8')
    for folder in (computer.source, computer.settings):
        writeYaml(folder / 'config_app.yaml', {'history-rows': 100, 'login-timeout': 0, 'query-review-rules': ['drop-or-truncate'],
                                               'log-max-mb': 5})
        writeYaml(folder / 'config_session.yaml', {'fetch-limit': 10000, 'internal_profile': 'dark-gray', 'language': 'en-US'})
    return computer


def openWindow(computer, pack):
    """The start of LUCK that opens the window."""
    computer.start(pack)
    settingPacks.syncSessionOptions(computer.source, computer.settings, computer.profiles)
    return {**computer.user('config_app.yaml'), **computer.user('config_session.yaml')}


def changeOption(computer, fileName, **values):
    writeYaml(computer.settings / fileName, {**computer.user(fileName), **values})


def testThePackGivesTheFirstValueOfTheOptions(options):
    writePack(options.packs, 'acme', options={'history-rows': 500, 'login-timeout': 30, 'fetch-limit': 2000,
                                              'style-profile': 'monokai', 'query-review-rules': ['select-star']})
    writePack(options.packs, 'acme-finance', extends='acme', options={'login-timeout': 60})
    assert openWindow(options, 'acme-finance') == {
        'history-rows': 500, 'login-timeout': 60, 'query-review-rules': ['select-star'], 'log-max-mb': 5,
        'fetch-limit': 2000, 'internal_profile': 'monokai', 'language': 'en-US'}


def testAnOptionChangedByTheUserStaysAndTheOthersFollowThePack(options):
    writePack(options.packs, 'acme', options={'history-rows': 500, 'login-timeout': 30, 'fetch-limit': 2000,
                                              'style-profile': 'monokai'})
    openWindow(options, 'acme')
    changeOption(options, 'config_app.yaml', **{'history-rows': 7})
    changeOption(options, 'config_session.yaml', **{'fetch-limit': 9})
    writePack(options.packs, 'acme', options={'history-rows': 600, 'login-timeout': 40, 'fetch-limit': 3000})
    now = openWindow(options, 'acme')
    assert (now['history-rows'], now['login-timeout'], now['fetch-limit'], now['internal_profile']) == (
        7, 40, 9, 'dark-gray')
    #Without the pack, only what the user changed stays
    now = openWindow(options, None)
    assert (now['history-rows'], now['login-timeout'], now['fetch-limit']) == (7, 0, 9)


def testAStartWithoutWindowDoesNotWriteTheSession(options):
    writePack(options.packs, 'acme', options={'fetch-limit': 2000})
    before = (options.settings / 'config_session.yaml').read_bytes()
    options.start('acme')
    assert (options.settings / 'config_session.yaml').read_bytes() == before
    assert openWindow(options, 'acme')['fetch-limit'] == 2000


def testARestoredFileGetsTheOptionsAgain(options):
    writePack(options.packs, 'acme', options={'history-rows': 500, 'fetch-limit': 2000})
    openWindow(options, 'acme')
    for name in ('config_app.yaml', 'config_session.yaml'):
        writeYaml(options.settings / name, readYaml(options.source / name))
    options.start('acme', fresh={'config_app.yaml', 'config_session.yaml'})
    now = openWindow(options, 'acme')
    assert (now['history-rows'], now['fetch-limit']) == (500, 2000)


def testAProfileThatDoesNotExistIsNotGiven(options, caplog):
    writePack(options.packs, 'acme', options={'style-profile': 'Acme'})
    assert openWindow(options, 'acme')['internal_profile'] == 'dark-gray'
    assert "'Acme' of the pack does not exist" in caplog.text


@pytest.mark.parametrize('values', [
    {'date-columns': 'load_date'}, {'date-columns': ['a, b FROM c; --']}, {'options': ['a']},
    {'options': {'history-rows': 0}}, {'options': {'history-rows': True}}, {'options': {'query-review-confirm': 1}},
    {'options': {'query-review-rules': ['other']}}, {'options': {'style-profile': ''}},
    {'options': {'session-backup-folder': 'C:/'}}, {'options': {'prede_dsn': 'dw'}}])
def testAWrongColumnOrOptionIsNotAccepted(computer, values):
    writePack(computer.packs, 'acme', **values)
    assert computer.start('acme')['problem'] == 'damaged'


def testEveryOptionOfAPackExistsInTheSettings(srcPath):
    source = AppPaths(srcPath).settingsDir
    assert set(settingPacks.appOptions) <= set(readYaml(source / 'config_app.yaml'))
    assert {key for key, _ in settingPacks.sessionOptions.values()} <= set(readYaml(source / 'config_session.yaml'))
    for files, names in ((readYaml(source / 'config_app.yaml'), {name: name for name in settingPacks.appOptions}),
                         (readYaml(source / 'config_session.yaml'),
                          {name: key for name, (key, _) in settingPacks.sessionOptions.items()})):
        for name, key in names.items():
            #The queue has no limit by default
            assert files[key] is None or settingPacks.isValidOption(name, files[key]), name


#The help
#--------
def testTheHelpOfTheAreaGoesWithTheOneOfItsOrganization(computer):
    guide, forms = {'name': 'Guide', 'url': 'https://acme.example/guide'}, {'name': 'Forms', 'url': 'https://acme.example/forms'}
    writePack(computer.packs, 'acme', help={'contact': 'Data team, ext. 12', 'links': [guide]})
    writePack(computer.packs, 'acme-finance', extends='acme', help={'links': [guide, forms]})
    assert computer.start('acme-finance')['help'] == {'contact': 'Data team, ext. 12', 'links': [guide, forms]}
    assert computer.start(None)['help'] == {'contact': '', 'links': []}


@pytest.mark.parametrize('content', [
    'text', {'contact': 3}, {'contact': ' '}, {'mail': 'x'}, {'links': 'x'}, {'links': [{'name': 'A'}]},
    {'links': [{'name': '', 'url': 'https://a.example'}]}, {'links': [{'name': 'A', 'url': 'http://a.example'}]},
    {'links': [{'name': 'A', 'url': 'file:///C:/x.exe'}]}, {'links': [{'name': 'A', 'url': 'https://a.example/ x'}]},
    {'links': [{'name': 'A', 'url': 'https://a.example', 'run': 'x'}]}])
def testAWrongHelpIsNotAccepted(computer, content):
    writePack(computer.packs, 'acme', help=content)
    assert computer.start('acme')['problem'] == 'damaged'


#The start of LUCK
#-----------------
@pytest.fixture
def start(monkeypatch, srcPath, tmp_path):
    """prepareEnvironment with the real distributed settings and a policy in a temporary folder."""
    Luck = importlib.import_module('Luck')
    settings = tmp_path / 'user' / 'Settings'
    settings.mkdir(parents=True)
    policy = tmp_path / 'system' / 'policy.yaml'
    monkeypatch.setattr(Luck, 'baseDir', srcPath)
    monkeypatch.setattr(Luck, 'settingsDir', settings)
    monkeypatch.setattr('MyPackages.AdminPolicy.policyFilePath', lambda: policy)
    return Luck.prepareEnvironment, settings, policy


def testThePolicyNamesThePackAndANewUserGetsIt(start):
    prepare, settings, policy = start
    writePack(policy.parent / 'packs', 'acme', {assistants: {'Sales': 'SELECT 1'}})
    writeYaml(policy, {'locked': {'settings-pack': 'acme'}})
    prepare()
    assert readYaml(settings / assistants)['Sales'] == 'SELECT 1'
    #A damaged file is restored with the pack, and a policy that cannot be read keeps it
    (settings / assistants).write_text('', encoding='utf-8')
    assert [name for name, _ in prepare()] == [assistants]
    assert readYaml(settings / assistants)['Sales'] == 'SELECT 1'
    policy.write_text('locked: [', encoding='utf-8')
    prepare()
    assert readYaml(settings / assistants)['Sales'] == 'SELECT 1'


def testTheDefaultPackIsUsedUnlessTheUserOrTheAdministratorTurnsItOff(start):
    prepare, settings, policy = start
    prepare()
    assert 'Count by ingestion' in readYaml(settings / assistants)
    writeYaml(settings / 'config_app.yaml', {**readYaml(settings / 'config_app.yaml'), 'default-pack': False})
    prepare()
    assert 'Count by ingestion' not in readYaml(settings / assistants)
    writeYaml(policy, {'locked': {'default-pack': True}})
    prepare()
    assert 'Count by ingestion' in readYaml(settings / assistants)


def testWithoutAnyPackTheFilesAreTheDistributedOnes(start, srcPath):
    prepare, settings, policy = start
    writeYaml(policy, {'locked': {'default-pack': False}})
    prepare()
    prepare()
    for name in settingPacks.layeredFiles:
        assert (settings / name).read_bytes() == (AppPaths(srcPath).settingsDir / name).read_bytes()


def testTheDefaultPackIsValid(srcPath):
    [pack] = readPackLayers(AppPaths(srcPath).settingPacksDir, 'default', '1.2.0')
    assert set(pack['tree-assistants']) == set(pack['files'][assistants])
