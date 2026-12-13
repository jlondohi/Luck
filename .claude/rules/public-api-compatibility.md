---
paths:
  - "src/**/*.py"
---

# Public API and Identifier Compatibility

The root `CLAUDE.md` defines LUCK's naming conventions and general code-protection rules. This rule adds safeguards for identifier translation and refactoring.

- Treat classes, methods, attributes, modules, and symbols as potentially public until their usage and exposure have been investigated.
- Before proposing a rename, search the repository for imports, call sites, signal/slot connections, reflection, `getattr`/`setattr`, serialization, configuration keys, plugin hooks, documentation, and tests.
- Do not rename a symbol merely because its name is Spanish or inconsistent with the preferred naming convention.
- Do not rename public or potentially externally consumed symbols without explicit developer approval.
- For an approved rename, assess whether a compatibility alias, wrapper, deprecation period, or migration note is needed.
- Keep user-facing translation separate from Python identifiers. Translate UI text through the existing localization mechanism; do not change internal identifiers as a side effect.
- In audit reports, list proposed risky renames separately and explain their potential impact. Do not implement them automatically.
