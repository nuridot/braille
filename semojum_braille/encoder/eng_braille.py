"""영어 점자 Grade 2(약자 점역) — 국어 문장 속 영어 구간 전담 모듈.

**권위**: 한국 점자 규정 [부록 1] 외국어 점자 제1항 — "외국어 점자는 해당 국가의 점자
규정에 따라 적는다". 부록의 영어 절(제2장 제1절)은 알파벳과 문장 부호만 정하고 약자는
정하지 않으므로, 약자는 영어권 표준(English Braille Grade 2)을 따른다. 즉 이 표의
정본은 한국 규정이 아니라 영어 점자 표준이며, 코퍼스와 독립이라 과적합 소지가 없다.

**왜 별도 모듈인가**: 종전에는 영어 구간도 braillify(한국 점자 엔진)가 처리했는데,
letter-group 약자(th·ed·st·er·ow·en·in·ch·gh·be)만 구현돼 단어 약자·어미 약자·단축형이
통째로 빠져 있었다(실측 2026-07-19: the → ⠹⠑ 출력, 정답 ⠮ / running → …⠔⠛, 정답 ⠬).
수식을 kor_math_rules가 소유하듯 영어는 이 모듈이 소유한다 — translator는 구간을 넘기고
결과만 받는다.

**셀 충돌 규칙**: 이 파일의 표들은 같은 점형을 여러 항목이 쓰는 일이 정상이다 — 알파벳
↔ 단독 단어 약자(⠃=b/but), 강약자 ↔ 단독 단어 약자(⠡=ch/child), 아래칸 약자 ↔ 첫머리
음절 약자(⠆=bb/be)는 **위치·단독 여부로 갈리므로** 영어 점자 표준 그대로다. 반면
**같은 dict·같은 위치 계층에서 셀이 겹치면 오류다** — ble/gg가 둘 다 ⠶였던 것이 그 예다
(2026-07-27 정정, 전수 점검 스크립트 `V2/temp/i2_cellaudit.py`).

**ble = 3456점(⠼) 근거**: EBAE(구 영어 점자)에서 ble은 3456점이다 — UEB 해설이
"the former 'ble' contraction, dots 3456, is defined as a prefix in UEB"라고 명시한다
(duxburysystems.com/js-adapting_UEB.asp). UEB는 이 약자를 폐지했으나 이 표는 ation·ally와
같은 이유로 **EBAE 관행을 따른다**(정답 코퍼스가 EBAE형이다). 코퍼스 실측도 같은 방향:
-ble 낱말의 gold 점형은 ⠼형 133건 : ⠶형 0건(val 116:0 · dev 17:0).

**적용 순서**(영어 점자 표준의 우선순위):
  1. 단독 단어 약자(alone)      — 앞뒤가 공백/문장부호일 때만
  2. 단축형(short form)          — 단어 전체가 일치할 때만
  3. 강약자(strong groups)       — 위치 무관, 긴 것 우선
  4. 첫글자 약자 / 끝글자 약자   — 위치 제약(첫/끝 음절 근처)
  5. 남은 글자 → 알파벳
"""
from __future__ import annotations

import logging
import os
import re
import unicodedata
from functools import lru_cache
from typing import Iterator

_CAPITAL = "⠠"          # 대문자 기호표 (규정 부록1 영어 절)

ALPHABET: dict[str, str] = {
    "a": "⠁", "b": "⠃", "c": "⠉", "d": "⠙", "e": "⠑", "f": "⠋", "g": "⠛",
    "h": "⠓", "i": "⠊", "j": "⠚", "k": "⠅", "l": "⠇", "m": "⠍", "n": "⠝",
    "o": "⠕", "p": "⠏", "q": "⠟", "r": "⠗", "s": "⠎", "t": "⠞", "u": "⠥",
    "v": "⠧", "w": "⠺", "x": "⠭", "y": "⠽", "z": "⠵",
}

# ── 변형 글자(통일영어점자 4.2 · 4.3, `통일영어점자 규정_UEB2013.txt` 2302~2475행) ──────────────────────────
# 변형표는 글자 **앞**에 적고(4.2.1), 변형된 글자 · 합자로 이은 글자는 약자에 들지 않는다(4.2.4 · 4.3.2). 이 모듈의 약자
#   열쇠는 전부 ASCII 라, 변형 글자를 낱말 안에 그대로 둔 채 약자를 매기면 4.2.4 가 저절로 지켜진다(`abbé` = a2^/e ·
#   `cinéaste` = c9^/ea/e · `fiancé` = fianc^/e). 마지막에 그 글자만 변형표 + 글자 셀로 바꾼다(`_render_modified`).
#   종전엔 낱말 정규식이 ASCII 뿐이라 이 낱말들이 braillify 로 갔다. é · è · ç 는 표시 없이 e · c 로 바뀌고, ñ · ô 는 한국
#   수학 점자의 '문자 위 기호' 꼴(n⠈⠈⠔)로 나가고, æ · ø · œ 는 통째로 빠졌다(1lv UEB 짝 11개).
_MODIFIERS = {"\u0301": "⠘⠌", "\u0300": "⠘⠡", "\u0302": "⠘⠩", "\u0303": "⠘⠻", "\u0308": "⠘⠒", "\u0327": "⠘⠯",
              "\u030a": "⠘⠫", "\u030c": "⠘⠬", "\u0306": "⠈⠬", "\u0304": "⠈⠤"}
# 4.3.1 합자 ⠘⠖(`Cœur` = ,co^6eur) · 4.2 겹쳐 그은 획(ø 빗금 ⠈⠡ · đ 가로획 ⠈⠒).
# ponytail: 대문자 합자 Æ · Œ 는 둘째 글자 대문자표(4.3.3 `Ætna` = ,a,^6etna)를 안 붙인다. 실물이 보이면 넣는다.
_SPECIAL_LETTERS = {"æ": "⠁⠘⠖⠑", "œ": "⠕⠘⠖⠑", "ø": "⠈⠡⠕", "đ": "⠈⠒⠙"}


def _modified_cells(ch: str) -> str | None:
    low = ch.lower()
    if low in _SPECIAL_LETTERS:
        return _SPECIAL_LETTERS[low]
    base, *marks = unicodedata.normalize("NFD", low)
    if not marks or base not in ALPHABET or any(m not in _MODIFIERS for m in marks):
        return None
    return "".join(_MODIFIERS[m] for m in marks) + ALPHABET[base]


_MODIFIED_CELLS = {c: cells for c in map(chr, range(0xC0, 0x250)) if (cells := _modified_cells(c))}
MODIFIED_LETTERS = "".join(_MODIFIED_CELLS)          # 번역기 로마자 런도 이 글자들을 낱말로 받는다
_MODIFIED_UPPER = "".join(c for c in MODIFIED_LETTERS if c.isupper())


def _render_modified(cells: str) -> str:
    """약자를 다 매긴 셀열에 남은 변형 글자를 변형표 + 글자 셀로 바꾼다(대문자표는 앞에서 이미 붙었다, 4.2.2)."""
    return "".join(_MODIFIED_CELLS.get(c, c) for c in cells) if any(c in _MODIFIED_CELLS for c in cells) else cells

# ── 1. 강약자(strong contractions) — 단어 어디에 있어도 쓴다 ──────────────────
STRONG_GROUPS: dict[str, str] = {
    "and": "⠯", "for": "⠿", "of": "⠷", "the": "⠮", "with": "⠾",
    "ch": "⠡", "gh": "⠣", "sh": "⠩", "th": "⠹", "wh": "⠱",
    "ed": "⠫", "er": "⠻", "ou": "⠳", "ow": "⠪",
    "st": "⠌", "ing": "⠬", "ar": "⠜",
    "bb": "⠆", "cc": "⠒", "ff": "⠖", "gg": "⠶",
    "in": "⠔", "en": "⠢",
    "ea": "⠂",
}
# ble = 3456점(⠼) — EBAE 약자다. **UEB 가 폐지했다**(#946, 규정 제29항 예문 `Table of Contents` =
#   ⠠⠞⠁⠃⠇⠑…). 정방향은 쓰지 않고, 역점역이 옛 EBAE 책을 되짚을 때만(`ebae=True`) 쓴다 — ation·ally(#932)와 같은 처리.
#   2027 dev·val 묵자에 -ble 낱말은 0회다. ⠼는 한글 점자에서 수표(제40항)와 같은 점형이라 number_sign.py 가 가른다.
# dd(⠲)도 UEB 가 폐지했다(#1167) — gold 영어책은 `middle` 을 ⠍⠊⠙⠙⠇⠑ 로 풀어 쓴다.
EBAE_ONLY_GROUPS: dict[str, str] = {"ble": "⠼", "dd": "⠲"}
# 아래칸 약자(ea·bb·cc·dd·ff·gg)는 **낱말 첫머리·끝에 못 쓴다**(영어 점자 표준).
# 위아래 칸이 비어 다른 셀과 혼동되기 때문이다.
_LOWER_CELL = {"ea", "bb", "cc", "dd", "ff", "gg"}
# 낱말 첫머리 전용 음절 약자 — 같은 셀이 낱말 중간에서는 겹자음(bb·cc·dd) 뜻이라
# 위치로 갈린다(영어 점자 표준). be/con/dis 는 첫머리에서만 쓴다.
WORD_INITIAL_SYLLABLE: dict[str, str] = {"be": "⠆", "con": "⠒", "dis": "⠲"}
# com(⠤)은 UEB 가 폐지했다(#1167) — gold 영어책 `company` = ⠉⠕⠍⠏⠁⠝⠽. 역점역(`ebae=True`)만 쓴다.
EBAE_ONLY_INITIAL: dict[str, str] = {"com": "⠤"}
# 위치 제약: 낱말 첫머리에는 쓰지 않는 약자(영어 점자 표준).
_NOT_WORD_INITIAL = {"ing", "ble"} | _LOWER_CELL

# ── 2. 단독 단어 약자(alone) — 그 낱말 하나로 설 때만 ────────────────────────
WORDSIGNS: dict[str, str] = {
    "but": "⠃", "can": "⠉", "do": "⠙", "every": "⠑", "from": "⠋", "go": "⠛",
    "have": "⠓", "just": "⠚", "knowledge": "⠅", "like": "⠇", "more": "⠍",
    "not": "⠝", "people": "⠏", "quite": "⠟", "rather": "⠗", "so": "⠎",
    "that": "⠞", "us": "⠥", "very": "⠧", "will": "⠺", "it": "⠭",
    "you": "⠽", "as": "⠵", "child": "⠡", "shall": "⠩", "this": "⠹",
    "which": "⠱", "out": "⠳", "still": "⠌", "enough": "⠢", "were": "⠶",
    "his": "⠦", "in": "⠔", "was": "⠴", "be": "⠆",
}
# 아래칸 단어기호 to·by·into — EBAE 는 뒤 낱말에 붙여 적었다. **UEB 가 폐지했다**(#1167).
#   「한국 점자 규정」 제7항(99행)·제28항(1329행)이 로마자를 「통일영어점자 규정」에 맡긴다.
#   gold 영어책 12권 영어 줄: `to` 풀어씀 ⠞⠕ 6,777 : ⠖ 0 · `by` ⠃⠽ 929 : 0(holdout 제외, 2026-10-07).
#   정방향은 쓰지 않고, 역점역이 옛 EBAE 책을 되짚을 때만(`ebae=True`·역맵) 쓴다 — ble·ation 과 같은 처리.
EBAE_ONLY_WORDSIGNS: dict[str, str] = {"to": "⠖", "by": "⠴", "into": "⠔⠖"}

# ── 3. 첫글자 약자 — 기호표 + 첫 글자 ────────────────────────────────────────
INITIAL_5: dict[str, str] = {          # 점5(⠐) + 글자
    "day": "⠙", "ever": "⠑", "father": "⠋", "here": "⠓", "know": "⠅",
    "lord": "⠇", "mother": "⠍", "name": "⠝", "one": "⠕", "part": "⠏",
    "question": "⠟", "right": "⠗", "some": "⠎", "time": "⠞", "under": "⠥",
    "work": "⠺", "young": "⠽", "there": "⠮", "character": "⠡", "through": "⠹",
    "where": "⠱", "ought": "⠳",
}
INITIAL_45: dict[str, str] = {         # 점45(⠘) + 글자
    "upon": "⠥", "word": "⠺", "these": "⠮", "those": "⠹", "whose": "⠱",
}
INITIAL_456: dict[str, str] = {        # 점456(⠸) + 글자
    "cannot": "⠉", "had": "⠓", "many": "⠍", "spirit": "⠎", "world": "⠺",
    "their": "⠮",
}

# ── 4. 끝글자 약자 — 기호표 + 글자 (낱말 끝·중간) ────────────────────────────
FINAL_46: dict[str, str] = {           # 점46(⠨) + 글자
    "ound": "⠙", "ance": "⠑", "sion": "⠝", "less": "⠎", "ount": "⠞",
}
FINAL_56: dict[str, str] = {           # 점56(⠰) + 글자
    "ence": "⠑", "ong": "⠛", "ful": "⠇", "tion": "⠝", "ness": "⠎",
    "ment": "⠞", "ity": "⠽",
}
# ⚠ ation·ally 는 EBAE에 있고 UEB에서 폐지됐다. **정방향 점역에는 쓰지 않는다**(#932 · 원장 R-79).
#   「한국 점자 규정」 제28항이 로마자를 「통일영어점자 규정」(UEB)에 맡긴다. 종전엔 쓰고 있었는데
#   근거('코퍼스가 구 EBAE 관행')가 구판(2012) 실측이었다. 2027 gold 는 ation/ally 낱말 7개 중
#   EBAE꼴 0 · UEB꼴 6(`globalization` = …⠵⠁⠰⠝). 사전은 남긴다 — 역점역(`braille_back`)이
#   옛 EBAE 책을 읽을 때 쓴다.
FINAL_EBAE_ONLY: dict[str, str] = {"ation": "⠠⠝", "ally": "⠠⠽"}

# ── 5. 단축형(short form) — 낱말 전체가 일치할 때만 ──────────────────────────
SHORT_FORMS: dict[str, str] = {
    "about": "⠁⠃", "above": "⠁⠃⠧", "according": "⠁⠉", "across": "⠁⠉⠗",
    "after": "⠁⠋", "afternoon": "⠁⠋⠝", "afterward": "⠁⠋⠺", "again": "⠁⠛",
    "against": "⠁⠛⠌", "almost": "⠁⠇⠍", "already": "⠁⠇⠗", "also": "⠁⠇",
    "although": "⠁⠇⠹", "altogether": "⠁⠇⠞", "always": "⠁⠇⠺",
    # before = bef(⠆⠋) — 통일영어점자 단축형. 종전 ⠆⠿(be+for 를 이어 붙인 꼴)는 단축형이 아니다(#1184).
    #   gold 영어책(holdout 제외) 홀로 선 ⠆⠋ 343 : ⠆⠿ 0. beforehand 도 bef 를 그대로 쓴다(gold ⠆⠋⠓⠯).
    "because": "⠆⠉", "before": "⠆⠋", "beforehand": "⠆⠋⠓⠯", "behind": "⠆⠓", "below": "⠆⠇",
    "beneath": "⠆⠝", "beside": "⠆⠎", "between": "⠆⠞", "beyond": "⠆⠽",
    "blind": "⠃⠇", "braille": "⠃⠗⠇", "children": "⠡⠝", "conceive": "⠒⠉⠧",
    "could": "⠉⠙", "deceive": "⠙⠉⠧", "declare": "⠙⠉⠇", "either": "⠑⠊",
    "first": "⠋⠌", "friend": "⠋⠗", "good": "⠛⠙", "great": "⠛⠗⠞",
    "herself": "⠓⠻⠋", "him": "⠓⠍", "himself": "⠓⠍⠋", "immediate": "⠊⠍⠍",
    "its": "⠭⠎", "itself": "⠭⠋", "letter": "⠇⠗", "little": "⠇⠇",
    "much": "⠍⠡", "must": "⠍⠌", "myself": "⠍⠽⠋", "necessary": "⠝⠑⠉",
    "neither": "⠝⠑⠊", "oneself": "⠐⠕⠋", "ourselves": "⠳⠗⠧⠎",
    "paid": "⠏⠙", "perceive": "⠏⠻⠉⠧", "perhaps": "⠏⠻⠓", "quick": "⠟⠅",
    "receive": "⠗⠉⠧", "rejoice": "⠗⠚⠉", "said": "⠎⠙", "should": "⠩⠙",
    "such": "⠎⠡", "themselves": "⠮⠍⠧⠎", "thyself": "⠹⠽⠋", "today": "⠞⠙",
    "together": "⠞⠛⠗", "tomorrow": "⠞⠍", "tonight": "⠞⠝", "would": "⠺⠙",
    "your": "⠽⠗", "yourself": "⠽⠗⠋", "yourselves": "⠽⠗⠧⠎",
    # 10.9 표(`통일영어점자 규정_UEB2013.txt` 5450 · 5454 · 5464 · 5466 · 5467 · 5480행)의 -ing 꼴 여섯. 75개 단축형에 든다 —
    #   종전엔 69개만 있어 `receiving` 이 receiv+ 로 나갔다.
    "conceiving": "⠒⠉⠧⠛", "deceiving": "⠙⠉⠧⠛", "declaring": "⠙⠉⠇⠛",
    "perceiving": "⠏⠻⠉⠧⠛", "receiving": "⠗⠉⠧⠛", "rejoicing": "⠗⠚⠉⠛",
}

_WORD_RE = re.compile(rf"[A-Za-z'{MODIFIED_LETTERS}]+")
# 낱말 **안**의 아포스트로피 — 양옆이 로마자일 때만(제61항 ⠄). 홀로 선 `'` 는 제49항
# 작은따옴표일 수 있어 여기 안 걸린다.
_INNER_APOS_RE = re.compile(rf"(?<=[A-Za-z{MODIFIED_LETTERS}])'(?=[A-Za-z{MODIFIED_LETTERS}])")
_APOS_CELL = "⠄"
# UEB 10.1.2 · 10.2.2 — 아포스트로피 뒤 이 글자일 때만 앞 낱말에 단어 약자를 쓴다(#1543)
_APOS_SUFFIX = frozenset({"d", "ll", "re", "s", "t", "ve"})
# UEB 10.9.2 · Appendix 1(같은 파일 8837 · 9038 · 9059 · 9960행) — 줄임말을 그대로 쓰는 n't 꼴: couldn't = cdn't · mustn't = m/n't
_SHORTFORM_NT = frozenset({"could", "would", "should", "must"})


def iter_words(text: str) -> Iterator[str]:
    """text 안의 영어 낱말 토큰 — 이 모듈이 약자를 적용하는 단위 그대로.

    number_sign.py가 '영어 약자가 만든 ⠼'를 세는 데 쓴다(수표와 같은 점형이라 구분 필요).
    """
    return (m.group() for m in _WORD_RE.finditer(text))


# UEB — be(⠆)도 첫 음절을 이룰 때만 쓴다(#1180). gold 영어책(holdout 제외) 낱말 머리 be:
#   ⠆ — because 263 · being 114 · become 81 · became 73 · believe 58 · began 49 · below 48 · behind 40 …
#   풀어씀 — been 246 · better 184 · best 122 · beard 79 · beautiful 55 · beach 50 · benefits 32 · beauty 30 …
# 소리 마디를 철자로만 가르는 근사다: be 뒤가 홑 자음 + 모음(be-ca · be-li · be-ga · be-ne)이면 음절,
#   겹자음(bett · bell · begg)·모음(bea · bee)·낱말 끝 자음(bed · best)이면 아니다. being 은 음절이다.
#   철자로 안 갈리는 benefit(BEN-e-fit)은 목록으로 뺀다.
# ponytail: 철자 근사 — 발음 사전이 없어 be-n-e 꼴(benefit·beneath)은 목록으로만 가른다. 틀린 낱말이 보이면 목록에 더한다.
_BE_NOT_SYLLABLE = frozenset({"benefit", "benefits", "beneficial", "benefited", "benefiting", "benefactor"})
_VOWELS_Y = frozenset("aeiouy")


def _be_is_syllable(word: str) -> bool:
    if word.startswith("being"):
        return True
    if word in _BE_NOT_SYLLABLE:
        return False
    c, v = word[2:3], word[3:4]
    return bool(c) and c not in _VOWELS_Y and v in _VOWELS_Y and c != v


# 낱말 속 머리글자 약자를 규칙으로 못 가르는 gold 예외(#1216) — 낱말에 이 글자열이 들면 그 약자를 풀어 쓴다.
#   gold 수: severe 22(severely · perseveres 포함, 같은 ever 라도 fever 3 · clever 5 · several 43 은 약자) · colonel 6.
#   ponytail: 서너 번 이하인 것(antigone 3 · indonesia 2 · pioneer 2 · founder 2 · tournament 1 · centimeters 1)은 넣지 않았다 — 잔여를 0 까지 쫓지 않는다.
_INITIAL_SPELLED: dict[str, tuple[str, ...]] = {"ever": ("severe",), "one": ("colonel",)}


# 통일영어점자 10.10 Preference(`통일영어점자 규정_UEB2013.txt` 5666~5809행): 겹치는 약자 고르기. 낱말 전체 셀 수가 적은 쪽이
#   먼저다(10.10.2, 5670행). 같으면 차례대로 첫 음절 be · con · dis 를 씀(10.10.4, 5707행) · encea · enced · encer 의 ence 를 씀
#   (10.10.6, 5740행) · 머리글자 약자와 끝 묶음 약자를 덜 씀(10.10.7, 5750행) · 강약자 and · for · of · the · with 를 더 씀(10.10.3,
#   5688행) · 아래칸 묶음 약자를 덜 씀(10.10.5, 5725행). 그래도 같으면 앞자리에서 긴 약자를 쓴다.
#   점수는 (셀 수, -첫 음절, -ence, 머리 · 끝 약자, -강약자, 아래칸) 이고 작은 쪽이 이긴다. 낱말마다 더하는 값이라 뒤에서부터 채우는
#   표(동적 계획)로 낱말 전체의 최선을 고른다. 종전엔 왼쪽부터 긴 약자를 써 `happiness` 가 happ+in+ess(8칸)로 나갔다(ness 약자를 쓰면 7칸).
#   ponytail: 발음 · 형태소로 가르는 규칙(10.10.8 · 10.11 합성어 경계 · 10.7.5 here · name 음절)은 철자로 못 갈라 셀 수가 이긴다
#   (`whereas` · `enamel` 은 셀이 적은 쪽이 규정과 다르다). 발음 사전이 들어오면 그 조건을 이 점수 앞에 건다.
_STRONG_CONTRACTIONS = frozenset({"and", "for", "of", "the", "with"})
_LOWER_GROUPS = _LOWER_CELL | {"en", "in"}
# 10.7.2(5155~5156행) upon · these · those · whose · there 는 낱말 뜻이 남을 때만 쓴다(`coupon` · `hypotheses` 는 안 씀). 낱말 속에서는
#   here · where · there 하나 뒤에 붙은 합성어만 그 뜻이 남는다.
_WHOLE_WORD_INITIAL = frozenset({"upon", "these", "those", "whose", "there"})
_WHOLE_WORD_HEADS = frozenset({"here", "where", "there"})
# 10.8.3(5427~5428행) 규정이 낱말 다섯을 못 박아 ity 를 안 쓰게 한다(hoity-toity 는 붙임표에서 갈려 두 조각으로 온다).
_ITY_SPELLED = frozenset({"biscuity", "dacoity", "fruity", "hoity", "toity", "rabbity"})


def _syllable_follows(rest: str) -> bool:
    """10.6.1(4793~4795행) be · con · dis 뒤가 묵음 e(e · es · ed)뿐이면 낱말이 한 음절이라 첫 음절이 따로 없다(`cone`).

    뒤가 자음뿐인 꼴(`cont` · `dist`)은 줄임말일 수 있어 그대로 쓴다. 10.6.4(4859~4864행)가 줄임말에는 허용한다.
    """
    return rest not in ("e", "es", "ed")


def _group_options(word: str, i: int, ebae: bool, mid: bool, initial_syl: dict[str, str],
                   keys: list[str]) -> Iterator[tuple[int, str, tuple[int, ...]]]:
    """i 자리에서 쓸 수 있는 (글자 수, 셀, 점수). keys 차례(긴 약자 먼저)이고 맨 끝은 글자 하나다."""
    n = len(word)
    for k in keys:
        if not word.startswith(k, i):
            continue
        if k in initial_syl:
            # 첫머리 음절 약자는 뒤에 글자가 더 있어야 한다(be/con/dis 단독 아님)
            if i != 0 or mid or n <= len(k):
                continue
            # UEB — 첫 음절을 이룰 때만 쓴다. `dish` 는 d-i-sh 라 dis 가 음절이 아니다
            #   (규정 제39항 예문 `dishes` = di%es, #950)
            if k == "dis" and word[3:4] == "h":
                continue
            if k == "be" and not ebae and not _be_is_syllable(word):
                continue
            if not ebae and not _syllable_follows(word[len(k):]):
                continue
            cells = initial_syl[k]
            yield len(k), cells, (len(cells), -1, 0, 0, 0, 0)
        elif k in STRONG_GROUPS or k in EBAE_ONLY_GROUPS:
            if i == 0 and k in _NOT_WORD_INITIAL and not (mid and k not in _LOWER_CELL):
                continue
            if k in _LOWER_CELL:
                if i + len(k) >= n:
                    continue    # 아래칸 약자는 낱말 끝에도 못 온다
                # 옛 책 되짚기는 종전대로 한 칸 물러서면 윗칸 약자가 시작되는 자리면 그쪽을 쓴다(year = y+e+ar). 정방향은
                #   10.10.5 점수가 같은 일을 한다.
                if ebae and any(word.startswith(k2, i + 1) for k2 in STRONG_GROUPS if k2 not in _LOWER_CELL):
                    continue
            # 10.11.2(5835~5836행) h 가 따로 소리 나면 gh 를 안 쓴다. ng 뒤 h 는 늘 새 음절 머리다(long + hand).
            if k == "gh" and i and word[i - 1] == "n" and not ebae:
                continue
            cells = STRONG_GROUPS.get(k) or EBAE_ONLY_GROUPS[k]
            yield len(k), cells, (len(cells), 0, 0, 0, -(k in _STRONG_CONTRACTIONS), int(k in _LOWER_GROUPS))
        elif k in FINAL_EBAE_ONLY:
            if i == 0:          # 끝글자 약자는 낱말 첫머리에 못 온다
                continue
            yield len(k), FINAL_EBAE_ONLY[k], (2, 0, 0, 1, 0, 0)
        elif k in FINAL_46 or k in FINAL_56:
            if i == 0 and not mid:      # 낱말 첫머리만 막는다 — 단축형 뒤 조각은 첫머리가 아니다(`blindness` = bl;s, #1582)
                continue
            # 10.8.4(5431~5432행) en · in 으로 끝난 낱말에 여성 어미 ess 를 붙이면 ness 를 안 쓴다. ai 뒤 ness 는 ain + ess 뿐이다
            #   (ain 뒤 ness 는 nness 로 적힌다). eness · iness 는 happiness 꼴과 철자로 안 갈려 ness 를 쓴다.
            if not ebae and ((k == "ity" and word in _ITY_SPELLED) or (k == "ness" and word[i - 2:i] == "ai")):
                continue
            cells = ("⠨" + FINAL_46[k]) if k in FINAL_46 else ("⠰" + FINAL_56[k])
            yield len(k), cells, (2, 0, -(k == "ence" and word[i + 4:i + 5] in ("a", "d", "r")), 1, 0, 0)
        else:                    # 머리글자 약자 — 낱말 속에서도 쓴다(#1216)
            # UEB 10.7: 머리글자 약자는 낱말 첫머리만이 아니라 낱말 속에서도 쓴다 — gold `phone` = ⠏⠓⠐⠕ ·
            #   `money` = ⠍⠐⠕⠽ · `never` = ⠝⠐⠑ · `bought` = ⠃⠐⠳. 영어책(holdout 제외) 낱말 단위 전수 gold 만 약자
            #   1,645낱말 · 우리만 0(`V2/temp/n46/e9/ini_census.py`). 종전엔 첫머리에서만 써 낱말 속에서 다 풀어 적었다.
            #   EBAE(옛 책 되짚기)는 종전대로 첫머리에서만.
            if i != 0 and ebae:
                continue
            if i != 0 and any(w in word for w in _INITIAL_SPELLED.get(k, ())):
                continue
            if i != 0 and k in _WHOLE_WORD_INITIAL and not ebae and word[:i] not in _WHOLE_WORD_HEADS:
                continue
            # 10.7.4(5194~5195행) ever 는 앞 글자가 e · i 면 안 쓴다 — `believer` = 2liev] · `McKeever` = ,mc,keev] ·
            #   `thievery` = ?iev]y. 강세 조건(severity · revere)은 발음이 있어야 해 그대로 둔다.
            if k == "ever" and i and word[i - 1] in "ei":
                continue
            cells = ("⠐" + INITIAL_5[k]) if k in INITIAL_5 else ("⠘" + INITIAL_45[k]) if k in INITIAL_45 \
                else ("⠸" + INITIAL_456[k])
            yield len(k), cells, (2, 0, 0, 1, 0, 0)
    yield 1, ALPHABET.get(word[i], word[i]), (1, 0, 0, 0, 0, 0)


def _apply_groups(word: str, ebae: bool = False, mid: bool = False) -> str:
    """소문자 낱말 → 약자 적용 셀열. 겹치는 약자는 10.10 차례로 고르고(위 점수), 위치 제약을 지킨다.

    `ebae=True` 는 역점역 왕복 검사 전용이다 — 옛 EBAE 책 줄(`DON,N` = donation)을 되짚는다. 이 길은 종전대로 왼쪽부터 긴 약자를 쓴다.
    `mid=True` 는 이 조각이 낱말 첫머리가 아니라는 뜻이다(아포스트로피 뒤 조각 #1543 · 단축형 뒤 조각 #1582) — 첫머리 음절
    약자(be · con · dis)를 안 쓰고, 첫머리에 못 오던 윗칸 약자 ing 와 끝 묶음표(ness · ance …)는 쓴다. UEB Appendix 2 `O'Connor` = ,o',connor · `Ch'ing` = ,*'+.
    아래칸 약자(ea · bb …)는 앞이 글자가 아니라 그대로 못 쓴다(`sou'east` = s\\'ea/).
    """
    initial_syl = {**WORD_INITIAL_SYLLABLE, **EBAE_ONLY_INITIAL} if ebae else WORD_INITIAL_SYLLABLE
    keys = sorted(set(STRONG_GROUPS) | (set(FINAL_EBAE_ONLY) | set(EBAE_ONLY_GROUPS) if ebae else set())
                  | set(initial_syl)
                  | set(FINAL_46) | set(FINAL_56)
                  | set(INITIAL_5) | set(INITIAL_45) | set(INITIAL_456),
                  key=lambda k: (-len(k), k in _LOWER_CELL))
    if ebae:
        out: list[str] = []
        i = 0
        while i < len(word):
            step, cells, _ = next(_group_options(word, i, ebae, mid, initial_syl, keys))
            out.append(cells)
            i += step
        return "".join(out)
    # 종전 덧댄 예외 둘(year 의 ea 대신 ar · 낱말 속 one · there 뒤 d · n · r 이면 풀어씀)은 10.10.5 · 10.10.7 점수가 맡는다.
    n = len(word)
    best: list[tuple[tuple[int, ...], str]] = [((0,) * 6, "")] * (n + 1)
    for i in range(n - 1, -1, -1):
        pick = None
        for step, cells, score in _group_options(word, i, ebae, mid, initial_syl, keys):
            rest_score, rest_cells = best[i + step]
            total = tuple(a + b for a, b in zip(score, rest_score))
            if pick is None or total < pick[0]:
                pick = (total, cells + rest_cells)
        best[i] = pick
    return best[0][1]


# 대문자 런 / 대문자 아닌 런 — 혼합 낱말의 대문자 표기 단위(#934)
_CASE_RUN_RE = re.compile(rf"[A-Z{_MODIFIED_UPPER}]+|[^A-Z{_MODIFIED_UPPER}]+")
# 이름꼴 낱말(#1685): 첫 토막은 대문자 + 소문자 하나 이상, 뒤 토막은 대문자 + 소문자 둘 이상
_NAME_CASE_RE = re.compile(r"[A-Z][a-z]+(?:[A-Z][a-z]{2,})+")


def _is_element_seq(word: str) -> bool:
    """낱말 전체가 원소 기호(대문자 + 소문자 0~1자)의 이음인가 — HCl·NaCl 은 예, ABd·SDGs 는 아니오.
    대문자 약어 복수(`CFCs` · `PCs`)는 끝 `Cs` 가 세슘과 같은 꼴이어도 약어다(#1900). 통일영어점자 8.6.3
    (규정서 3789행 `ABCs ,,abc,'s` · 3843행 `CDs ,,cd,'s`)대로 대문자 단어표 + 종료표로 적는다."""
    from semojum_braille.encoder.kor_math_rules import _ELEMENTS   # 순환 import 회피(지연)
    return bool(word) and not re.fullmatch(r"[A-Z]{2,}s", word) and all(
        t in _ELEMENTS for t in re.findall(r"[A-Z][a-z]?|.", word))


def _is_abbrev(word: str) -> bool:
    """약어·단위인가 — 전부 대문자(ATP·DNA)이거나 대소문자가 섞인 형태(mV·pH·mmHg).

    첫 글자만 대문자인 보통 낱말(The·Korea)은 약어가 아니므로 제외한다.

    ⚠ **이 판정이 참이라고 해서 규정이 축소를 막는 것은 아니다**(원장 R-126). 통일영어점자
    10.12.2(`통일영어점자 규정_UEB2013.txt` 6056~6058행)는 약어·두문자어에 **축소를 쓰는 것이
    기본**이고, 10.12.1(6032~6036행)은 글자를 따로 읽는 것이 확인될 때만 쓰지 말라는 **예외**다
    ("In case of doubt, use the contraction", 6035~6036행). 「한국 점자 규정」 제28항(재추출
    1329행)·제32항(1650~1651행)이 국어 문장 안 로마자를 통째로 통일영어점자에 넘기므로 그
    기본이 그대로 걸린다. 한국 규정이 축소를 막는 자리는 둘인데 **막는 폭이 다르다** —
    제37항(1795~1796행)은 **단어 약자 29개만** 막고 묶음 약자는 오히려 쓰라고 하지만(제69항도
    같다. 예문 `min` = ⠍⠔, 2696행), 과학 제1항(4309~4310행)은 원소 기호를 **「약자로 적지 않는
    1급 점자」** 로 적게 해 **묶음 약자까지 막는다**(아래 `_is_element_seq` 갈래가 그것이다).

    **이 판정이 축소를 끄는 것은 두문자어에 한해 판정 수단이 없기 때문이다.** 10.12.1 의 조건은
    낱말을 어떻게 읽는지를 알아야 하는데 엔진에 그 값이 없어(규정이 든 방법인 「글 또는 표준
    사전」도 없다) 「글자를 따로 읽는 약어가 대부분」인 쪽에 맞춰 두었다. 말뭉치 467,122문장에서
    축소 쪽 gold 15,533자리 : 풀어 쓴 쪽 11,837자리로 갈리고, 교과서 gold 는 한 권(EBS-E26-016)
    안에서 MERCOSUR 는 축소, ASEAN·UNCCD 는 풀어 적는다.

    ⚠ **판정 수단이 없다는 말이 이 판정이 닿는 범위 전부에 통하지는 않는다.** `STEP`·`NOW`·`START`
    처럼 **전부 대문자로 조판된 보통 낱말**은 약어도 두문자어도 아니라 10.12 의 대상 자체가
    아니고(표제 6031행 · 본문 6056~6057행 "abbreviations and acronyms"), 낱말 목록만 있으면
    판정된다. 전부 대문자인 제37항 29낱말도 닫힌 목록이라 판정된다(`_spell_out` 참조 —
    `EVERY` 가 ⠠⠠⠑⠧⠑⠗⠽ 로 나가는데 제37항 꼴은 ⠠⠠⠐⠑⠽ 다). 그 범위는 R-126 에 별건으로 적었다.
    """
    letters = [c for c in word if c.isalpha()]
    if len(letters) < 2:
        return False
    if all(c.isupper() for c in letters):
        return True
    return any(c.isupper() for c in letters[1:])


def _groups_only(word: str, ebae: bool = False, uncontracted: bool = False, mid: bool = False) -> str:
    """안쪽 아포스트로피에 붙은 조각 — 단어 약자 · 줄임말 없이 글자 묶음 약자만(UEB 10.1.2 · 10.2.2 의 'standing alone'
    이 아니다, #1543). 앞 조각이 묶음 하나로 남아도 단어 약자로 안 읽힌다(`th'n` = ?'n · `Ch'ing` = ,*'+)."""
    if not word or uncontracted or _is_abbrev(word):
        return translate_word(word, ebae, uncontracted)
    return (_CAPITAL if word[0].isupper() else "") + _apply_groups(word.lower(), ebae, mid)


def translate_word(word: str, ebae: bool = False, uncontracted: bool = False) -> str:
    """영어 낱말 하나 → Grade 2 점자. 변형 글자는 약자를 다 매긴 뒤 셀로 바꾼다(위 `_render_modified`)."""
    return _render_modified(_translate_word(word, ebae, uncontracted))


_LOUIS_BROKEN: list[str] = []      # 표를 못 읽은 까닭(한 번 경고하고 그 뒤로는 우리 규칙)


@lru_cache(maxsize=65536)
def _louis_word(word: str) -> str | None:
    """UEB 2급 낱말 약자를 liblouis en-ueb-g2 표로 낸다(P-21 (라), 대표 결정 2026-11-27). 표는 `liblouis/tables/` 에 고치지 않은
    사본으로 두고 `louis_tables`(liblouis C 소스를 옮긴 LGPL-2.1-or-later 모듈)가 읽는다. 형태소 · 발음 경계 약자(UEB 10.9 ·
    10.11)처럼 사전이 있어야 갈리는 자리를 표의 낱말 목록이 가른다.
    표가 정의하지 않은 글자(병음 `ǜ` · `Ǻ` 같은 악센트 16자, B-23 검토 1)는 None 이라 부르는 쪽이 우리 규칙으로 간다.
    표 폴더를 못 읽으면(엔진을 옮기며 데이터가 빠진 경우, 검토 3) 한 번 경고하고 그 뒤로 None."""
    if _LOUIS_BROKEN:
        return None
    try:
        from semojum_braille.encoder import louis_tables   # 엔진 저장소에 표 파서를 안 옮긴 판(법무 확인 전)도 우리 규칙으로 돈다
        louis_tables.get_table()
    except Exception as e:                        # 표 · 파서가 빠졌거나 깨짐(재검토: 깨진 표의 IndexError 도)
        _LOUIS_BROKEN.append(repr(e))
        logging.getLogger(__name__).warning("liblouis 표를 못 읽어 영어 약자를 우리 규칙으로 낸다: %r", e)
        return None
    try:
        out = louis_tables.translate_word(word)
    except ValueError:                            # 표가 정의하지 않은 글자 — 이 낱말만 우리 규칙으로
        return None
    # 머리 1종 지시자 ⠰ 는 떼고 문맥으로 정하는 우리 길(`translate` 의 grade1)에 맡긴다.
    return out[1:] if out.startswith("⠰") else out


# liblouis 3.20 표에 예외가 없어 통일영어점자 규정서와 다르게 나오는 낱말. 우리 규칙은 규정서대로 낸다.
#   hoity-toity 는 ity 약자를 안 쓴다(10.8.3, 규정서 5428 · 9783행. 붙임표 앞뒤를 따로 옮기므로 두 낱말로 든다) ·
#   mod cons = mod 3s(10.6.4, 4873 · 9936행)
_LOUIS_EXCEPT = frozenset({"hoity", "toity", "cons"})
# ain 뒤 여성 어미 ess 는 ness 약자를 안 쓴다(10.8.4, 5431~5432행 · 10.10.2 But captainess = capta9ess 5686행). liblouis 는
#   chieftainess 만 맞고 captainess · villainess 를 ness 로 줄였다. 우리 규칙(`_apply_groups` 10.8.4 자리)은 ainess 를 다 맞힌다.
#   en 뒤(citizeness · heatheness 5436~5437행)는 liblouis 가 맞고 우리 규칙이 틀려 liblouis 에 둔다.
_LOUIS_RULES_SUFFIX = ("ainess", "ainesses")
# 표 파서(`louis_tables`)가 옮긴 범위는 글자와 낱말 안 아포스트로피뿐이다(숫자 모드 · 문장 부호 안 옮김). `7th` · `www.sch.kr` ·
#   바깥 작은따옴표 `'hello'` 는 우리 규칙으로.
_LOUIS_SCOPE_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def _louis_ok(word: str) -> bool:
    low = word.lower()
    return (bool(_LOUIS_SCOPE_RE.fullmatch(word)) and not (len(word) > 1 and word.isupper()) and not _letter_run(word)
            and low not in _LOUIS_EXCEPT and not low.endswith(_LOUIS_RULES_SUFFIX))


# 같은 글자를 대소문자로 짝지어 이은 낱말(유전자형 `AABbDd` · `AaBb` · `Tt` · `aabb`)은 낱자 나열이지 영어 낱말이 아니다. liblouis 는
#   `bb` 를 묶음 기호 ⠆ 로 줄였다(eval 21:31, 001 생명과학 해설 24곳 · 14쪽, 정답 ⠃⠃). 지금 엔진 규칙으로 둔다(pm 21:31).
_LETTER_PAIRS_RE = re.compile(r"(?:([A-Za-z])(?i:\1))+")


def _letter_run(word: str) -> bool:
    """영어 낱말 꼴(모두 소문자 · 모두 대문자 · 첫 글자만 대문자)이 아닌 대소문자 섞임은 낱자 나열이다.
    다른 대립 유전자를 이은 유전자형 `ACACbbDd` · `AACBbdd` 는 같은 글자 짝 정규식에 안 걸려 liblouis 가 `bb` 를 ⠆ 로
    줄였다(eval 00:02, 001 해설 43쪽 4칸 · pm 00:02 거름 넓히기). `iPhone` · `McDonald` 같은 이름도 우리 규칙으로 간다."""
    letters = re.sub(r"[^A-Za-z]", "", word)
    return bool(_LETTER_PAIRS_RE.fullmatch(word)) or not (
        letters.islower() or letters.isupper() or (letters[:1].isupper() and letters[1:].islower()))


def _translate_word(word: str, ebae: bool = False, uncontracted: bool = False) -> str:
    # 대문자로만 된 낱말(`WHO` · `CAN` · `IT`)은 약어라 우리 규칙으로 둔다 — liblouis 는 낱말 약자를 붙였다(`,,c`).
    # 역점역 왕복(`ebae`)은 옛 EBAE 책 규칙이라 우리 규칙으로. 되돌리기 `ENG_ENGINE=rules`(호출 때 읽음).
    if not uncontracted and not ebae and os.environ.get("ENG_ENGINE", "liblouis") == "liblouis" and _louis_ok(word):
        out = _louis_word(word)
        if out is not None:
            return out
    return _translate_word_rules(word, ebae, uncontracted)


def _translate_word_rules(word: str, ebae: bool = False, uncontracted: bool = False) -> str:
    """영어 낱말 하나 → Grade 2 점자.

    전부 대문자인 낱말은 대문자 단어표 ⠠⠠ 를 앞세운다 — **「한글 점자」 제28항 [붙임]**(재추출
    1480~1483행) "단어 전체가 대문자이거나 두 글자 이상 연속해서 대문자일 때에는 대문자 단어표
    ⠠⠠을 그 앞에 적는다". 2026-07-19(`1e50da39`)에 이 쪽을 넣어 표 축 dev 20.5 → 24.4 를 되찾았다.
    그 커밋이 근거로 적은 「제35항 [붙임]」은 **장을 안 밝혀 둘로 읽힌다** — 「한글 점자」 제35항
    (1720행)은 로마자와 숫자가 이어 날 때의 종료표 조항이고 [붙임]이 없지만, **「수학 점자」
    제35항 [붙임]**(3731~3732행)은 "기하에서 대문자가 연이어 나타날 때에는 그 앞에 대문자 단어표
    ⠠⠠을 적는다" 로 이 동작 그대로다. 아마 그쪽을 가리켰을 것이다.

    약어·단위는 축약하지 않고 글자 그대로 적는다. **이 쪽은 규정 근거가 없다**(원장 R-126,
    `_is_abbrev` 설명문 참조). 같은 커밋이 든 ATP·mV·pH·mmHg 에는 축소가 걸리는 글자열이 하나도
    없으므로 그때의 표 축 회복이 축소 끄기에서 나왔을 수는 없다. 다만 「대문자 단어표에서 나왔다」
    쪽도 **같은 자(kpi_v2 표 축)로 다시 재지는 않았다** — 뒤집는 팔은 말뭉치로만 쟀다(R-126).
    """
    if not word:
        return ""
    # ── 낱말 안 아포스트로피 (#513 · 원장 R-26) ────────────────────────────────
    # 「한국 점자 규정」 제61항 — 아포스트로피(’)는 `'`(⠄) 한 칸이다. 종전에는 ASCII
    # 작은따옴표가 표에 없어 `ALPHABET.get(c, c)` 를 그대로 빠져나가 **점자 출력에
    # 점자가 아닌 글자**가 실렸다(`don't` -> ⠙⠕⠝'⠞).
    # ★ 자리마다 잘라 각각 점역하고 ⠄ 로 잇는다. 단어 약자는 UEB 10.1.2 · 10.2.2(`통일영어점자 규정_UEB2013.txt`
    #   4400~4410 · 4477~4486행)대로 아포스트로피 뒤가 d · ll · re · s · t · ve 일 때 앞 조각에만 쓴다(`can't` = c't ·
    #   `this'd` = ?'d). 그 밖은 풀어 적고(`this'n` = ?is'n · `d'you` = d'y\, #1543), 뒤 조각은 낱말 첫머리가 아니다.
    #   종전(#513)엔 조각마다 따로 점역해 `be'ave` 가 2'ave · `more'n` 이 m'n 으로 나갔다.
    # ⚠ 낱말 **안**(양옆이 로마자)일 때만이다. 홀로 선 `'` 는 제49항 작은따옴표일 수
    #   있어 건드리지 않는다(제품 경로는 따옴표를 먼저 처리한다).
    if _INNER_APOS_RE.search(word):
        parts = _INNER_APOS_RE.split(word)
        low0 = parts[0].lower()
        if parts[1].lower() == "t" and low0.endswith("n") and low0[:-1] in _SHORTFORM_NT and not uncontracted:
            head = (_CAPITAL if parts[0][0].isupper() else "") + SHORT_FORMS[low0[:-1]] + ALPHABET["n"]
        else:
            head = (translate_word(parts[0], ebae, uncontracted) if parts[1].lower() in _APOS_SUFFIX
                    else _groups_only(parts[0], ebae, uncontracted))
        return _APOS_CELL.join([head] + [_groups_only(p, ebae, uncontracted, mid=True) for p in parts[1:]])
    letters = [c for c in word if c.isalpha()]
    # 이름꼴(`SmithInge` · `McKeever` · `YouTube`)은 약어가 아니라 낱말이다(#1685). 「통일영어점자 규정」 10.4.3 예(재추출 4638행)
    #   `SmithInge` = `,smi?,+e` · 10.7.4 예(5211행) `McKeever` = `,mc,keev]`. 대문자 자리에서 토막 내 토막마다 ⠠ 를 달고 약자를
    #   매긴다. 약자는 대문자 자리를 넘지 않고, 뒤 토막은 낱말 첫머리가 아니라 ing 를 쓴다(10.4.3). 뒤 토막은 소문자 둘 이상만
    #   보고, 대문자 바로 뒤가 같은 글자 소문자인 토막(`Aa` · `Bb`)이 있으면 유전자형이라 뺀다. 원소 기호 · 유전자형(`HCl` ·
    #   `AaBbdd`)은 아래 약어 갈래 그대로다.
    segs = re.findall(r"[A-Z][a-z]+", word) if not uncontracted and _NAME_CASE_RE.fullmatch(word) else []
    if segs and all(s[0].lower() != s[1] for s in segs):
        return "".join(_CAPITAL + _apply_groups(s.lower(), ebae, mid=k > 0) for k, s in enumerate(segs))
    if _is_abbrev(word):
        if all(c.isupper() for c in letters):
            return "⠠⠠" + "".join(ALPHABET.get(c.lower(), c) for c in word)
        # 대소문자 혼합(mV·mmHg·ABd) — 약자는 쓰지 않는다. 대문자 표기는 통일영어점자대로(#934):
        #   홑 대문자는 ⠠ 하나(mV·AaBb), 둘 이상 이어지면 대문자 단어표 ⠠⠠ 를 쓰고
        #   같은 낱말에 소문자가 이어지면 대문자 종료표 ⠠⠄ 로 닫는다.
        #   2027 gold: `ABd` = ⠠⠠⠁⠃⠠⠄⠙ · `HFCs` = ⠠⠠⠓⠋⠉⠠⠄⠎ · `SDGs` = ⠠⠠⠎⠙⠛⠠⠄⠎.
        #   ⚠ 원소 기호로 끊기는 낱말(HCl · NaCl · CaCO)은 종전대로 원소마다 ⠠ 다 — 「과학 점자」
        #   제1항이 원소 기호를 제29항 로마자로 적게 하고 gold 도 `HCl` = ⠠⠓⠠⠉⠇ 로 쓴다.
        if _is_element_seq(word):
            return "".join((_CAPITAL + ALPHABET.get(c.lower(), c)) if c.isupper()
                           else ALPHABET.get(c, c) for c in word)
        out = []
        for m in _CASE_RUN_RE.finditer(word):
            run = m.group()
            cells = "".join(ALPHABET.get(c.lower(), c) for c in run)
            if not run[0].isupper():
                out.append(cells)
            elif len(run) == 1:
                out.append(_CAPITAL + cells)
            else:
                out.append(_CAPITAL * 2 + cells + ("⠠⠄" if m.end() < len(word) else ""))
        return "".join(out)
    if uncontracted:
        # 영어 1급(#1189) — 약자 없이 글자대로. 대문자 표기는 위 약어 갈래가 이미 맡았고 여기 오는 것은
        #   첫 글자만 대문자이거나 전부 소문자인 낱말이다. gold 초등 두 권 `Read and Write` = ⠠⠗⠑⠁⠙⠀⠁⠝⠙⠀⠠⠺⠗⠊⠞⠑.
        return (_CAPITAL if word[0].isupper() else "") + "".join(ALPHABET.get(c.lower(), c) for c in word)
    low = word.lower()
    caps = _CAPITAL if word[0].isupper() else ""
    if low in WORDSIGNS:
        return caps + WORDSIGNS[low]
    if ebae and low in EBAE_ONLY_WORDSIGNS:
        return caps + EBAE_ONLY_WORDSIGNS[low]
    if low in SHORT_FORMS:
        return caps + SHORT_FORMS[low]
    return caps + ((not ebae and _shortform_in_word(low)) or _apply_groups(low, ebae))


# 통일영어점자 10.9.3(`통일영어점자 규정_UEB2013.txt` 5576~5621행) — 부록 1 목록 밖 긴 낱말에서도 쓰는 단축형 열 개.
#   (단축형, 낱말 첫머리에서만, 뒤가 모음 · y 이면 안 씀). `rebrailled` = rebrld · `Greatorex` = ,grtorex · `godchildren` = god*n ·
#   `quickly` = qkly 이고 `Blindoc` = ,bl9doc(뒤가 모음) · `Linkletter` = ,l9klett](첫머리 아님)는 풀어 쓴다(#1582).
#   ⚠ 10.9.2(a) 부록 1 Shortforms List 낱말(declaring · newsletter · repaid …)은 ICEB 목록이라 싣지 않는다 — ICEB 글은
#   엔진 패키지 밖이다. 옛 EBAE 되짚기(`ebae=True`)는 규칙이 달라 안 쓴다.
_SF_IN_WORD = (("braille", False, False), ("great", False, False), ("children", False, True),
               ("blind", True, True), ("first", True, True), ("friend", True, True), ("good", True, True),
               ("letter", True, True), ("little", True, True), ("quick", True, True))


def _shortform_in_word(low: str) -> str | None:
    """긴 낱말 안 단축형(10.9.3)을 쓴 셀열. 걸리는 자리가 없으면 None. 사이 조각은 묶음 약자로(뒤 조각은 낱말 첫머리가 아니다)."""
    parts, start, i = [], 0, 0
    while i < len(low):
        for sf, head, no_vowel in _SF_IN_WORD:
            nxt = low[i + len(sf):i + len(sf) + 1]
            if low.startswith(sf, i) and (i == 0 or not head) and not (no_vowel and nxt in _VOWELS_Y):
                if start < i:
                    parts.append(_apply_groups(low[start:i], mid=start > 0))
                parts.append(SHORT_FORMS[sf])
                i = start = i + len(sf)
                break
        else:
            i += 1
    if not parts:
        return None
    if start < len(low):
        parts.append(_apply_groups(low[start:], mid=True))
    return "".join(parts)


# 1종 지시자 ⠰ (「한글 점자」 제32항 → 통일영어점자 위임 · 원장 C-99) ─────────────────────
# 홀로 선 낱자·낱자열이 약자와 셀이 같으면 약자로 읽힌다(V = very · CD = could · AB = about).
# 그 앞에 ⠰ 를 적어 "글자 그대로" 임을 밝힌다. 표에서 뽑으므로 a·i·o(약자 아님)는 저절로 빠진다.
_GRADE1 = "⠰"
_WORDSIGN_CELLS = frozenset(v for v in WORDSIGNS.values() if len(v) == 1 and v in ALPHABET.values())
_SHORTFORM_CELLS = frozenset(v for v in SHORT_FORMS.values() if all(c in ALPHABET.values() for c in v))
# 10.9.3 — 긴 낱말 안에서도 쓰는 단축형(글자로만 된 것). (셀, 어디서나 쓰는가)
_SHORTFORM_HEADS = tuple((SHORT_FORMS[w], w in ("braille", "great"))
                         for w in ("braille", "great", "blind", "friend", "good", "letter", "little", "quick"))
_VOWEL_Y_CELLS = frozenset(ALPHABET[c] for c in "aeiouy")


def _looks_contracted(word: str) -> bool:
    """글자 그대로 적은 낱말이 약자와 셀이 같은가 — 홑 낱자는 단어 약자, 둘 이상은 단축형."""
    if not (word.isascii() and word.isalpha()):
        return False
    # 낱말 안쪽 대문자는 대문자표 ⠠ 가 셀 사이에 끼어 약자 모양이 깨진다 — `aB` = ⠁⠠⠃ 는 about(⠁⠃)로
    #   안 읽힌다. gold 001 p0115 유전자형 `AB, Ab, aB, ab` 도 aB 만 ⠰ 가 없다.
    if len(word) > 1 and not (word.isupper() or word[1:].islower()):
        return False
    cells = "".join(ALPHABET[c] for c in word.lower())
    if cells in (_WORDSIGN_CELLS if len(word) == 1 else _SHORTFORM_CELLS):
        return True
    # 통일영어점자 10.9.5 — 단축형으로 **시작하는** 긴 낱자열도 적는다(`BLCUP` = ;,,blcup). 긴 낱말
    #   안에서 단축형으로 읽히는 것은 10.9.3 의 열 개뿐이라 그 앞머리만 본다: braille·great 는 늘,
    #   blind·friend·good·letter·little·quick 은 뒤가 모음·y 가 아닐 때. 2027 gold `GDP` ⠰ 12/12 ·
    #   10.9.3 밖(ABC·ABO·ABD) 0/257(재현 `V2/temp/n14-acc/g1_prefix_measure.py`). 구판은 GDP 0/21(판본 역전).
    # 첫 글자만 대문자인 낱말(고유명사)도 본다 — 1lv 영어 `Grtsamada` 는 grt(great)로 시작한다(#1710). 보통 낱말은 단축형 머리
    #   글자로 시작하지 않는다(braille · great 는 뒤가 모음이라 brl · grt 가 아니고, 나머지는 뒤가 모음 · y 면 안 본다).
    # ponytail: 소문자 낱말은 약자 적용 경로가 따로라 안 본다.
    return (word.isupper() or word.istitle()) and any(
        cells.startswith(h) and (any_pos or cells[len(h):][:1] not in _VOWEL_Y_CELLS) for h, any_pos in _SHORTFORM_HEADS)


# 통일영어점자 2.6.1~2.6.3(1345~1426행) — 앞이 빈칸 · 붙임표 · 줄표(사이에 여는 괄호 · 따옴표 · 아포스트로피가 껴도 된다),
#   뒤가 빈칸 · 붙임표 · 줄표(사이에 마침표 · 쉼표 · 닫는 괄호 · 따옴표가 껴도 된다)면 "홀로 선다". 글자 · 숫자나 아래 기호에
#   붙으면 홀로 서지 않는다(`4th` 의 th · `www.sch.edu` 의 sch). 구간 밖 이웃 글자는 호출부가 `before` · `after` 로 넘긴다.
_NOT_ALONE_BEFORE = frozenset("./@_&+=#%*\\^~|$:;,!?)]}")
_NOT_ALONE_AFTER = frozenset("/@_&+=#%*\\^~|$([{")
# 홀로 선 낱말을 약자로 줄였더니 **다른 낱말의** 단어 약자 · 단축형과 셀이 같아지면 그 낱말로 읽힌다. 그때는 글자대로 적는다.
#   10.4.2(4609~4622행) 강약자 ch · sh · th · wh · ou · st(`Sh!` = ,sh6 · `St.` = ,st4 · `th'` = th') ·
#   10.9.4(5622~5632행) 단축형의 일부가 되는 묶음 약자(`Herf` = ,herf, herself 로 읽힘 · `mst` = mst, must 로 읽힘) ·
#   10.6.9(5019~5027행) 홀로 선 en(enough 로 읽힘, `en route` = en r\te). 목록이 아니라 셀 맞대기라 처음 보는 낱말에도 통한다.
_WORD_CELLS = {v: k for k, v in {**WORDSIGNS, **SHORT_FORMS}.items()}
# 10.9.6(5653~5659행) — 낱말 첫머리가 **아닌** 자리의 글자열이 단축형으로 읽히면 낱말 앞에 1종 낱말표 ⠰⠰ 를 적고 그 안에서는
#   약자를 하나도 안 쓴다(`Dobrljin` = ;;,dobrljin · `ozbrl` = ;;ozbrl). 낱말 속 어디서나 읽히는 단축형은 10.9.3(a)의 둘뿐이다.
_SF_ANYWHERE = ("brl", "grt")


def _alone_side(ch: str, attached: frozenset) -> bool:
    return not (ch.isascii() and ch.isalnum()) and ch not in attached


# 앞 세그에서 이미 점자가 된 끝 칸(영어 산문 줄, 호출부 `ctx.prev`). 빈칸이나 여는 부호 · 표지(2.6.2: 여는 따옴표 · 괄호 ·
#   글자체 표지 · 대문자표)로 끝나면 홀로 서고, 글자체 종료표(⠸⠄ 등)나 글자로 끝나면 앞 낱말이 이어진다 —
#   `<!강조>possession<!/강조>s` 의 s 는 낱말 끝이다(gold HS-REF-T26-013 …⠨⠝⠸⠄⠎).
_OPEN_TAILS = ("⠦", "⠠⠦", "⠘⠦", "⠸⠦", "⠐⠣", "⠨⠣", "⠸⠣", "⠠", "⠠⠠", "⠸⠂", "⠸⠶", "⠸⠆", "⠨⠂", "⠨⠶", "⠨⠆",
               "⠘⠂", "⠘⠶", "⠘⠆", "⠈⠂", "⠈⠶", "⠈⠆", "⠤", "⠠⠤")


def _cells_tail_alone(tail: str) -> bool:
    return not tail or tail[-1] in "⠀ " or tail.endswith(_OPEN_TAILS)


# 2.6.2 · 2.6.3 — 낱말과 빈칸 · 붙임표 · 줄표 사이에 껴도 되는 부호. 이 부호를 **건너 그 너머**가 빈칸 · 붙임표 · 줄표여야
#   홀로 선다. `p.m.` 의 p 는 마침표 너머가 m 이라 홀로 서지 않는다(gold EBS-E26-008 `#i p4m4` · `K.Allen` = .1,k4,all5 ·
#   `Q&A` = ,q@&,a, 모두 ⠰ 없음). 점자로 먼저 바뀐 닫는 부호(한글 꼴 포함)도 건넌다 — 그 밖의 셀(`&` = ⠈⠯)은 붙는다.
_OPEN_MARKS = frozenset("([{\"'“‘")
_CLOSE_MARKS = frozenset(",;:.…!?)]}\"'”’")
_CLOSE_CELLS = ("⠲⠲⠲", "⠠⠴", "⠴⠄", "⠐⠜", "⠨⠜", "⠸⠜", "⠠⠶", "⠠⠄", "⠨⠄", "⠸⠄", "⠈⠄", "⠘⠄", "⠐⠂", "⠰⠆",
                "⠲", "⠂", "⠆", "⠒", "⠖", "⠦", "⠴", "⠄", "⠐")


def _alone_before(left: str) -> bool:
    """left 는 낱말 바로 앞 글(호출부 이웃 + 구간 안 글, 가까운 쪽이 끝)."""
    i = len(left)
    while i and left[i - 1] in _OPEN_MARKS:
        i -= 1
    if not i:
        return True
    if "⠁" <= left[i - 1] <= "⣿":
        return _cells_tail_alone(left[:i])
    return _alone_side(left[i - 1], _NOT_ALONE_BEFORE)


def _alone_after(rest: str) -> bool:
    """rest 는 낱말 바로 뒤 글(구간 안 글 + 호출부 이웃)."""
    i = 0
    while i < len(rest):
        if rest[i] in _CLOSE_MARKS:
            i += 1
            continue
        tok = next((c for c in _CLOSE_CELLS if rest.startswith(c, i)), "")
        if not tok:
            break
        i += len(tok)
    if i == len(rest):
        return True
    if "⠁" <= rest[i] <= "⣿":
        return rest.startswith(("⠤", "⠠⠤"), i)       # 붙임표 · 줄표 셀만 홀로 선 쪽이다
    return _alone_side(rest[i], _NOT_ALONE_AFTER)


def _plain_if_misread(w: str, alone: bool) -> str | None:
    """약자로 적으면 다른 낱말로 읽히는 낱말의 글자 꼴(10.9.6 · 10.4.2 · 10.9.4 · 10.6.9). 해당 없으면 None."""
    low = w.lower()
    if any(low.find(s, 1) > 0 for s in _SF_ANYWHERE):
        return "⠰⠰" + translate_word(w, uncontracted=True)
    core = w.strip("'")
    lo = core.lower()
    if (not alone or not (core.isascii() and core.isalpha()) or _is_abbrev(core)
            or lo in WORDSIGNS or lo in SHORT_FORMS or _WORD_CELLS.get(_translate_word(lo), lo) == lo):
        return None
    head, tail = w[:len(w) - len(w.lstrip("'"))], w[len(w.rstrip("'")):]
    return head + (_CAPITAL if core[0].isupper() else "") + "".join(ALPHABET[c] for c in lo) + tail


# 「한글 점자」 제37항(재추출 1795~1851행) — 로마자표 **바로 뒤** 영어 낱말은 단어 약자를 쓰지 않고
#   알파벳과 묶음 약자로 풀어 적는다(`Can you` = `0,can`y` · rather = `ra!r` · in = `in`).
#   [붙임](1847~1848행) be·enough·his·in·was·were 는 로마자 종료표 앞에서도 풀어 적는다 — 예문
#   `be, his, was, were의` = `0be1`his1`was1`w]e4w`. 쉼표에 붙은 자리도 풀었으므로 문장 부호에
#   닿은 자리 전부로 읽는다(통일영어점자의 아래칸 단어 약자 규칙과 같은 방향).
_LOWER_WORDSIGNS = frozenset({"be", "enough", "his", "in", "was", "were"})
# 제37항이 든 낱말은 29개다(알파벳 단어 약자 23 + 아래칸 6). 강약자 child · shall · this · which · out · still 은 목록에 없어
#   로마자표 바로 뒤에서도 약자를 쓴다(`0*4` = child, #1582). 종전엔 단어 약자 표 전체에 걸어 이 여섯도 풀었다.
_R37_WORDS = frozenset({"but", "people", "be", "can", "quite", "enough", "do", "rather", "his", "every", "so", "in",
                        "from", "that", "was", "go", "us", "were", "have", "very", "just", "will", "knowledge", "it",
                        "like", "you", "more", "as", "not"})


_HYPHENS = frozenset("-‐‑⠤")
# 아래 점만 쓰는 문장 부호(통일영어점자 10.5.1 · 10.5.4 — 따옴표는 늘 아래 점으로 본다). 점자 셀로 먼저 바뀐 부호는 1 · 4점이
#   없는 셀이 아래 칸 부호다.
_LOWER_PUNCT = frozenset(",;:.!?\"'“”‘’…–—―") | _HYPHENS


def _is_lower_sign(ch: str) -> bool:
    return ch in _LOWER_PUNCT or ("⠁" <= ch <= "⣿" and not (ord(ch) - 0x2800) & 0x09)


def _lower_touch(side: str) -> bool:
    """낱말에 닿은 이웃(가까운 글자부터)이 아래 점만 쓰는 문장 부호인가. 점자 셀로 먼저 바뀐 부호는 셀 둘까지 본다 —
    닫는 괄호 `⠐⠜` 는 첫 셀만 아래 점이고 둘째 셀에 4점이 있다(10.5.1 `(not his)` = "<n 8">)."""
    if not side or side[0].isspace() or side[0] == "⠀":
        return False
    if not "⠁" <= side[0] <= "⣿":
        return side[0] in _LOWER_PUNCT
    return all(_is_lower_sign(c) for c in (side[:2] if "⠁" <= side[1:2] <= "⣿" else side[:1]))


def _seq_has_upper(text: str, m: re.Match, before: str, after: str) -> bool:
    """10.5.4 — 이 낱말이 든 빈칸 사이 줄(앞뒤 문장 부호까지)에 1 · 4점이 있는 셀이 있는가. 글자 · 숫자는 늘 있다."""
    left, right = before + text[:m.start()], text[m.end():] + after
    for side in (reversed(left), right):
        for ch in side:
            if ch.isspace() or ch == "⠀":
                break
            if not _is_lower_sign(ch):
                return True
    return False


def _spell_out(w: str, text: str, m: re.Match, lead: bool, b1: str = "", a1: str = "") -> bool:
    low = w.lower()
    if low not in _R37_WORDS or _is_abbrev(w):
        return False
    if lead and m.start() == 0:
        return True
    if low not in _LOWER_WORDSIGNS:
        return False
    before = text[m.start() - 1:m.start()] or b1
    after = text[m.end():m.end() + 1] or a1
    if low in ("in", "enough"):
        # 붙임표로 이어진 합성어 속(`mother-in-law`)은 구간 끝도 문장 부호도 아니다 — 10.5.3 · 10.5.4 대로 약자를 쓴다.
        #   1lv 로마자 짝 `기호는 mother-in-law 이다` = ⠴⠐⠍⠤⠔⠤⠇⠁⠺⠲.
        return any(c and not c.isspace() and c not in _HYPHENS for c in (before, after)) or (
            m.end() == len(text) and after not in _HYPHENS)
    return m.end() == len(text) or (after and not after.isspace()) or (before and not before.isspace())


def _spell_lower_wordsign(low: str, text: str, m: re.Match, before: str, after: str) -> bool:
    """한글 없는 영어 줄(로마자표 없음)의 아래칸 단어 약자 — 통일영어점자 그대로.

    10.5.1(4663~4700행) be · were · his · was 는 아래 점만 쓰는 문장 부호(붙임표 · 줄표 · 따옴표 포함)에 닿으면 풀어 쓴다
    (`his-and-hers` = his-&-h]s · `"Was that his?"` = 8,was t .1his80). 10.5.4(4762~4775행) in · enough 는 문장 부호에 닿은
    줄에 1 · 4점 셀이 하나도 없으면 풀어 쓴다(`Take enough.` = ,take 5\\<4 · `Come in, stay in.` = …in1 /ay in4) — 합성어
    속(`mother-in-law` = "m-9-law)은 글자가 있으니 약자다. gold 영어책 EBS-E26-008(홀드아웃 아님) 문장 부호에 닿은 자리
    풀어씀 43 : 약자 0(`WAS6` · `BE4` · `GET IN4` · `5\\<1`), 홀로 선 자리 약자 596.
    """
    left, right = (before + text[:m.start()])[::-1], text[m.end():] + after
    if low in ("in", "enough"):
        return (any(s[:1] and not s[:1].isspace() and s[:1] != "⠀" for s in (left, right))
                and not _seq_has_upper(text, m, before, after))
    return _lower_touch(left) or _lower_touch(right)


def translate(text: str, ebae: bool = False, grade1: str = "", uncontracted: bool = False,
              before: str = "", after: str = "") -> str:
    """영어 구간 문자열 → Grade 2 점자. 본문은 `_translate_impl`, 캐시 열쇠에 `ENG_ENGINE` 을 넣는다(B-23 검토 4)."""
    return _translate_cached(text, ebae, grade1, uncontracted, before, after, os.environ.get("ENG_ENGINE", "liblouis"))


@lru_cache(maxsize=4096)
def _translate_cached(text, ebae, grade1, uncontracted, before, after, engine):   # engine 은 캐시 열쇠로만 쓴다
    return _translate_impl(text, ebae, grade1, uncontracted, before, after)


translate.cache_clear = _translate_cached.cache_clear
translate.cache_info = _translate_cached.cache_info


def _translate_impl(text: str, ebae: bool = False, grade1: str = "", uncontracted: bool = False,
                    before: str = "", after: str = "") -> str:
    """영어 구간 문자열 → Grade 2 점자(낱말 단위 적용, 그 외 문자는 그대로).

    캐시가 붙은 이유 — `_break_offsets`가 줄바꿈 지점을 찾으려고 문자 위치마다 접두를
    통째로 재점역한다(O(n²)). 접두는 매번 다르지만 그 안의 **영어 구간은 같은 것이
    반복**된다. 실측(표 요소 1,662자): 호출 69,853회 중 서로 다른 입력은 8개.
    캐시로 그 요소 점역이 2,056ms → 664ms(3.1배), 출력은 바이트 동일이다.

    순수 함수라 캐시가 안전하다 — 입력 문자열만 보고 모듈 전역 표(WORDSIGNS·SHORT_FORMS)로
    변환한다. 표가 런타임에 바뀌지 않으므로 무효화할 일이 없다.

    grade1 — 한국어 문장 속 로마자 구간에서만 켠다(`translator._split_english`). "lead" 는 이
    문자열이 로마자표 ⠴ 바로 뒤에서 시작한다는 뜻이고 "cont" 는 구간 안에서 이어진다는 뜻이다.
    규정 예문 여섯 곳과 2027 gold 가 같은 세 갈래다(재현 `V2/temp/n14-acc/g1_measure.py`):
      로마자표 바로 뒤 첫 홑 낱자는 안 적는다(`v-x` 의 v · 제36항 표 V)     gold 0/4,896
      이어지는 약자꼴 홑 낱자는 적는다(`a, b, c` 의 b·c · `George V`)       gold 347/347
      두 글자 이상 약자꼴은 로마자표 바로 뒤라도 적는다(`CD 1장`)           gold 100/102
    ⚠ 구판 gold 는 셋 다 안 적는다(판본 역전). 구판 수치로 판정하지 말 것.

    uncontracted — 영어 1급(#1189, `constants.ENGLISH_GRADE1`). 약자가 없으니 1종 지시자 ⠰ 도 적지 않는다
    (gold 초등 두 권 `A` = ⠴⠠⠁⠲). 캐시 열쇠에 들어가야 해서 문맥 값을 여기서 읽지 않고 인자로 받는다.

    grade1 "eng" — 한글 없는 영어 줄에서 붙임표로 이어진 구간. ⠰ 는 "cont" 처럼 적고 제37항 [붙임] 대신 통일영어점자 아래칸 단어
    약자 규칙(10.5)을 쓴다.

    grade1 "label" — 한글도 없고 영어 산문도 아닌 줄(라벨 · 표 칸 · 홀로 선 낱말). 홀로 선 **두 글자 이상** 약자꼴(`CD` · `BLCUP`)에만
    ⠰ 를 적는다(통일영어점자 10.9.5, #1710). 홑 낱자는 원장 C-99 대로 안 적는다 — 그 근거(표 칸 · 그림 라벨의 홑 낱자)가 여러 글자
    약자꼴까지 덮지 않는다.

    before · after — text 앞뒤로 이어지는 글자 두어 개(호출부 세그와 그 뒤 줄 글에서). 첫 낱말 · 끝 낱말이 '홀로 서는가'(2.6) ·
    문장 부호에 닿았는가(10.5)를 가르는 데만 쓴다.
    """
    words = list(_WORD_RE.finditer(text))
    passage: dict[int, str] = {}
    # 대문자 구절표(UEB, #946) — 대문자로만 된 낱말이 빈칸만 사이에 두고 셋 이상 이어지면 ⠠⠠⠠ 로 열고
    #   ⠠⠄ 로 닫는다. 규정 제28항 예문 `WELCOME TO KOREA` = ⠠⠠⠠⠺⠑⠇⠉⠕⠍⠑⠀⠞⠕⠀⠅⠕⠗⠑⠁⠠⠄.
    #   낱말마다 ⠠⠠ 를 붙이던 종전 꼴은 UEB 가 아니다. 쉼표 등이 끼면(`DNA, RNA, ATP`) 구절로 안 본다.
    #   두 글자 이상 낱말만 센다 — 홑 대문자 나열(`A B C D` 표 머리·라벨)은 종전대로 둔다.
    run: list[int] = []

    def _flush() -> None:
        if len(run) >= 3:
            for j, k in enumerate(run):
                cells = "".join(ALPHABET.get(c.lower(), c) for c in words[k].group())
                passage[k] = ("⠠⠠⠠" if j == 0 else "") + cells + ("⠠⠄" if j == len(run) - 1 else "")
        run.clear()

    for k, m in enumerate(words):
        w = m.group()
        # EBAE(옛 책 되짚기)는 낱말마다 ⠠⠠ 다. 홑 대문자 나열(`A B C D` 라벨)은 구절이 아니다(2027 실물 001 p0156).
        caps = not ebae and len(w) >= 2 and w.isalpha() and w.isupper()
        if caps and run and text[words[run[-1]].end():m.start()].strip(" ") == "":
            run.append(k)
            continue
        _flush()
        if caps:
            run.append(k)
    _flush()
    out: list[str] = []
    last = 0
    for k, m in enumerate(words):
        out.append(text[last:m.start()])
        w = m.group()
        if uncontracted:
            out.append(passage.get(k) or translate_word(w, ebae, True))
            last = m.end()
            continue
        mark = (grade1 and not ebae and k not in passage and _looks_contracted(w)
                and not (grade1 == "lead" and k == 0 and m.start() == 0 and len(w) == 1)
                and not (grade1 == "label" and len(w) == 1))
        b1 = text[m.start() - 1] if m.start() else before[-1:]
        a1 = text[m.end()] if m.end() < len(text) else after[:1]
        alone = _alone_before(before + text[:m.start()]) and _alone_after(text[m.end():] + after)
        if grade1 in ("eng", "label") and not alone:
            mark = False
        # 수 바로 뒤 a~j 글자는 앞단이 수와 띄워 넘긴다(「수학 점자」 [다만], C5 방어). 그 빈칸은 홀로 선 자리가 아니다(`3ab`).
        if grade1 == "label" and re.search(r"[0-9⠼][ ⠀]*$", before + text[:m.start()]):
            mark = False
        # ★ 홀로 서지 않는 낱자 · 낱자열에는 1종 지시자를 적지 않는다(#2082). 통일영어점자 2.6.1~2.6.3
        #   (재추출 1345~1426행)이 "홀로 선다"를 빈칸 · 붙임표 · 줄표 사이로 못 박았고, 숫자나 마침표
        #   너머에 글자가 있으면 홀로 서지 않는다. 예: 5.7.1(2723~2724행) `p7` = `p#g` 대 홀로 선 `p. 7` = `;p4 #g` ·
        #   5.2(2625행) `22B` = `#bb,b` · `22p` = `#bbp` · 10.12.1(6043행) `W2N` = `,w#b,n` ·
        #   10.12.2(6063행) `G.B.S.` = `,g4,b4,s4`(마침표로 끊긴 머리글자에는 ⠰ 가 없다).
        #   판정은 위 `_alone_before` · `_alone_after` 에 이미 있는데 한국어 문장 속 구간("lead" · "cont")
        #   에서만 안 보고 있었다. 홀로 **선** 자리(`GDP` · `CD`)는 말뭉치와 교과서 gold 가 맞서 그대로 둔다(원장 R-133).
        #   [다만] 수 바로 뒤 소문자 a~j 는 수 모드에서 숫자로 읽히므로 홀로 서지 않아도 적는다 —
        #   제33항 예문(재추출 1676~1677행) `1998a, 1998b;` = `#aiih0a1 #aiih;b;2` · 통일영어점자 5.2(2625행)
        #   `22b` = `#bb;b` 대 `22B` = `#bb,b` · `22p` = `#bbp`.
        if not alone and not (b1.isdigit() and w[0] in "abcdefghij"):
            mark = False
        low = w.lower()
        if not ebae and k not in passage and (
                _spell_out(w, text, m, grade1 == "lead" and k == 0, b1, a1) if grade1 in ("lead", "cont") else
                low in _LOWER_WORDSIGNS and alone and _spell_lower_wordsign(low, text, m, before, after)):
            body = "".join(ALPHABET[c] for c in low) if low == "in" else _apply_groups(low)
            out.append((_CAPITAL if w[0].isupper() else "") + body)
            last = m.end()
            continue
        if not ebae and k not in passage:
            plain = _plain_if_misread(w, alone)
            if plain is not None:
                out.append(("" if plain.startswith("⠰⠰") or not mark else _GRADE1) + plain)
                last = m.end()
                continue
        # 홀로 서지 않은 조각(`7th` 의 th · `www.sch.kr` 의 sch)은 liblouis 표가 앞뒤 문맥 없이 홀로 선 낱말로 읽어 묶음 약자를
        #   풀어 버린다(⠞⠓). 그 조각은 문맥을 보는 우리 규칙으로(B-23).
        body = passage.get(k) or (translate_word(w, ebae) if alone else _render_modified(_translate_word_rules(w, ebae)))
        out.append((_GRADE1 if mark else "") + body)
        last = m.end()
    out.append(text[last:])
    return _render_modified("".join(out))


translate.__wrapped__ = _translate_impl   # 캐시 없는 원본(시험이 바이트 같음을 본다)
