"""#1928(원장 C-221 · B-27) — 번호로 여는 발문 · 한 자리 해설 문항 머리 앞에 빈 줄 하나.

「점자 자료 제작 지침」 4.1.2(1) 줄띄기(재추출 2304~2314행): ① 문항과 문항 사이(2306행) · ② 지문 다음에 이어지는 발문 사이
(2311행) 한 줄을 띈다. 「점자 도서 제작 지침」 3장 평가 문제 2)(2)(2989행): 지시문과 발문의 이전 줄은 각각 한 줄을 띈다.
앞 요소가 출처 제목 · 문항 코드 한 줄이면 그 줄에 딸린 발문이라 붙인다. 글은 지어낸 것이다.
"""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from semojum_braille.encoder.layout_braille import flatten_elements
from semojum_braille.encoder.text_braille import TextBraille
from semojum_braille.schemas import LLMOutput


def _blanks_before_last(items):
    outs, els = [], []
    for k, (etype, text, level) in enumerate(items):
        eid = uuid4()
        outs.append(TextBraille().translate([LLMOutput(element_id=eid, corrected_text=text, render_mode="text_only",
                                                       routing_tier="ZERO")])[0])
        els.append(SimpleNamespace(element_id=eid, type=etype, reading_order=k, heading_level=level))
    flat = flatten_elements(outs, SimpleNamespace(elements=els))
    prev, last = flat[els[-2].element_id], flat[els[-1].element_id]
    return len(prev.suffix) - 1 + len(last.prefix)          # 앞 요소 꼬리 빈 줄(끝 개행 하나는 줄 끝내기) + 이 요소 머리 빈 줄


@pytest.mark.parametrize("stem", [
    "4 다음 글에 대한 설명으로 옳은 것은?",
    "12 밑줄 친 부분의 뜻으로 가장 적절한 것은? [3점]",
    "7 다음 자료를 읽고 물음에 답하시오.",
])
def test_번호로_여는_발문_앞에_빈_줄(stem):
    assert _blanks_before_last([("text", "앞 문항의 마지막 선택지이다.", 0), ("text", stem, 0)]) == 1


def test_한_자리_해설_문항_머리_앞에_빈_줄():
    assert _blanks_before_last([("text", "앞 해설의 끝 문장이다.", 0), ("text", "3 고대 문명의 이해", 0)]) == 1


@pytest.mark.parametrize("prev", [("title", "[2026학년도 모의평가]", 4), ("text", "[12345-0678]", 0),
                                  ("text", "12345-0678", 0),            # 괄호 없는 문항 코드 줄(그 앞에 이미 문항 빈 줄)
                                  ("title", "해설 3쪽", 4)])     # 제목 바로 뒤 문항 머리(4단계 제목은 아래 빈 줄 없음, 도서 지침 869행)
def test_출처_제목_문항_코드_줄_뒤_발문은_붙인다(prev):
    assert _blanks_before_last([("text", "앞 글이다.", 0), prev, ("text", "2 다음 중 옳은 것은?", 0)]) == 0


@pytest.mark.parametrize("text", ["3 고대 문명은 강가에서 일어났다.", "2 다음은 학생의 발표 내용이다."])
def test_물음이_아닌_번호_줄은_종전대로(text):
    assert _blanks_before_last([("text", "앞 글이다.", 0), ("text", text, 0)]) == 0


def test_지문_상자_아래_테두리_다음_선택지는_붙인다():
    """원장 C-222: 「점자 도서 제작 지침」 [예 2-10](유니코드 점자본 1019~1020행) · 「점자 자료 제작 지침」 [예 2-21](1228~1229행)은
    아래 테두리 ⠿⠶…⠿ 바로 다음 줄에 선택지 `⠼⠂ …`(①)를 빈 줄 없이 적는다."""
    box = "<!상자><!/상자>\n지문 글이다.\n<!상자끝><!/상자끝>"
    for choice in ("① 첫째 선택지이다.", "① 가  ② 나  ③ 다"):        # 문장 선택지 · 한 줄에 여럿(지침 예 꼴)
        assert _blanks_before_last([("text", "앞 글이다.", 0), ("text", box, 0), ("text", choice, 0)]) == 0, choice
    # 선택지가 아닌 글 · 개념 정리 번호 항목(쌍점 풀이 · 소제목)은 종전대로 상자 아래 빈 줄(1장 2절 5. 2)(6), 재추출 489~490행)
    for text in ("상자 뒤 글이다.", "③ 층 구조: 여러 층으로 이루어진 꼴", "③ 특징"):
        assert _blanks_before_last([("text", "앞 글이다.", 0), ("text", box, 0), ("text", text, 0)]) == 1, text


def test_글머리_기호_줄표_줄은_원문_줄마다_3칸에서_연다():
    """원장 C-224: 「점자 도서 제작 지침」 2장 3절 5. 1)(재추출 1434행) 「문단 시작 위치의 글머리 기호는 3칸에 표기」.
    [예 2-32] 점자(유니코드 점자본 1445 · 1472 · 1477행)는 `◎` 줄 `⠀⠀⠸⠴⠴⠀` · `○` 줄 `⠀⠀⠸⠴⠀` · 줄표 줄 `⠀⠀⠤⠀` 로 연다.
    글은 지어낸 것이다."""
    eid = uuid4()
    text = "◎ 큰 물음이 먼저 온다.\n○ 둘째 항목이 이어진다.\n- 아래 단계 항목이다.\n- 또 다른 아래 항목이다."
    bo = TextBraille().translate([LLMOutput(element_id=eid, corrected_text=text, render_mode="text_only", routing_tier="ZERO")])[0]
    fe = flatten_elements([bo], SimpleNamespace(elements=[SimpleNamespace(element_id=eid, type="text", reading_order=0,
                                                                          heading_level=0)]))[eid]
    rows = [ln for ln in fe.text.split("\n") if ln]
    assert [r[:6] if k == 0 else r[:5] if k == 1 else r[:4] for k, r in enumerate(rows)] == [
        "⠀⠀⠸⠴⠴⠀", "⠀⠀⠸⠴⠀", "⠀⠀⠤⠀", "⠀⠀⠤⠀"]


def _rows(text):
    eid = uuid4()
    bo = TextBraille().translate([LLMOutput(element_id=eid, corrected_text=text, render_mode="text_only", routing_tier="ZERO")])[0]
    fe = flatten_elements([bo], SimpleNamespace(elements=[SimpleNamespace(element_id=eid, type="text", reading_order=0,
                                                                          heading_level=0)]))[eid]
    return [ln for ln in fe.text.split("\n") if ln]


def test_글머리_뒤_끊긴_이어지는_줄은_안_든다():
    """C-224 좁힘: `• …` 한 줄과 원문 줄 끝에서 끊긴 `(가)의 …` 가 항목 머리 둘로 잡혀 이어지는 줄까지 3칸이 되던 자리."""
    rows = _rows("• 그림은 우리 마을 공원의 나무와\n(가)의 위치를 함께 나타낸 것이다.")      # 지어낸 글
    assert not rows[1].startswith("⠀")                                   # 이어지는 줄은 첫 칸


def test_글상자_안_줄표_줄은_이_규칙_밖이다():
    """〈보기〉 · 지문 상자 안 글머리 줄은 「점자 자료 제작 지침」 4.2.3(2)(재추출 2344~2346행) 강제 줄바꿈 5칸 자리라 건드리지 않는다."""
    rows = _rows("<!상자>보기<!/상자>\n- 첫째 물음을 적는다.\n- 둘째 물음을 적는다.\n<!상자끝><!/상자끝>")
    body = [r for r in rows if not r.startswith("⠿")]
    assert body[1].startswith("⠤")         # 테두리 안 첫 줄 들임(원장 C-01b)은 종전대로, 둘째 줄표 줄은 손대지 않는다


def test_빈자리_동그라미는_글머리가_아니다():
    rows = _rows("○번 문제입니다.\n○번 다음 문제입니다.")
    assert not rows[1].startswith("⠀⠀")


def test_한자리_숫자_문장은_해설_머리가_아니다():
    assert _blanks_before_last([("text", "앞 글이다.", 0), ("text", "3 대 1로 우리 반이 이겼다", 0)]) == 0



def test_상자_안_양끝_줄표_출처_줄은_3칸이다():
    """`- 지은이의 편지 -` 꼴 출처 줄은 상자 안에서도 항목 머리처럼 3칸(gold 019 본책). 〈보기〉 목록 줄(`- …`, 끝 줄표 없음)은 밖."""
    rows = _rows("<!상자><!/상자>\n(가) 첫째 글이 여기에 온다.\n- 지은이의 편지 -\n(나) 둘째 글이 여기에 온다.\n<!상자끝><!/상자끝>")
    body = [r for r in rows if not r.startswith("⠿")]
    assert body[1].startswith("⠀⠀⠤⠀") and body[2].startswith("⠀⠀")


def test_출처_줄표는_가로줄_줄표도_받고_쪽_번호_꼴은_뺀다():
    """#1936 검토 3: 「―」(U+2015) 양 끝 출처 줄을 못 잡고, `- 15 -` 쪽 번호 꼴을 출처 줄로 잡았다."""
    from semojum_braille.encoder.layout_braille import _SOURCE_DASH_RE as R
    assert R.match("― 지은이의 편지 ―") and R.match("- 지은이의 편지 -")
    assert not R.match("- 15 -") and not R.match("– 3 –")
