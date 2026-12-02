# SPDX-License-Identifier: LGPL-2.1-or-later
#
# This file is a Python translation of parts of liblouis 3.20.0
# (liblouis/compileTranslationTable.c, liblouis/lou_translateString.c, liblouis/pattern.c).
# Copyright notices of the original files:
#   Based on the Linux screenreader BRLTTY, copyright (C) 1999-2006 by The BRLTTY Team
#   Copyright (C) 2004, 2005, 2006 ViewPlus Technologies, Inc. www.viewplus.com
#   Copyright (C) 2004, 2005, 2006 JJB Software, Inc. www.jjb-software.com
#   Copyright (C) 2016 Mike Gray, American Printing House for the Blind
#   Copyright (C) 2016 Davy Kager, Dedicon
#
# Modification notice (LGPL-2.1 section 2(b)): translated from C to Python by the Semojum team,
# 2026-11-27 to 2026-11-30. Only forward translation of a single word for the English UEB tables is
# kept; see the module docstring for the scope that was not translated.
# 2026-12-03: `include` opens only files inside the table folder and stops on a circular include.
#
# This file is free software: you can redistribute it and/or modify it under the terms of the GNU
# Lesser General Public License as published by the Free Software Foundation, either version 2.1 of
# the License, or (at your option) any later version. It is distributed in the hope that it will be
# useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR
# A PARTICULAR PURPOSE. See the GNU Lesser General Public License for more details. A copy of the
# license is in liblouis/COPYING.LESSER next to this file.
"""liblouis 번역표를 직접 읽는 순수 파이썬 정방향 번역기(영어 UEB 2급, 낱말 하나).

liblouis 3.20.0 의 C 소스(compileTranslationTable.c · lou_translateString.c · pattern.c)
에서 정방향 번역 알고리즘을 옮겼다. 결과는 louis.translateString(
["unicode.dis", "en-ueb-g2.ctb"], word) 와 바이트 단위로 같아야 한다.

표(LGPL-2.1+)는 liblouis/tables/ 에 원본 그대로 두고 실행 때 읽는다. 규칙·점형을
코드에 옮겨 적지 않는다. liblouis 공유 라이브러리와 ctypes 는 쓰지 않는다. 이 모듈 자체는
liblouis C 소스를 옮긴 것이라 LGPL-2.1-or-later 저작물이다(위 머리말). 다른 코드와 섞지 않고
따로 두어, 받는 이가 이 파일을 바꾸거나 갈아 끼울 수 있게 한다.

범위: 공백 없는 낱말 하나(영문자 대소문자, 아포스트로피, 라틴 악센트 글자).
숫자 모드, 강조(typeform), 커서·compbrl, 여러 낱말 대문자 구절은 옮기지 않았다.
"""
from __future__ import annotations

import os

TABLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'liblouis', 'tables')
MAIN_TABLE = 'en-ueb-g2.ctb'

# 글자 속성 비트(internal.h 의 CTC_* 와 같은 값)
SPACE, LETTER, DIGIT, PUNCT, UPPER, LOWER, MATH, SIGN, LITDIGIT, CAPSMODE = (
    0x1, 0x2, 0x4, 0x8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200)
NUMMODE, NUMNOCONT, SEQDELIM, SEQBEFORE, SEQAFTER = 0x800, 0x1000, 0x2000, 0x4000, 0x8000
EOI = 0x1000000          # 패턴 전용: 입력 끝(%[^...])
NUM_ATTR0 = 1 << 32      # attribute 0~7 (번호 속성)

CHARDEF = {'space': SPACE, 'digit': DIGIT, 'punctuation': PUNCT, 'math': MATH,
           'sign': SIGN, 'letter': LETTER, 'uppercase': UPPER, 'lowercase': LOWER,
           'litdigit': LITDIGIT}
# C 의 CTO_Space..CTO_Grouping 범위(정의 규칙). litdigit 은 여기 들지 않는다.
DEF_OPS = frozenset(CHARDEF) - {'litdigit'}
# 글자와 점형을 받는 번역 규칙
TRANS_OPS = frozenset('always word sufword prfword begword begmidword midword midendword '
                      'endword partword lowword largesign prepunc postpunc hyphen '
                      'decpoint repeated'.split())
CAPS_OPS = {'capsletter': 'letter', 'begcapsword': 'begword', 'endcapsword': 'endword',
            'begcaps': 'beg', 'endcaps': 'end', 'begcapsphrase': 'begphrase'}
# 패턴 %[...] 속성 글자(pattern.c)
PTN_ATTR = {'_': SPACE, '#': DIGIT, 'a': LETTER, 'u': UPPER, 'l': LOWER, '.': PUNCT,
            '$': SIGN, '~': SEQDELIM, '<': SEQBEFORE, '>': SEQAFTER, '^': EOI}
# 다중 패스 $ 속성 글자(passGetAttributes)
PASS_ATTR = {'d': DIGIT, 'D': LITDIGIT, 'l': LETTER, 'm': MATH, 'p': PUNCT, 'S': SIGN,
             's': SPACE, 'U': UPPER, 'u': LOWER}
ESCAPES = {'\\': '\\', 'e': '\x1b', 'f': '\f', 'n': '\n', 'r': '\r', 's': ' ', 't': '\t',
           'v': '\v', '"': '"'}
DOT_BITS = {c: 1 << i for i, c in enumerate('123456789abcdef')}
DOTS = 0x8000            # LOU_DOTS: 점형 칸 표시 비트


class Char:
    __slots__ = ('value', 'attrs', 'rules', 'defrule', 'base', 'mode', 'linked')

    def __init__(self, value):
        self.value, self.attrs, self.rules, self.defrule = value, 0, [], None
        self.base, self.mode, self.linked = None, 0, []


class Rule:
    __slots__ = ('op', 'chars', 'dots', 'emp_before', 'emp_after', 'before', 'after',
                 'test', 'action', 'key')

    def __init__(self, op, chars, dots='', emp_before=False, emp_after=False):
        self.op, self.chars, self.dots = op, chars, dots
        self.emp_before, self.emp_after = emp_before, emp_after
        self.before = self.after = self.test = self.action = None


def parse_chars(tok):
    """parseChars: 역슬래시 이스케이프를 푼다."""
    out, i = [], 0
    while i < len(tok):
        c = tok[i]
        i += 1
        if c == '\\' and i < len(tok):
            e = tok[i]
            if e in 'xX' and len(tok) - i > 4:
                c, i = chr(int(tok[i + 1:i + 5], 16)), i + 4
            elif e in 'yY' and len(tok) - i > 5:
                c, i = chr(int(tok[i + 1:i + 6], 16)), i + 5
            else:
                c = ESCAPES.get(e, e)
            i += 1
        out.append(c)
    return ''.join(out)


def parse_dots(tok):
    """parseDots: '1-12456-0' 을 칸 문자열로(칸마다 chr(LOU_DOTS|비트))."""
    if tok == '=':
        return ''
    cells = []
    for part in tok.split('-'):
        bits = 0
        for d in part:
            if d != '0':
                bits |= DOT_BITS[d.lower()]
        cells.append(chr(DOTS | bits))
    return ''.join(cells)


# ---------------------------------------------------------------- 패턴(pattern.c)
# 마디: ('c', 글자집합) ('a', 속성) ('.',) ('$',) ('g', 열) ('!', 열) ('*'|'+'|'?', 열)
# ('|', 왼열, 오른열). 열은 마디 목록.

def _ptn_seq(s, i, end):
    """pattern_compile_1/2/3: s[i:end] 를 마디 열로."""
    seq = []
    while i < end:
        node, i = _ptn_expr(s, i, end)
        if node[0] in '*+?' and len(node) == 1:           # 앞 마디에 붙는 반복·선택
            seq.append((node[0], [seq.pop()]))
        else:
            seq.append(node)
    if any(n[0] == '|' and len(n) == 1 for n in seq):     # 선택: 왼쪽부터 묶는다
        parts, cur = [], []
        for n in seq:
            if n[0] == '|' and len(n) == 1:
                parts.append(cur)
                cur = []
            else:
                cur.append(n)
        acc = parts[0]
        for p in parts[1:] + [cur]:
            acc = [('|', acc, p)]
        seq = acc
    return seq


def _ptn_expr(s, i, end):
    c = s[i]
    if c == '(':
        nest = esc = 0
        j = i + 1
        while j < end:
            if s[j] == '\\' and not esc:
                esc = 1
                j += 1
                continue
            if s[j] == '(' and not esc:
                nest += 1
            elif s[j] == ')' and not esc:
                if not nest:
                    break
                nest -= 1
            esc = 0
            j += 1
        return ('g', _ptn_seq(s, i + 1, j)), j + 1
    if c == '!':
        node, j = _ptn_expr(s, i + 1, end)
        return ('!', [node]), j
    if c in '*+?|':
        return (c,), i + 1
    if c == '.':
        return ('.',), i + 1
    if c in '^$':
        return ('$',), i + 1
    if c == '%':
        if s[i + 1] == '[':
            j = s.index(']', i + 2)
            spec, nxt = s[i + 2:j], j + 1
        else:
            spec, nxt = s[i + 1], i + 2
        attrs = 0
        for a in spec:
            attrs |= NUM_ATTR0 << int(a) if a.isdigit() else PTN_ATTR[a]
        return ('a', attrs), nxt
    if c == '[':
        chars, j, esc = set(), i + 1, 0
        while s[j] != ']' or esc:
            if s[j] == '\\' and not esc:
                esc = 1
            else:
                chars.add(s[j])
                esc = 0
            j += 1
        return ('c', chars), j + 1
    if c == '\\':
        i += 1
    return ('c', {s[i]}), i + 1


def _ptn_reverse(seq):
    """pattern_reverse: 앞 문맥용. 열을 뒤집고 선택의 두 갈래를 맞바꾼다."""
    out = []
    for n in reversed(seq):
        if n[0] == '|':
            n = ('|', _ptn_reverse(n[2]), _ptn_reverse(n[1]))
        elif n[0] in 'g!*+?':
            n = (n[0], _ptn_reverse(n[1]))
        out.append(n)
    return out


def compile_pattern(text, reverse=False):
    seq = [] if text == '-' else _ptn_seq(text, 0, len(text))
    return _ptn_reverse(seq) if reverse else seq


# ---------------------------------------------------------------- 표 읽기

class Table:
    def __init__(self, name=MAIN_TABLE):
        self.chars = {}
        self.dots_attrs = {}
        self.multi = {}           # 소문자 글자열 -> 규칙 목록(always 뒤, 넣은 순서)
        self.max_len = 2
        self.passes = {0: [], 2: []}
        self.caps = {}
        self.nocontract = ''
        self.num_attrs = {}
        self.seq_patterns = []
        self.uses_sequences = False
        self._order = 0
        self._loading = []        # include 사슬(순환 막기)
        self._load(name)
        self._finalize()

    def char(self, c):
        ch = self.chars.get(c)
        if ch is None:
            ch = self.chars[c] = Char(c)
        return ch

    def attrs(self, c):
        ch = self.chars.get(c)
        return SPACE if ch is None else ch.attrs     # 표에 없는 글자는 공백 취급(getChar)

    def lower(self, c):
        """toLowercase: base uppercase 로 정의된 글자는 바탕 글자로."""
        ch = self.chars.get(c)
        if ch is not None and ch.mode & UPPER and ch.base:
            return ch.base
        return c

    def _load(self, name):
        # 표 폴더 밖(절대 경로 · ../)은 열지 않고, 순환 include 는 멈춘다(upstream 도 표 검색 경로 안에서만 찾는다).
        root = os.path.realpath(TABLE_DIR)
        path = os.path.realpath(os.path.join(root, name))
        try:
            inside = os.path.commonpath([path, root]) == root
        except ValueError:                      # 윈도우: 드라이브가 다르다
            inside = False
        if not inside:
            raise ValueError(f'table outside the table folder: {name}')
        if path in self._loading:
            raise ValueError(f'circular include: {name}')
        self._loading.append(path)
        try:
            with open(path, encoding='utf-8') as f:
                text = f.read().replace('\r', '').replace('\\\n', '')
            for line in text.split('\n'):
                toks = line.split()
                if toks and toks[0][0] not in '#<':
                    self._line(line, toks)
        finally:
            self._loading.pop()

    def _line(self, line, toks):
        nofor = noback = emp_b = emp_a = False
        while toks[0] in ('noback', 'nofor', 'empmatchbefore', 'empmatchafter'):
            nofor |= toks[0] == 'nofor'
            emp_b |= toks[0] == 'empmatchbefore'
            emp_a |= toks[0] == 'empmatchafter'
            toks = toks[1:]
        op, args = toks[0], toks[1:]
        if op == 'include':
            self._load(parse_chars(args[0]))
        elif op in CHARDEF:
            c, dots = parse_chars(args[0]), parse_dots(args[1])
            a = CHARDEF[op] | (LETTER if CHARDEF[op] & (UPPER | LOWER) else 0)
            self.char(c).attrs |= a                 # nofor 여도 속성은 붙는다
            if len(dots) == 1:
                self.dots_attrs[dots] = self.dots_attrs.get(dots, 0) | a
            if not nofor:
                self._add(Rule(op, c, dots))
        elif op == 'base':
            ch = self.char(parse_chars(args[1]))
            ch.defrule, ch.base, ch.mode = None, parse_chars(args[2]), UPPER
            self.char(ch.base)
        elif op == 'attribute':
            bit = NUM_ATTR0 << int(args[0]) if args[0].isdigit() else 0
            for c in parse_chars(args[1]):
                self.char(c).attrs |= bit
        elif op in ('seqdelimiter', 'seqbeforechars', 'seqafterchars', 'numericmodechars',
                    'numericnocontchars', 'capsmodechars'):
            bit = {'seqdelimiter': SEQDELIM, 'seqbeforechars': SEQBEFORE,
                   'seqafterchars': SEQAFTER, 'numericmodechars': NUMMODE,
                   'numericnocontchars': NUMNOCONT, 'capsmodechars': CAPSMODE}[op]
            for c in parse_chars(args[0]):
                self.chars[c].attrs |= bit
            self.uses_sequences |= op == 'seqdelimiter'
            if op == 'capsmodechars':
                raise NotImplementedError('capsmodechars')
        elif op == 'seqafterpattern':
            self.seq_patterns += list(parse_chars(args[0])) + ['']
        elif op in CAPS_OPS:
            self.caps[CAPS_OPS[op]] = parse_dots(args[0])
        elif op == 'endcapsphrase':
            self.caps['endphrase' + args[0]] = parse_dots(args[1])
        elif op == 'nocontractsign':
            self.nocontract = parse_dots(args[0])
        elif nofor:
            return
        elif op in TRANS_OPS:
            self._add(Rule(op, parse_chars(args[0]), parse_dots(args[1]), emp_b, emp_a))
        elif op == 'contraction':
            self._add(Rule(op, parse_chars(args[0])))
        elif op == 'replace':
            self._add(Rule(op, parse_chars(args[0]),
                           parse_chars(args[1]) if len(args) > 1 and args[1][0] != '#' else ''))
        elif op == 'match':
            r = Rule(op, parse_chars(args[1]), parse_dots(args[3]), emp_b, emp_a)
            r.before = compile_pattern(parse_chars(args[0]), reverse=True)
            r.after = compile_pattern(parse_chars(args[2]))
            self._add(r)
        elif op in ('correct', 'pass2'):
            self._add_pass(op, line)
        elif op in ('context', 'pass3', 'pass4', 'compbrl', 'literal', 'nocont', 'repword',
                    'rependword', 'joinnum', 'joinword', 'letsign', 'begnum', 'midnum',
                    'endnum', 'capsnocont', 'undefined'):
            raise NotImplementedError(op)   # 이 표들에는 없다(정방향)
        # 그 밖(display, comp6, 강조, numsign, multind, seqafterexpression 등)은 정방향
        # 낱말 번역에 쓰이지 않는다.

    def _add(self, r):
        """addRule: C 와 같은 순서로 후보 목록에 넣는다."""
        self._order += 1
        if len(r.chars) == 1:
            ch = self.char(r.chars)
            if r.op in DEF_OPS:
                if ch.base:          # 정의 규칙이 base 를 덮는다
                    ch.base, ch.mode = None, 0
                ch.defrule = r
                ch.rules.append(r)
            else:                    # 정의 아닌 규칙은 정의 규칙들 앞에(넣은 순서대로)
                k = next((i for i, x in enumerate(ch.rules) if x.op in DEF_OPS), len(ch.rules))
                ch.rules.insert(k, r)
        elif len(r.chars) > 1:
            r.key = (r.op == 'always', self._order)
            self.multi.setdefault(r.chars, []).append(r)

    def _add_pass(self, op, line):
        """compilePassOpcode: 시험부·동작부를 토막 목록으로."""
        rest = line.split(op, 1)[1].lstrip()
        k = next(i for i, c in enumerate(rest) if c <= ' ')
        rest = parse_chars(rest[:k] + '\x01' + rest[k + 1:])
        test_s, act_s = rest.split('\x01', 1)
        r = Rule(op, '')
        r.test, r.action = self._pass_ops(test_s), self._pass_ops(act_s.lstrip())
        # 부정(!)이 붙지 않은 글자열은 입력에 있어야 맞을 수 있다(빠른 거름용)
        r.chars = [o[1] for i, o in enumerate(r.test)
                   if o[0] == 's' and not (i and r.test[i - 1][0] == '!')]
        lookback, r.key = 0, 0
        for o in r.test:                     # passFindCharacters: 정렬 열쇠
            if o[0] == '_':
                lookback += o[1]
            elif o[0] == 's':
                if len(o[1]) > lookback:
                    r.key = len(o[1]) - lookback
                    break
                lookback -= len(o[1])
            elif o[0] == '$' and o[2] == o[3] <= lookback:
                lookback -= o[2]
            elif o[0] == '$':
                break
        lst = self.passes[0 if op == 'correct' else 2]
        lst.insert(next((i for i, x in enumerate(lst) if r.key > x.key), len(lst)), r)

    @staticmethod
    def _pass_ops(s):
        ops, i = [], 0
        while i < len(s) and s[i] > ' ':
            c = s[i]
            i += 1
            if c == '"':
                j = s.index('"', i)
                ops.append(('s', s[i:j]))
                i = j + 1
            elif c == '@':
                j = i
                while j < len(s) and (s[j] in '-0123456789' or s[j].lower() in 'abcdef'):
                    j += 1
                ops.append(('s', parse_dots(s[i:j])))
                i = j
            elif c in '_$':
                j = i
                attrs = 0
                if c == '$':
                    while j < len(s) and s[j] in PASS_ATTR:
                        attrs |= PASS_ATTR[s[j]]
                        j += 1
                k = j
                while k < len(s) and s[k].isdigit():
                    k += 1
                lo = int(s[j:k] or 0) or 1
                hi = lo
                if c == '$' and k < len(s) and s[k] == '-':
                    m = k + 1
                    while m < len(s) and s[m].isdigit():
                        m += 1
                    hi, k = int(s[k + 1:m]), m
                ops.append(('_', lo) if c == '_' else ('$', attrs, lo, hi))
                i = k
            elif c in '[]*!`~?':
                ops.append((c,))
            else:
                raise NotImplementedError('pass op ' + c)
        return ops

    def _finalize(self):
        """finalizeTable: base 글자에 대문자 속성을 붙이고 바탕 글자에 잇는다."""
        for ch in list(self.chars.values()):
            if ch.base:
                ch.attrs |= ch.mode | LETTER
                base = self.chars[ch.base]
                if base.defrule is not None and len(base.defrule.dots) == 1:
                    d = base.defrule.dots
                    self.dots_attrs[d] = self.dots_attrs.get(d, 0) | ch.mode | LETTER
                base.linked.append(ch)
        # C 는 앞 두 글자(원래 꼴) 해시로 찾고 소문자로 맞댄다. 그래서 앞 두 글자에
        # 대문자가 든 규칙은 영영 안 걸린다. 같은 소문자 글자열끼리 묶어 길이별로 찾는다.
        multi, self.multi = self.multi, {}
        for chars, rules in multi.items():
            low = ''.join(map(self.lower, chars))
            if low[:2] == chars[:2]:
                self.multi.setdefault(low, []).extend(rules)
                self.max_len = max(self.max_len, len(low))
        for rules in self.multi.values():
            rules.sort(key=lambda r: r.key)
        self.seq_first = {c for i, c in enumerate(self.seq_patterns)
                          if c and (i == 0 or not self.seq_patterns[i - 1])}


_TABLE = None


def get_table():
    global _TABLE
    if _TABLE is None:
        _TABLE = Table()
    return _TABLE


# ---------------------------------------------------------------- 패턴 대조

def _ptn_check(T, s, start, lim, d, seq):
    """_lou_pattern_check: 되돌이 대조. 즉시 성공(입력 끝 %[^]) 도 C 와 같게."""

    def run(seq, i, p, neg, k):
        if i == len(seq):
            return k(p)
        n = seq[i]
        t = n[0]
        if t == '$':                         # 맨 ^ $: 결과를 바로 돌려준다
            return (not neg) if p * d >= lim * d else neg
        if p * d >= lim * d:
            if t == 'a':
                return bool(n[1] & EOI) and not neg
            if t in 'c.':
                return False
        if t in 'ca':
            hit = (s[p] in n[1]) if t == 'c' else bool(T.attrs(s[p]) & n[1] & ~EOI)
            if hit == neg:
                return False
            return run(seq, i + 1, p + d, neg, k)
        if t == '.':
            return run(seq, i + 1, p + d, neg, k)
        rest = lambda q: run(seq, i + 1, q, neg, k)  # noqa: E731
        if t == 'g':
            return run(n[1], 0, p, neg, rest)
        if t == '!':
            return run(n[1], 0, p, not neg, rest)
        if t == '?':
            return run(n[1], 0, p, neg, rest) or rest(p)
        if t == '|':
            return run(n[1], 0, p, neg, rest) or run(n[2], 0, p, neg, rest)

        def loop(q, cnt):                    # * +: 욕심껏, 빈 반복은 실패
            if run(n[1], 0, q, neg, lambda r: r != q and loop(r, cnt + 1)):
                return True
            return False if t == '+' and cnt == 0 else rest(q)
        return loop(p, 0)

    return run(seq, 0, start, False, lambda p: True)


# ---------------------------------------------------------------- 다중 패스

def _pass_test(T, r, s, pos, use_dots):
    """passDoTest: 맞으면 (startMatch, startReplace, endReplace, endMatch)."""
    n = len(s)
    start, rs, re_, neg = pos, -1, -1, False
    for o in r.test:
        if pos > n:
            return None
        t, ok = o[0], True
        if t == '!':
            neg = not neg
            continue
        if t == '_':
            pos -= o[1]
            ok = pos >= 0
        elif t == '`':
            ok = pos == 0
        elif t == '~':
            ok = pos == n
        elif t == 's':
            ok = s.startswith(o[1][:n - pos], pos) if pos < n else True
            pos += len(o[1])
        elif t == '[':
            rs = pos
        elif t == ']':
            re_ = pos
        elif t == '$':
            get = T.dots_attrs.get if use_dots else T.attrs
            for k in range(o[3]):
                if pos >= n:
                    ok = k >= o[2]
                    break
                a = (get(s[pos], 0) if use_dots else get(s[pos])) & o[1]
                if bool(a) == neg:
                    ok = k >= o[2]
                    break
                pos += 1
            neg = False
            if not ok:
                return None
            continue
        if ok == neg:
            return None
        neg = False
    if pos > n:
        return None
    if rs == -1:
        rs, re_ = start, pos
    return None if rs < start else (start, rs, re_, pos)


def _run_pass(T, rules, s, use_dots):
    """translatePass / makeCorrections: 규칙이 맞으면 동작, 아니면 그대로 옮긴다."""
    rules = [r for r in rules if all(map(s.__contains__, r.chars))]
    out, pos, stalled = [], 0, False
    while pos < len(s):
        m = None
        if not stalled:
            for r in rules:
                m = _pass_test(T, r, s, pos, use_dots)
                if m:
                    break
        stalled = False
        if not m:
            out.append(s[pos])
            pos += 1
            continue
        sm, rs, re_, em = m
        head = len(out)
        out.append(s[sm:rs])
        new = re_
        for o in r.action:
            if o[0] == 's':
                out.append(o[1])
            elif o[0] == '*':
                # pass_copy: 앞 토막 길이 c 만큼만 memmove 로 당긴다(C 그대로)
                c, x = rs - sm, ''.join(out[head + 1:])
                out[head:] = [x[:c] + x[:len(x) - c] if len(x) > c else x]
                out.append(s[rs:re_])
                new = em
        stalled = new == pos
        pos = new
    return ''.join(out)


# ---------------------------------------------------------------- 1패스(translateString)

def _in_sequence(T, s, pos, r):
    """inSequence: 낱말 앞뒤가 seq* 글자나 공백인지(C 의 seqPatterns 대조 그대로)."""
    n = len(s)
    for i in range(pos - 1, -1, -1):
        if T.attrs(s[i]) & SEQBEFORE:
            continue
        if not T.attrs(s[i]) & (SPACE | SEQDELIM):
            return False
        break
    pats = T.seq_patterns
    i = pos + len(r.chars)
    while i < n:
        if s[i] in T.seq_first:     # 첫 글자가 안 맞으면 아래 대조는 아무 일도 안 한다
            match, j, k = 0, i, 0
            while j <= n and k < len(pats):
                cj = s[j] if j < n else '\0'
                if match == 1:
                    if pats[k]:
                        if cj == pats[k]:
                            match = 1
                        else:
                            match, j = -1, i - 1
                    else:
                        if j >= n:
                            return True
                        i = j
                        break
                elif match == 0:
                    if pats[k]:
                        if cj == pats[k]:
                            match = 1
                        else:
                            match, j = -1, i - 1
                elif not pats[k]:
                    match, j = 0, i - 1
                j += 1
                k += 1
        if i >= n:
            break
        if T.attrs(s[i]) & SEQAFTER:
            i += 1
            continue
        if not T.attrs(s[i]) & (SPACE | SEQDELIM):
            return False
        break
    return True


def _mark_caps(T, s):
    """markEmphases 의 대문자 부분: begin/end/word/symbol 표시(길이 n+1)."""
    n = len(s)
    upper = [bool(T.attrs(c) & UPPER) for c in s]

    def emphasizable(c):
        ch = T.chars.get(c)
        if ch is None:
            return False
        if ch.attrs & UPPER:
            return True
        root = T.chars[ch.base] if ch.base else ch
        return any(x.mode & ch.mode == ch.mode and x.attrs & UPPER for x in root.linked)

    def resets(c):
        return not T.attrs(c) & LETTER and not T.attrs(c) & CAPSMODE

    if not any(upper):                               # 대문자가 없으면 표시도 없다
        return upper, *([False] * (n + 1) for _ in range(4))
    word = [not T.attrs(c) & SPACE for c in s]       # WORD_CHAR
    whole = [False] * n                              # WORD_WHOLE
    beg, end, wrd, sym = ([False] * (n + 1) for _ in range(4))
    phrase = 'begphrase' in T.caps
    letter = 'letter' in T.caps
    endphrase_after = phrase and ('endphraseafter' in T.caps or 'end' in T.caps)

    # resolveEmphasisBeginEnd
    last_space = emph_start = last_word = -1
    emph = False
    i = 0
    while i < n:
        sp = not word[i]
        if sp:
            last_space = i
            if emph:
                last_word, emph = i, False
        if not sp and upper[i] and emphasizable(s[i]):
            if emph_start < 0:
                emph_start = i
            emph = True
        elif not sp and emphasizable(s[i]) and emph_start >= 0:
            beg[emph_start] = True
            if emph:
                if phrase and emph_start < last_space:
                    end[last_word] = True
                    emph_start = last_word = -1
                    emph = False
                    i = last_space + 1
                    continue
                end[i] = True
            else:
                end[last_word] = True
            emph_start = last_word = -1
            emph = False
        i += 1
    if emph_start >= 0:
        beg[emph_start] = True
        end[n if emph else last_word] = True

    # resolveEmphasisWords
    in_word = in_emp = False
    word_start = last_char = -1
    char_cnt = 0

    def drop_tail(last_char, upto):
        for j in range(last_char + 1, upto):
            word[j] = False
        if last_char >= 0 and not sym[last_char]:
            if wrd[last_char] and not end[last_char]:
                sym[last_char] = True
            for j in range(last_char, upto - 1):
                if end[j + 1]:
                    end[j + 1] = wrd[j + 1] = False
                    break

    for i in range(n):
        if not in_emp and beg[i]:
            in_emp, beg[i] = True, False
            if in_word:
                word_start = i
            if not word[i]:
                word_start = -1
        if in_emp and end[i]:
            in_emp, end[i] = False, False
            if in_word and word_start >= 0:
                if letter and char_cnt == 1:
                    sym[word_start] = True
                else:
                    wrd[word_start] = True
                    if word[i]:
                        end[i] = wrd[i] = True
        if not in_word and word[i] and emphasizable(s[i]):
            in_word = True
            if in_emp:
                word_start = i
            drop_tail(last_char, i)
        if in_word and not word[i]:
            if in_emp and word_start >= 0:
                if letter and char_cnt == 1:
                    sym[word_start] = True
                else:
                    wrd[word_start] = True
            in_word, word_start = False, -1
        if i == word_start:
            last_char, char_cnt = i, 1
        elif in_word and (endphrase_after or emphasizable(s[i])):
            last_char = i
            if in_emp:
                char_cnt += 1
    if in_emp:
        end[n] = False
        if in_word and word_start >= 0:
            if letter and char_cnt == 1:
                sym[word_start] = True
            else:
                wrd[word_start] = True
    drop_tail(last_char, n)
    word_start = -1
    for i in range(n):
        if sym[i]:
            if (i == 0 or not word[i - 1]) and (i + 1 == n or not word[i + 1]):
                whole[i] = True
        elif wrd[i]:
            if end[i]:
                if word_start >= 0 and word[i]:
                    whole[word_start] = False
                word_start = -1
            else:
                if i == 0 or not word[i - 1]:
                    whole[i] = True
                word_start = i
    # resolveEmphasisPassages 는 낱말이 lencapsphrase(3) 개 이상이어야 움직인다.
    # 낱말 하나 입력에서는 할 일이 없어 옮기지 않았다.

    # resolveEmphasisResets (WORD_RESET 은 쓰이지 않는다)
    in_word = in_pass = word_reset = False
    word_start = pass_end = -1
    letter_cnt = 0
    i = 0
    while i < n:
        if in_pass:
            if end[i]:
                in_pass = False
            elif wrd[i]:
                in_pass, pass_end = False, i
        if not in_pass:
            if beg[i]:
                in_pass = True
            else:
                if not in_word:
                    if wrd[i]:
                        if resets(s[i]) and letter and pass_end != i:
                            sym[i] = True
                            if i + 1 < n and word[i + 1]:
                                wrd[i + 1] = True
                                if whole[i]:
                                    whole[i + 1] = True
                                if pass_end == i:
                                    pass_end += 1
                            wrd[i] = whole[i] = False
                            i += 1
                            continue
                        in_word, word_start, letter_cnt, word_reset = True, i, 0, False
                    elif sym[i] and resets(s[i]):
                        sym[i] = False
                if in_word:
                    if not word[i] or (wrd[i] and end[i]):
                        in_word = False
                        if letter and letter_cnt == 1 and word_start != pass_end:
                            sym[word_start], wrd[word_start] = True, False
                            whole[word_start] = False
                            end[i] = wrd[i] = False
                        if word_reset or resets(s[i]):
                            end[i] = wrd[i] = False
                        if i == word_start:
                            whole[word_start] = False
                            end[i] = wrd[i] = False
                    elif resets(s[i]):
                        if letter and letter_cnt == 1 and word_start != pass_end:
                            sym[word_start], wrd[word_start] = True, False
                            whole[word_start] = False
                        word_reset = True
                        i += 1
                        continue
                    else:
                        if word_reset:
                            if word_start == pass_end:
                                wrd[pass_end] = False
                            pass_end, word_reset, word_start, letter_cnt = -1, False, i, 0
                            wrd[i] = True
                        letter_cnt += 1
        i += 1
    if in_word:
        if letter and letter_cnt == 1 and word_start != pass_end:
            sym[word_start], wrd[word_start] = True, False
            end[n] = wrd[n] = False
        if word_reset:
            end[n] = wrd[n] = False
    return upper, beg, end, wrd, sym


def _select(T, s, low, A, pos, emph):
    """for_selectRule: (규칙, 길이). 맞는 규칙이 없으면 (None, 1)."""
    n = len(s)
    beg, end, wrd, sym, upper = emph

    def marked(i):
        return beg[i] or end[i] or wrd[i] or sym[i]

    def changes(ln):              # checkEmphasisChange
        return any(marked(i) for i in range(pos + 1, pos + ln))

    before = A[pos - 1] if pos else SPACE
    tries = []
    if n - pos >= 2:              # 길이 내림차순(addForwardRuleWithMultipleChars 순서)
        tries.append([r for ln in range(min(T.max_len, n - pos), 1, -1)
                      for r in T.multi.get(low[pos:pos + ln], ())])
    ch = T.chars.get(s[pos])
    tries.append(ch.rules if ch else ())
    for level, cands in enumerate(tries):
        multi = level == 0 and len(tries) == 2
        for r in cands:
            ln = len(r.chars)
            if multi and not _valid_match(A, pos, ln, upper):
                continue
            if r.emp_before and marked(pos) or r.emp_after and marked(pos + ln):
                break
            aft = A[pos + ln] if pos + ln < n else SPACE
            op = r.op
            if op in DEF_OPS or op in ('litdigit', 'hyphen', 'replace'):
                return r, ln
            if op == 'always':
                if not changes(ln):
                    return r, ln
            elif op in ('word', 'contraction'):
                if op == 'word' and changes(ln):
                    continue
                if T.uses_sequences:
                    if _in_sequence(T, s, pos, r):
                        return r, ln
                elif before & (SPACE | PUNCT) and aft & (SPACE | PUNCT):
                    return r, ln
            elif op == 'match':
                if (not changes(ln) and _ptn_check(T, s, pos - 1, -1, -1, r.before)
                        and _ptn_check(T, s, pos + ln, n, 1, r.after)):
                    return r, ln
            elif _position_ok(op, before, aft, A, pos, ln):
                return r, ln
    return None, 1


def _position_ok(op, before, aft, A, pos, ln):
    """for_selectRule 의 자리 조건(낱말 앞뒤 속성)."""
    SP = SPACE | PUNCT
    ok = {'sufword': before & SP and aft & (SP | LETTER),
          'prfword': before & (SP | LETTER) and aft & SP,
          'begword': before & SP and aft & LETTER,
          'begmidword': before & (SP | LETTER) and aft & LETTER,
          'midword': before & LETTER and aft & LETTER,
          'midendword': before & LETTER and aft & (SP | LETTER),
          'endword': before & LETTER and aft & SP,
          'partword': before & LETTER or aft & LETTER,
          'lowword': before & SPACE and aft & SPACE}.get(op)
    if ok is not None:
        return bool(ok)
    if op in ('postpunc', 'prepunc'):
        if not A[pos] & PUNCT:
            return False
        if op == 'postpunc':
            if pos < len(A) - 1 and A[pos + 1] & LETTER:
                return False
            scan = range(pos, -1, -1)
        else:
            if pos > 0 and A[pos - 1] & LETTER:
                return False
            scan = range(pos + ln, len(A))
        for k in scan:
            if A[k] & (LETTER | DIGIT):
                return True
            if A[k] & SPACE:
                return False
    return False      # largesign, repeated, decpoint: 숫자·공백 문맥 전용, 낱말에선 안 쓴다


def _valid_match(A, pos, ln, upper):
    """validMatch 의 나머지(글자 비교는 소문자 열쇠로 이미 했다): 대소문자 바뀜 제한."""
    prev = A[pos]
    for k in range(pos, pos + ln):
        a = A[k]
        if not upper[pos] and upper[k]:
            return False
        if a != LETTER and k != pos + 1 and prev & LETTER and a & LETTER and (
                a & (LOWER | UPPER | LETTER)) != (prev & (LOWER | UPPER | LETTER)):
            return False
        prev = a
    return True


def _put_char(T, c):
    """putCharacter: base 글자면 바탕 글자의 정의 점형."""
    ch = T.chars.get(c) or Char(c)
    if ch.base:
        ch = T.chars[ch.base]
    if ch.defrule is None:
        # undefinedCharacter('\\xhhhh' 를 C 코드 속 대체 점형표로 찍는다)는 옮기지 않았다
        raise ValueError('표에 정의되지 않은 글자: %r' % c)
    return ch.defrule.dots


def _pass1(T, s):
    n = len(s)
    upper, beg, end, wrd, sym = _mark_caps(T, s)
    emph = (beg, end, wrd, sym, upper)
    caps = T.caps
    out = []

    def caps_end(at):
        if end[at]:
            out.append(caps.get('endword', '') if wrd[at] else
                       caps.get('end') or caps.get('endphraseafter') or
                       caps.get('endphrasebefore', ''))

    def caps_begin(at, pos):
        if beg[at]:
            out.append(caps.get('begphrase') or caps.get('beg', ''))
        if wrd[at] and not end[at]:
            out.append(caps.get('begword', ''))
        if sym[at] and pos < n and upper[pos]:
            out.append(caps.get('letter', ''))

    A = [T.attrs(c) for c in s]
    low = ''.join(map(T.lower, s))
    pos = ins_from = 0
    while pos < n:
        r, ln = _select(T, s, low, A, pos, emph)
        for at in range(ins_from, pos + 1):
            caps_end(at)
            if at < pos:
                caps_begin(at, pos)
        ins_from = pos + 1
        if r is not None and r.op == 'contraction':
            out.append(T.nocontract)
        caps_begin(pos, pos)
        if r is None:
            out.append(_put_char(T, s[pos]))
            pos += 1
        elif r.op == 'replace':
            pos += ln
            out.extend(_put_char(T, c) for c in r.dots)
        elif r.dots:
            out.append(r.dots)
            pos += ln
        else:
            for _ in range(ln):
                out.append(_put_char(T, s[pos]))
                pos += 1
    for at in range(ins_from, pos + 1):
        caps_end(at)
        caps_begin(at, pos)
    return ''.join(out)


def translate_word(word: str) -> str:
    """낱말 하나를 UEB 2급 유니코드 점자로(liblouis en-ueb-g2.ctb 와 같은 결과)."""
    T = get_table()
    s = _run_pass(T, T.passes[0], word, False)
    cells = _run_pass(T, T.passes[2], _pass1(T, s), True)
    return ''.join(chr(0x2800 | (ord(c) & 0xff)) for c in cells)
