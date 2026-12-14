"""A new installation has generic assistants and templates; the ones of the ingestion zones
of one organization are an optional pack that the user adds from the SQL menu.

Adding a pack only adds the items the user does not have: an item with the same name keeps
the user's value, and nothing is removed. The real window is built over the user folder of
test_MainWindow.
"""
import shutil

import pytest
import yaml
from PyQt6.QtWidgets import QMessageBox

from MyPackages.AppPaths import AppPaths
from MyPackages.MainWindow import MainWindow
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import window_methods
from MyPackages.utils.window_methods import addSettingPack, settingPackNames
from test_MainWindow import connectCalls, userDataDir  # noqa: F401  (fixtures)

packName = 'impala-ingestion'
#Names of the items that belong to the ingestion zones of one organization
packAssistants = ['Count by ingestion', 'Count by f_analisis', 'Show zones LZ', 'Show tables of zone']
packTemplates = ['Copy table', 'Create table', 'Duplicates validation', 'Group by ingestions', 'Ingestions',
                 'Ingestions bigint', 'Order by ingestions', 'Row number', 'Select from']
#Words of those conventions, absent from the generic items
organizationWords = ('ingestion', 'f_analisis', 'proceso', 'ZONE', 'zone')


def readYaml(path):
    with open(path, encoding='utf-8') as file:
        return yaml.safe_load(file)


def userFiles(folder, assistants: dict, templates: dict) -> dict:
    """The user's assistant and template files in `folder`, as the window loads them."""
    handlers = {}
    for fileName, items in (('config_assistant.yaml', assistants), ('config_templates.yaml', templates)):
        path = folder / fileName
        path.write_text(yaml.safe_dump(items, allow_unicode=True), encoding='utf-8')
        handlers[fileName] = YamlHandler(str(path))
    return handlers


#The distributed files
#---------------------
def testANewInstallationHasGenericItemsAndNoDefaultDsn(srcPath):
    settings = AppPaths(srcPath).settingsDir
    for fileName in ('config_assistant.yaml', 'config_templates.yaml'):
        for name, value in readYaml(settings / fileName).items():
            assert not any(word in f'{name} {value}' for word in organizationWords), name
    assert readYaml(settings / 'config_session.yaml')['prede_dsn'] == ''


def testThePackHoldsTheItemsOfTheIngestionZones(srcPath):
    packsDir = AppPaths(srcPath).settingPacksDir
    assert settingPackNames(packsDir) == [packName]
    assert list(readYaml(packsDir / packName / 'config_assistant.yaml')) == packAssistants
    assert list(readYaml(packsDir / packName / 'config_templates.yaml')) == packTemplates
    generic = readYaml(AppPaths(srcPath).settingsDir / 'config_assistant.yaml')
    assert not set(generic) & set(packAssistants)


def testWithoutThePacksFolderThereIsNoPack(tmp_path):
    assert settingPackNames(tmp_path / 'missing') == []


#Adding a pack
#-------------
def testAddingThePackAddsOnlyTheMissingItems(srcPath, tmp_path):
    handlers = userFiles(tmp_path, {'Count': 'SELECT 1', 'Count by ingestion': 'MY OWN'},
                         {'My template': 'SELECT 2'})

    added = addSettingPack(AppPaths(srcPath).settingPacksDir / packName, handlers)

    assert added == {'config_assistant.yaml': packAssistants[1:], 'config_templates.yaml': packTemplates}
    assistants = readYaml(tmp_path / 'config_assistant.yaml')
    assert assistants['Count by ingestion'] == 'MY OWN' and assistants['Count'] == 'SELECT 1'
    assert set(assistants) == {'Count', *packAssistants}
    assert set(readYaml(tmp_path / 'config_templates.yaml')) == {'My template', *packTemplates}


def testAddingThePackTwiceAddsNothing(srcPath, tmp_path):
    handlers = userFiles(tmp_path, {}, {})
    packDir = AppPaths(srcPath).settingPacksDir / packName
    addSettingPack(packDir, handlers)
    before = readYaml(tmp_path / 'config_assistant.yaml')

    assert addSettingPack(packDir, handlers) == {'config_assistant.yaml': [], 'config_templates.yaml': []}
    assert readYaml(tmp_path / 'config_assistant.yaml') == before


def testAPackThatIsNotADictionaryIsRejected(tmp_path):
    pack = tmp_path / 'broken'
    pack.mkdir()
    (pack / 'config_assistant.yaml').write_text('- a list\n', encoding='utf-8')
    handlers = userFiles(tmp_path, {'Count': 'SELECT 1'}, {})

    with pytest.raises(ValueError):
        addSettingPack(pack, handlers)
    assert readYaml(tmp_path / 'config_assistant.yaml') == {'Count': 'SELECT 1'}


#The menu of the real window
#---------------------------
@pytest.fixture
def window(qtbot, srcPath, userDataDir, connectCalls):
    built = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and built.asyncConnMan.isFinished(), timeout=5000)
    yield built
    built.close()


@pytest.fixture
def answers(monkeypatch):
    """The message boxes of the packs: their texts are recorded and they answer No."""
    shown = []

    def answer(box):
        shown.append(box.text())
        return QMessageBox.StandardButton.No
    monkeypatch.setattr(window_methods.QMessageBox, 'exec', answer)
    return shown


def testTheSqlMenuAddsThePackAndOffersARestart(window, userDataDir, answers, monkeypatch):
    restarts = []
    monkeypatch.setattr(window, 'restartApp', lambda: restarts.append(True))
    [action] = window.menuSettingPacks.actions()
    assert (action.text(), action.data()) == ('Impala — ingestion zones', packName)
    assert window.menuSettingPacks.menuAction() in window.menuSQL.actions()

    action.trigger()

    assert answers == [window.i18nNes('packs-msg', 'added').format(len(packAssistants), len(packTemplates))]
    assert restarts == []
    settings = userDataDir / 'Settings'
    assert set(packAssistants) <= set(readYaml(settings / 'config_assistant.yaml'))
    assert set(packTemplates) <= set(readYaml(settings / 'config_templates.yaml'))

    action.trigger()
    assert answers[-1] == window.i18nNes('packs-msg', 'nothing')


def testAFailedPackIsReportedAndChangesNothing(window, userDataDir, answers, tmp_path, monkeypatch):
    settings = userDataDir / 'Settings'
    before = readYaml(settings / 'config_assistant.yaml')
    brokenPacks = tmp_path / 'packs'
    shutil.copytree(window.paths.settingPacksDir, brokenPacks)
    (brokenPacks / packName / 'config_assistant.yaml').write_text('key: [unclosed', encoding='utf-8')
    monkeypatch.setattr(window.paths, 'settingPacksDir', brokenPacks)

    window.menuSettingPacks.actions()[0].trigger()

    assert answers == [window.i18nNes('packs-msg', 'failed')]
    assert readYaml(settings / 'config_assistant.yaml') == before


def testWithoutADsnTheStatusBarAsksForOne(qtbot, srcPath, userDataDir, connectCalls):
    session = YamlHandler(str(userDataDir / 'Settings' / 'config_session.yaml'))
    session.index['prede_dsn'] = ''
    assert session.save()

    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: window.asyncConnMan.isFinished() and window.lbl_status.text() != '', timeout=5000)
    qtbot.waitUntil(lambda: window.lbl_status.text() == window.i18nNes('status-bar', 'no-dsn'), timeout=5000)
    assert window.conn is None and connectCalls == []
    window.close()
