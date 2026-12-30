# SPDX-License-Identifier: GPL-3.0-or-later
"""Every Python file starts with the identifier of its license (https://spdx.org/licenses/).

A file that is copied alone still says under which license it is.
"""
from pathlib import Path

repoDir = Path(__file__).resolve().parents[2]
header = '# SPDX-License-Identifier: GPL-3.0-or-later'


def testEveryPythonFileNamesItsLicense():
    files = [file for folder in ('src', 'tests', 'packaging') for file in (repoDir / folder).rglob('*.py')
             if '__pycache__' not in file.parts]

    assert len(files) > 200
    assert [file.relative_to(repoDir).as_posix() for file in files
            if file.read_text(encoding='utf-8').splitlines()[:1] != [header]] == []
