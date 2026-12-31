"""T30 — 기호표에 없어 조용히 사라지던 기호 중 점형이 있거나 gold 가 짚는 것(원장 R-86)."""
from semojum_braille.encoder.translator import dropped_symbols, translate_body


def _b(text: str) -> str:
    return translate_body(text)[0][0]


def test_괄호_한글은_괄호와_낱자():
    # 생명과학 dv-001 p0032 gold `㈀+㈁>6` = ⠦⠄⠿⠁⠠⠴⠢⠦⠄⠿⠒⠠⠴⠢⠢⠼⠋
    assert "⠦⠄⠿⠁⠠⠴⠢⠦⠄⠿⠒⠠⠴⠢⠢⠼⠋" in _b("되어 ㈀+㈁>6의 조건")
    assert _b("㈎ ㈏") == _b("(가) (나)")


def test_연속_하트는_숨김표():
    # 화법과 작문 vl-005 p0201 gold `♡♡ 고등학교` = ⠸⠔⠔⠇
    assert "⠸⠔⠔⠇⠀⠈⠥⠊⠪⠶⠚⠁⠈⠬" in _b("저희는 ♡♡ 고등학교")


def test_홑_하트는_점역자_주():
    assert _b("가족사랑♡").endswith("⠠⠄⠚⠓⠪⠠⠄")      # 점역자 주표로 묶은 "하트"
    assert not dropped_symbols("가족사랑♡ ㈀ ♡♡")


def test_가리킴표는_아직_경고로_남긴다():
    assert dropped_symbols("☞ 메뉴판(클릭)") == {"☞": 1}
    assert _b("가족사랑♡").endswith("⠠⠄⠚⠓⠪⠠⠄")      # 점역자 주표로 묶은 "하트"
    assert not dropped_symbols("가족사랑♡ ㈀ ♡♡")


def test_가리킴표는_아직_경고로_남긴다():
    assert dropped_symbols("☞ 메뉴판(클릭)") == {"☞": 1}


def test_괄호_한글_주_오전_오후는_풀어_쓴_꼴과_같다():
    # 표가 U+3200~U+321B 까지만 깔려 ㈜(U+321C)부터 ⣿(글자 빠짐)으로 나가던 자리(#2080).
    # 기대값은 생산 코드가 아니라 **같은 글자의 다른 코드포인트**에서 온다 — 순환이 아니다.
    for 붙인꼴, 푼꼴 in (("㈜", "(주)"), ("㈝", "(오전)"), ("㈞", "(오후)")):
        assert _b(f"상호는 {붙인꼴} 보기") == _b(f"상호는 {푼꼴} 보기")
        assert "⣿" not in _b(f"상호는 {붙인꼴} 보기")


def test_가운뎃점_변종도_같은_점형():
    # U+30FB 는 U+00B7 과 같은 가운뎃점인데 기호표에 없어 사라졌다(#2080).
    assert _b("빨강\u30fb파랑") == _b("빨강\u00b7파랑")
    assert "⣿" not in _b("빨강\u30fb파랑")
