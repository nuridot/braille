"""#146(P-26 · AI #1922) — 줄 끝에서 강제로 끊긴 수식에 식의 연결표 ⠠ 를 단다.

「한국 점자 규정」 수학 점자 제66항(재추출 4287~4288행): "한 수식이 두 줄 이상 이어질 경우에는 사칙연산, 등호, 분수표
뒤에서 줄바꿈을 하고 그렇지 않은 경우에는 식의 연결표 ⠠을 적는다." 예(재추출 유니코드 점자본 4301~4303행)
`함수 f(x+a)f(x−a)=f(x+1)f(x−1)` 는 첫 줄을 `…⠋⠦⠭⠢⠼⠁⠴⠠` 로 끝내고 둘째 줄을 `⠋⠦⠭⠔⠼⠁⠴` 로 잇는다.
"""
from dataclasses import replace

from semojum_braille import assist, sidecar

# 4302행 본문(줄머리 2칸 · 「함수」 · 줄 끝 ⠠ · 뒤 빈칸을 뺀 수식 몫)과 4303행
_L1 = "⠋⠦⠭⠢⠁⠴⠋⠦⠭⠔⠁⠴⠒⠒⠋⠦⠭⠢⠼⠁⠴"
_L2 = "⠋⠦⠭⠔⠼⠁⠴"
_EQ = _L1.index("⠒⠒") + 2          # 등호 뒤 끊을 자리
_ALL = [[0, len(_L1 + _L2)]]


def test_수식_안을_강제로_자르면_닫는_괄호_뒤에서_자르고_연결표를_단다():
    # 둘째 줄 첫 인수가 안 들어가는 폭. 끊을 자리가 없으니 강제로 자른다.
    assert assist.wrap(_L1 + _L2, len(_L1) + 1, "syllable", [], formula_spans=_ALL) == [_L1 + "⠠", _L2]
    assert assist.wrap(_L1 + _L2, len(_L1) + 1, "word", formula_spans=_ALL) == [_L1 + "⠠", _L2]


def test_등호_뒤에서_접히면_연결표가_없다():
    out = assist.wrap(_L1 + _L2, len(_L1) + 1, "syllable", [_EQ], formula_spans=_ALL)
    assert out == [_L1[:_EQ], _L1[_EQ:] + _L2] and not out[0].endswith("⠠")


def test_수식_구간을_안_주면_종전대로_칸에서_자른다():
    line = _L1 + _L2
    assert assist.wrap(line, len(_L1) + 1, "syllable", []) == [line[:len(_L1) + 1], line[len(_L1) + 1:]]


def test_수_안은_가르지_않는다():
    """이어지는 줄이 수표 없는 숫자 셀로 시작하면 다른 글자로 읽힌다(제40항 수표). 수 앞에서 자른다."""
    line = "⠭⠽⠼⠁⠃⠉⠙⠑⠋⠛⠓"        # xy12345678 — 닫는 괄호도 연산도 없다
    out = assist.wrap(line, 8, "syllable", [], formula_spans=[[0, len(line)]])
    assert out[0] == "⠭⠽⠠" and out[1].startswith("⠼")


def test_조판_블록도_수식_구간을_받는다():
    opts = replace(assist.DEFAULT, cols=len(_L1) + 1)
    rows = assist._fold_blocks([{"text": _L1 + _L2, "breaks": [], "formula_spans": _ALL}], opts)
    assert [w for w, _ in rows] == [_L1 + "⠠", _L2]


def test_사이드카는_글_속_수식_구간을_낸다():
    r = sidecar.translate("함수 $f(x+1)f(x-1)$ 이다.", blank_lines=False)
    (a, z), = r["formula_spans"]
    assert r["cells"][a:z] == "⠋⠦⠭⠢⠼⠁⠴⠋⠦⠭⠔⠼⠁⠴"          # f(x+1)f(x−1), 4302~4303행 같은 꼴
    assert sidecar.translate("봄이 오면 꽃이 핀다.")["formula_spans"] == []


def test_자를_자리_바로_앞에서_시작한_수식은_수식_앞에서_자르고_연결표가_없다():
    """#147 검토 1: 구간이 강제 절단 바로 앞 칸에서 시작하면(`점P$(1,2)$` 처럼 앞 글에 붙은 수식) IndexError 로 문서 전체가 실패했다."""
    head, f = "⠫" * 9, "⠦⠼⠁⠂⠼⠃⠴"                     # 앞 글 아홉 칸 + 수식 (1,2)
    for mode in ("syllable", "word"):
        assert assist.wrap(head + f, 10, mode, [], formula_spans=[[9, 9 + len(f)]]) == [head, f]
    rows = assist._fold_blocks([{"text": "⠫" * 31 + f, "breaks": [], "formula_spans": [[31, 31 + len(f)]]}],
                               replace(assist.DEFAULT, cols=32))
    assert [w for w, _ in rows] == ["⠫" * 31, f]


def test_수식_맨_앞_수_앞에서_자르면_연결표가_없다():
    """#147 검토 2: 수 앞으로 당긴 자리가 수식 시작이면 수식을 안 갈랐다. 한글 뒤 ⠠ 는 된소리표 · ㅅ 으로 읽힌다."""
    line = "⠫" * 6 + "⠼⠁⠃⠉⠙⠢⠼⠑"                     # 앞 글 + 수식 1234+5
    assert assist.wrap(line, 9, "syllable", [], formula_spans=[[6, len(line)]]) == ["⠫" * 6, "⠼⠁⠃⠉⠙⠢⠼⠑"]
