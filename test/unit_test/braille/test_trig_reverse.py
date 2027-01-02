"""삼각함수 역맵 — 규정 제47항.

sin=⠖⠎ · cos=⠖⠉ · tan=⠖⠞ · sec=⠖⠤ · csc=⠖⠣ · cot=⠖⠳ 가 역맵에 통째로 없어
`tan x` 가 `∈얼옥` 으로 깨졌다. 규정 제11항 예시에서 바로 재현된다.

★ 표는 **정방향 `kor_math_rules._TRIG` 를 뒤집어** 만든다 — 손으로 적으면 어긋난다.
"""
import pytest

from braille_ascii import ascii_to_unicode
from semojum_braille.decoder.back import decode


@pytest.mark.parametrize("brf,expect", [
    ("6sx", "sin"), ("6cx", "cos"), ("6tx", "tan"),
])
def test_삼각함수를_읽는다(brf, expect):
    assert expect in decode(ascii_to_unicode(brf, backtick="space"), math=True)


def test_규정_제11항_예시():
    # tan x의 값은 (3+√5)/2 이다.
    d = decode(ascii_to_unicode("``6tx``w`$b'z``#b/(#c5>#e)``oi4`", backtick="space"))
    assert "tan" in d and "분의" in d and "√" in d, d


# 제47항 여섯 함수(`한국 점자 규정_재추출.txt` 3843~3855행). 제48항 `arc6s`(3873~3874행)와 제49항 `6sh` · `6ch` · `6th`
# (3889~3890행)는 그 앞뒤에 arc · h 를 붙인 꼴이다. 예문이 없는 나머지 여덟(arccos … coth)은 같은 꼴로 폈다.
_ART47 = {"sin": "6s", "csc": "6<", "cos": "6c", "sec": "6-", "tan": "6t", "cot": "6\\"}
_TRIG_RULE = {**_ART47, **{"arc" + k: "arc" + v for k, v in _ART47.items()}, **{k + "h": v + "h" for k, v in _ART47.items()}}


def test_정방향_표와_역맵이_규정과_같다():
    """두 표를 서로 대면 정방향이 틀려도 같이 뒤집혀 통과한다. 규정 셀에 각각 댄다."""
    from semojum_braille.encoder.kor_math_rules import _TRIG
    from semojum_braille.decoder.back import _MATH_REV_MULTI
    rule = {k: ascii_to_unicode(v) for k, v in _TRIG_RULE.items()}
    assert _TRIG == rule
    assert {k: _MATH_REV_MULTI.get(c) for k, c in rule.items()} == {k: k for k in rule}
