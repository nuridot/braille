"""같은 속 채움끼리 크기만 다른 코드포인트는 기본 꼴과 같은 점형이다(#2019).

종전에는 기호표에 없어 빠짐 표시 ⣿ 로 통째로 나갔다. 묵자 글자층 전수(짝 2,211쪽, 홀드아웃 제외)
실측에서 ▵ 가 6회 이렇게 빠졌다.

기대 점형은 규정·지침 원문에서 도출해 **리터럴로 박는다**. 기본 꼴 쪽 점형이 바뀌면 이 시험이
먼저 깨져야 하기 때문이다(동치만 재면 둘이 함께 따라가 아무도 못 잡는다).
행 번호는 `braille-source/text/규정_텍스트.txt` 기준이다.

  △  제57항 숨김표 2506행(예문 「△△도서관」 2512행) · 제72항 글머리 2892행 → 홑 ⠸⠬⠇
  ▲  규정에 **없다**(0회). 「점자 도서 제작 지침」 재추출 1484행 짝 예문이 근거이고
     판정표상 '규정 모호 → 관행대로'다 → 홑 ⠸⠲
  ←  제10항 화살표 3199행 「왼쪽 화살표(←) `[3`」 → ⠪⠒
     (제61항은 ← 를 안 정한다. 2호 조건문은 → 다.)

속 채움이 다른 짝(▫→□ · ▪→■)은 넣지 않는다. 제72항 [붙임] 2926행이 ○↔◎ · □↔▣ 에 따로
점형을 주므로 빈 꼴과 찬 꼴은 같은 글자가 아니다. ▫ 는 앞단이 글머리 글리프로 등록했는데
□ 로 보내면 제58항 빠짐표로 적혀, 빠뜨려 알리는 것보다 나쁘다.
⨯(외적)도 뺐다. × 로 모으면 곱셈(제2항 3034행)과 한 칸이 되는데 규정이 외적에 점형을 주지 않는다.
"""
import pytest

from semojum_braille.encoder.translator import normalized_variants, translate_tagged_text

# (변종, 기본 꼴, 규정·지침에서 도출한 홑 점형)
# ▲ 는 2027-01-02 에 ⠸⠲(제72항 가운뎃점붙임표)에서 ⠸⠬(제72항 세모 글머리 `_+`)로 고쳤다.
# 근거는 규정 제72항 글머리 표 · 도서 지침 [예 2-33] · 병렬 말뭉치 내부 대조(수치는 내부 원장).
PAIRS = [
    ("▵", "△", "⠸⠬⠇"),
    ("▴", "▲", "⠸⠬"),
    ("⟵", "←", "⠪⠒"),
]

# 기본 꼴 자체가 규정에도 지침 두 종에도 없어 빠지는 것이 맞는 모양
STILL_DROPPED = ["▶", "★", "☞", "▼", "↳", "▫", "▪", "⨯"]


@pytest.mark.parametrize("variant,canonical,cells", PAIRS)
def test_변종은_규정이_정한_점형으로_나간다(variant, canonical, cells):
    assert translate_tagged_text(variant) == cells
    assert translate_tagged_text(canonical) == cells


@pytest.mark.parametrize("variant,canonical,cells", PAIRS)
def test_줄_안에서도_기본_꼴과_같다(variant, canonical, cells):
    """줄머리 글머리냐 줄 안 숨김표냐를 가르는 문맥 규칙을 그대로 타는지 본다."""
    for 틀 in ("{} 보기", "값은 {} 이다"):
        got = translate_tagged_text(틀.format(variant))
        assert got == translate_tagged_text(틀.format(canonical))
        assert "⣿" not in got


@pytest.mark.parametrize("ch", STILL_DROPPED)
def test_근거_없는_모양은_그대로_빠진다(ch):
    """점역사 판단 전까지 임의로 칸을 주지 않는다. 빠짐은 R17 로 알린다."""
    assert "⣿" in translate_tagged_text(ch)


def test_바꿔_적은_자리를_센다():
    """빠뜨릴 때 붙던 R17 이 사라지지 않게, 치환 건수를 대신 센다."""
    assert dict(normalized_variants("▵ 보기 ▵ 또 ▴")) == {"▵": 2, "▴": 1}
    assert not normalized_variants("△ 보기 ▲ 또")


def test_긴_화살표는_세지_않는다():
    """⟵ 는 글꼴 차이라 원본과 대조할 거리가 아니다(#1780 과 같은 취급)."""
    assert not normalized_variants("p ⟵ q")


@pytest.mark.xfail(reason="⇐ 점형이 규정에 없는데 한글 ㅥ(제21항)과 같은 칸으로 나간다. "
                          "코드에도 '미확인' 으로 적혀 있다(kor_math_rules `\\Leftarrow`). "
                          "규정 제61항은 ⇒ ↔ ⇔ ⇄ 만 정하고 ⇐ 조항이 없으며 내부 대조에서도 "
                          "쓰인 자리를 못 찾았다. 점역사 판단 대기.",
                   strict=False)
def test_좌향_겹화살표는_한글과_같은_칸을_쓰면_안_된다():
    assert translate_tagged_text("⇐") != translate_tagged_text("ᄔ")
