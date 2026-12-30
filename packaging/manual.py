# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the user manual of LUCK as PDF, from the pages of the wiki.

Usage, from the repository root and with the development environment active::

    python packaging/manual.py [--output FOLDER]

It joins the pages for users of ``docs/wiki``, in the order of ``pages.yaml``, in one file for each
language: ``Luck-<version>-manual-en.pdf`` and ``Luck-<version>-manual-es.pdf``, in ``dist`` by
default. The wiki stays as the only text: nothing is written here but the cover. The pages are read
and drawn by Qt, so nothing more has to be installed, and no window is shown.
"""
import argparse
import os
import re
import sys
from pathlib import Path

import yaml

repoDir = Path(__file__).resolve().parent.parent
wikiDir = repoDir / 'docs' / 'wiki'
resourcesDir = repoDir / 'src' / 'resources'
wikiAddress = 'https://github.com/jlondohi/Luck/wiki/'
#The texts of the cover, by language
coverTexts = {
    'en': ('User manual', 'Version {}', 'Contents', 'The wiki has the latest text of these pages:'),
    'es': ('Manual de usuario', 'Versión {}', 'Contenido', 'La wiki tiene el texto más reciente de estas páginas:')}
#Most width of a picture in the page, in pixels of the document
pictureWidth = 620
styleSheet = """
body { font-family: 'Noto Sans'; font-size: 10pt; color: #1e1e1e; }
h1 { font-size: 20pt; color: #14607a; } h2 { font-size: 15pt; color: #14607a; } h3 { font-size: 12pt; }
a { color: #14607a; text-decoration: none; } p, li { line-height: 130%; }
code { font-family: 'Cascadia Mono'; font-size: 9pt; } pre { font-family: 'Cascadia Mono'; font-size: 8pt; background-color: #f0f0f0; }
th { background-color: #dff1f7; } td, th { padding: 4px; }
"""


def readVersion() -> str:
    """Return the version of LUCK, from ``version.yaml``."""
    return yaml.safe_load((resourcesDir / 'settings' / 'version.yaml').read_text(encoding='utf-8'))['version']


def userPages(language: str) -> list[str]:
    """Return the names of the pages for users in `language` ('en' or 'es'), in the order of the wiki."""
    pages = yaml.safe_load((wikiDir / 'pages.yaml').read_text(encoding='utf-8'))['pages']
    return [page[language] for page in pages if page['audience'] == 'users']


def headingAnchor(heading: str) -> str:
    """Return the anchor that GitHub gives to a heading of a page."""
    return re.sub(r'[^\w\- ]', '', heading.replace('`', '').strip().lower()).replace(' ', '-')


def pageText(name: str, pages: list[str]) -> str:
    """
    Return the Markdown of the page `name` for the manual: without the links to the home page,
    its other language and its neighbors, and with its links to other pages of the manual inside it, and to the wiki for the rest.
    """
    text = (wikiDir / f'{name}.md').read_text(encoding='utf-8')
    text = re.sub(r'\A(# [^\n]*\n)\s*\[[^\n]*\]\(Home\)[^\n]*\n', r'\1', text)
    text = re.sub(r'\n+---\n+[^\n]*\]\(Home\)[^\n]*\n*\Z', '\n', text)

    def link(match):
        label, page, anchor = match.group(1), match.group(2) or name, match.group(3) or ''
        if page in pages:
            return f'[{label}](#{page}{"-" + anchor[1:] if anchor else ""})'
        return f'[{label}]({wikiAddress}{page}{anchor})'
    return re.sub(r'(?<!!)\[([^\]]+)\]\((E[NS]-[\w-]+)?(#[^)]*)?\)', link, text)


def pageHtml(name: str, pages: list[str]) -> str:
    """Return the page `name` as HTML, with an anchor in each heading."""
    from PyQt6.QtGui import QTextDocument

    document = QTextDocument()
    document.setMarkdown(pageText(name, pages))
    body = document.toHtml()
    body = body[body.index('<body'):body.index('</body>')]
    body = body[body.index('>') + 1:]
    headings = []

    def heading(match):
        level, content = match.group(1), match.group(2)
        title = re.sub(r'<[^>]+>', '', content)
        anchor = name if level == '1' else f'{name}-{headingAnchor(title)}'
        headings.append(anchor)
        return f'<h{level}><a name="{anchor}"></a>{title}</h{level}>'
    body = re.sub(r'<h([1-3])[^>]*>(.*?)</h\1>', heading, body, flags=re.S)
    body = body.replace('color:#0000ff', 'color:#14607a')
    #Qt writes the sizes and the families of the text; the ones of the manual are in its style
    body = re.sub(r"font-size:\s*[\w.]+;|font-family:\s*'(?!monospace)[^;]*;", '', body)
    return re.sub(r'<img src="([^"]+)"[^>]*/?>', lambda match: pictureTag(match.group(1)), body)


def pictureTag(source: str) -> str:
    """Return the tag of a picture of the wiki, no wider than the page."""
    from PyQt6.QtGui import QImageReader

    path = wikiDir / source
    size = QImageReader(str(path)).size()
    width = min(size.width(), pictureWidth)
    #With its height too: Qt would leave the room of the whole picture
    return f'<br/><img src="{path.as_uri()}" width="{width}" height="{round(size.height() * width / size.width())}"/>'


def manualHtml(language: str) -> str:
    """Return the whole manual in `language` as HTML: the cover, the contents and the pages."""
    title, version, contents, latest = coverTexts[language]
    pages = userPages(language)
    titles = [re.search(r'^# (.+)$', (wikiDir / f'{name}.md').read_text(encoding='utf-8'), re.M)[1] for name in pages]
    logo = (resourcesDir / 'images' / 'start.png').as_uri()
    parts = [f'<div align="center"><br/><br/><br/><img src="{logo}" width="260"/><h1>LUCK</h1><h2>{title}</h2>'
             f'<p>{version.format(readVersion())}</p><p>{latest}<br/><a href="{wikiAddress}">{wikiAddress}</a></p></div>',
             f'<h2 style="page-break-before: always;">{contents}</h2><ol>',
             *(f'<li><a href="#{name}">{text}</a></li>' for name, text in zip(pages, titles)), '</ol>']
    parts += [f'<div style="page-break-before: always;"></div>{pageHtml(name, pages)}' for name in pages]
    return f'<html><head><meta charset="utf-8"/></head><body>{"".join(parts)}</body></html>'


def writeManual(language: str, folder: Path) -> Path:
    """Write the manual in `language` to `folder` and return its path."""
    from PyQt6.QtCore import QMarginsF, QSizeF
    from PyQt6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

    path = folder / f'Luck-{readVersion()}-manual-{language}.pdf'
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(18, 16, 18, 16), QPageLayout.Unit.Millimeter)
    writer.setTitle(f'LUCK {readVersion()} - {coverTexts[language][0]}')
    document = QTextDocument()
    document.setDefaultStyleSheet(styleSheet)
    document.setHtml(manualHtml(language))
    document.setPageSize(QSizeF(writer.width(), writer.height()) * (96 / writer.logicalDpiX()))
    document.print(writer)
    return path


def main() -> int:
    """Write the manual in both languages."""
    parser = argparse.ArgumentParser(description='Write the user manual of LUCK as PDF, from the pages of the wiki.')
    parser.add_argument('--output', type=Path, default=repoDir / 'dist', help='Folder of the files (dist by default).')
    args = parser.parse_args()
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt6.QtGui import QFontDatabase
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv[:1])
    for font in (resourcesDir / 'fonts').rglob('*.ttf'):
        QFontDatabase.addApplicationFont(str(font))
    args.output.mkdir(parents=True, exist_ok=True)
    for language in coverTexts:
        path = writeManual(language, args.output)
        print(f'{path} ({path.stat().st_size / 2**20:.1f} MiB)')
    app.processEvents()
    return 0


if __name__ == '__main__':
    sys.exit(main())
