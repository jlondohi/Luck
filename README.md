# LUCK

'Luck' was the name of my beloved pet, a Siberian wolf-dog who is no longer with me.  
This application is a heartfelt tribute to him, reflecting the joy, loyalty, and energy he brought into my life.

<img src="src/resources/images/start.png" alt="LUCK Logo" width="200">

---

## About

LUCK is a desktop SQL client for Windows and Linux that connects to databases through ODBC. It is written first for Impala and Hive, and works with other databases that have an ODBC driver.  
It is an open-source application built with PyQt6 and released under the GNU General Public License, version 3 or later.  
The project is free to use, modify, and distribute, as long as it complies with the GPLv3 terms.

![LUCK with a script, its parameter and the rows of a query](docs/wiki/images/en/main-window.png)

- **Write:** autocompletion of tables and columns, parameters, templates, several cursors and colored blocks.
- **Run:** one query, a selection or a whole script, now or at a time you choose, with a review of risky statements before they run.
- **Several data sources:** each tab has its own, with its color.
- **Results:** filters, profile, comparison of two results, SQL over the results, and files in CSV, Excel, Parquet and NDJSON.
- **Command line:** run a `.sql` file without the window, with its log and a summary for other programs.
- **For organizations:** packs with their own assistants, templates and data source names, and a policy for the administrator.
- **Private:** no telemetry; your settings, sessions and results stay on your computer.

The interface is in English and Spanish.

---

## Install

1. Download the file of your system from the [releases page](https://github.com/jlondohi/Luck/releases/latest): `.zip` for Windows, `.tar.gz` for Linux.
2. Extract it to a folder of your own and start `Luck.exe`, or `Luck` on Linux. There is no installer, and no administrator rights are needed.
3. Choose your data source in **SQL** > **Select DSN**, write a query and press `F9`.

The Windows build is not code-signed yet, so Windows may warn about it.

**Requirements:** 64-bit Windows 10 (1809) or later, or Linux with glibc 2.38 or later (Ubuntu 24.04, Debian 13, Fedora 39); a processor with AVX2; and an ODBC driver with a data source (DSN) of your database. On Linux, also unixODBC.  
Everything else comes inside. See the [installation page](https://github.com/jlondohi/Luck/wiki/EN-Installation) and the [ODBC requirements](docs/ODBC_REQUIREMENTS.md).

---

## Documentation

- **User guide:** the [wiki](https://github.com/jlondohi/Luck/wiki), in English and Spanish. Start with the [first steps](https://github.com/jlondohi/Luck/wiki/EN-First-steps).
- **For organizations:** the [administrator guide](https://github.com/jlondohi/Luck/wiki/EN-Administrator-guide) and [how to write a pack](https://github.com/jlondohi/Luck/wiki/EN-Writing-a-pack).
- **For other programs:** the [silent mode](https://github.com/jlondohi/Luck/wiki/EN-Silent-mode) and its [contract](docs/coordination/COMMAND_LINE_CONTRACT.md).
- **What changed:** the [changelog](CHANGELOG.md).

---

## Development

The public history has one commit for each version, with its original date. The names of tables and databases of the first versions were replaced by generic ones.

To set up a development environment on Windows or Linux, run LUCK from the source code, run the tests, and build the documentation and the packages, see the [development guide](docs/DEVELOPMENT.md).

---

## License

This project is licensed under the **GNU General Public License, version 3 or (at your option) any later version** (`GPL-3.0-or-later`).  
See the [LICENSE](LICENSE) file for the full license text.

---

## Privacy & Terms

Please review our [Privacy Policy and Terms of Use](PRIVACY-POLICY.md).

---

## Trademark Policy

The name **LUCK** and its logo are claimed as trademarks of the author, and the license of the code does not cover them.  
A modified version must not use them in a way that suggests that it comes from the author or is endorsed by them. See the [trademark policy](TRADEMARK.md).

---

## Contributing

Contributions are welcome! See [how to contribute](CONTRIBUTING.md).  
Please note that while the source code follows GPLv3, any use of the **LUCK** name or logo must respect the trademark policy.

---

## Contact

- **A problem or an idea:** open an [issue](https://github.com/jlondohi/Luck/issues). Never include real data or credentials.
- **A security problem:** follow the [security policy](SECURITY.md), not a public issue.

---

## Attribution

The interface icons are made from these free sets, with changes in their size, color and composition, together with some drawn for LUCK:

- [Material Design Icons](https://pictogrammers.com/library/mdi/) by Pictogrammers, under the Apache License 2.0
- [Font Awesome Free](https://fontawesome.com) by Fonticons, Inc., under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [Bootstrap Icons](https://icons.getbootstrap.com) by The Bootstrap Authors, under the MIT License

Their licenses, and the ones of the fonts, are in `src/resources/licenses/`. The packages also have a `licenses` folder with the ones of the libraries that they bring.

---

## Author

Copyright © 2024–2026  
**Julian D. Londoño H.**  
Released under the GNU GPL, version 3 or later
