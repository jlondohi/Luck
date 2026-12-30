# Contributing

[Home](Home) · [Español](ES-Contribuir)

LUCK changes in small steps, each one tested. The rules below apply to every contributor.

## Languages

- Code, comments, docstrings, commit messages and the documentation of the repository are written in English.
- The only exception is this wiki: each page also exists in Spanish (see [About this wiki](EN-About-this-wiki)).

## Code conventions

- Names in camelCase for variables, functions and methods, and PascalCase for classes, as in the existing code. Do not convert names to snake_case and do not rename existing ones.
- Every Python file starts with the line of its license: `# SPDX-License-Identifier: GPL-3.0-or-later`.
- Keep changes local: do not rewrite a module when a small change is enough, and do not change unrelated files.
- Every change must work on Windows and on Linux: use `pathlib` and the paths of `AppPaths`, never write to the installation folder, and avoid commands of one system only.
- Do not block the interface thread: slow work goes to a worker (see [Architecture](EN-Architecture)).
- Handle errors explicitly, without silent failures, and never write credentials to the code or the logs.
- Do not add or upgrade dependencies without agreeing it first.

## Proposing a change

1. Open an [issue](https://github.com/jlondohi/Luck/issues) first, to agree on what will change and why.
2. Change only that. A new problem found on the way goes to its own issue.
3. Add or adapt its tests and run them: always the tests of the change, and on Linux too when it depends on the operating system (paths, ODBC, windows and display, fonts, packaging). The pull request runs the full suite on both systems.
4. An accepted pull request is closed, not merged: its commits join the next version, whose commit and notes name you.

## Branches and commits

- `main` has one commit and one tag (`v1.2.0`) per version. The next version is prepared apart and published when it is finished.
- Create a branch for each change from `main`, such as `feat/short-name`, and open a pull request.
- Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/): `feat(results): ...`, `fix(editor): ...`, `docs(wiki): ...`, `test(...)`, `refactor(...)`.
- Never rewrite published history and never discard changes that are not yours.

## Reporting a problem

Open an [issue](https://github.com/jlondohi/Luck/issues) with the steps to reproduce it, your system and the relevant part of the debug log. Never include real data or credentials.

---

[← Development setup and tests](EN-Development-setup-and-tests) · [Home](Home) · [Adding a language or a style profile →](EN-Adding-a-language-or-a-style-profile)
