# About this wiki

[Home](Home) · [Español](ES-Acerca-de-esta-wiki)

This wiki documents LUCK for its users and for the developers who work on it, in English and in Spanish.

## Where the pages live

The pages are written in the repository, in [`docs/wiki`](https://github.com/jlondohi/Luck/tree/main/docs/wiki), and reviewed and tested like the code. When a change of `docs/wiki` reaches the default branch, the workflow [`wiki.yml`](https://github.com/jlondohi/Luck/blob/main/.github/workflows/wiki.yml) copies the folder to this wiki. **Do not edit the pages on GitHub:** the next copy replaces them.

## Page names

The wiki has no folders, so each page name starts with its language: `EN-` for English and `ES-` for Spanish. Every page exists in both languages, and the line under its title links to the home page and to the other one. Its last line links to the previous and the next page. The file [`pages.yaml`](https://github.com/jlondohi/Luck/blob/main/docs/wiki/pages.yaml) lists each page with its two names and its audience (users or developers); it is not published.

- `Home.md` is the home page, in both languages.
- `_Sidebar.md` and `_Footer.md` are the sidebar and the footer of every page.
- `images/en/` and `images/es/` hold the screenshots of the user guide, with the interface in each language and the same file names. `tests/manual/wikiScreenshots.py` generates them again.

## Adding or changing a page

1. Write the page in both languages, as `EN-<Name>.md` and `ES-<Nombre>.md`, starting with its title.
2. Add it to `pages.yaml`, to `_Sidebar.md` and to `Home.md`, in its group.
3. Link other pages by their name without `.md`, as `[About this wiki](EN-About-this-wiki)`. Link files of the repository with their full address on GitHub, as `https://github.com/jlondohi/Luck/blob/main/README.md`: relative links to the repository do not work in a wiki.
4. Run `python tests/manual/wikiNavigation.py`, which writes the links under the title and at the end of every page.
5. Run the tests: `python -m pytest tests/unit/test_wiki.py`. They check that every page exists in both languages, that it is in the sidebar and the home page, and that its links lead to pages, images and files that exist.

## Languages

The repository is written in English, as its language policy requires. The Spanish pages of `docs/wiki` are the only exception, requested by the project owner, so that the users and developers who read Spanish have the whole wiki in their language. Keep both versions with the same content.

---

[← Adding a language or a style profile](EN-Adding-a-language-or-a-style-profile) · [Home](Home)
