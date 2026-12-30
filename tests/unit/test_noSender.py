# SPDX-License-Identifier: GPL-3.0-or-later
"""No slot of LUCK asks for the sender of its signal.

PyQt keeps the last sender in one variable for every thread, so a slot running in another
thread changes it or leaves there an object already destroyed, whose use ends the process. The
connection gives the object to the slot instead (``functools.partial``).
"""
import ast


def testTheCodeDoesNotCallSender(srcPath):
    calls = [f'{path.name}:{node.lineno}'
             for path in srcPath.rglob('*.py')
             for node in ast.walk(ast.parse(path.read_text(encoding='utf-8')))
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'sender']

    assert calls == []
