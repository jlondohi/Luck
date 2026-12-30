# SPDX-License-Identifier: GPL-3.0-or-later
"""Continuous integration of LUCK.

``.github/workflows/ci.yml`` runs on GitHub, so these tests read it and check what
can be checked here: when it runs (only for main), on which systems, with which Python, that the
packages are only built for version tags or by hand, that only a version tag drafts a
release, that it uses no secret, and that the files and options it names exist.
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


def testTheSuiteRunsOnlyForMainOrByHand(workflow):
    #A pull request into main and the commit merged into it; pushes to the release and
    ##hotfix branches do not run it, and a manual run can choose any branch
    triggers = triggersOf(workflow)

    assert triggers['push']['branches'] == ['main']
    assert triggers['pull_request']['branches'] == ['main']
    assert 'workflow_dispatch' in triggers
    assert set(triggers) == {'push', 'pull_request', 'workflow_dispatch'}
    assert workflow['jobs']['tests'].get('if') is None


def testTheSuiteRunsOnWindowsAndLinux(workflow):
    systems = workflow['jobs']['tests']['strategy']['matrix']['os']

    assert any(system.startswith('windows') for system in systems)
    assert any(system.startswith('ubuntu') for system in systems)
    assert '-m pytest' in stepsRun(workflow['jobs']['tests'])


def testTheSuiteRunsUnderCoverageAndKeepsTheReport(workflow):
    tests = workflow['jobs']['tests']
    uploads = [step['with'] for step in tests['steps']
               if step.get('uses', '').startswith('actions/upload-artifact@')]

    assert 'python -m coverage run -m pytest' in stepsRun(tests)
    assert 'python -m coverage html' in stepsRun(tests)
    assert uploads == [{'name': 'coverage-${{ runner.os }}', 'path': 'htmlcov',
                        'if-no-files-found': 'error'}]


def testThePythonVersionIsTheOneOfTheProject(workflow):
    guide = (repoDir / 'docs' / 'DEVELOPMENT.md').read_text(encoding='utf-8')
    projectVersion = re.search(r'\*\*Python (\d+\.\d+\.\d+)\*\*', guide).group(1)

    assert workflow['env']['PYTHON_VERSION'] == projectVersion


def testThePackagesAreBuiltOnlyForAVersionTagOrByHand(workflow):
    packages = workflow['jobs']['packages']

    assert triggersOf(workflow)['push']['tags'] == ['v*']
    assert packages['if'] == (
        "(startsWith(github.ref, 'refs/tags/v') && github.repository == 'jlondohi/Luck')"
        " || github.event_name == 'workflow_dispatch'")
    assert packages['needs'] == 'tests'
    assert packages['strategy']['matrix']['os'] == workflow['jobs']['tests']['strategy']['matrix']['os']


def testThePackagesAreBuiltWithTheBuildScriptAndKept(workflow):
    packages = workflow['jobs']['packages']
    uploads = [step for step in packages['steps'] if step.get('uses', '').startswith('actions/upload-artifact@')]

    assert 'python packaging/build.py --smoke-test --package' in stepsRun(packages)
    assert {step['with']['path'] for step in uploads} == {'dist/Luck-*-linux-*.tar.gz', 'dist/Luck-*-manual-*.pdf', 'dist/Luck'}
    assert all(step['with']['if-no-files-found'] == 'error' for step in uploads)


def testTheBuildOptionsOfTheWorkflowExist(workflow):
    buildText = (repoDir / 'packaging' / 'build.py').read_text(encoding='utf-8')
    declared = set(re.findall(r"add_argument\([^)]*?'(--[a-z-]+)'", buildText, re.S))
    used = set(re.findall(r'packaging/build\.py((?: --[a-z-]+)*)', stepsRun(workflow['jobs']['packages'])))
    usedOptions = {option for options in used for option in options.split()}

    assert usedOptions and usedOptions <= declared


@pytest.mark.parametrize('job', ['tests', 'realdb', 'packages'])
def testTheRequirementFilesOfTheWorkflowExist(workflow, job):
    files = re.findall(r'pip install -r (\S+)', stepsRun(workflow['jobs'][job]))

    assert files
    assert all((repoDir / name).is_file() for name in files)


def testTheWorkflowUsesNoSecretAndOnlyTheReleaseWrites(workflow, workflowText):
    assert 'secrets.' not in workflowText
    assert workflow['permissions'] == {'contents': 'read'}
    assert {name: job.get('permissions') for name, job in workflow['jobs'].items()} == {
        'tests': None, 'realdb': None, 'packages': None, 'release': {'contents': 'write'}}


def testTheRealDatabaseTestsRunOnLinuxAndMayNotBeSkipped(workflow):
    realdb = workflow['jobs']['realdb']
    [step] = [step for step in realdb['steps'] if step.get('name') == 'Real ODBC tests']

    assert realdb['runs-on'].startswith('ubuntu')
    assert realdb.get('if') is None
    assert 'libsqliteodbc' in stepsRun(realdb)
    assert step['env'] == {'LUCK_REALDB_DSN': 'luck_realdb', 'LUCK_REALDB_REQUIRED': '1'}
    assert '[luck_realdb]' in step['run'] and 'Driver = SQLite3' in step['run']
    assert 'python -m pytest -q -m realdb' in step['run']


def testOnlyAVersionTagDraftsAReleaseAfterThePackages(workflow):
    release = workflow['jobs']['release']
    commands = stepsRun(release)

    assert release['if'] == "startsWith(github.ref, 'refs/tags/v') && github.repository == 'jlondohi/Luck'"
    assert release['needs'] == 'packages'
    assert 'gh release create "$GITHUB_REF_NAME" --draft' in commands
    assert release['steps'][-1]['env'] == {'GH_TOKEN': '${{ github.token }}'}


def testTheReleaseAttachesThePackagesOfTheRun(workflow):
    uploads = [step['with']['name'] for step in workflow['jobs']['packages']['steps']
               if step.get('uses', '').startswith('actions/upload-artifact@')]
    commands = stepsRun(workflow['jobs']['release'])

    assert any(step.get('uses', '').startswith('actions/download-artifact@')
               for step in workflow['jobs']['release']['steps'])
    assert sorted(uploads) == ['Luck-linux-x86_64', 'Luck-manual', 'Luck-windows-x64-unsigned']
    assert all(name in commands for name in uploads)
    assert 'src/resources/settings/version.yaml' in commands
    assert 'SHA256SUMS.txt' in commands


@pytest.mark.parametrize('name', ['bug.yml', 'idea.yml'])
def testTheFormsOfTheIssuesAreValidAndWarnOfPrivateData(name):
    form = yaml.safe_load((repoDir / '.github' / 'ISSUE_TEMPLATE' / name).read_text(encoding='utf-8'))

    assert {'name', 'description', 'labels', 'body'} == set(form)
    assert 'Never include real data' in form['body'][0]['attributes']['value']
    fields = [entry for entry in form['body'] if entry['type'] != 'markdown']
    assert len({entry['id'] for entry in fields}) == len(fields) and any(entry.get('validations') for entry in fields)


def testTheReleaseNotesOfTheVersionExist():
    versionData = yaml.safe_load((repoDir / 'src' / 'resources' / 'settings' / 'version.yaml').read_text(encoding='utf-8'))
    notes = repoDir / 'docs' / 'releases' / f"{versionData['version']}.md"

    assert notes.is_file()
    assert notes.read_text(encoding='utf-8').startswith(f"## LUCK {versionData['version']}")


def testEveryActionIsPinnedToACommit(workflowText):
    actions = re.findall(r'uses:\s*(\S+)', workflowText)

    assert actions
    assert all(re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', action) for action in actions)
