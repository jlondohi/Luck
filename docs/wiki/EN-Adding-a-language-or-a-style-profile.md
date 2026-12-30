# Adding a language or a style profile

[Home](Home) · [Español](ES-Agregar-un-idioma-o-un-perfil-de-estilo)

Languages and style profiles are data files: adding one needs no code.

## A language

Each language is a file of `src/resources/i18n`, named with its code: `en-US.yaml`, `es-CO.yaml`. LUCK offers every file of that folder in **Settings** > **Language**, by its file name.

1. Copy `src/resources/i18n/en-US.yaml` to a file named with the code of the new language, such as `pt-BR.yaml`.
2. Translate the values and keep the keys. Keep the placeholders as they are: `{}` is replaced by a value, such as the number of columns in `Finished: {} column(s) as exact text`.
3. Add the code to `languages` in `tests/unit/test_i18nKeys.py`, so the tests check that the new file has every key that the code uses. `testBothLanguagesHaveTheSameKeys` compares exactly two languages: extend it to compare the new one with English.
4. Run the tests, then start LUCK, choose the language and look at the menus, the dialogs and the status bar.

The menus open with `Alt` and a letter of their name, so a translation may change those letters. When the code needs a new text, add its key to every language file in the same change.

## A style profile

A style profile gives the colors of the editor and of the results. Each one is a file of `src/resources/styles/profiles`, and its file name is the value LUCK saves in the session. **Settings** > **Style profile** shows the name that the profile has for the language of LUCK, in its `names`; without it, the English one, and without any, its file name.

1. Copy one of the profiles, such as `monokai.yaml`, to a new file with the name of the new profile, in English, with lowercase letters and hyphens.
2. Change the colors. Keep every key: a profile that lacks one is skipped with a warning in the debug log. The keys are listed in `requiredProfileKeys` and `requiredOtherColors` in `src/MyPackages/utils/window_methods.py`.
3. Write its name in `names`, at the start of the file, for the code of each language (`en-US`, `es-CO`).
4. Run the tests: `tests/unit/test_styleProfiles.py` checks that every distributed profile has exactly the required keys, and `tests/gui/test_profileNames.py` that each one has a name in each language.
5. Start LUCK, choose the profile and try it with a script and a result.

The rest of the window takes its colors from the theme (`src/resources/styles/themes/dark.css`, a set of CSS variables) and from the style sheets of the widgets (`src/resources/styles/widgets`), which use those variables.

## Shortcuts and templates

The default shortcuts are in `src/resources/settings/config_shortcut.yaml` and the templates of **SQL** > **Templates** in `src/resources/settings/config_templates.yaml`. LUCK copies these files to the user folder on the first start. When the version in `src/resources/settings/version.yaml` changes, LUCK backs up the settings of the user and merges each file: the new keys are added and the values of the user are kept. So a new shortcut reaches existing users with the next version, but a changed default value does not replace theirs. The templates, the assistants (`config_assistant.yaml`) and the autocompletion words follow each version: what the user left as it was is updated, and what they added, changed or removed is kept.

The items for tables with ingestion dates are in `src/resources/packs/default`, the default pack, which the user or the administrator can turn off and `python packaging/build.py --without-default-pack` leaves out of a build. It has the format of the packs of an organization (see [Writing a pack](EN-Writing-a-pack)), so it is also an example of one.

---

[← Contributing](EN-Contributing) · [Home](Home) · [About this wiki →](EN-About-this-wiki)
