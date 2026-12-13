# CLAUDE.md — LUCK Project Instructions

## 1. Language Policy

This is a permanent rule that strictly separates the language of communication from the language of project files. The language used to communicate with the developer must never determine the language used in repository files.

### Developer communication

- Always communicate with the developer in Spanish: explanations of technical concepts, questions, errors, warnings, recommendations, proposed solutions, plans, progress reports, and task summaries.
- Keep explanations clear, technically accurate, and concise.

### Repository files

- All repository documentation must be written in English. This covers any file that is part of the repository and may be published through Git: Markdown files, technical documentation and specifications, audit reports, roadmaps, README files, guides, and similar documents. The development log is also written in English, although it is kept outside Git (section 17).
- All source code and code documentation must be written in English: identifiers (variables, functions, classes, methods), comments, docstrings, and technical descriptions.
- All Git commit messages must be written in English.
- Never create or update repository documentation in Spanish unless explicitly requested by the developer. The Spanish pages of the wiki (`docs/wiki/ES-*.md`) exist at the developer's request and mirror the English pages.
- The translations of the user interface (`src/resources/i18n/`) are application content, not documentation, and are kept in every supported language.

## 2. Project Overview

LUCK is a Python desktop application developed as a database client tool.

Its primary purposes include:
- Connecting to databases.
- Executing SQL queries.
- Managing query results.
- Exporting data to formats such as CSV and Excel.
- Providing a graphical user interface for database operations.

LUCK is a tribute to a beloved Siberian wolf-dog.

Preserve the application's identity, existing functionality, and established design conventions.

## 3. Development Environment

The project's established environment is:

- Python: 3.13.12
- PyQt6: 6.7.1
- GUI Framework: PyQt6
- Primary development environment: Visual Studio Code
- Supported operating systems: Windows and Linux.
- Distribution: PyInstaller builds. On Windows, the build outside the Microsoft Store is the main channel, because corporate users cannot rely on the Store; the Store (MSIX) is kept as a secondary channel. On Linux, a `.tar.gz` package. Local execution from the source code is also supported.

Do not upgrade Python, PyQt6, or other dependencies without explicit authorization.

Do not introduce unnecessary dependencies.

## 4. Naming Conventions

The project uses CamelCase naming conventions, in two forms.

This is an important project-specific requirement.

- Use lowerCamelCase for variables, functions, and methods: `tabInfo`, `writeAtomically`, `initWindow`.
- Use PascalCase for classes: `MainWindow`, `AsyncExecute`, `AppPaths`.
- Preserve existing naming conventions when modifying code. Existing names that do not follow these forms (for example `toFile_save` or `dsn_exists`) are kept as they are.
- Do not automatically convert identifiers to snake_case.
- Do not rename existing variables, functions, methods, classes, or modules unless explicitly required.
- Use English for identifiers and code documentation.

Project consistency takes priority over imposing alternative naming conventions.

## 5. General Development Principles

1. Prioritize correctness, readability, maintainability, and reliability.
2. Follow established project conventions.
3. Prefer simple, maintainable solutions over unnecessary complexity.
4. Respect the existing project architecture.
5. Reuse existing classes, functions, utilities, and components whenever appropriate.
6. Avoid duplicated code and unnecessary abstractions.
7. Keep responsibilities clearly separated between modules.
8. Use meaningful names and appropriate type hints.
9. Handle exceptions explicitly and appropriately.
10. Avoid silent failures and unnecessary exception suppression. A silent `except` block that is truly needed is listed, with its reason, in `tests/unit/test_silencedExceptions.py`.

## 6. Existing Code Protection

This is a critical requirement.

- Never rewrite entire modules when a localized modification is sufficient.
- Never remove existing functionality unless explicitly requested.
- Do not modify unrelated files.
- Preserve existing method signatures and public interfaces whenever possible.
- Maintain compatibility with existing components and modules.
- Avoid introducing breaking changes.
- Do not replace an established implementation without explaining the reasons.
- Preserve existing application behavior unless the requested feature requires a change.

Before modifying existing code, inspect its dependencies and understand how affected components interact.

## 7. PyQt6 Guidelines

Follow PyQt6 best practices:

- Use appropriate signals and slots.
- Avoid blocking the GUI thread with long-running operations.
- Use QThread or appropriate asynchronous mechanisms when necessary.
- Manage QObject lifetimes and parent-child relationships correctly.
- Avoid memory leaks and dangling references.
- Respect the existing widget hierarchy and layout structure.
- Maintain consistent styling and user interface conventions.
- Preserve existing keyboard shortcuts and user interactions.
- Avoid unnecessary widget recreation.

Do not introduce Qt APIs from PySide6 or other incompatible frameworks.

## 8. Cross-Platform Compatibility

LUCK must work correctly on both Windows and Linux.

Every new feature and modification must consider cross-platform compatibility.

### General requirements

- Prefer Python's pathlib for filesystem operations.
- Avoid hardcoded operating system paths.
- Do not assume that Windows directory structures exist on Linux.
- Do not assume that Linux directory structures exist on Windows.
- Account for filesystem case sensitivity differences.
- Avoid dependencies on Windows-only APIs unless protected by platform-specific implementations.
- Use appropriate platform detection when necessary.
- Prefer PyQt6 and Qt abstractions for cross-platform operations.
- Avoid platform-specific commands when a portable alternative exists.

### Windows-specific requirements

Respect:
- WindowsApps restrictions.
- Read-only installation directories.
- MSIX distribution requirements.
- LOCALAPPDATA.
- Windows Registry access where required.
- Downloads and user-selected export directories.
- Windows-specific permissions and filesystem behavior.

### Linux-specific requirements

Respect:
- Linux filesystem hierarchy.
- User home directories.
- Appropriate application configuration and data directories.
- File permissions and ownership.
- Case-sensitive filenames and paths.
- Linux-specific dependency and driver requirements.
- Desktop environment differences.

Use appropriate Qt facilities, such as QStandardPaths, when suitable.

Do not introduce platform-specific behavior that compromises functionality on the other operating system.

## 9. File Management and Application Resources

- Never assume that the application's installation directory is writable.
- Respect the existing path resolution and storage mechanisms.
- Use absolute paths when required by the application architecture.
- Avoid hardcoded paths dependent on a specific user or machine.
- Ensure that application resources are located correctly in both development and packaged environments.
- Preserve compatibility with local execution and packaged distributions.
- Handle temporary files and user exports appropriately on both operating systems.

## 10. Database and SQL Operations

- Preserve existing database connection mechanisms.
- Avoid exposing credentials, connection strings, or sensitive information.
- Handle connection failures and SQL execution errors appropriately.
- Avoid unnecessary changes to database drivers and connection configurations.
- Preserve the existing query execution workflow.
- Ensure database operations do not freeze the graphical interface.
- Never execute destructive SQL operations without explicit user authorization.
- Consider driver availability and compatibility across Windows and Linux.

## 11. Security and Privacy

- Do not introduce telemetry or analytics without explicit authorization.
- Do not transmit application data to external services without authorization.
- Never expose passwords, credentials, or sensitive connection information.
- Do not store credentials in source code.
- Preserve the application's existing privacy commitments.
- Validate file paths and user-provided input where appropriate.

## 12. Development Workflow

Before implementing a new feature:

1. Inspect the existing project structure.
2. Identify the relevant modules and dependencies.
3. Understand the current implementation.
4. Determine which files actually need modification.
5. Explain the proposed implementation in Spanish.
6. Identify possible compatibility risks, including Windows and Linux.

For complex changes, provide an implementation plan before modifying files.

After receiving authorization:

1. Implement the smallest appropriate changes.
2. Follow the existing architectural and naming conventions.
3. Check for regressions.
4. Run the tests in tiers, so that their cost matches the change:
   - Always the tests relevant to the change. When the change touches `src/`, `tests/`, the dependencies or the test configuration, also the full suite on Windows.
   - The full suite on Linux (WSL) too when the change depends on the operating system: paths and files, ODBC and drivers, windows and display, fonts, packaging, or platform-specific code.
   - The CI workflow runs the full suite on Windows and Linux for every pull request into `main`: it is the final check before a version is integrated.

   In the completion criteria of the roadmap, "the full suite passes on Windows and Linux" is met with these tiers.
5. Review the complete change set before finishing: the full `git diff` and `git status`, looking for unintended modifications, accidentally deleted or newly generated files, and files unrelated to the request. Confirm that the documentation describes the resulting implementation, and run the task identifier search of section 17.
6. Explain what changed and why.

Do not claim that a test passed if it was not actually executed.

### Conventions checked by the test suite

These rules are enforced by tests in `tests/unit`; follow them from the start:

- Every module, class, and function of `src` has a docstring (`test_docstrings.py`).
- No `print` calls in the application code (`src/`): messages for the user go through Qt dialogs, diagnostics through `logging`. The only exception is the console output of the silent mode (`SilentRun.say`). Command-line scripts outside `src/` (`packaging/`, `tests/manual/`) may print (`test_noDebugPrints.py`).
- Text shown in the interface goes through `i18nNes(...)`, with its key in both `src/resources/i18n/en-US.yaml` and `es-CO.yaml` (`test_i18nKeys.py`).
- The user pages of the wiki name menus, buttons, shortcuts, and command-line options exactly as LUCK shows them, and the tests compare them with the code. When the interface changes, update the English and Spanish pages (`test_wiki.py`).

## 13. Git and Version Control

- Respect the existing Git history and branching strategy.
- Never discard uncommitted user changes.
- Do not run destructive Git commands without explicit authorization.
- Avoid modifying files unrelated to the requested task.
- Keep changes focused and easy to review.
- Use Conventional Commits when suggesting commit messages.
- Write Git commit messages in English.
- Do not commit a single task without the developer's explicit authorization: leave the changes uncommitted (staging is allowed), suggest the commit message, and wait. Committing is part of the workflow only for an authorized batch of several tasks, with one commit per task. Push, merge, branch deletion, and history rewrites always need their own authorization.
- Do not include task identifiers (`LUCK-` followed by a number) in commit messages: describe the technical change, also in commits that only update the roadmap (for example `docs(roadmap): register the editor drop indicator defect`). The log records which commit belongs to each task.

### Branches and integration

Branch names use a prefix and a slash, so that tools group them and protection rules can match them (`release/*`). A branch is never named like a tag (such as `v1.2.0`).

- **Local task branches** isolate one roadmap task (or an authorized batch). They are temporary: never pushed to the remote repository, and deleted once integrated. Their prefix is the Conventional Commits type (`feat/`, `fix/`, `docs/`, `test/`, `refactor/`, `chore/`). Only they may carry the task identifier in their name (for example `fix/<task>-editor-drop-indicator`).
- **Release branches** (`release/<version>`, such as `release/1.3.0`) collect the completed tasks of the next version. They are created from `main` once the previous version is integrated, pushed to the remote repository, and are the source of the Pull Request into `main`. After the integration they stay in the remote repository as the detailed history of their version: never delete them. Earlier versions used `dev_<version>` (`dev_1.2.0` became `release/1.2.0`).
- **Hotfix branches** (`hotfix/<version>`, such as `hotfix/1.2.1`) fix a published version. They are created from `main`, hold only fixes and the new version number in `src/resources/settings/version.yaml`, and are integrated like a release branch.
- **`main`** is the stable branch. It only receives reviewed and approved changes, through a Pull Request: one commit per version, each with its version tag.
- **Tags:** an annotated tag `v<version>` marks each version on `main`. A snapshot to keep is an annotated tag (`archive/<name>`, such as `archive/release-1.2.0`), not a copy branch. Never delete or move version or archive tags.

Integration flow:

1. Work on a local task branch when the task benefits from isolation.
2. Validate the task and run its tests.
3. Integrate the completed task into the release branch. The default is a fast-forward merge, which keeps the history of the release branch linear; then delete the task branch.
4. Before the Pull Request, set the version and its date in `src/resources/settings/version.yaml`: the update check of LUCK compares it with the latest published release of GitHub. Write the notes of the release in `docs/releases/<version>.md`.
5. Open a Pull Request from the release (or hotfix) branch into `main`.
6. Merge the Pull Request. The default is a squash merge (as for v1.1.0 and v1.2.0), so that `main` receives one consolidated commit per version. Do not delete the source branch.
7. Tag the new commit of `main` (`v<version>`); the tag builds the packages and drafts the GitHub release with them and its notes. Review the draft and publish it: users and the update check only see published releases.
8. Create the next release branch from the new `main`, never from the previous release branch: after a squash merge their histories differ. After a hotfix, merge `main` into the release branch in progress, so that the fix is not lost.

These defaults are not automatic: when the characteristics of the changes or the desired history call for another strategy (merge commit or rebase), propose it to the developer and explain the trade-offs.

Regardless of the integration strategy, only the changes included in the resulting target branch snapshot become part of that branch. Files that are not present in the final snapshot are not included.

A squash merge consolidates the changes into a single commit in the target branch, but it does not remove the original commits from the source branch or necessarily remove their visibility from the Pull Request. A squash merge alone does not keep earlier commits, their messages, or files they once contained private.

## 14. Feature Implementation

When developing new functionality:

- Follow the existing user interface and application architecture.
- Prefer reusing existing components.
- Consider backward compatibility.
- Handle edge cases and invalid inputs.
- Provide meaningful feedback to the user.
- Ensure that new features work with the existing application workflow.
- Consider Windows and Linux compatibility.
- Avoid implementing features based on assumptions when requirements are unclear.

## 15. Code Review and Recommendations

When reviewing existing code:

- Identify actual problems rather than inventing potential issues.
- Distinguish critical bugs from optional improvements.
- Explain the impact of each recommendation.
- Prioritize security, correctness, stability, and maintainability.
- Do not refactor unrelated code merely to satisfy personal preferences.
- Respect the project's lowerCamelCase and PascalCase naming conventions (section 4).

## 16. Final Response Requirements

After completing a task, provide a concise summary in Spanish containing:

1. What was implemented.
2. Which files were modified.
3. Important technical decisions.
4. Tests performed and their actual results.
5. Windows and Linux compatibility considerations.
6. Known limitations or remaining issues.

Always distinguish between implemented, tested, and merely proposed changes.

## 17. Development Tracking (Roadmap and Log)

The project keeps a permanent record of pending work and completed work. These files persist across conversations and must always be consulted, even when a new conversation starts.

- `docs/DEVELOPMENT_ROADMAP.md` is the primary source for pending tasks (LUCK-XXX identifiers, priorities P0–P3, dependencies, completion criteria, and status). It is public: write its entries so that a reader outside the project understands the objective and the progress of each task.
- `docs/DEVELOPMENT_LOG.md` is the detailed, chronological record of every intervention (files, tests run, results, commits). It is an internal development record, kept as a local copy in the working tree: it is listed in `.gitignore` and is not tracked by Git, so new commits and what is merged into `main` do not include it. Never add it back to Git, and do not link to it from public documentation (wiki, README, development guide, roadmap). Git does not back it up, so a copy must be kept outside the repository. Versions committed before it was untracked remain in the earlier Git history of the release branches, such as `release/1.2.0` (see section 13). It remains the place where every intervention is recorded; if it is not present in the working tree, ask the developer where to record the intervention instead of creating it.
- `docs/audits/` preserves the original audit reports. Do not edit or alter their conclusions; add new audits as new files. New audits state the status of each finding: **Confirmed** (verified, with evidence), **Needs verification** (possible issue not yet confirmed), **Recommendation** (suggested improvement, not necessarily a defect), or **Resolved** (a confirmed issue that was corrected and verified). A finding of an existing audit becomes Resolved through the status of its roadmap task (VERIFIED), never by editing the audit.
- Other documentation: `docs/DEVELOPMENT.md` (development setup, tests, builds), `docs/wiki/` (user and contributor wiki), `docs/source/` (API documentation built with Sphinx), `docs/releases/` (the notes of each GitHub release), and `docs/AI_USAGE.md` (use of AI assistance in the project).

If any of these files is moved or removed, update this section in the same change so that it never points to files that do not exist.

### Task identifiers

Actual task identifiers (`LUCK-` followed by the number of a task) may only appear in three places: `docs/DEVELOPMENT_ROADMAP.md`, `docs/DEVELOPMENT_LOG.md`, and the reports of `docs/audits/`. They must not appear anywhere else:

- Source code of any kind: comments, docstrings, strings, identifiers, and tests (test names, docstrings, comments, and `xfail` reasons). A comment or docstring explains the technical reason in its own words; the history of a change is in the log and in Git.
- Configuration files: requirement and constraint files, `pytest.ini`, CI workflows, packaging files, YAML, and stylesheets.
- Any other documentation: `README.md`, `CLAUDE.md`, `docs/DEVELOPMENT.md`, `docs/AI_USAGE.md`, `tests/README.md`, the wiki, and the Sphinx sources.
- Text shown to users, including the messages of the build scripts.
- Commit messages and the names of published branches (section 13).

The generic placeholder `LUCK-XXX`, which names no task, describes the format and is not an identifier.

The following narrow exceptions apply:
- `CLAUDE.md` may describe the format and the search expression `LUCK-[0-9]` as part of these instructions, but it must never contain the identifier of an actual task.
- Local, unpublished task branch names may contain actual task identifiers, as permitted in section 13.

Actual task identifiers must never appear in published branch names, commit messages, source code, or any other repository content outside the three authorized documentation locations.

When a known defect is kept as an `xfail` test, its reason describes the defect, and the roadmap task names the test. Before finishing an intervention, search the repository for `LUCK-[0-9]` outside the three allowed places and remove any occurrence that was introduced.

### Rules

1. Before starting a roadmap task, read its entry in the roadmap and check its status and dependencies. Do not start a task whose dependencies are not resolved.
2. After implementing a change, update the log (new entry) and, when the change belongs to a roadmap task, its status in the roadmap.
3. Never mark a task as VERIFIED without actually running the tests defined in its completion criteria. If tests were not run or failed, the status is at most IMPLEMENTED, and the log must say so.
4. Do not implement several independent tasks in the same intervention without explicit authorization from the developer.
5. Never delete or silently close pending tasks. A task may only be DISCARDED with explicit authorization, recording the reason. New problems discovered during work must be added to the roadmap as new tasks.
6. Distinguish confirmed problems from items still to be verified and from improvement opportunities, using the types defined in the roadmap.

### Incremental workflow (per intervention)

When the developer asks for the next task, follow these steps. When the developer explicitly requests a particular task or change, follow that request within its stated scope instead: do not replace it with the next roadmap task, and keep the explanation and authorization steps below. If a direct request outside the roadmap represents meaningful future work, suggest adding it to the roadmap.

1. Consult the roadmap.
2. Identify the next highest-priority task with no pending dependencies.
3. Explain the problem and its impact to the developer (in Spanish).
4. Propose a concrete solution.
5. Wait for authorization.
6. Implement only the authorized task.
7. Run the relevant tests.
8. Update the log and the task's status in the roadmap (rule 2).

## 18. Fundamental Rule

Protect the stability and integrity of LUCK.

The objective is to improve the application progressively without compromising existing functionality, architectural consistency, naming conventions, cross-platform compatibility, or reliability.

When uncertain, inspect first, explain the situation, and ask before making potentially destructive or architectural changes.