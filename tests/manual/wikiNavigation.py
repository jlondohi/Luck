# SPDX-License-Identifier: GPL-3.0-or-later
"""The links that go from a page of the wiki to the home page and to its neighbors.

Every page has a line under its title, with the home page and its other language, and another one
at its end, with the previous page, the home page and the next one, in the order of the sidebar.
``test_wiki.py`` checks them. After adding a page or changing a title, write them again, from the
repository root::

    python tests/manual/wikiNavigation.py
"""
import re
import sys
from pathlib import Path

import yaml

wikiDir = Path(__file__).resolve().parents[2] / 'docs' / 'wiki'
homeNames = {'en': 'Home', 'es': 'Inicio'}
languageNames = {'en': 'English', 'es': 'Español'}


def readPages() -> list[dict]:
    """Return the pages of ``pages.yaml``, in the order of the sidebar."""
    return yaml.safe_load((wikiDir / 'pages.yaml').read_text(encoding='utf-8'))['pages']


def titleOf(name: str) -> str:
    """Return the title of the page `name`."""
    return re.search(r'^# (.+)$', (wikiDir / f'{name}.md').read_text(encoding='utf-8'), re.M)[1]


def topLine(page: dict, language: str) -> str:
    """Return the line under the title of `page` in `language` ('en' or 'es')."""
    other = 'es' if language == 'en' else 'en'
    return f'[{homeNames[language]}](Home) · [{languageNames[other]}]({page[other]})'


def endLine(page: dict, language: str, pages: list[dict]) -> str:
    """Return the last line of `page`: the first page has no previous one, and the last no next one."""
    place = pages.index(page)
    parts = []
    if place > 0:
        name = pages[place - 1][language]
        parts.append(f'[← {titleOf(name)}]({name})')
    parts.append(f'[{homeNames[language]}](Home)')
    if place + 1 < len(pages):
        name = pages[place + 1][language]
        parts.append(f'[{titleOf(name)} →]({name})')
    return ' · '.join(parts)


def withNavigation(text: str, page: dict, language: str, pages: list[dict]) -> str:
    """Return the `text` of `page` with both lines, written again when it already has them."""
    title, _, body = text.partition('\n')
    body = re.sub(r'\A\s*\[[^\n]*\n', '', body, count=1).strip('\n')
    body = re.sub(r'\n+---\n+[^\n]*\]\(Home\)[^\n]*\Z', '', body)
    return f'{title}\n\n{topLine(page, language)}\n\n{body}\n\n---\n\n{endLine(page, language, pages)}\n'


def main() -> int:
    """Write the lines of every page."""
    pages = readPages()
    for page in pages:
        for language in homeNames:
            path = wikiDir / f'{page[language]}.md'
            text = path.read_text(encoding='utf-8')
            new = withNavigation(text, page, language, pages)
            if new != text:
                path.write_text(new, encoding='utf-8', newline='\n')
                print(path.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
