# Copyright (C) 2023 Adrien Vergé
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

"""
Use this rule to report duplicated anchors and aliases referencing undeclared
anchors.

.. rubric:: Options

* Set ``forbid-undeclared-aliases`` to ``true`` to avoid aliases that reference
  an anchor that hasn't been declared (either not declared at all, or declared
  later in the document).
* Set ``forbid-duplicated-anchors`` to ``true`` to avoid duplications of a same
  anchor.
* Set ``forbid-unused-anchors`` to ``true`` to avoid anchors being declared but
  not used anywhere in the YAML document via alias.
* Set ``forbid-ambiguous-anchor-names`` to ``true`` to avoid colons in anchor
  and alias names. Some YAML parsers end the name at the first colon.
* Set ``require-space-after-alias-key`` to ``true`` to require a space between
  an alias used as a mapping key and the colon that follows it. For example,
  write ``*key : value`` instead of ``*key: value``.

.. rubric:: Default values (when enabled)

.. code-block:: yaml

 rules:
   anchors:
     forbid-undeclared-aliases: true
     forbid-duplicated-anchors: false
     forbid-unused-anchors: false
     forbid-ambiguous-anchor-names: true
     require-space-after-alias-key: true

.. rubric:: Examples

#. With ``anchors: {forbid-undeclared-aliases: true}``

   the following code snippet would **PASS**:
   ::

    ---
    - &anchor
      foo: bar
    - *anchor

   the following code snippet would **FAIL**:
   ::

    ---
    - &anchor
      foo: bar
    - *unknown

   the following code snippet would **FAIL**:
   ::

    ---
    - &anchor
      foo: bar
    - <<: *unknown
      extra: value

#. With ``anchors: {forbid-duplicated-anchors: true}``

   the following code snippet would **PASS**:
   ::

    ---
    - &anchor1 Foo Bar
    - &anchor2 [item 1, item 2]

   the following code snippet would **FAIL**:
   ::

    ---
    - &anchor Foo Bar
    - &anchor [item 1, item 2]

#. With ``anchors: {forbid-unused-anchors: true}``

   the following code snippet would **PASS**:
   ::

    ---
    - &anchor
      foo: bar
    - *anchor

   the following code snippet would **FAIL**:
   ::

    ---
    - &anchor
      foo: bar
    - items:
      - item1
      - item2
"""


import yaml

from yamllint.linter import LintProblem

ID = 'anchors'
TYPE = 'token'
CONF = {'forbid-undeclared-aliases': bool,
        'forbid-duplicated-anchors': bool,
        'forbid-unused-anchors': bool,
        'forbid-ambiguous-anchor-names': bool,
        'require-space-after-alias-key': bool}
DEFAULT = {'forbid-undeclared-aliases': True,
           'forbid-duplicated-anchors': False,
           'forbid-unused-anchors': False,
           'forbid-ambiguous-anchor-names': True,
           'require-space-after-alias-key': True}


def _check_colon(conf, token, next):
    if not isinstance(token, (yaml.AnchorToken, yaml.AliasToken)):
        return
    mark = token.end_mark
    # PyYAML stops the name at the first colon, even when the colon is part
    # of the name according to the YAML grammar.
    if mark.buffer[mark.pointer:mark.pointer + 1] != ':':
        return
    if (isinstance(token, yaml.AliasToken) and
            isinstance(next, yaml.ValueToken)):
        if conf['require-space-after-alias-key']:
            yield LintProblem(mark.line + 1, mark.column + 1,
                              'missing space after alias used as a key')
    elif conf['forbid-ambiguous-anchor-names']:
        yield LintProblem(mark.line + 1, mark.column + 1,
                          'ambiguous colon in anchor or alias name')


def _check_unused(token, next, anchors):
    if isinstance(next, (yaml.StreamEndToken, yaml.DocumentStartToken,
                         yaml.DocumentEndToken)):
        for name, info in anchors.items():
            if not info['used']:
                yield LintProblem(info['line'] + 1, info['column'] + 1,
                                  f'found unused anchor "{name}"')
    elif isinstance(token, yaml.AliasToken):
        anchors.get(token.value, {})['used'] = True


def check(conf, token, prev, next, nextnext, context):
    yield from _check_colon(conf, token, next)
    track = (conf['forbid-undeclared-aliases'] or
             conf['forbid-duplicated-anchors'] or
             conf['forbid-unused-anchors'])
    if track and isinstance(token, (yaml.StreamStartToken,
                                    yaml.DocumentStartToken,
                                    yaml.DocumentEndToken)):
        context['anchors'] = {}

    if (conf['forbid-undeclared-aliases'] and
            isinstance(token, yaml.AliasToken) and
            token.value not in context['anchors']):
        yield LintProblem(
            token.start_mark.line + 1, token.start_mark.column + 1,
            f'found undeclared alias "{token.value}"')

    if (conf['forbid-duplicated-anchors'] and
            isinstance(token, yaml.AnchorToken) and
            token.value in context['anchors']):
        yield LintProblem(
            token.start_mark.line + 1, token.start_mark.column + 1,
            f'found duplicated anchor "{token.value}"')

    if conf['forbid-unused-anchors']:
        yield from _check_unused(token, next, context['anchors'])

    if track and isinstance(token, yaml.AnchorToken):
        context['anchors'][token.value] = {
            'line': token.start_mark.line,
            'column': token.start_mark.column,
            'used': False
        }
