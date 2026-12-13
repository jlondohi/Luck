---
paths:
  - "src/**/*.py"
  - "src/resources/i18n/**/*.yaml"
---

# Internationalization and English Audit

Follow the localization requirements in the root `CLAUDE.md`, including use of `i18nNes(...)` and synchronized English and Spanish translation keys.

When auditing language consistency:

1. Separate user-visible text from source identifiers, comments, docstrings, and developer documentation.
2. Identify Spanish user-visible strings that bypass the localization mechanism.
3. Identify missing, duplicated, unused, or inconsistent translation keys.
4. Preserve the application's supported languages and existing key structure.
5. Do not replace localized UI content with hardcoded English.
6. Report comments and docstrings that can safely be translated separately from identifiers.
7. Treat public or potentially external identifiers as compatibility-sensitive; follow `public-api-compatibility.md`.
8. Do not rename classes, methods, attributes, modules, configuration keys, or serialized values without explicit approval.

For each finding, provide the file, key or symbol, current text, proposed English wording where appropriate, and risk classification.
