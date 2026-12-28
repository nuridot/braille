"""로마자표 없는 영문 문단(제29항 [다만])의 아래칸·낱자 단어 약자 역점역.

BRF 줄은 통일영어점자 규정 예문(행 번호를 적은 것) · 지어낸 줄 · 정답 도서(수능특강 외국어·수학2) 실물이다.
이 표들이 없으면 낱말 하나가 문장 부호로 깎여 빈 껍데기가 되고, `_english_line` 이 그 한 낱말 때문에
**줄 전체를 버려** 영어 지문이 통째로 뜻 없는 한글로 샜다(전 코퍼스 1,251쪽 실측).
"""
from braille_ascii import ascii_to_unicode
from semojum_braille.decoder.back import decode


def _dec(brf: str) -> str:
    return decode(ascii_to_unicode(brf, backtick="cell"))


def test_아래칸_단어약자가_홀로_선다():
    """`2`(⠆)=be · `0`(⠴)=was · `8`(⠦)=his — 제37항 [붙임]을 뒤집은 것."""
    assert "to be or not to be" in _dec("to 2 or n to 2")                        # 통일영어점자 규정 4680행
    assert "medal was given" in _dec("! M$AL 0 GIV5 6 !M")                     # 지어낸 줄
    assert "boy and his dog were on" in _dec(",a boy & 8 dog 7 on ! pa?4")      # 2290행


def test_낱자_단어기호를_편다():
    """`T`=that · `H`=have · `N`=not · `Z`=as — eng_braille.WORDSIGNS 뒤집기."""
    # 지어낸 줄. T · Y · W · N · H 는 통일영어점자 규정 10.1 표(4327~4349행)
    assert "hope that you will not have a cold" in _dec("WE HOPE T Y W N H A COLD")
    assert "twice as many" in _dec("WE SOLV$ TWICE Z _M PUZZLES TD")           # 지어낸 줄


def test_낱말_첫머리_TO_와_DIS():
    """`6`(⠖)+낱말 = `to`(붙여 적는 단어기호) · `4`(⠲)+낱말 = `dis`(첫머리 음절 약자)."""
    assert "to focus on the things" in _dec("6 FOCUS ON ! ?+S >.D U")           # 지어낸 줄
    assert "illness discovered today" in _dec("A R>E ILL;S 4COV}$ TD 9 ! VILLAGE")  # 지어낸 줄


def test_답지_머리_괄호는_영어_낱말로_안_샌다():
    """`7,A7 7,B7 7,C7` = `(A) (B) (C)` — 대문자 낱자는 단어기호로 펴지 않는다."""
    out = _dec("  7,A7  7,B7  7,C7")
    assert "But" not in out and "Can" not in out


def test_수식_표_한_줄은_영어로_안_샌다():
    """수학2 p016 실물 — 한 칸짜리 약자만 선 줄은 영어 줄이 못 된다."""
    out = _dec("  X33#A      5  #J  9  #J")
    assert "in" not in out and "enough" not in out
