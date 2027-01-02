"""하단 약자(EBAE lower signs) — 낱말 처음·끝에 올 수 없다.

로마자 런 안의 쉼표 ⠂ 가 'ea' 로 읽혀 `Ⅲ, Ⅳ` 가 `IIIEA IV` 로 나갔다.
`in`(⠔)·`en`(⠢)은 낱말 끝에 올 수 있으므로 이 규칙에서 뺀다.
"""
import pytest

from semojum_braille.encoder.translator import translate_plain
from braille_ascii import ascii_to_unicode
from semojum_braille.decoder.back import decode


def _양쪽(text: str, brf: str, want: str | None = None) -> None:
    """규정 셀을 가운데 두고 정방향 · 역방향을 따로 맞춘다(되읽기만 하면 둘이 같이 틀려도 통과한다)."""
    cells = ascii_to_unicode(brf, backtick="space")
    assert translate_plain(text) == cells
    assert decode(cells) == (want or text)


# 로마 숫자 — 「한글 점자」 제36항(`한국 점자 규정_재추출.txt` 1753~1763행): Ⅰ `0,i4` · Ⅱ `0,,ii4` · Ⅲ `0,,iii4`.
# Ⅳ 는 표에 없어 Ⅸ `0,,ix4` 와 같은 꼴로 폈다.
# 구간 안 쉼표는 영어 쉼표 1 — 제32항 1654행 `0a1`;b1`;c4w`
@pytest.mark.parametrize("text,brf,want", [
    ("구간 Ⅲ, Ⅳ", "@m$3`0,,iii1`,,iv4", "구간 III, IV"),        # 쉼표가 'ea' 로 새지 않는다
    ("서랍 Ⅰ과 Ⅱ", ',s"<b`0,i4@v`0,,ii4', "서랍 Ⅰ과 Ⅱ"),   # 홑 Ⅰ 도 제36항대로 되돌린다(원장 R-51)
])
def test_쉼표가_약자로_새지_않는다(text, brf, want):
    _양쪽(text, brf, want)

# `captain` 처럼 낱말 끝의 in(⠔)·en(⠢)은 그대로 약자다 — 기존
# test_back_roundtrip.py::test_로마자표_없는_영어줄을_읽는다[the captain in the garden] 가 지킨다.


# 둘째 낱자부터 1급 점자 기호표 ; — 제32항 1654행 `0a1`;b1`;c4w`, 대문자는 「수학 점자」 3349행 `0,a1`;,b1`;,c4`
@pytest.mark.parametrize("text,brf", [
    ("점 A, B, C를", '.s5`0,a1`;,b1`;,c4"!'),
    ("네 줄 OX, OR, OK의", "cn`.&`0,,ox1`,,or1`,,ok4w"),
    ("두 수 m, n은 자연수", "im`,m`0m1`;n4z`.<*,m"),
    ("함수 f, g의", "j5,m`0f1`;g4w"),
])
def test_로마자_나열이_쉼표에서_안_끊긴다(text, brf):
    """제32항 구간은 종료표까지다 — 쉼표에서 끊으면 뒤 글자가 한글로 읽힌다."""
    _양쪽(text, brf)
