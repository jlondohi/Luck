# CLAUDE.md — LUCK Project Instructions

## 1. Language Policy

This is a permanent rule that separates the language of communication from the language of project files.

- All communication with the developer must be in Spanish. This includes explanations of technical concepts, errors, warnings, proposed solutions, plans, and task summaries.
- All repository documentation must be written in English. This covers any file that is part of the repository and may be published through Git: Markdown files, technical documentation, audit reports, roadmaps, development logs, README files, guides, and similar documents.
- All source code and code documentation must be written in English: variable names, function names, class names, methods, comments, and docstrings.
- All Git commit messages must be written in English.
- Never create or update repository documentation in Spanish unless explicitly requested by the developer.
- Keep explanations clear, technically accurate, and concise.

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
- Windows distribution: Local execution and Microsoft Store (MSIX).

Do not upgrade Python, PyQt6, or other dependencies without explicit authorization.

Do not introduce unnecessary dependencies.

## 4. Naming Conventions

The project uses CamelCase naming conventions.

This is an important project-specific requirement.

- Use CamelCase for variable names, functions, methods, and identifiers, following the existing project conventions.
- Use PascalCase for class names.
- Preserve existing naming conventions when modifying code.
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
10. Avoid silent failures and unnecessary exception suppression.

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
4. Run relevant tests when available.
5. Review the modified files.
6. Explain what changed and why.

Do not claim that a test passed if it was not actually executed.

## 13. Git and Version Control

- Respect the existing Git history and branching strategy.
- Never discard uncommitted user changes.
- Do not run destructive Git commands without explicit authorization.
- Avoid modifying files unrelated to the requested task.
- Keep changes focused and easy to review.
- Use Conventional Commits when suggesting commit messages.
- Write Git commit messages in English.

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
- Respect the project's CamelCase naming convention.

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

- `docs/DEVELOPMENT_ROADMAP.md` is the primary source for pending tasks (LUCK-XXX identifiers, priorities P0–P3, dependencies, completion criteria, and status).
- `docs/DEVELOPMENT_LOG.md` is the official, chronological history of all modifications.
- `docs/audits/` preserves the original audit reports. Do not edit or alter their conclusions; add new audits as new files.

### Rules

1. Before starting a task, read its entry in the roadmap and check its status and dependencies. Do not start a task whose dependencies are not resolved.
2. After implementing a change, update both the roadmap (task status) and the log (new entry).
3. Never mark a task as VERIFIED without actually running the tests defined in its completion criteria. If tests were not run or failed, the status is at most IMPLEMENTED, and the log must say so.
4. Do not implement several independent tasks in the same intervention without explicit authorization from the developer.
5. Never delete or silently close pending tasks. A task may only be DISCARDED with explicit authorization, recording the reason. New problems discovered during work must be added to the roadmap as new tasks.
6. Distinguish confirmed problems from items still to be verified and from improvement opportunities, using the types defined in the roadmap.

### Incremental workflow (per intervention)

1. Consult the roadmap.
2. Identify the next highest-priority task with no pending dependencies.
3. Explain the problem and its impact to the developer (in Spanish).
4. Propose a concrete solution.
5. Wait for authorization.
6. Implement only the authorized task.
7. Run the relevant tests.
8. Update the roadmap and the log.

## 18. Fundamental Rule

Protect the stability and integrity of LUCK.

The objective is to improve the application progressively without compromising existing functionality, architectural consistency, naming conventions, cross-platform compatibility, or reliability.

When uncertain, inspect first, explain the situation, and ask before making potentially destructive or architectural changes.

## 19. Language Policy

A strict separation between communication language and repository language is required.

### Developer Communication
- Always communicate with the developer in Spanish.
- All explanations, questions, recommendations, warnings, and progress reports must be in Spanish.

### Repository Documentation
- All documentation committed to the repository must be written in English.
- This includes Markdown files, audit reports, development roadmaps, development logs, technical specifications, README files, and guides.
- All source code, comments, docstrings, identifiers, and technical descriptions must be written in English.
- All Git commit messages must be written in English.
- Never create or update repository documentation in Spanish unless explicitly requested by the developer.

### Important
The language used to communicate with the developer must never determine the language used in repository files.

Always explain changes in Spanish while creating and maintaining project documentation in English.