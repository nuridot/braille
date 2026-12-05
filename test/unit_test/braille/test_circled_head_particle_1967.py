"""#1967 — 줄 머리 동그라미 숫자 바로 뒤에 붙은 조사 앞에 칸을 넣지 않는다.

기대값은 「한국 점자 규정」 재추출본 행에서만 가져왔다(`ascii_to_unicode` 기본 = 규정 표기, 백틱은 빈칸).
- 제44항(1984행) 숫자 뒤에 이어 나오는 한글의 띄어쓰기는 묵자를 따른다. [다만](2005~2006행) ㄴ · ㄷ · ㅁ · ㅋ · ㅌ · ㅍ · ㅎ
  첫소리와 「운」은 숫자 뒤에 붙어 나와도 띄운다, 예 「2도」 = `#b`iu`(2009~2010행) · 「3명」 = `#c`e]`(2011~2012행).
- 제64항(2566~2567행) 동그라미 숫자 = 수표 + 한 단 내린 숫자: ① `#1` · ② `#2` · ③ `#3` · ⑪ `#11`.
- 제64항 예(2588~2590행) 「다음 ⓐ, ⓑ, ⓒ가 가리키는 것은?」 = `…70c7$`$"ofocz` / `_sz8`. 동그라미 글자 뒤 「가」를 붙인다.
  가 `$` · 가리키는 `$"ofocz`(는 `cz`) · 것은 `_sz`(은 `z`) · 물음표 `8`.
- 에서 `n,s`(제69항 [붙임 2] 예 2760~2761행 `℃에서` → `n,s`), 쉼표 `"`(제64항 예 2586~2587행 `ㄱ,` = `=a"`),
  을 `!`(제64항 예 2591~2592행 「들어갈」 = `i!s$1`).
"""
import pytest

from semojum_braille.encoder.translator import translate_tagged_text as T
from semojum_braille.encoder.translator import translate_with_breaks as W
from braille_ascii import ascii_to_unicode as A


def test_규정_예의_동그라미_글자를_원문자로_바꿔도_조사는_붙는다():
    # 제64항 예 2588~2590행의 「ⓒ가 가리키는 것은?」에서 ⓒ 를 ① 로(2567행 `#1`)
    assert T("①가 가리키는 것은?") == A('#1$`$"ofocz`_sz8')


@pytest.mark.parametrize("text,head", [
    ("⑪에서 두 식을 더하면", "#11n,s`"),     # 앞 식 번호를 받는 해설 줄
    ("②\n①에서 두 식", "#2`#1n,s`"),       # 번호만 든 줄은 다음 줄과 잇는다(B-30, gold 30곳 모두 한 줄)
])
def test_줄_머리_원문자_뒤_조사는_붙는다(text, head):
    assert T(text).startswith(A(head))


def test_조사_뒤에서_줄이_끝나도_붙는다():
    assert T("②은\n③보다 크다").split("\n")[0] == A("#2z")


@pytest.mark.parametrize("text,head", [
    ("②을\n③병", "#2`!"),       # 갑을병정 선지: 「을」 뒤가 줄끝
    ("③을, 병", '#3`!"`'),      # 갑을병정 선지: 「을」 뒤가 쉼표
    ("①가, 나", '#1`$"`'),      # 가 · 나 · 다 표지 선지
    ("①은행", "#1`"),           # 조사 뒤에 한글이 이어지면 선지 내용
])
def test_선지_이름과_겹치는_자리는_종전대로_한_칸이다(text, head):
    assert T(text).startswith(A(head))


@pytest.mark.parametrize("tail", ["⑪에서 두 식을 더하면", "②은 크다", "③의 값"])
def test_줄_가운데와_같은_꼴이다(tail):
    """줄 가운데는 고치기 전에도 붙었다. 줄 머리도 같은 셀이어야 한다."""
    assert T("가 " + tail) == A("$`") + T(tail)


def test_빈칸_뒤_관형사는_종전대로_한_칸이다():
    assert T("③   이 나무") == T("③ 이 나무")


@pytest.mark.parametrize("text,head", [
    ("①는 크다", "#1`cz"),     # ㄴ 첫소리
    ("②도 크다", "#2`iu"),     # ㄷ 첫소리(「2도」 그대로)
    ("③만 크다", "#3`e"),      # ㅁ 첫소리(「3명」의 ㅁ)
])
def test_제44항_다만에_걸리는_첫소리_조사는_띄운다(text, head):
    """원장 R-110. 줄 가운데(`가 ②는` 붙음)와는 아직 다르다 — 자문 항목."""
    assert T(text).startswith(A(head))


@pytest.mark.parametrize("attached,spaced", [
    ("④에서의 값을 보면", "④ 에서의 값을 보면"),   # 조사꼴 「에서」 뒤에 한글
    ("②이웃의 집", "② 이웃의 집"),                 # 조사꼴 「이」 뒤에 한글
    ("①의자를 옮긴다", "① 의자를 옮긴다"),         # 조사꼴 「의」 뒤에 한글
])
def test_칸이_남는_줄은_끊을_자리도_칸_든_꼴과_같다(attached, spaced):
    """E-61: 점자는 한 칸 그대로인데 접두 점역이 잘린 `④에` 를 조사로 읽어 낱말 안 음절 후보가 빠졌다."""
    assert W(attached) == W(spaced)
