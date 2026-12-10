"""Continuous integration of LUCK (LUCK-104).

``.github/workflows/ci.yml`` runs on GitHub, so these tests read it and check what
can be checked here: when it runs, on which systems, with which Python, that the
packages are only built for version tags or by hand, that it uses no secret, and that
the files and options it names exist.
"""
import re
from pathlib import Path

import pytest
import yaml

repoDir = Path(__file__).resolve().parents[2]
workflowFile = repoDir / '.github' / 'workflows' / 'ci.yml'


@pytest.fixture(scope='module')
def workflowText():
    return workflowFile.read_text(encoding='utf-8')


@pytest.fixture(scope='module')
def workflow(workflowText):
    return yaml.safe_load(workflowText)


def triggersOf(workflow):
    #YAML 1.1 reads the key "on" as True
    return workflow.get('on', workflow.get(True))


def stepsRun(job):
    return '\n'.join(step.get('run', '') for step in job['steps'])


def testTheSuiteRunsForEveryPushAndPullRequest(workflow):
    triggers = triggersOf(workflow)

    assert triggers['push']['branches'] == ['**']
    assert 'pull_request' in triggers
    assert workflow['jobs']['tests'].get('if') is None


def testTheSuiteRunsOnWindowsAndLinux(workflow):
    systems = workflow['jobs']['tests']['strategy']['matrix']['os']

    assert any(system.startswith('windows') for system in systems)
    assert any(system.startswith('ubuntu') for system in systems)
    assert 'python -m pytest' in stepsRun(workflow['jobs']['tests'])


def testThePythonVersionIsTheOneOfTheProject(workflow):
    guide = (repoDir / 'docs' / 'DEVELOPMENT.md').read_text(encoding='utf-8')
    projectVersion = re.search(r'\*\*Python (\d+\.\d+\.\d+)\*\*', guide).group(1)

    assert workflow['env']['PYTHON_VERSION'] == projectVersion


def testThePackagesAreBuiltOnlyForAVersionTagOrByHand(workflow):
    packages = workflow['jobs']['packages']

    assert triggersOf(workflow)['push']['tags'] == ['v*']
    assert packages['if'] == "startsWith(github.ref, 'refs/tags/v') || github.event_name == 'workflow_dispatch'"
    assert packages['needs'] == 'tests'
    assert packages['strategy']['matrix']['os'] == workflow['jobs']['tests']['strategy']['matrix']['os']


def testThePackagesAreBuiltWithTheBuildScriptAndKept(workflow):
    packages = workflow['jobs']['packages']
    uploads = [step for step in packages['steps'] if step.get('uses', '').startswith('actions/upload-artifact@')]

    assert 'python packaging/build.py --smoke-test --package' in stepsRun(packages)
    assert {step['with']['path'] for step in uploads} == {'dist/Luck-*-linux-*.tar.gz', 'dist/Luck'}
    assert all(step['with']['if-no-files-found'] == 'error' for step in uploads)


def testTheBuildOptionsOfTheWorkflowExist(workflow):
    buildText = (repoDir / 'packaging' / 'build.py').read_text(encoding='utf-8')
    declared = set(re.findall(r"add_argument\([^)]*?'(--[a-z-]+)'", buildText, re.S))
    used = set(re.findall(r'packaging/build\.py((?: --[a-z-]+)*)', stepsRun(workflow['jobs']['packages'])))
    usedOptions = {option for options in used for option in options.split()}

    assert usedOptions and usedOptions <= declared


@pytest.mark.parametrize('job', ['tests', 'packages'])
def testTheRequirementFilesOfTheWorkflowExist(workflow, job):
    files = re.findall(r'pip install -r (\S+)', stepsRun(workflow['jobs'][job]))

    assert files
    assert all((repoDir / name).is_file() for name in files)


def testTheWorkflowUsesNoSecretAndOnlyReadsTheRepository(workflow, workflowText):
    assert 'secrets.' not in workflowText
    assert workflow['permissions'] == {'contents': 'read'}


def testEveryActionIsPinnedToACommit(workflowText):
    actions = re.findall(r'uses:\s*(\S+)', workflowText)

    assert actions
    assert all(re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', action) for action in actions)
