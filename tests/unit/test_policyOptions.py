# SPDX-License-Identifier: GPL-3.0-or-later
"""The policy file with every setting: its form, its check, and the values that it proposes."""
import importlib

import pytest
import yaml

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.core.policyOptions import (checkPolicy, policyOptions, policyText, readPolicyContent, withProposals)


@pytest.fixture
def bundled(srcPath):
    return srcPath / 'resources' / 'admin' / 'policy.yaml'


def testTheDistributedFileIsTheOneOfThisVersion(bundled):
    """Write it again when a setting changes: docs/DEVELOPMENT.md says how."""
    assert bundled.read_text(encoding='utf-8') == policyText()


def testTheDistributedFileHasEverySettingAndChangesNothing(bundled):
    policy = AdminPolicy(bundled)

    assert list(yaml.safe_load(bundled.read_text(encoding='utf-8'))) == list(policyOptions)
    assert (policy.locked, policy.defaults, policy.warnings) == ({}, {}, [])


def testTheValuesOfTheFileAreTheOnesOfLuck(srcPath):
    """The ones distributed in config_app.yaml, so that a setting left as it was proposes nothing."""
    distributed = yaml.safe_load((srcPath / 'resources' / 'settings' / 'config_app.yaml').read_text(encoding='utf-8'))

    assert distributed.get('settings-pack') is None
    for name, option in policyOptions.items():
        assert option.isValid(option.default), name
        if name != 'settings-pack':
            assert distributed[name] == option.default, name


def testTheLimitsAreTheOnesOfTheCode():
    from MyPackages import ConnectionOptions
    from MyPackages.utils import execute_methods, schedule_methods, window_methods
    Luck = importlib.import_module('Luck')

    assert policyOptions['log-max-mb'].limits == Luck.logMaxMbRange
    assert policyOptions['log-backup-count'].limits == Luck.logBackupCountRange
    assert policyOptions['history-rows'].limits == execute_methods.historyRowsRange
    for module, name in ((ConnectionOptions, 'login-timeout'), (schedule_methods, 'schedule-max-attempts'),
                         (window_methods, 'update-check-days')):
        ranges = [value for key, value in vars(module).items() if key.endswith(('Range', 'Limits')) and isinstance(value, tuple)]
        assert policyOptions[name].limits in ranges, name


def testEverySettingThatAcceptsAPolicyIsInTheFile(srcPath):
    """A new setting of the policy must be added to the file."""
    import re
    text = (srcPath / 'resources' / 'settings' / 'config_app.yaml').read_text(encoding='utf-8')
    announced = {line.split(':')[0] for line in text.splitlines() if 'An administrator can set it' in line}

    assert announced | {'settings-pack'} == set(policyOptions)
    assert re.search('An administrator can set it', text)


@pytest.mark.parametrize('entry, locked, defaults', [
    ({'value': 30, 'user-can-change': False}, {'login-timeout': 30}, {}),
    ({'value': 30, 'user-can-change': True}, {}, {'login-timeout': 30}),
    ({'value': 30}, {}, {'login-timeout': 30}),
    ({'value': 0, 'user-can-change': True}, {}, {}),
    ({'value': 0, 'user-can-change': False}, {'login-timeout': 0}, {})])
def testEachSettingSaysItsValueAndWhetherTheUserCanChangeIt(entry, locked, defaults):
    content = readPolicyContent({'login-timeout': entry})

    assert (content.locked, content.defaults, content.problems) == (locked, defaults, [])


@pytest.mark.parametrize('data, words', [
    ({'login-timeout': 30}, "needs a line 'value:'"), ({'login-timeout': {'user-can-change': False}}, "needs a line 'value:'"),
    ({'login-timeout': {'value': 'many'}}, 'from 0 to 3600'), ({'login-timeout': {'value': True}}, 'from 0 to 3600'),
    ({'login-timeout': {'value': 30, 'user-can-change': 'maybe'}}, 'yes or no'),
    ({'login-timeout': {'value': 30, 'locked': True}}, "does not have 'locked'"),
    ({'login-timeouts': {'value': 30}}, "Unknown setting 'login-timeouts'"), ({'other': {'a': 1}}, "Unknown section 'other'"),
    ({'query-review-rules': {'value': ['other']}}, 'a list of'), ({'settings-pack': {'value': 'My Pack'}}, 'the id of a pack'),
    ({'schedule-enabled': {'value': 'false'}}, 'true or false'), ({'locked': {'log-max-mbs': 10}}, "Unknown setting 'log-max-mbs'")])
def testAWrongSettingIsToldAndTheOthersAreUsed(data, words):
    content = readPolicyContent({**data, 'history-rows': {'value': 500, 'user-can-change': False}})

    assert len(content.problems) == 1 and words in content.problems[0]
    assert content.locked['history-rows'] == 500


def testBothFormsCanBeInTheSameFile():
    content = readPolicyContent({'locked': {'log-max-mb': 10}, 'history-rows': {'value': 500}})

    assert (content.locked, content.defaults) == ({'log-max-mb': 10}, {'history-rows': 500})


def testTheCheckAlsoReadsTheValuesOfTheFormerSections():
    content = checkPolicy({'locked': {'log-max-mb': 1000, 'login-timeout': 30}})

    assert content.locked == {'login-timeout': 30} and 'from 1 to 100' in content.problems[0]
    assert checkPolicy(None).problems and checkPolicy(['a']).problems


@pytest.mark.parametrize('user, applied, expected', [
    (0, None, 30),          #As LUCK wrote it: the proposed value
    (60, None, 60),         #Chosen by the user
    (30, {'login-timeout': 30}, 45),   #Proposed before, and the administrator changed it
    (0, {'login-timeout': 30}, 0)])    #The user went back to the value of LUCK
def testAProposedValueReachesTheUserWhoDidNotChooseAnother(user, applied, expected):
    proposal = 45 if expected == 45 else 30
    settings = {'login-timeout': user, 'history-rows': 100}

    assert withProposals(settings, {'login-timeout': proposal, 'other': 1}, applied) == {**settings, 'login-timeout': expected}
    assert withProposals(None, {'login-timeout': 30}, None) is None


# --- The proposed values in the settings of the user, at each start --------------------------

@pytest.fixture
def start(monkeypatch, tmp_path, srcPath):
    """A start of LUCK that prepares the settings of the user, with a policy."""
    Luck = importlib.import_module('Luck')
    settings, system = tmp_path / 'Luck' / 'Settings', tmp_path / 'system'
    settings.mkdir(parents=True)
    system.mkdir()
    monkeypatch.setattr(Luck, 'settingsDir', settings)
    monkeypatch.setattr('MyPackages.AdminPolicy.policyFilePath', lambda: system / 'policy.yaml')

    def run(policy: dict | None = None, choose: dict | None = None) -> dict:
        file = settings / 'config_app.yaml'
        if choose:
            file.write_text(yaml.safe_dump({**yaml.safe_load(file.read_text(encoding='utf-8')), **choose}), encoding='utf-8')
        if policy is not None:
            (system / 'policy.yaml').write_text(yaml.safe_dump(policy), encoding='utf-8')
        fresh = {'config_app.yaml'} if not file.exists() else set()
        for item in (srcPath / 'resources' / 'settings').glob('*.yaml'):
            if not (settings / item.name).exists():
                (settings / item.name).write_bytes(item.read_bytes())
        Luck.syncSettingLayers(srcPath / 'resources' / 'settings', fresh, False)
        return yaml.safe_load(file.read_text(encoding='utf-8'))
    return run


@pytest.mark.parametrize('name, first, second, chosen', [
    ('login-timeout', 30, 45, 60), ('schedule-enabled', False, True, True), ('log-max-mb', 10, 20, 7),
    ('query-review-rules', ['select-star'], [], ['drop-or-truncate']), ('default-pack', False, True, True)])
def testAProposedValueFollowsTheAdministratorUntilTheUserChooses(start, name, first, second, chosen):
    original = start()[name]
    assert start({name: {'value': first}})[name] == first
    assert start()[name] == first
    assert start({name: {'value': second}})[name] == second
    assert start({})[name] == original

    start({name: {'value': first}})
    assert start(choose={name: chosen})[name] == chosen
    assert start({name: {'value': second}})[name] == chosen


def testTheDefaultPackCanBeProposedOff(start, tmp_path):
    words = lambda: (tmp_path / 'Luck' / 'Settings' / 'config_assistant.yaml').read_text(encoding='utf-8')
    start()
    assert 'Count by ingestion' in words()

    start({'default-pack': {'value': False}})

    assert 'Count by ingestion' not in words()


# --- The command line -------------------------------------------------------------------------

@pytest.mark.parametrize('text, code, words', [
    ('login-timeout: {value: 30, user-can-change: no}\nhistory-rows: {value: 500}', 0,
     ['The user cannot change:\n  login-timeout: 30', 'Proposed, the user can change:\n  history-rows: 500', 'LUCK can use the policy.']),
    (None, 0, ['The file changes nothing']),
    ('settings-pack: {value: acme}', 0, ["Note: the pack 'acme' is not in the folder"]),
    ('login-timeouts: {value: 30}', 2, ["Unknown setting 'login-timeouts'", 'would not use all']),
    ('locked: {log-max-mb: 1000}', 2, ['from 1 to 100']), ('a: [', 2, ['cannot be read']), ('', 2, ['The file has no settings'])])
def testTheCheckSaysWhatThePolicySets(capsys, tmp_path, text, code, words):
    from MyPackages import SilentRun
    file = tmp_path / 'policy.yaml'
    file.write_text(policyText() if text is None else text, encoding='utf-8')

    assert SilentRun.reportPolicyCheck(file) == code

    output = capsys.readouterr()
    for word in words:
        assert word in output.out + output.err
