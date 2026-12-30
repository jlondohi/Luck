# SPDX-License-Identifier: GPL-3.0-or-later
"""The preferences of the user in one file: what it has, and what an import changes."""
import shutil

import pytest
import yaml

from MyPackages.AppPaths import AppPaths
from MyPackages.core import preferences as module
from MyPackages.core.preferences import (PreferencesError, applyPreferences, collectPreferences, countPreferences,
                                         readPreferences)
from MyPackages.core.settingPacks import layeredFiles, syncSettings
from MyPackages.core.settingsCheck import checkSettingsText

assistants, templates, words = layeredFiles
app, session, shortcuts = 'config_app.yaml', 'config_session.yaml', 'config_shortcut.yaml'
languages = {'en-US', 'es-CO'}


class Computer:
    """The settings of LUCK in one computer, after its first start."""

    def __init__(self, root, paths):
        self.paths, self.settings = paths, root / 'Settings'
        shutil.copytree(paths.settingsDir, self.settings)
        syncSettings(paths.settingsDir, self.settings, root / 'packs', None, '1.3.0', bundledDir=paths.settingPacksDir)

    def read(self, name):
        return yaml.safe_load((self.settings / name).read_text(encoding='utf-8'))

    def change(self, name, change):
        content = self.read(name)
        change(content)
        (self.settings / name).write_text(yaml.safe_dump(content, sort_keys=False, allow_unicode=True), encoding='utf-8')

    def all(self):
        return {name: self.read(name) for name in (*layeredFiles, app, session, shortcuts)}

    def collect(self):
        return collectPreferences(self.paths.settingsDir, self.settings, '1.3.0', languages)

    def importFile(self, path, replace, problemsOf=None):
        check = problemsOf or (lambda content: checkSettingsText(shortcuts, yaml.safe_dump(content, sort_keys=False)))
        return applyPreferences(readPreferences(path), replace, self.paths.settingsDir, self.settings,
                                {item.stem for item in self.paths.profilesDir.glob('*.yaml')}, languages, check)


@pytest.fixture
def newComputer(tmp_path, srcPath):
    count = iter(range(9))
    return lambda: Computer(tmp_path / f'computer{next(count)}', AppPaths(srcPath))


@pytest.fixture
def mine(newComputer):
    """A computer whose user changed something of every kind."""
    computer = newComputer()

    def texts(content):
        content.update({'Mine': 'SELECT 1', 'Count': 'SELECT COUNT(1) FROM {table}'})
        del content['Describe']
    computer.change(assistants, texts)
    computer.change(templates, lambda content: content.update({'Añadido': 'SELECT \'ñ\'\nFROM t'}))
    computer.change(words, lambda content: content.update(levelOne=['my_table'] + content['levelOne'][1:]))
    computer.change(app, lambda content: content.update({'history-rows': 7, 'session-backup-folder': 'C:/private',
                                                         'hostname': 'server'}))
    computer.change(session, lambda content: content.update({
        'language': 'es-CO', 'system-language': '', 'internal_profile': 'monokai', 'tab-spaces': 2,
        'prede_dsn': 'dw_private', 'prede_screen': 'DISPLAY1', 'prede_font': {**content['prede_font'], 'editor-size': 14}}))
    computer.change(shortcuts, lambda content: (content['file'].update(new='Ctrl+Alt+N'), content['help'].update(about=None)))
    return computer


def save(preferences, tmp_path, name='preferences.yaml'):
    path = tmp_path / name
    path.write_text(yaml.safe_dump(preferences, allow_unicode=True, sort_keys=False), encoding='utf-8')
    return path


#Exporting
#---------
def testANewUserHasNothingToExport(newComputer):
    assert set(countPreferences(newComputer().collect()).values()) == {0}


def testOnlyTheChangesAreExported(mine):
    preferences = mine.collect()
    assert preferences['files'][assistants] == {
        'changed': {'Count': 'SELECT COUNT(1) FROM {table}', 'Mine': 'SELECT 1'}, 'removed': ['Describe']}
    assert preferences['files'][words] == {'added': {'levelOne': ['my_table']},
                                           'removed': {'levelOne': ['DROP TABLE IF EXISTS']}}
    assert preferences['shortcuts'] == {'file': {'new': 'Ctrl+Alt+N'}, 'help': {'about': ''}}
    assert preferences['options'][app] == {'history-rows': 7}
    assert set(preferences['options'][session]) == {'language', 'internal_profile', 'tab-spaces', 'prede_font'}
    assert countPreferences(preferences) == {'assistants': 3, 'templates': 1, 'words': 2, 'shortcuts': 2, 'options': 5}


def testNothingPrivateIsExported(mine):
    text = yaml.safe_dump(mine.collect())
    for private in ('dw_private', 'C:/private', 'server', 'DISPLAY1', 'prede_dsn', 'splitter', 'status_frame'):
        assert private not in text


def testALanguageOfTheSystemIsNotAPreference(mine):
    mine.change(session, lambda content: content.update({'system-language': 'es-CO'}))
    assert 'language' not in mine.collect()['options'][session]


def testEveryOptionExistsInTheSettingsAndItsValueIsValid(newComputer):
    computer = newComputer()
    for name, checks in module.optionFiles.items():
        content = yaml.safe_load((computer.paths.settingsDir / name).read_text(encoding='utf-8'))
        assert set(checks) <= set(content)
        assert [key for key, check in checks.items() if not check(content[key])] == []


#Importing
#---------
@pytest.mark.parametrize('replace', [False, True])
def testAnotherComputerGetsTheSamePreferences(mine, newComputer, tmp_path, replace):
    other = newComputer()
    folder, skipped = other.importFile(save(mine.collect(), tmp_path), replace)
    assert skipped == [] and other.collect()['files'][assistants]['changed'] == mine.collect()['files'][assistants]['changed']
    if replace:
        assert other.collect() == mine.collect()
    #What is of each computer stays
    assert other.read(session)['prede_dsn'] == '' and other.read(app)['session-backup-folder'] is None


def testCompletingKeepsWhatTheUserChanged(mine, newComputer, tmp_path):
    other = newComputer()
    other.change(assistants, lambda content: (content.update({'Count': 'THEIRS'}), content.pop('Copy columns')))
    other.change(app, lambda content: content.update({'history-rows': 9}))
    other.change(session, lambda content: content.update({'internal_profile': 'classic', 'language': 'en-US'}))
    other.importFile(save(mine.collect(), tmp_path), False)
    content = other.read(assistants)
    assert content['Count'] == 'THEIRS' and content['Mine'] == 'SELECT 1'
    assert 'Describe' in content and 'Copy columns' not in content
    assert other.read(app)['history-rows'] == 9
    assert (other.read(session)['internal_profile'], other.read(session)['tab-spaces'], other.read(session)['language']) == (
        'classic', 2, 'en-US')


def testReplacingForgetsTheOthers(mine, newComputer, tmp_path):
    other = newComputer()
    other.change(assistants, lambda content: content.update({'Theirs': 'SELECT 3'}))
    other.change(app, lambda content: content.update({'login-timeout': 30}))
    other.importFile(save(mine.collect(), tmp_path), True)
    assert 'Theirs' not in other.read(assistants) and other.read(app)['login-timeout'] == 0


def testAShortcutOfAnotherActionIsLeftOut(mine, newComputer, tmp_path):
    other = newComputer()
    other.change(shortcuts, lambda content: content['edit'].update(search='Ctrl+Alt+N'))
    _, skipped = other.importFile(save(mine.collect(), tmp_path), False)
    assert skipped == ['file.new: Ctrl+Alt+N']
    assert other.read(shortcuts)['edit']['search'] == 'Ctrl+Alt+N' and other.read(shortcuts)['help']['about'] is None


def testAnUnknownProfileOrLanguageIsLeftOut(mine, newComputer, tmp_path):
    preferences = mine.collect()
    preferences['options'][session].update(internal_profile='Theirs', language='pt-BR')
    preferences['options'][app]['an-option-of-later'] = 'value'
    other = newComputer()
    other.importFile(save(preferences, tmp_path), True)
    assert other.read(session)['internal_profile'] == 'dark-gray' and 'an-option-of-later' not in other.read(app)


def testACopyIsKeptAndAFailurePutsEverythingBack(mine, newComputer, tmp_path, monkeypatch):
    other = newComputer()
    before = other.all()
    path = save(mine.collect(), tmp_path)
    write = module.YamlHandler.save
    monkeypatch.setattr(module.YamlHandler, 'save',
                        lambda self: False if self.yaml_path.endswith(shortcuts) else write(self))
    with pytest.raises(OSError):
        other.importFile(path, True)
    assert other.all() == before
    monkeypatch.undo()
    folder, _ = other.importFile(path, True)
    assert yaml.safe_load((folder / assistants).read_text(encoding='utf-8')) == before[assistants]


#A file that cannot be used
#--------------------------
@pytest.mark.parametrize('change, problem', [
    (lambda data: data.update(kind='other'), 'other'), (lambda data: data.pop('kind'), 'other'),
    (lambda data: data.update(format=2), 'newer'), (lambda data: data.update(format='1'), 'newer'),
    (lambda data: data.update(files=[]), 'damaged'), (lambda data: data['files'].update({assistants: 'x'}), 'damaged'),
    (lambda data: data['files'][assistants]['changed'].update({'Bad': 3}), 'damaged'),
    (lambda data: data['files'][words]['added'].update({'levelOne': 'x'}), 'damaged'),
    (lambda data: data.update(shortcuts={'file': {'new': 3}}), 'damaged'),
    (lambda data: data['options'][app].update({'history-rows': 0}), 'damaged'),
    (lambda data: data['options'][app].update({'max-width-tabs': '1px; } * { color: red'}), 'damaged'),
    (lambda data: data['options'][session].update({'prede_font': {'editor-font': 'x'}}), 'damaged')])
def testAWrongFileIsNotImported(mine, tmp_path, change, problem):
    preferences = mine.collect()
    change(preferences)
    with pytest.raises(PreferencesError) as error:
        readPreferences(save(preferences, tmp_path))
    assert error.value.problem == problem


@pytest.mark.parametrize('content', [b'kind: [', b'\xff\xfe\x00', b''])
def testAFileThatIsNotYamlIsNotImported(tmp_path, content, monkeypatch):
    path = tmp_path / 'file.yaml'
    path.write_bytes(content)
    with pytest.raises(PreferencesError):
        readPreferences(path)
    with pytest.raises(PreferencesError):
        readPreferences(tmp_path / 'missing.yaml')
    monkeypatch.setattr(module, 'maxFileSize', -1)
    with pytest.raises(PreferencesError):
        readPreferences(path)
