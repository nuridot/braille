"""#154(AI#1987) — 어절 접기(`assist._wrap`)가 빈 괄호 · 네모 빈칸 안에서 자르지 않고, 강제 분리에서 두 칸 부호를 안 가른다.

앱은 점자를 고친 블록을 끊을 자리 없이 다시 접는다. `wrap(줄, 32, "syllable", [])` 이 그 길이다(`breaks` 가 비면 어절).
셀은 지어낸 채움이다(가 ⠫ · 이 ⠕ · a ⠁ · b ⠃). 행 번호는 `braille-source/text` 재추출 글의 `grep -n` 행이다.
"""
import pytest

from semojum_braille import assist

SP = "⠀"
FILL = "⠫" * 28                     # 28칸. 그 뒤 빈칸 하나 + 부호가 32칸 경계에 걸린다(자료 지침 예 2-15 1031행과 같은 자리)
# 「한국 점자 규정」 2156~2159 · 2166~2167행: 소괄호 ⠦⠄ ⠠⠴ · 중괄호 ⠦⠂ ⠐⠴ · 대괄호 ⠦⠆ ⠰⠴
EMPTY_PARENS = ("⠦⠄⠀⠠⠴", "⠦⠂⠀⠐⠴", "⠦⠆⠀⠰⠴")
SQUARE = "⠸⠦⠀⠴⠇"                     # 네모 빈칸. 「한국 점자 규정」 제73항 2926행 `_8`0l`


def _fold(line):
    """앱의 점자 고친 블록 길과 어절 갈래. 둘이 같아야 한다."""
    got = assist.wrap(line, 32, "syllable", [])
    assert got == assist.wrap(line, 32, "word")
    return got


@pytest.mark.parametrize("mark", EMPTY_PARENS)
def test_빈_괄호는_통째로_다음_줄로(mark):
    # 「점자 도서 제작 지침」 973~974행 · 「점자 자료 제작 지침」 1008~1009행: 괄호 빈칸은 여는 괄호와 닫는 괄호 사이에 한 칸.
    #   자료 지침 예 2-15: 1031행이 28칸에서 끝나고 `8'`,0o_/$`(`( )이/가`)를 1032행에 통째로 넘겼다.
    line = FILL + SP + mark + "⠕" + SP + "⠫⠫"
    assert _fold(line) == [FILL, mark + "⠕" + SP + "⠫⠫"]


def test_네모_빈칸은_통째로_다음_줄로():
    # 「점자 자료 제작 지침」 1012~1013행: 네모 빈칸은 `_8 0l` 사이에 한 칸(한 기호).
    #   「점자 도서 제작 지침」 예 2-9 999행은 `_8`0l` 을 줄 끝에 통째로 둔다.
    line = FILL + SP + SQUARE + "⠕" + SP + "⠫⠫"
    assert _fold(line) == [FILL, SQUARE + "⠕" + SP + "⠫⠫"]


@pytest.mark.parametrize("mark", EMPTY_PARENS + (SQUARE, "⠦⠄⠀⠀⠀⠠⠴"))
def test_어느_자리에_걸려도_부호_안에서_안_자른다(mark):
    # 위 두 시험과 같은 근거. 부호가 32칸 경계를 가로지르는 모든 자리에서 본다(안 빈칸이 여럿인 빈 괄호 포함).
    for head in range(20, 33):
        line = "⠫" * head + SP + mark + SP + "⠫" * 10
        lines = _fold(line)
        assert any(mark in ln for ln in lines), (head, lines)
        assert [c for c in "".join(lines) if c != SP] == [c for c in line if c != SP]


def test_글이_든_괄호_둘_사이는_종전대로_접는_자리():
    # `(가) (나)` 의 가운데 빈칸은 어절 사이다(「점자 자료 제작 지침」 448~449행 어절 단위 줄바꿈). 빈 괄호 식이 잡지 않는다.
    line = "⠫" * 26 + "⠦⠄⠫⠠⠴" + SP + "⠦⠄⠉⠠⠴"
    assert _fold(line) == ["⠫" * 26 + "⠦⠄⠫⠠⠴", "⠦⠄⠉⠠⠴"]


def test_강제로_자를_때_점역자_주_표를_안_가른다():
    # 「한국 점자 규정」 제66항 2636~2637행: 점역자 주표 `,'`(⠠⠄) 두 칸이 한 기호다.
    line = "⠁" * 31 + "⠠⠄" + "⠃" * 7
    assert _fold(line) == ["⠁" * 31, "⠠⠄" + "⠃" * 7]


def test_강제로_자를_때_빗금을_안_가른다():
    # 통일영어점자 규정 3187행: solidus `_/`(⠸⠌) 두 칸.
    line = "⠁" * 31 + "⠸⠌" + "⠃" * 5
    assert _fold(line) == ["⠁" * 31, "⠸⠌" + "⠃" * 5]


def test_강제로_자를_때_수표를_수와_안_가른다():
    # 「한국 점자 규정」 제40항 1912행: 숫자는 수표 `#`(⠼)을 앞세워 적는다. 줄 끝에 수표만 남기지 않는다.
    line = "⠁" * 31 + "⠼⠁⠃"
    assert _fold(line) == ["⠁" * 31, "⠼⠁⠃"]


def test_강제로_자를_때_첫소리와_모음을_안_가른다():
    # 「점자 자료 제작 지침」 446~449행: 한글은 음절 단위, 특별한 경우 어절 단위 줄바꿈. 첫소리 ㅅ ⠠ 와 모음 ㅏ ⠣ 를
    #   가르면 음절도 어절도 아니다.
    line = "⠫" * 31 + "⠠⠣" + "⠫" * 3
    assert _fold(line) == ["⠫" * 31, "⠠⠣" + "⠫" * 3]


def test_홀로_못_끝나는_셀만_이어져도_조각은_비지_않는다():
    line = "⠼" * 40
    lines = _fold(line)
    assert all(lines) and "".join(lines) == line


def test_조판_블록도_같은_길로_접힌다():
    # build_pages 블록에 breaks 가 없으면(점자 고친 블록) 어절로 접는다(docs/assist.md wrap 표).
    text = FILL + SP + EMPTY_PARENS[0] + "⠕"
    pages = assist.build_pages([{"orig_page": 1, "blocks": [{"order": 0, "text": text}]}],
                               opts=assist.Options(rows=6))
    body = [ln.rstrip(SP) for pg in pages for ln in pg]
    assert FILL in body and EMPTY_PARENS[0] + "⠕" in body
