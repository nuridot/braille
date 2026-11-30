"""#1922(P-26) — 펼친 요소 통 문자열에 수식 구간 `formula_spans` 를 싣는다.

「한국 점자 규정」 수학 점자 제66항(재추출 4287~4288행): 사칙연산 · 등호 · 분수표 뒤가 아닌 자리에서 수식 줄을 바꾸면
줄 끝에 식의 연결표 ⠠ 를 적는다. 접는 쪽(엔진 `assist.wrap`)은 강제로 자르는 자리가 수식 안인지 이 구간으로 안다.
이 시험은 구간 자리만 본다(점형은 수식 점역 시험 몫). 글은 지어낸 것이다.
"""
from types import SimpleNamespace
from uuid import uuid4

from semojum_braille.encoder.formula_braille import FormulaBraille
from semojum_braille.encoder.kor_math_rules import convert_latex
from semojum_braille.encoder.layout_braille import flatten_elements
from semojum_braille.encoder.text_braille import TextBraille
from semojum_braille.schemas import LLMOutput


def _flat(items):
    outs, els = [], []
    for k, (etype, text) in enumerate(items):
        eid = uuid4()
        opt = LLMOutput(element_id=eid, corrected_text=text, render_mode="text_only", routing_tier="ZERO")
        outs.append((FormulaBraille() if etype == "formula" else TextBraille()).translate([opt])[0])
        els.append(SimpleNamespace(element_id=eid, type=etype, reading_order=k, heading_level=0))
    flat = flatten_elements(outs, SimpleNamespace(elements=els))
    return [flat[e.element_id] for e in els]


def test_글_속_수식_구간은_수식_셀만_덮는다():
    (fe,) = _flat([("text", "함수 $f(x+1)f(x-1)$ 이다.")])
    assert [fe.text[s:e] for s, e in fe.formula_spans] == [convert_latex("f(x+1)f(x-1)")]


def test_수식_요소는_줄_전체가_구간이다():
    (fe,) = _flat([("formula", "f(x+1)f(x-1)f(x+2)")])
    (s, e), = fe.formula_spans
    assert fe.text[s:e] == convert_latex("f(x+1)f(x-1)f(x+2)") and not fe.text[e:].strip("\n")


def test_수식이_없으면_구간도_없다():
    a, b = _flat([("text", "봄이 오면 꽃이 핀다."), ("text", "둘째 문단이다.")])
    assert a.formula_spans == () and b.formula_spans == ()


def test_같은_점형의_평문이_줄에_더_있으면_구간을_뺀다():
    """평문 `12+3` 과 수식 `$12+3$` 은 점형이 같다. 셀열로 찾으면 앞 평문에 엇걸리므로 그 구간은 싣지 않는다(연결표를 안 단다)."""
    (fe,) = _flat([("text", "12+3 이고 $12+3$ 이다.")])
    assert fe.formula_spans == ()


def test_다른_수식_안에_든_같은_셀열은_평문이_아니다():
    """#1927 재검토: 짧은 수식 셀열이 긴 수식 안에도 들면(`$f(x)$와 $f(x)+g(x)$`) 평문으로 쳐서 맞는 구간을 뺐다."""
    (fe,) = _flat([("text", "$f(x)$와 $f(x)+g(x)$ 를 비교한다.")])
    assert [fe.text[s:e] for s, e in fe.formula_spans] == [convert_latex("f(x)"), convert_latex("f(x)+g(x)")]
