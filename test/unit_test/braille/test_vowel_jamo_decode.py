"""모음 낱자 역점역 — 규정 제7항.

온표 ⠿ 는 약자 '옹'이기도 하다. 자음 낱자(㉠=⠿⠁)는 뒤 셀이 음절 첫소리와 안 겹쳐
무조건 펴도 되지만, 모음은 겹친다. 그래서 양옆이 경계일 때만 편다.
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


# 온표 = 뒤에 모음은 그 점형, 자음은 받침 꼴 — 「한글 점자」 제8항(재추출 474~493행,
# 예문 `=u"`=s"`=<"`=o` 503~504행 · `,8=a"`=3"` 484행). 모음 점형은 제6 · 7항 표다.
@pytest.mark.parametrize("text,brf", [
    ("ㅏ ㅓ ㅗ ㅜ ㅡ ㅣ", "=<`=s`=u`=m`=[`=o"),
    ("ㅢ ㅖ ㅑ ㅛ ㅒ ㅘ ㅠ ㅞ ㅙ ㅕ ㅝ", "=w`=/`=>`=+`=>r`=v`=%`=pr`=vr`=:`=p"),
    ("‘ㅐ, ㅔ’", ",8=r\"`=n0'"),
    ("모음 ㅑ ㅕ ㅛ", "eu[5`=>`=:`=+"),
    ("자음 ㄱ, ㄴ, ㄷ", '.<[5`=a"`=3"`=9'),
])
def test_낱자_왕복(text, brf):
    _양쪽(text, brf)


# 옹 = — 제15항 709행(예문 `=@u.ob` 옹고집 753행)
@pytest.mark.parametrize("text,brf", [("옹알이", "=<1o"), ("나무 옹이가", "cem`=o$")])
def test_약자_옹은_안_건드린다(text, brf):
    _양쪽(text, brf)
