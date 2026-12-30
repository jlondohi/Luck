# SPDX-License-Identifier: GPL-3.0-or-later
"""
The settings that an administrator can set for every user of a computer, and the file that holds
them (``policy.yaml``), without Qt.

LUCK is distributed with the whole file (``admin/policy.yaml``, written by ``policyText``): each
setting has its value and says whether the user can change it. As it comes, it changes nothing:
the administrator changes the ones that they need and gives the file to every computer. A setting
that they leave as it was follows the value of each version of LUCK. ``--check-policy`` checks it.

The sections ``locked`` and ``defaults`` of the first versions are still read.
"""
from dataclasses import dataclass, field

from MyPackages.core.queryReview import defaultReviewRules, reviewRules
from MyPackages.core.settingPacks import isValidIdentifier

policyFileName = 'policy.yaml'
lockedSection, defaultsSection = policySections = ('locked', 'defaults')
valueKey, changeKey = 'value', 'user-can-change'


@dataclass(frozen=True)
class PolicyOption:
    """
    A setting that an administrator can set.

    Attributes:
        default: The value of LUCK.
        comment (str): What it does, for the file.
        limits (tuple | None): The smallest and the largest number.
        items (tuple | None): The texts that a list can have.
    """
    default: object
    comment: str
    limits: tuple | None = None
    items: tuple | None = None

    def isValid(self, value) -> bool:
        """Return whether LUCK can use `value`."""
        if isinstance(self.default, bool):
            return isinstance(value, bool)
        if self.limits is not None:
            #bool is a subclass of int
            return (isinstance(value, int) and not isinstance(value, bool)
                    and self.limits[0] <= value <= self.limits[1])
        if self.items is not None:
            return isinstance(value, list) and all(isinstance(item, str) and item in self.items for item in value)
        return isinstance(value, str) and (value == '' or isValidIdentifier(value))

    def expected(self) -> str:
        """Return what a valid value is, in words."""
        if isinstance(self.default, bool):
            return 'true or false'
        if self.limits is not None:
            return f'a whole number from {self.limits[0]} to {self.limits[1]}'
        if self.items is not None:
            return 'a list of ' + ', '.join(self.items)
        return "the id of a pack, or '' for none"


#Every setting of the policy, by groups and in the order of the file
policyGroups = {
    'The organization': {
        'settings-pack': PolicyOption('', "Pack of the organization, or of the area: its id. Its folder goes in 'packs', next to this file"),
        'default-pack': PolicyOption(True, 'Use the assistants, templates and words of LUCK for tables with ingestion dates')},
    'The queries': {
        'query-review-rules': PolicyOption(list(defaultReviewRules), 'Rules checked before a query runs', items=tuple(reviewRules)),
        'query-review-confirm': PolicyOption(True, 'Ask before running a query with a finding of the review'),
        'login-timeout': PolicyOption(0, 'Seconds that a connection waits for the data source; 0 is without a limit of LUCK', limits=(0, 3600)),
        'history-rows': PolicyOption(100, 'Rows kept in the history of queries', limits=(1, 10000))},
    'The scheduled runs': {
        'schedule-enabled': PolicyOption(True, 'Allow scheduling the run of a query'),
        'schedule-max-attempts': PolicyOption(3, 'Most attempts of a scheduled run that fails', limits=(1, 10))},
    'The application': {
        'update-check-days': PolicyOption(0, 'Days between two checks for a new version at start; 0 turns them off', limits=(0, 365)),
        'single-instance': PolicyOption(True, 'One window of LUCK for each user: the files opened later go to it'),
        'keep-awake-enabled': PolicyOption(True, 'Offer to keep the computer awake while LUCK is open'),
        'moon-chase-enabled': PolicyOption(True, 'Offer the animation of Luck while the computer is kept awake')},
    'The debug log': {
        'log-max-mb': PolicyOption(5, 'Size in MB at which the log starts a new file', limits=(1, 100)),
        'log-backup-count': PolicyOption(3, 'Older files of the log that are kept', limits=(1, 20))}}
policyOptions = {name: option for group in policyGroups.values() for name, option in group.items()}

fileHeader = """#Settings of LUCK for every user of a computer.
#
#As it comes, this file changes nothing. To set something, change its line:
#  - value: the value for every user.
#  - user-can-change: yes, the user can choose another value; no, they cannot.
#
#Check the file, and see what it sets:
#  Luck-cli.exe --check-policy policy.yaml     (Windows)
#  ./Luck --check-policy policy.yaml           (Linux)
#
#Then copy it to each computer, where only administrators can write. LUCK reads it when it starts:
#  C:\\\\ProgramData\\\\Luck\\\\policy.yaml              (Windows)
#  /etc/luck/policy.yaml                       (Linux)
#
#Guide: https://github.com/jlondohi/Luck/wiki/EN-Administrator-guide
""".replace('\\\\', '\\')


@dataclass
class PolicyContent:
    """
    What a policy file sets.

    Attributes:
        locked (dict): Values that the user cannot change.
        defaults (dict): Values proposed: the user can choose another one.
        problems (list[str]): What is wrong. LUCK uses the rest of the file.
    """
    locked: dict = field(default_factory=dict)
    defaults: dict = field(default_factory=dict)
    problems: list = field(default_factory=list)


def valueText(value) -> str:
    """Return `value` as it is written in the file."""
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, list):
        return '[' + ', '.join(value) + ']'
    return "''" if value == '' else str(value)


def policyText() -> str:
    """Return the whole policy file, with every setting and the value of LUCK."""
    lines = [fileHeader]
    for group, options in policyGroups.items():
        lines.append(f'\n#--- {group} ---\n')
        for name, option in options.items():
            lines.append(f'\n#{option.comment}.\n#Value: {option.expected()}.\n{name}:\n'
                         f'  {valueKey}: {valueText(option.default)}\n  {changeKey}: yes\n')
    return ''.join(lines)


def readPolicyContent(data: dict) -> PolicyContent:
    """
    Read the content of a policy file, in the form of each setting or in the sections ``locked``
    and ``defaults``. A wrong setting is left out and told; the others are used.

    Args:
        data (dict): The content of the file.
    """
    content = PolicyContent()
    for name in policySections:
        section = data.get(name)
        if section is None:
            continue
        if not isinstance(section, dict):
            content.problems.append(f"The section '{name}' of the administrator's policy is ignored: it is not a dictionary")
            continue
        #The values of these sections are checked when they are used
        getattr(content, name).update(section)
        content.problems += [f"Unknown setting '{key}' in the administrator's policy is ignored"
                             for key in section if key not in policyOptions]
    for name, entry in data.items():
        if name in policySections:
            continue
        if name not in policyOptions:
            kind = 'setting' if isinstance(entry, dict) and valueKey in entry else 'section'
            content.problems.append(f"Unknown {kind} '{name}' in the administrator's policy is ignored")
            continue
        problem = entryProblem(policyOptions[name], entry)
        if problem:
            content.problems.append(f"The setting '{name}' of the administrator's policy is ignored: {problem}")
        elif not entry.get(changeKey, True):
            content.locked[name] = entry[valueKey]
        elif entry[valueKey] != policyOptions[name].default:
            #The value of LUCK proposes nothing, so that it follows the one of each version
            content.defaults[name] = entry[valueKey]
    return content


def entryProblem(option: PolicyOption, entry) -> str:
    """Return what is wrong in the `entry` of a setting ('' when nothing is)."""
    if not isinstance(entry, dict) or valueKey not in entry:
        return f"it needs a line '{valueKey}:' and another '{changeKey}:'"
    unknown = [str(key) for key in entry if key not in (valueKey, changeKey)]
    if unknown:
        return f"it does not have '{unknown[0]}', only '{valueKey}' and '{changeKey}'"
    if not isinstance(entry.get(changeKey, True), bool):
        return f"'{changeKey}' is yes or no, not {entry[changeKey]!r}"
    if not option.isValid(entry[valueKey]):
        return f'{entry[valueKey]!r} is not valid: {option.expected()} is expected'
    return ''


def withProposals(userSettings: dict | None, proposals: dict, applied: dict | None) -> dict | None:
    """
    Return the settings of the user with the values that the administrator proposes, where the
    user did not choose another one. LUCK writes every setting in the file of the user, so what
    tells a choice is that it is not the value that LUCK gave.

    Args:
        userSettings (dict | None): The ``config_app.yaml`` of the user, which is not changed.
        proposals (dict): The proposed values (``AdminPolicy.defaults``).
        applied (dict | None): The values given the last time (``inherited.yaml``).
    """
    if not isinstance(userSettings, dict):
        return userSettings
    result = dict(userSettings)
    for name, value in proposals.items():
        option = policyOptions.get(name)
        if option is not None and name in result and option.isValid(value) \
                and result[name] == (applied or {}).get(name, option.default):
            result[name] = value
    return result


def checkPolicy(data) -> PolicyContent:
    """
    Check the content of a policy file before it is distributed (``--check-policy``): also the
    values of the sections ``locked`` and ``defaults``.
    """
    if not isinstance(data, dict):
        return PolicyContent(problems=['The file has no settings'])
    content = readPolicyContent(data)
    for values in (content.locked, content.defaults):
        for name in list(values):
            option = policyOptions.get(name)
            if option is None:
                del values[name]
            elif not option.isValid(values[name]):
                content.problems.append(f"The setting '{name}' of the administrator's policy is ignored: "
                                        f'{values[name]!r} is not valid: {option.expected()} is expected')
                del values[name]
    return content
