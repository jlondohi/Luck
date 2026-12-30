# SPDX-License-Identifier: GPL-3.0-or-later
"""
The checks of a settings file edited in LUCK, without Qt.

The five settings files that a user may edit in a settings tab (``settingsFiles``) are
checked before they are written: the YAML must parse, its top level must be a mapping, and
each file has its own shape (texts for the assistants and the templates, sections of
shortcuts, lists of words). Each problem names the line where it is, so the tab can show it.
The checks of a shortcut that need Qt (a valid key sequence, a key kept by the editor) are
given by the caller (``checkShortcut``).
"""
from dataclasses import dataclass

import yaml

#The files that can be edited in a settings tab, with the kind of their content
settingsFiles = {
    'config_assistant.yaml': 'texts',
    'config_templates.yaml': 'texts',
    'config_shortcut.yaml': 'shortcuts',
    'config_autocomplete_list.yaml': 'lists',
    'config_syntax_list.yaml': 'lists',
}
#The section of the shortcut file whose values are patterns (``Alt+{}``), not shortcuts
shortcutPatternSection = 'header'
#Buttons of the title bar shown one at a time (the light or the dark theme, the panels
##joined or apart), which share their shortcut
sharedShortcuts = (frozenset({'buttons.lighter', 'buttons.darker'}),
                   frozenset({'buttons.panelize', 'buttons.expand'}))
#Sections of the context menus of a part of the window, by that part: their keys only work
##while the part has the focus, so two parts may share a key; the keys of the other sections
##work in the whole window, and no part may repeat one of them
widgetShortcutParts = {'result-table': 'table', 'status-table': 'table', 'tree': 'tree',
                       'params': 'params'}


@dataclass(frozen=True)
class SettingsProblem:
    """
    A problem of a settings file.

    Attributes:
        line (int): The line where it is, counted from 1.
        problem (str): What is wrong: 'yaml' (it does not parse), 'empty', 'not-mapping',
            'repeated-key', 'missing-key', 'not-text', 'not-section', 'not-list', 'not-word',
            'repeated-shortcut', or a problem given by ``checkShortcut`` ('invalid-shortcut',
            'reserved-shortcut').
        detail (str): The key, the value or the message of the YAML parser.
    """
    line: int
    problem: str
    detail: str = ''


def nodeLine(node) -> int:
    """The line of a YAML node, counted from 1."""
    return node.start_mark.line + 1


def mappingItems(node, problems: list) -> list:
    """
    Return the (key, key node, value node) of a YAML mapping, adding a 'repeated-key'
    problem for each key written twice (the YAML parser keeps only the last one).
    """
    items, seen = [], set()
    for keyNode, valueNode in node.value:
        key = keyNode.value if isinstance(keyNode, yaml.ScalarNode) else str(keyNode.value)
        if key in seen:
            problems.append(SettingsProblem(nodeLine(keyNode), 'repeated-key', key))
        seen.add(key)
        items.append((key, keyNode, valueNode))
    return items


def isText(node) -> bool:
    """True when `node` is a text that is not empty (a YAML scalar that is not null)."""
    return (isinstance(node, yaml.ScalarNode) and node.tag == 'tag:yaml.org,2002:str'
            and node.value.strip() != '')


def isEmptyValue(node) -> bool:
    """True when `node` is an empty value: null or an empty text."""
    return isinstance(node, yaml.ScalarNode) and (node.tag == 'tag:yaml.org,2002:null' or node.value == '')


def checkTexts(items, problems: list):
    """Each value of the assistants and the templates is a text that is not empty."""
    for key, keyNode, valueNode in items:
        if not isText(valueNode):
            problems.append(SettingsProblem(nodeLine(valueNode), 'not-text', key))


def checkShortcuts(items, problems: list, checkShortcut=None):
    """
    Each section of the shortcut file is a mapping of texts or empty values; a shortcut is
    not given to two actions that work at the same time (except the buttons of
    ``sharedShortcuts``): two actions of the window, two of one part of the window
    (``widgetShortcutParts``), or one of the window and one of a part. Each one passes
    `checkShortcut` (the checks that need Qt).
    """
    #The actions of each shortcut, with the part where they work (None: the window)
    used = {}
    for section, keyNode, sectionNode in items:
        if isEmptyValue(sectionNode):
            continue
        if not isinstance(sectionNode, yaml.MappingNode):
            problems.append(SettingsProblem(nodeLine(sectionNode), 'not-section', section))
            continue
        for name, nameNode, valueNode in mappingItems(sectionNode, problems):
            if isEmptyValue(valueNode):
                continue
            if not isText(valueNode):
                problems.append(SettingsProblem(nodeLine(valueNode), 'not-text', f'{section}.{name}'))
                continue
            if section == shortcutPatternSection:
                continue
            value = valueNode.value.strip()
            if checkShortcut is not None:
                problem = checkShortcut(value)
                if problem:
                    problems.append(SettingsProblem(nodeLine(valueNode), problem, value))
                    continue
            normalized = value.replace(' ', '').lower()
            action = f'{section}.{name}'
            part = widgetShortcutParts.get(section)
            others = used.setdefault(normalized, [])
            other = next((otherAction for otherAction, otherPart in others
                          if (otherPart is None or part is None or otherPart == part)
                          and frozenset({otherAction, action}) not in sharedShortcuts), None)
            if other is not None:
                problems.append(SettingsProblem(nodeLine(valueNode), 'repeated-shortcut', f'{value} ({other})'))
            others.append((action, part))


def checkLists(items, problems: list):
    """Each value of the word lists is a list of texts (it may be empty)."""
    for key, keyNode, valueNode in items:
        if not isinstance(valueNode, yaml.SequenceNode):
            problems.append(SettingsProblem(nodeLine(valueNode), 'not-list', key))
            continue
        for itemNode in valueNode.value:
            if not isText(itemNode):
                problems.append(SettingsProblem(nodeLine(itemNode), 'not-word', key))


def checkSettingsText(fileName: str, text: str, requiredKeys=(), checkShortcut=None) -> list:
    """
    Check the text of the settings file `fileName` before it is written.

    Args:
        fileName (str): The name of the file, one of ``settingsFiles``.
        text (str): The text to check.
        requiredKeys (iterable): The keys of the top level that must be there (those of the
            distributed file, for the shortcuts and the word lists).
        checkShortcut (callable | None): Receives a shortcut and returns the problem of it
            ('' or None when it is valid); the checks that need Qt.

    Returns:
        list[SettingsProblem]: The problems, in the order of the lines; empty when the text
        can be written.
    """
    try:
        root = yaml.compose(text, Loader=yaml.SafeLoader)
        yaml.safe_load(text)
    except yaml.YAMLError as exc:
        mark = getattr(exc, 'problem_mark', None) or getattr(exc, 'context_mark', None)
        line = mark.line + 1 if mark is not None else 1
        detail = getattr(exc, 'problem', None) or str(exc)
        return [SettingsProblem(line, 'yaml', str(detail))]
    if root is None:
        return [SettingsProblem(1, 'empty')]
    if not isinstance(root, yaml.MappingNode):
        return [SettingsProblem(nodeLine(root), 'not-mapping')]
    problems = []
    items = mappingItems(root, problems)
    present = {key for key, _, _ in items}
    for key in requiredKeys:
        if key not in present:
            problems.append(SettingsProblem(1, 'missing-key', key))
    kind = settingsFiles.get(fileName)
    if kind == 'texts':
        checkTexts(items, problems)
    elif kind == 'shortcuts':
        checkShortcuts(items, problems, checkShortcut)
    elif kind == 'lists':
        checkLists(items, problems)
    return sorted(problems, key=lambda problem: problem.line)
