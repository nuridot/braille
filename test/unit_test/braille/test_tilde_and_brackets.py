"""물결표·겹낫표 역점역.

물결표는 재추출 묵자 전수에서 `~` 832회 · `∼` 1회다 — ASCII 쪽으로 편다.
겹낫표 닫는 `』`(⠴⠆)는 받침 ㅎ 가드가 ⠴ 를 닫는 큰따옴표로 굳혀 사라졌다.

기대 셀은 규정에서 뽑았다(행 번호는 「한국 점자 규정_재추출」). 한글은 「한글 점자」 제1~16항 표,
기호는 줄마다 적은 행이다.
"""
import pytest

from semojum_braille.encoder.translator import translate_plain
from braille_ascii import ascii_to_unicode
from semojum_braille.decoder.back import decode


def _양쪽(text: str, brf: str) -> None:
    """규정 셀을 가운데 두고 정방향 · 역방향을 따로 맞춘다.

    정방향 출력을 되읽기만 하면 역표가 정방향 표에서 만들어지므로 둘이 같이 틀려도 통과한다.
    """
    cells = ascii_to_unicode(brf, backtick="space")
    assert translate_plain(text) == cells
    assert decode(cells) == text


@pytest.mark.parametrize("text,brf", [
    ("『천둥론』 출간", ';8;)im7"(02`;&$3'),      # 『 ;8 · 』 02 — 제49항 2174~2175행(예문 2274행)
    ("『삼국사기』를", ';8l5@mal@o02"!'),
    ("~1895", "@9#ahie"),                       # ~ @9 — 제49항 2200행
    ("400~600", "#djj@9#fjj"),                  # 숫자 사이 @9 — 제43항 1977행 `#igge@9#f`
    ("고1~2", "@u#a@9#b"),
])
def test_왕복(text, brf):
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("[목]", "82ex;0"),                         # [ 82 · ] ;0 — 제49항 2166~2167행
    ("좋다", ".u0i"), ("옳지", "u10.o"),        # 받침 ㅎ 0 · ㅀ 10 — 360행 `u10i`(옳다)
    ("그의 말이 좋다", "@[w`e1o`.u0i"),
])
def test_받침_ㅎ와_대괄호는_그대로(text, brf):
    """⠴ 를 한 칸 물러 읽게 했으니 받침 ㅎ·대괄호가 안 깨지는지 지킨다."""
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("『황명세법』을", ";8jv7e],n~sb02!"),       # 을 ! — 제15항 표, 02! 는 』 + 을
    ("『대학』을 읽고", ";8irja02!`o1a@u"),
])
def test_낫표_뒤_조사가_영어약자로_안_샌다(text, brf):
    """제29항 — 로마자표는 낱말 앞에 온다. 낱말 중간 ⠴ 는 닫는 낫표다.

    이 조건이 없으면 `⠴⠆⠮` 가 be+the 로 3셀을 먹어 `『황명세법bethe` 가 나갔다.
    """
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("pH 농도", "0p,h4`c=iu"),                  # 0p,h4 — 「과학 점자」 제30항 5055행
    ("50%이다", "#ej0p`oi"),                    # % 0p, 뒤 한글 앞 한 칸 — 제69항 [붙임 2] 2719~2727 · 2757행
    ("25%이므로", '#be0p`oe["u'),
    ("MP4 Player 를", '0,,mp#d`,play}4`"!'),    # 제35항 1732행
    ("℃ 단위", "0d,c`i3mr"),                    # ℃ 0d,c — 제69항 2742행
])
def test_어절_첫_로마자표는_그대로(text, brf):
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("국가」라는", '@ma$01"<cz'),                # 「 "8 · 」 01 — 제49항 2176~2177행
    ("「보기」의 국가」", '"8~u@o01w`@ma$01'),
])
def test_닫는_홑낫표(text, brf):
    """`」`(⠴⠂) 는 받침 ㅎ 음절이 목록에 있어도 낫표다.

    실측(전 코퍼스 1,131쪽): 점자 ⠴⠂ 187건 · 묵자 `」` 189건으로 사실상 1:1.
    """
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("좋다", ".u0i"), ("옳지", "u10.o"),
    ("그것이 좋, 나쁨", '@[_so`.u0"`c,~[5'),
    ("놓고", "cu0@u"),                          # 제8항 [붙임] 예문 494행 `cu0@u`
])
def test_받침_ㅎ은_그대로(text, brf):
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("자료 [A]", '."+`820,a;0'),                # 묶인 로마자는 종료표를 안 적는다 — 제34항 1709행
    ("자료 [A]와 [B]", '."+`820,a;0v`820,b;0'),
    ("[A]", "820,a;0"),
])
def test_대괄호_안_로마자(text, brf):
    """닫는 대괄호 ⠰⠴ 를 로마자 런이 첨자표로 보고 삼켰다(`[A]` → `[A”`)."""
    _양쪽(text, brf)


@pytest.mark.parametrize("text,brf", [
    ("(A)를", "8'0,a,0\"!"), ("자료 [가]", '."+`82$;0'),
    ("pH 농도", "0p,h4`c=iu"), ("MP4 Player 를", '0,,mp#d`,play}4`"!'),
])
def test_로마자_런_비회귀(text, brf):
    _양쪽(text, brf)
