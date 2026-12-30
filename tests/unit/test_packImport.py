# SPDX-License-Identifier: GPL-3.0-or-later
"""The packs that a user imports from a file, and which pack is used."""
import zipfile
from pathlib import Path

import pytest

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.core import packImport
from MyPackages.core.packImport import availablePacks, importPacks, readPackArchive, removePack
from MyPackages.core.settingPacks import PackError, bundledFileName, choosePack, readPackLayers

acme = {'acme/pack.yaml': 'id: acme\nname: Acme\nformat: 1\n', 'acme/config_assistant.yaml': 'Sales: SELECT 1\n'}
finance = {'acme-finance/pack.yaml': 'id: acme-finance\nname: Finance\nformat: 1\nextends: acme\n'}


@pytest.fixture
def archive(tmp_path):
    def build(files, name='packs.zip'):
        with zipfile.ZipFile(tmp_path / name, 'w', zipfile.ZIP_DEFLATED) as file:
            for path, content in files.items():
                file.writestr(path, content)
        return tmp_path / name
    return build


@pytest.fixture
def user(tmp_path):
    return tmp_path / 'Packs'


def write(folder, files):
    for path, content in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(content, encoding='utf-8')


def contentOf(folder) -> dict:
    return {item.relative_to(folder).as_posix(): item.read_text(encoding='utf-8') for item in Path(folder).rglob('*') if item.is_file()}


#The file
#--------
def testTheUsualFormsOfAFileAreRead(archive):
    for prefix in ('', 'packs/', 'a/b/'):
        packs = readPackArchive(archive({prefix + path: text for path, text in {**acme, **finance}.items()}))
        assert set(packs) == {'acme', 'acme-finance'} and set(packs['acme']) == {'pack.yaml', 'config_assistant.yaml'}
    #The files of a single pack, without a folder, and one compressed on Windows with other names
    assert set(readPackArchive(archive({'pack.yaml': acme['acme/pack.yaml']}))) == {'acme'}
    assert set(readPackArchive(archive({'Copy of acme\\pack.yaml': acme['acme/pack.yaml']}))) == {'acme'}


def testOnlyTheFilesOfAPackAreTakenAndNeverToAnotherPlace(archive, user, tmp_path):
    packs = readPackArchive(archive({**acme, 'acme/program.exe': 'x', 'acme/sub/readme.md': 'x', '__MACOSX/acme/._pack.yaml': 'x',
                                     '../../outside.yaml': 'x', '../evil/config_templates.yaml': 'A: b'}))
    importPacks(packs, user, [], '1.3.0')
    assert contentOf(user) == acme
    assert not (tmp_path / 'evil').exists() and not (tmp_path / 'outside.yaml').exists()


@pytest.mark.parametrize('files, problem', [
    ({'readme.txt': 'x'}, 'missing'), ({'pack.yaml': 'id: ../x\nname: A\nformat: 1'}, 'damaged'), ({'pack.yaml': 'x: ['}, 'damaged'),
    ({'pack.yaml': '- a'}, 'damaged'), ({'pack.yaml': 'id: default\nname: A\nformat: 1'}, 'damaged'),
    ({'a/pack.yaml': 'id: acme', 'b/pack.yaml': 'id: acme'}, 'damaged')])
def testAFileWithoutARightPackIsRefused(archive, files, problem):
    with pytest.raises(PackError) as error:
        readPackArchive(archive(files))
    assert error.value.problem == problem


def testAFileThatIsNotAZipOrIsTooBigIsRefused(archive, tmp_path, monkeypatch):
    (tmp_path / 'x.zip').write_bytes(b'PK not a zip')
    for path in (tmp_path / 'x.zip', tmp_path / 'missing.zip'):
        with pytest.raises(PackError):
            readPackArchive(path)
    monkeypatch.setattr(packImport, 'maxPackSize', 10)
    with pytest.raises(PackError, match='too big'):
        readPackArchive(archive(acme))


#Importing
#---------
def testAnImportReplacesThePreviousOne(archive, user):
    importPacks(readPackArchive(archive({**acme, 'acme/config_templates.yaml': 'Old: a'})), user, [], '1.3.0')
    summary = importPacks(readPackArchive(archive(acme)), user, [], '1.3.0')
    assert contentOf(user) == acme and summary['acme']['assistants'] == 1
    assert [item.name for item in user.iterdir()] == ['acme']


@pytest.mark.parametrize('files', [finance, {**acme, 'acme/config_assistant.yaml': 'Bad: 3'}, {**acme, **finance, 'acme/pack.yaml':
                                   'id: acme\nname: A\nformat: 9'}])
def testAPackThatLuckCannotUseChangesNothing(archive, user, files):
    write(user, {'other/pack.yaml': 'id: other\nname: O\nformat: 1\n'})
    before = contentOf(user)
    with pytest.raises(PackError):
        importPacks(readPackArchive(archive(files)), user, [], '1.3.0')
    assert contentOf(user) == before


def testAnAreaCanUseTheOrganizationOfTheAdministrator(archive, user, tmp_path):
    write(tmp_path / 'system', acme)
    importPacks(readPackArchive(archive(finance)), user, [tmp_path / 'system'], '1.3.0')
    assert [pack['id'] for pack in readPackLayers([tmp_path / 'system', user], 'acme-finance', '1.3.0')] == ['acme', 'acme-finance']


def testAFailureKeepsThePreviousPacks(archive, user, monkeypatch):
    importPacks(readPackArchive(archive({**acme, **finance})), user, [], '1.3.0')
    before = contentOf(user)
    rename = Path.rename

    def failing(self, target):
        if self.parent.name.startswith('.import-') and self.name == 'acme-finance':
            raise OSError('in use')
        return rename(self, target)
    monkeypatch.setattr(Path, 'rename', failing)
    with pytest.raises(OSError):
        importPacks(readPackArchive(archive({**acme, **finance, 'acme/config_templates.yaml': 'New: a'})), user, [], '1.3.0')
    assert contentOf(user) == before


def testOnlyAPackOfTheUserIsRemoved(user, tmp_path):
    write(user, acme)
    (tmp_path / 'secret').mkdir()
    assert removePack(user, '../secret') is False and removePack(user, 'other') is False
    assert removePack(user, 'acme') is True and list(user.iterdir()) == []


def testTheListHasThePacksThatWorkByTheirName(user, tmp_path, caplog):
    write(user, {**finance, 'broken/pack.yaml': 'x', 'acme/pack.yaml': 'id: acme\nname: False\nformat: 1\n'})
    write(tmp_path / 'system', acme)
    assert availablePacks([tmp_path / 'system', user, tmp_path / 'missing'], '1.3.0') == {
        'acme': 'Acme', 'acme-finance': 'Acme — Finance'}
    assert 'broken is not offered' in caplog.text


#Which one is used
#-----------------
@pytest.mark.parametrize('policy, chosen, expected', [
    ('', {}, ('built', False)), ('', {'settings-pack': 'mine'}, ('mine', True)), ('', {'settings-pack': ''}, ('', True)),
    ('', {'settings-pack': None}, ('built', False)), ('defaults: {settings-pack: office}', {}, ('office', False)),
    ('defaults: {settings-pack: office}', {'settings-pack': 'mine'}, ('mine', True)),
    ('locked: {settings-pack: office}', {'settings-pack': 'mine'}, ('office', False))])
def testTheAdministratorTheUserAndTheBuildChooseInThatOrder(tmp_path, policy, chosen, expected):
    (tmp_path / 'policy.yaml').write_text(policy, encoding='utf-8')
    (tmp_path / 'bundled').mkdir()
    (tmp_path / 'bundled' / bundledFileName).write_text('settings-pack: built', encoding='utf-8')
    system, user, bundled = tmp_path / 'system', tmp_path / 'user', tmp_path / 'bundled'
    identifier, folders, _ = choosePack(AdminPolicy(tmp_path / 'policy.yaml'), chosen, system, user, bundled)
    #A pack that the user did not choose is never read from their folder
    assert (identifier, user in folders) == expected and folders[0] == system
