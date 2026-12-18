# Copyright (C) 2016 Adrien Vergé
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import codecs
import io
import unittest

from yamllint import linter
from yamllint.config import YamlLintConfig


class LinterTestCase(unittest.TestCase):
    def fake_config(self):
        return YamlLintConfig('extends: default')

    def test_run_on_string(self):
        linter.run('test: document', self.fake_config())

    def test_run_on_bytes(self):
        linter.run(b'test: document', self.fake_config())

    def test_run_on_unicode(self):
        linter.run('test: document', self.fake_config())

    def test_run_on_stream(self):
        linter.run(io.StringIO('hello'), self.fake_config())

    def test_run_on_int(self):
        self.assertRaises(TypeError, linter.run, 42, self.fake_config())

    def test_run_on_list(self):
        self.assertRaises(TypeError, linter.run,
                          ['h', 'e', 'l', 'l', 'o'], self.fake_config())

    def test_run_on_non_ascii_chars(self):
        s = ('- hétérogénéité\n'
             '# 19.99 €\n')
        linter.run(s, self.fake_config())
        linter.run(s.encode('utf-8'), self.fake_config())
        linter.run(s.encode('iso-8859-15'), self.fake_config())

        s = ('- お早う御座います。\n'
             '# الأَبْجَدِيَّة العَرَبِيَّة\n')
        linter.run(s, self.fake_config())
        linter.run(s.encode('utf-8'), self.fake_config())

    def test_run_on_undecodable_bytes(self):
        buffer = b'---\nkey: \xc3\xa9t\xc3\xa9 \xff\n'
        problems = list(linter.run(buffer, self.fake_config()))
        self.assertEqual(len(problems), 1)
        self.assertEqual((problems[0].line, problems[0].column), (2, 10))
        self.assertEqual(problems[0].level, 'error')
        self.assertEqual(problems[0].rule, None)
        self.assertEqual(problems[0].desc,
                         'syntax error: cannot decode as utf-8 '
                         '(invalid start byte) (syntax)')

    def test_run_on_undecodable_bytes_with_bom(self):
        for buffer in (codecs.BOM_UTF8 + b'ab\xff\n',
                       codecs.BOM_UTF16_LE + 'ab'.encode('utf-16-le')
                       + b'\x00\xdc\n\x00'):
            problems = list(linter.run(buffer, self.fake_config()))
            self.assertEqual((problems[0].line, problems[0].column), (1, 3))

    def test_linter_problem_repr_without_rule(self):
        problem = linter.LintProblem(1, 2, 'problem')

        self.assertEqual(str(problem), '1:2: problem')

    def test_linter_problem_repr_with_rule(self):
        problem = linter.LintProblem(1, 2, 'problem', 'rule-id')

        self.assertEqual(str(problem), '1:2: problem (rule-id)')
