"""굵은 글자체표 — 규정 제56항.

제56항은 강조를 두 갈래로 적는다.
· 드러냄표·밑줄 → `,-` … `-'` (⠠⠤ … ⠤⠄)
· 굵은 글자     → `;-` … `-2` (⠰⠤ … ⠤⠆)

역맵에 굵은 쪽이 없어 뜻 없는 ASCII 가 새어 나갔다(`_-…-;`).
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


def test_굵은_글자체표를_벗긴다():
    # 제56항 예문(한국 점자 규정 재추출 2476행) `… ⠰⠤⠠⠍⠊⠥⠤⠆⠕⠊⠲`
    raw = "⠀⠀⠠⠎⠯⠵⠀⠊⠗⠚⠒⠑⠟⠈⠍⠁⠺⠀⠰⠤⠠⠍⠊⠥⠤⠆⠕⠊⠲"
    assert decode(raw) == "  서울은 대한민국의 수도이다."


# 붙임표 - 2199행 · 소괄호 8' ,0 2156~2157행(제49항, `한국 점자 규정_재추출.txt`)
@pytest.mark.parametrize("text,brf", [
    ("고복지-저부담", "@u~x.o-.s~mi5"), ("(가)와 (나)", "8'$,0v`8'c,0"), ("근대화(1)", "@zirjv8'#a,0"),
])
def test_붙임표_괄호_비회귀(text, brf):
    """⠤ 는 붙임표와 같은 셀이다 — 짝일 때만 벗기므로 안 깨진다."""
    _양쪽(text, brf)


def test_한글표를_벗긴다():
    """제39항 — 수식 안 한글은 한글표 ⠸⠷ … 한글 종료표 ⠸⠾ 으로 묶는다.

    역맵에 없어 `(㉠)+(㉢)=` 가
    `⟨2838⟩온㉠⟨2838⟩언+⟨2838⟩온㉢⟨2838⟩언=` 로 풀렸다.
    """
    raw = "⠀⠀⠦⠄⠴⠠⠭⠠⠴⠿⠁⠲⠀⠸⠷⠶⠿⠁⠶⠸⠾⠢⠸⠷⠶⠿⠔⠶⠸⠾⠒⠒"
    assert decode(raw) == "  (X)ㄱ. ㉠+㉢="


@pytest.mark.parametrize("raw,want", [
    ("⠴⠠⠝⠁⠘⠢", "Na^+"),      # 화학 이온 — ⠘⠢ 가 한글 `밤` 과 같은 셀이다
    ("⠴⠠⠅⠘⠢", "K^+"),
])
def test_로마자_런_안_위첨자(raw, want):
    assert decode(raw) == want


# 초성 ㅂ ~ 153행 · pH `0p,h4` 「과학 점자」 제30항 5055행
@pytest.mark.parametrize("text,brf", [("밤에", "~5n"), ("바람", '~"<5'), ("pH 농도", "0p,h4`c=iu")])
def test_한글_초성_ㅂ_비회귀(text, brf):
    """⠘ 는 한글 초성 ㅂ 이기도 하다 — 로마자 런 안에서만 위첨자로 읽는다."""
    _양쪽(text, brf)


# 소괄호 8' ,0 2156~2157행 · 숫자 사이 물결표 @9 뒤에는 수표를 다시 적는다 — 제43항 1977행 `#igge@9#f`
@pytest.mark.parametrize("text,brf", [
    ("전쟁(1840)", ".).r78'#ahdj,0"),
    ("제1차 아침전쟁(2041~2048)", ".n#a;<`<;o5.).r78'#bjda@9#bjdh,0"),
    ("사진전(2031~2032)", "l.q.)8'#bjca@9#bjcb,0"),
    ("산책(2046)", "l3;ra8'#bjdf,0"),
    ("전쟁(가)", ".).r78'$,0"),
])
def test_한글_뒤_괄호_숫자가_수식으로_안_빠진다(text, brf):
    """닫는 묶음 괄호 ⠾ 는 한글 `전`(⠨⠾)과 겹친다.

    수표 + ⠾ 만으로 MATH 로 분류돼 `전쟁(1840)` 이 `전ρ{(1840)` 으로 깨졌다.
    묶음 괄호는 짝으로 오므로 여는 ⠷ 를 요구한다.
    """
    _양쪽(text, brf)


def test_굵은_글자체표가_줄을_넘어도_벗긴다():
    """점자책은 32칸 조판이라 강조 구간이 두세 줄에 걸친다.

    줄 단위로만 벗기면 여는 표와 닫는 표가 갈려 둘 다 이물질로 남는다.
    """
    got = decode("⠀⠀⠰⠤⠎⠨⠝⠊⠥\n⠚⠐⠍⠄⠤⠆")
    assert got == "  어제도\n하룻"
    assert "-" not in got          # 표가 이물질로 남지 않는다


@pytest.mark.parametrize("raw,want", [
    ("⠴⠠⠁⠘⠼⠃", "A^2"),          # 로마자표로 시작하면 수식이 아니라 로마자 런
    ("⠴⠠⠉⠁⠘⠼⠃⠢", "Ca^2+"),      # 숫자 위첨자 뒤 부호까지 읽는다
])
def test_로마자표로_시작하는_토큰(raw, want):
    assert decode(raw) == want


def test_숫자_뒤_단위표는_그대로():
    """`50%`(⠼⠑⠚⠴⠏) — ⠴ 가 토큰 첫 칸이 아니면 단위표다."""
    assert decode("⠼⠑⠚⠴⠏") == "50%"


@pytest.mark.parametrize("raw,want", [
    ("⠶⠿⠁⠶⠦⠄⠠⠛⠰⠼⠁", "㉠("),   # 동그라미 낱자로 시작하면 본문이다
    ("⠶⠿⠒⠶⠦⠄⠠⠛⠰⠼⠃", "㉡("),
])
def test_동그라미_낱자로_시작하면_수식이_아니다(raw, want):
    """첨자 신호(⠰⠼) 때문에 수식으로 분류돼 ⠶ 가 `{`, ⠿ 가 `∞` 로 읽혔다."""
    assert decode(raw).startswith(want)


def test_동그라미_낱자_단독():
    assert decode("⠶⠿⠁⠶⠵") == "㉠은"
