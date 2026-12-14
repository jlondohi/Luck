# Adding a language or a style profile

[Español](ES-Agregar-un-idioma-o-un-perfil-de-estilo)

Languages and style profiles are data files: adding one needs no code.

## A language

Each language is a file of `src/resources/i18n`, named with its code: `en-US.yaml`, `es-CO.yaml`. LUCK offers every file of that folder in **View** > **Language**, by its file name.

1. Copy `src/resources/i18n/en-US.yaml` to a file named with the code of the new language, such as `pt-BR.yaml`.
2. Translate the values and keep the keys. Keep the placeholders as they are: `{}` is replaced by a value, such as the name of the DSN in `Connected to {}`.
3. Add the code to `languages` in `tests/unit/test_i18nKeys.py`, so the tests check that the new file has every key that the code uses. `testBothLanguagesHaveTheSameKeys` compares exactly two languages: extend it to compare the new one with English.
4. Run the tests, then start LUCK, choose the language and look at the menus, the dialogs and the status bar.

The menus open with `Alt` and a letter of their name, so a translation may change those letters. When the code needs a new text, add its key to every language file in the same change.

## A style profile

A style profile gives the colors of the editor and of the results. Each one is a file of `src/resources/styles/profiles`, and its file name is the value LUCK saves in the session. **View** > **Style profile** shows the name of the profile in the language of LUCK, from the `profiles` section of each language file, or its file name when that section has no name for it (a profile of your own).

1. Copy one of the profiles, such as `Monokai.yaml`, to a new file with the name of the new profile.
2. Change the colors. Keep every key: a profile that lacks one is skipped with a warning in the debug log. The keys are listed in `requiredProfileKeys` and `requiredOtherColors` in `src/MyPackages/utils/window_methods.py`.
3. For a profile that LUCK distributes, add its name to the `profiles` section of every language file, with the file name as the key.
4. Run the tests: `tests/unit/test_styleProfiles.py` checks that every distributed profile has exactly the required keys, and `tests/gui/test_profileNames.py` that each one has a name in each language.
5. Start LUCK, choose the profile and try it with a script and a result.

The rest of the window takes its colors from the theme (`src/resources/styles/themes/dark.css`, a set of CSS variables) and from the style sheets of the widgets (`src/resources/styles/widgets`), which use those variables.

## Shortcuts and templates

The default shortcuts are in `src/resources/settings/config_shortcut.yaml` and the templates of **SQL** > **Templates** in `src/resources/settings/config_templates.yaml`. LUCK copies these files to the user folder on the first start. When the version in `src/resources/settings/version.yaml` changes, LUCK backs up the settings of the user and merges each file: the new keys are added and the values of the user are kept. So a new shortcut reaches existing users with the next version, but a changed default value does not replace theirs. The templates and the assistants (`config_assistant.yaml`) are the exception: their items belong to the user, so a version change does not add the new ones, and an item the user removed stays removed.

An optional pack of assistants and templates is a folder of `src/resources/packs` with a `config_assistant.yaml`, a `config_templates.yaml` or both. **SQL** > **Add assistants and templates** lists each pack, by the name of the `setting-packs` section of the language file (key: the folder name), and adds to the user's files the items they do not have.
