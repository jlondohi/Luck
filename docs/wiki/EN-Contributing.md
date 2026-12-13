# Contributing

[Español](ES-Contribuir)

LUCK changes in small steps, each one recorded and tested. The rules below come from [CLAUDE.md](https://github.com/jlondohi/Luck/blob/main/CLAUDE.md), the project instructions, which apply to every contributor.

## Languages

- Code, comments, docstrings, commit messages and the documentation of the repository are written in English.
- The only exception is this wiki: each page also exists in Spanish (see [About this wiki](EN-About-this-wiki)).

## Code conventions

- Names in camelCase for variables, functions and methods, and PascalCase for classes, as in the existing code. Do not convert names to snake_case and do not rename existing ones.
- Keep changes local: do not rewrite a module when a small change is enough, and do not change unrelated files.
- Every change must work on Windows and on Linux: use `pathlib` and the paths of `AppPaths`, never write to the installation folder, and avoid commands of one system only.
- Do not block the interface thread: slow work goes to a worker (see [Architecture](EN-Architecture)).
- Handle errors explicitly, without silent failures, and never write credentials to the code or the logs.
- Do not add or upgrade dependencies without agreeing it first.

## Tasks: the roadmap and the log

- [docs/DEVELOPMENT_ROADMAP.md](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT_ROADMAP.md) lists every task as `LUCK-XXX`, with its type, its priority (P0 to P3), its dependencies, its completion criteria and its status: PENDING, IMPLEMENTED, VERIFIED or DISCARDED.
- The maintainer records each change, one entry per task, in an internal development log that is not published in `main`.
- `docs/audits/` keeps the original audit reports: do not edit them; a new audit is a new file.

To work on a task:

1. Read its entry in the roadmap and check that its dependencies are resolved.
2. Implement only that task. A new problem found on the way becomes a new task in the roadmap.
3. Run its tests: always the tests of the change; the full suite on Windows when the code or the tests change; and on Linux too when the change depends on the operating system (paths, ODBC, windows and display, fonts, packaging). The pull request into `main` runs the full suite on both systems.
4. Update its status in the roadmap; the maintainer adds its entry to the development log. A task is VERIFIED only when its completion criteria were actually run; until then it is IMPLEMENTED at most.

## Branches and commits

- `main` is the default branch, with one commit and one tag (`v1.2.0`) per version. Work is integrated in the release branch of the next version (such as `release/1.3.0`), and fixes of a published version in a hotfix branch (such as `hotfix/1.2.1`).
- Create a branch for each task from the release branch, such as `feat/<task>-short-name`, or `feat/batch-<first task>-<last task>` for a group of tasks with one commit per task.
- Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/): `feat(results): ...`, `fix(editor): ...`, `docs(wiki): ...`, `test(...)`, `refactor(...)`.
- Never rewrite published history and never discard changes that are not yours.

## Reporting a problem

Open an [issue](https://github.com/jlondohi/Luck/issues) with the steps to reproduce it, your system and the relevant part of the debug log. Never include real data or credentials.
