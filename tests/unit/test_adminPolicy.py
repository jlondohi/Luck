"""Debug log limits set by the user and by an administrator.

The size limit and the number of older files of the debug log were fixed in the code.
They are now read from ``config_app.yaml`` of the user and from the
administrator's policy file (``%ProgramData%\\Luck\\policy.yaml`` on Windows,
``/etc/luck/policy.yaml`` on Linux), whose ``locked`` values the user cannot change and
whose ``defaults`` are used when the user has not set a value. Invalid values are
skipped with a warning. The policy files here are temporary files; the real system
file is never read or written.
"""
import importlib
import logging
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from MyPackages import AdminPolicy as adminPolicyModule
from MyPackages.AdminPolicy import AdminPolicy, policyFilePath

megabyte = 1024 * 1024


@pytest.fixture
def Luck():
    """The Luck module, imported after conftest isolated the user folders."""
    return importlib.import_module('Luck')


@pytest.fixture
def writePolicy(tmp_path):
    def write(text):
        path = tmp_path / 'policy.yaml'
        path.write_text(textwrap.dedent(text), encoding='utf-8')
        return AdminPolicy(path)
    return write


def noPolicy(tmp_path):
    return AdminPolicy(tmp_path / 'missing' / 'policy.yaml')


#Location of the policy file
def testThePolicyFileIsInProgramDataOnWindows(monkeypatch):
    monkeypatch.setattr(adminPolicyModule.sys, 'platform', 'win32')
    monkeypatch.setenv('PROGRAMDATA', r'D:\SharedData')

    assert policyFilePath() == Path(r'D:\SharedData') / 'Luck' / 'policy.yaml'


def testThePolicyFileIsInEtcOnLinux(monkeypatch):
    monkeypatch.setattr(adminPolicyModule.sys, 'platform', 'linux')

    assert policyFilePath() == Path('/etc/luck/policy.yaml')


#Resolution of a value
def testWithoutPolicyNorUserValueTheBuiltInValueIsUsed(tmp_path):
    policy = noPolicy(tmp_path)

    assert policy.resolveInt('log-max-mb', None, 5, 1, 100) == (5, 'default')
    assert policy.warnings == []


def testTheUserValueIsUsed(tmp_path):
    policy = noPolicy(tmp_path)

    assert policy.resolveInt('log-max-mb', {'log-max-mb': 20}, 5, 1, 100) == (20, 'user')


def testTheAdministratorDefaultIsUsedWhenTheUserHasNoValue(writePolicy):
    policy = writePolicy('''
        defaults:
          log-max-mb: 10
    ''')

    assert policy.resolveInt('log-max-mb', {}, 5, 1, 100) == (10, 'administrator (default)')
    assert policy.resolveInt('log-max-mb', {'log-max-mb': None}, 5, 1, 100) == (10, 'administrator (default)')
    assert policy.resolveInt('log-max-mb', {'log-max-mb': 20}, 5, 1, 100) == (20, 'user')


def testALockedValueTakesPrecedenceOverTheUser(writePolicy):
    policy = writePolicy('''
        locked:
          log-max-mb: 2
        defaults:
          log-max-mb: 10
    ''')

    assert policy.resolveInt('log-max-mb', {'log-max-mb': 50}, 5, 1, 100) == (2, 'administrator (locked)')


@pytest.mark.parametrize('value', [0, 101, -3, 2.5, '10', True, [10]])
def testAnInvalidUserValueFallsBackWithAWarning(tmp_path, value):
    policy = noPolicy(tmp_path)

    assert policy.resolveInt('log-max-mb', {'log-max-mb': value}, 5, 1, 100) == (5, 'default')
    assert len(policy.warnings) == 1
    assert "'log-max-mb' (user)" in policy.warnings[0]


def testAnInvalidLockedValueIsSkippedAndTheNextSourceIsUsed(writePolicy):
    policy = writePolicy('''
        locked:
          log-max-mb: 1000
        defaults:
          log-max-mb: 10
    ''')

    assert policy.resolveInt('log-max-mb', {'log-max-mb': 20}, 5, 1, 100) == (20, 'user')
    assert policy.resolveInt('log-max-mb', {}, 5, 1, 100) == (10, 'administrator (default)')
    assert 'administrator (locked)' in policy.warnings[0]


#Values that are not whole numbers
@pytest.fixture
def typedPolicy(writePolicy):
    return writePolicy('''
        locked:
          ai-enabled: false
          ai-endpoints: [local]
        defaults:
          theme: dark
          export-formats: [csv, parquet]
    ''')


def testATrueOrFalseSettingFollowsTheSameOrder(typedPolicy, tmp_path):
    assert typedPolicy.resolveBool('ai-enabled', {'ai-enabled': True}, True) == (False, 'administrator (locked)')
    assert noPolicy(tmp_path).resolveBool('ai-enabled', {'ai-enabled': False}, True) == (False, 'user')
    assert noPolicy(tmp_path).resolveBool('ai-enabled', None, True) == (True, 'default')


@pytest.mark.parametrize('value', ['yes', 'true', 'on', 1, 0, [True]])
def testOnlyTrueOrFalseIsATrueOrFalseValue(tmp_path, value):
    policy = noPolicy(tmp_path)

    assert policy.resolveBool('ai-enabled', {'ai-enabled': value}, False) == (False, 'default')
    assert policy.warnings == [f"Invalid value {value!r} of 'ai-enabled' (user) is ignored: "
                               "true or false is expected"]


def testAChoiceSettingTakesOneOfItsValues(typedPolicy, tmp_path):
    choices = ('light', 'dark', 'system')
    assert typedPolicy.resolveChoice('theme', {}, 'light', choices) == ('dark', 'administrator (default)')
    assert typedPolicy.resolveChoice('theme', {'theme': 'system'}, 'light', choices) == ('system', 'user')

    policy = noPolicy(tmp_path)
    assert policy.resolveChoice('theme', {'theme': 'Dark'}, 'light', choices) == ('light', 'default')
    assert policy.warnings == ["Invalid value 'Dark' of 'theme' (user) is ignored: "
                               "one of light, dark, system is expected"]


def testAListSettingIsAListOfTexts(typedPolicy, tmp_path):
    assert typedPolicy.resolveList('ai-endpoints', {'ai-endpoints': ['cloud']}, []) == (['local'], 'administrator (locked)')
    assert typedPolicy.resolveList('export-formats', {}, ['csv']) == (['csv', 'parquet'], 'administrator (default)')
    #An empty list is a value: nothing allowed
    assert noPolicy(tmp_path).resolveList('ai-endpoints', {'ai-endpoints': []}, ['local']) == ([], 'user')


@pytest.mark.parametrize('value', ['csv', ['csv', 3], {'csv': 1}, ['xml']])
def testAnInvalidListFallsBackWithAWarning(tmp_path, value):
    policy = noPolicy(tmp_path)

    assert policy.resolveList('export-formats', {'export-formats': value}, ['csv'],
                              allowed=('csv', 'parquet', 'ndjson')) == (['csv'], 'default')
    assert policy.warnings == [f"Invalid value {value!r} of 'export-formats' (user) is ignored: "
                               "a list of csv, parquet, ndjson is expected"]


def testTheResolvedListIsACopy(typedPolicy):
    value, _ = typedPolicy.resolveList('ai-endpoints', {}, [])
    value.append('changed')

    assert typedPolicy.locked['ai-endpoints'] == ['local']


#Reading the policy file
def testAMissingPolicyIsNoPolicy(tmp_path):
    policy = noPolicy(tmp_path)

    assert (policy.locked, policy.defaults, policy.warnings) == ({}, {}, [])


def testAnEmptyPolicyIsNoPolicy(writePolicy):
    policy = writePolicy('')

    assert (policy.locked, policy.defaults, policy.warnings) == ({}, {}, [])


@pytest.mark.parametrize('text', ['locked: [unclosed', '- log-max-mb\n- 10\n'])
def testADamagedPolicyIsIgnoredWithAWarning(writePolicy, text):
    policy = writePolicy(text)

    assert (policy.locked, policy.defaults) == ({}, {})
    assert len(policy.warnings) == 1
    assert 'is ignored' in policy.warnings[0] or 'cannot be read' in policy.warnings[0]


def testAnUnknownOrWrongSectionIsIgnoredWithAWarning(writePolicy):
    policy = writePolicy('''
        lockd:
          log-max-mb: 2
        defaults: 10
        locked:
          log-backup-count: 4
    ''')

    assert policy.locked == {'log-backup-count': 4}
    assert policy.defaults == {}
    assert len(policy.warnings) == 2


#Limits of the debug log
def testTheLogLimitsDefaultToTheBuiltInValues(Luck, tmp_path):
    maxBytes, backupCount, description, problems = Luck.readLogLimits(noPolicy(tmp_path), None)

    assert (maxBytes, backupCount) == (5 * megabyte, 3)
    assert description == 'Debug log limits: 5 MB per file (default), 3 older files (default)'
    assert problems == []


def testTheLogLimitsComeFromTheUserAndTheAdministrator(Luck, writePolicy):
    policy = writePolicy('''
        locked:
          log-backup-count: 6
    ''')
    userSettings = {'log-max-mb': 12, 'log-backup-count': 2}

    maxBytes, backupCount, description, problems = Luck.readLogLimits(policy, userSettings)

    assert (maxBytes, backupCount) == (12 * megabyte, 6)
    assert description == ('Debug log limits: 12 MB per file (user), '
                           '6 older files (administrator (locked))')
    assert problems == []


def testNoOlderFilesIsRefusedBecauseTheLogWouldNeverRotate(Luck, tmp_path):
    maxBytes, backupCount, _, problems = Luck.readLogLimits(noPolicy(tmp_path), {'log-backup-count': 0})

    assert backupCount == 3
    assert len(problems) == 1


def testTheDistributedSettingsHoldTheBuiltInValues(Luck, srcPath):
    import yaml
    settings = yaml.safe_load((srcPath / 'resources' / 'settings' / 'config_app.yaml').read_text(encoding='utf-8'))

    assert settings['log-max-mb'] * megabyte == Luck.logMaxBytes
    assert settings['log-backup-count'] == Luck.logBackupCount


setupScript = textwrap.dedent('''
    import logging
    import Luck

    Luck.setupLogging()
    [handler] = logging.getLogger().handlers
    handler.flush()
    print(handler.maxBytes, handler.backupCount)
''')


def runSetupLogging(srcPath, isolatedUserDirs, configText):
    """Run setupLogging in a child process with the user's config_app.yaml given."""
    if sys.platform != 'win32' and policyFilePath().exists():
        pytest.skip('this machine has an administrator policy in /etc/luck')
    dataDir = isolatedUserDirs / ('LOCALAPPDATA' if sys.platform == 'win32' else 'XDG_DATA_HOME')
    settings = dataDir / 'Luck' / 'Settings'
    settings.mkdir(parents=True, exist_ok=True)
    (settings / 'config_app.yaml').write_text(configText, encoding='utf-8')
    #No administrator policy of this machine is read on Windows
    environment = dict(os.environ, PROGRAMDATA=str(isolatedUserDirs / 'ProgramData'))
    result = subprocess.run([sys.executable, '-c', setupScript], cwd=srcPath, env=environment,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    [logPath] = list(isolatedUserDirs.rglob('Luck-Debug.log'))
    return result.stdout.split(), logPath.read_text(encoding='utf-8')


def testSetupLoggingAppliesAndLogsTheUserLimits(srcPath, isolatedUserDirs):
    output, log = runSetupLogging(srcPath, isolatedUserDirs, 'log-max-mb: 8\nlog-backup-count: 2\n')

    assert output == [str(8 * megabyte), '2']
    assert ' - [INFO] - Debug log limits: 8 MB per file (user), 2 older files (user)' in log


def testSetupLoggingWithDamagedSettingsUsesTheBuiltInLimits(srcPath, isolatedUserDirs):
    output, log = runSetupLogging(srcPath, isolatedUserDirs, 'log-max-mb: [unclosed\n')

    assert output == [str(5 * megabyte), '3']
    assert ' - [WARNING] - The debug log limits of config_app.yaml cannot be read' in log
    assert 'Debug log limits: 5 MB per file (default), 3 older files (default)' in log
