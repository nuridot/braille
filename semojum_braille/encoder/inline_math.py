"""평문 인라인 수식 탐지 — 구분자 없이 본문에 섞인 수식을 찾아 수식 태그로 감싼다.

**문제**: 수학 교재 본문은 수식을 `$…$` 없이 그대로 쓴다.

    (1) cos 2α=1-2 sin² α에서 sin² α=\\frac{1-\\cos 2\\alpha}{2}이므로

translator의 `_INLINE_MATH_RE`는 `$…$`·`\\(…\\)` 같은 **구분자가 있을 때만** 수식으로
라우팅하므로, 위 문장은 통째로 한글 텍스트로 점역돼 `cos`가 로마자로, `²`가 장식으로
나간다. 정답은 삼각함수 접두(제47항 ⠖⠉)와 위첨자(제18항)로 적는다.
수학2 텍스트 요소 1,932개 중 313개(16%)가 이 경우였다(2026-07-19 실측). 다른 과목은
0~2%라 수학 특유의 문제다.

**왜 별도 모듈인가**: 이건 '번역'이 아니라 '탐지' 책임이다. 어디까지가 수식인지 정하는
일과 그 수식을 점자로 바꾸는 일(kor_math_rules)은 분리돼야 바뀔 때 서로 안 흔든다.
translator는 이 모듈이 태그를 붙인 결과를 받아 기존 수식 경로로 흘려보낸다.

**오탐 방지**(가장 중요): 한글 본문을 수식으로 잘못 잡으면 문장이 통째로 깨진다. 그래서
  · 한글·문장부호를 만나면 즉시 구간을 끊는다.
  · 구간 안에 **강한 수식 신호**(그리스 문자·위첨자·함수 이름·연산자 낀 등식)가 하나라도
    없으면 버린다. 단순 영단어나 숫자 나열은 수식이 아니다.
  · 이미 `<!수식>`으로 감싸인 구간은 건드리지 않는다.
"""
from __future__ import annotations

import re
from contextvars import ContextVar

from semojum_braille.encoder.constants import WRAP_HYPHEN_CLOSE, WRAP_HYPHEN_OPEN
from semojum_braille.encoder.kor_math_rules import _ELEMENTS, UNI_SUB, UNI_SUP, is_genotype, unicode_scripts_to_latex

# 캡셔닝 LLM이 쓰는 유니코드 수학 표기(QA 10번, 2026-08-08). 아래 _ATOM·_STRONG에
# 넣어야 `Ca²⁺`·`aₙ₊₁`·`f′(x)`·`2ˣ`가 **한 구간**으로 잡힌다. 안 넣으면 구간이 그
# 글자에서 끊겨 뒷조각이 한글 텍스트 경로로 새고, 그 이음매에 빈칸이 하나 더 생긴다
# (두 칸 = 항목 구분 부호라 점역사가 오독) — 또는 앞에 로마자표 ⠴가 붙는다.
# 실측(현실적 표기 14개, 유니코드형 vs LaTeX형 점형 대조): 다름 10 → 6.
# ⚠ 화살표 →는 **일부러 뺐다**. 캡셔닝 프롬프트가 흐름을 →로 적으라고 지시하므로
#   ('Client → 서버: 요청') 수식으로 삼키면 본문 개조식이 깨진다.
# ⚠ ∽도 뺐다 — 점역자 주 마커(⠠⠄)와 자형이 겹쳐 오인 위험이 있다.
# ⚠ △도 뺐다 — 제57항 숨김표다(△△도서관 = ⠸⠬⠬⠇). 수식 삼각형으로 보면 숨김표가
#   깨진다(test_hidden_marks_reg57). ○☆◇◆도 같은 이유로 애초에 넣지 않는다.
_UNI_SCRIPTS = "".join(UNI_SUP) + "".join(UNI_SUB)
# ⚠ °도 뺐다 — dev-2027 실측 80건이 각도가 아니라 **깨진 아래첨자 ₅**다
#   (생물 `d°`=d₅ · `A°`=A₅. 교재 폰트가 첨자를 U+00B0에 매핑했다).
#   수식 신호로 삼으면 그 80건이 도(⠴⠙)로 나간다.
# ⚠ ∴·∵도 뺐다 — 국어 문장 안에서 접속어로 쓰인다("개체 수 증가(∵ 많은 영양염류)").
_UNI_RELATIONS = "∈∉⊂⊃⊆⊇∪∩∠⊥∥≡≈∝′″"

# 수식 구간을 이룰 수 있는 문자 — 한글이 나오면 여기서 끊긴다.
# `|`(절댓값·조건제시 세로바)를 포함한다: 없으면 |α-β| 같은 구간이 막대에서 끊겨
# 막대만 텍스트 경로로 새고, symbol_table의 텍스트 세로선 ⠸⠳(제71항, 2셀)가 나간다.
# 정답은 제21항 절댓값 ⠳ 1셀 — gold 실측도 ⠳⠈⠁⠔⠈⠃⠳(=|α-β|)로 ⠸⠳는 1131p 0회다.
# ★ 감쌈 붙임표 자리표시자(WRAP_HYPHEN_*)는 하이픈의 대역이라 하이픈과 같이 원자로 친다.
#   빼면 "x(x-a)(x-1)²<0"처럼 감쌈이 낀 수식 구간이 표식에서 쪼개져 라우팅이 달라진다.
# 빼기표 U+2212(`−`)는 ASCII `-` 와 같은 뺄셈표다(「한국 점자 규정」 제45항 2030 · 2035행 ⠔, 수학 제2항 3017~3020행
#   `23−18` = ⠼⠃⠉⠔⠼⠁⠓). 한컴 글리프 복원 · 그림 설명 LLM 이 이 글자를 낸다. 빠져 있어 구간이 `−` 앞에서 끊겨 이음매에 수식
#   앞뒤 두 칸이 서고(`9−3=6` = ⠼⠊⠔⠀⠀⠼⠉⠒⠒⠼⠋, 제45항 2052~2053행 ⠼⠊⠔⠼⠉⠒⠒⠼⠋) 괄호가 글 괄호로 나갔다(#1973).
# 공집합 ∅ 과 앞뒤 한 칸 연산 · 논리 기호(수학 제15 · 29~32 · 60 · 61항)도 원자다. 없으면 구간이 그 글자에서 끊겨 `A∩B=∅` 가
#   ⠠⠁⠀⠩⠀⠠⠃⠒⠒⠀⠀⠨⠋ 로 나갔다(재추출 4116~4117행 ⠠⠁⠀⠩⠀⠠⠃⠒⠒⠨⠋, #1978). 화살표 · △ □ 는 위 까닭으로, ∗ ∙ ⦾ ▷ ◁ 는
#   각주 · 가운뎃점 · 글머리표로 쓰여 뺀다.
_SPACED_OPS = "∅⊕⊖⊗∧∨⊻⊢⊣⊨≲≺≊≃≅"
_ATOM = (r"[A-Za-z0-9αβγδεζηθικλμνξπρστυφχψωΑΒΓΔΘΛΞΠΣΦΨΩ"
         r"+\-−=×÷<>≤≥≠±∞√∑∫·^_(){}\[\]/,.'\\| "
         + _UNI_SCRIPTS + _UNI_RELATIONS + _SPACED_OPS
         + WRAP_HYPHEN_OPEN + WRAP_HYPHEN_CLOSE + "]")
_SPAN_RE = re.compile(rf"{_ATOM}{{2,}}")
_ATOM_RE = re.compile(_ATOM)   # 낱글자 판정용(_latex_start)
# 아래첨자를 지닌 2자 토큰(O₂·t₂ 등 원소·변수)도 수식으로 잡기 위한 신호.
# 3자 임계는 유지하되 아래첨자만 예외로 2자를 허용한다 — 아래첨자 유니코드는 한글
# 본문에 안 나오고(코퍼스 실측 0건, r15) 깨진 글리프 정화 후에만 생기므로 오탐이 없다.
# 없으면 짧은 O₂·t₂가 라우팅을 못 타 규정형 ⠰⠼(gold 0회)로 나가 되레 어긋난다(r16 생물 p073).
_SUB_CHARS = re.compile(f"[{''.join(UNI_SUB)}]")
# 이온 전하를 지닌 2자 토큰(H⁺·K⁺)도 같은 이유로 예외다. 라우팅을 못 타면 텍스트
# 경로가 로마자 종료표를 끼워 ⠠⠓⠲⠘⠢를 내는데, 과학점자 제2항 붙임은 '이온 표시
# 뒤에는 로마자 종료표 없이 한 칸 띄어 쓴다'이다(H+ = ,h^5).
_ION_CHARS = re.compile("[⁺⁻]")

# 강한 수식 신호 — 이게 없으면 수식으로 보지 않는다.
_STRONG = re.compile(
    r"[αβγδεζηθικλμνξπρστυφχψωΑΒΓΔΘΛΞΠΣΦΨΩ]"          # 그리스 문자
    f"|[{_UNI_SCRIPTS}]"                                 # 위·아래 첨자
    r"|(?<![A-Za-z])(?:sin|cos|tan|sec|csc|cot|log|ln|lim)(?![A-Za-z])"
    r"|\\[a-zA-Z]{2,}"                                   # LaTeX 명령
    f"|[√∑∫∞≤≥≠±×÷{_UNI_RELATIONS}]"
    # 등식(양쪽에 피연산자) — 오른쪽 피연산자 집합에 감쌈 자리표시자도 넣는다(하이픈 대역)
    r"|[A-Za-z0-9)\]]\s*=\s*[-−A-Za-z0-9(\\" + WRAP_HYPHEN_OPEN + WRAP_HYPHEN_CLOSE + r"]"
    # 핵형(상염색체 수 + 성염색체). 「과학 점자」 제23항 예(재추출 4938~4940행) `정상 여자의 염색체는 44+XX이다.` =
    #   `…:5,ra;ncz``#dd5,,xx`/`oi4` 로 식 앞뒤 두 칸 · 로마자표 없음(제6항 4423행). 등호가 없어 글로 새 `⠴⠠⠠⠭⠭⠲` 가 나갔다.
    #   gold 생명과학 001 세 쪽도 규정 꼴이다(`#dd5,,xy`).
    r"|(?<![A-Za-z0-9])\d+\s*\+\s*[XY]{1,3}(?![A-Za-z])"
    # 홑 글자 함수 표기 `f(x)` · `g(t)` · `h(x+1)`(원장 B-61, #1762). 「한국 점자 규정」 수학 제11항 2호(재추출 3321~3325행)
    #   `두 연속함수 f(x),g(x)가` = `…⠀⠀⠋⠦⠭⠴⠐⠀⠛⠦⠭⠴⠀⠀⠫…`. gold 수식 꼴 7,696 : 글 꼴 0. 함수 이름은 f · g · h 소문자만 —
    #   대문자 앞 글자(화학 상태 `O(l)` · 확률 `P(A)`)와 영어 복수 `student(s)`(앞에 글자) · 괄호 안 한글은 안 건다.
    r"|(?<![A-Za-z0-9])[fgh]\((?=[^()가-힣]*[a-z0-9])[^()가-힣]{1,12}\)"
)

# 절댓값 쌍(제21항) — |x|·|f(x)|·|α-β|. 이것만으로도 수식 신호로 친다.
# 오탐 방지 두 겹: (1) 막대 안쪽 가장자리에 공백이 없어야 하고 (2) 안에 문자가 있어야 한다.
# 표 draft의 마크다운 칸 구분자 `| 89.2 |`는 둘 다 어겨서 걸리지 않는다(숫자만·양끝 공백).
_ABS_PAIR_RE = re.compile(
    r"\|[^|가-힣\s](?:[^|가-힣]*[^|가-힣\s])?\|"
)
_LETTER_RE = re.compile(r"[A-Za-zαβγδεζηθικλμνξπρστυφχψωΑΒΓΔΘΛΞΠΣΦΨΩ]")
_UNIT_GLOSS_RE = re.compile(r"\([A-Za-z]{1,4}\)")   # 한글 낱말에 붙은 단위 · 유전자형 괄호 `(m)` `(kg)` `(Aa)` (#941 한글 사이 연산)
_BIN_OPS = "+-−×÷=<>≤≥≠"   # 두 피연산자 사이에 서는 연산·비교 기호(#941)


# ★ 그리스 문자가 든 **단위 기호**(`μm`·`μg`)는 수식 신호가 아니다(#955). 「한국 점자 규정」
#   제69항 [붙임 1](재추출 2710행) "그리스 문자가 포함된 단위 기호는 그 앞에 로마자표를 적고 그
#   뒤에는 로마자 종료표를 적으며, 띄어쓰기는 묵자를 따른다" — 예문 `1 μm는` = `#a`0.mm4cz`
#   (⠼⠁⠀⠴⠨⠍⠍⠲⠉⠵). 수식으로 감싸면 숫자 뒤 빈칸이 빠지고 구간 앞뒤에 제11항 두 칸이 붙었다
#   (`⠼⠁⠴⠨⠍⠍⠲⠀⠀⠉⠵`). 라틴 단위 `1 mm` 는 원래 수식 신호가 없어 바르다.
#   μ 바로 뒤에 로마자가 붙은 것만 뺀다. 홀로 선 μ(마찰 계수·평균)는 여전히 수식 신호다.
_GREEK_UNIT_RE = re.compile(r"(?<![A-Za-z])μ(?=[A-Za-z])")


# ── 수식 지면의 약한 신호(T16 · 원장 R-85) ─────────────────────────────────────────────
# `_has_strong` 은 기호 종류만 보므로 `p-q`·`(x, y)` 처럼 `-`·`+`·쉼표·괄호뿐인 식을 못 잡아 글로 샜다.
# 같은 꼴이 과목에 따라 gold 가 반대다 — 수학 009 `p-q의 값` = ⠀⠀⠏⠔⠟⠀⠀ (수식) · 사회 013 `t+10년` =
# ⠴⠞⠲⠀⠢⠀⠼⠁⠚ (글) · 생명 001 `(Q, n)` = ⠴⠠⠟⠂⠀⠰⠝⠠⠴ (글). 피연산자 모양으로는 못 가르므로 **수식 지면**
# (추출 effort 라우터와 같은 한컴 수식 글꼴 신호, 2027 수학 I 151/152 · 그 밖 모든 책 0)일 때만 켠다.
# 쪽 문맥은 파이프라인이 요청 PDF 로 재서 세운다. 기본값 거짓 = 종전 동작.
MATH_PAGE: ContextVar[bool] = ContextVar("inline_math_page", default=False)
_OPND = r"(?:[A-Za-z]|\d+(?:\.\d+)?)"                  # 홑 로마자 또는 수
_EXPR = rf"{_OPND}(?:\s*[-+−]\s*{_OPND})*"
_ELEM = rf"[-+−]?\s*{_EXPR}"
# 부등식(xfail 해제). `<` · `>` 는 `_STRONG` 에 없어 `a>1일 때` 가 글로 새고 줄에 한글이 있으니 로마자표가 열렸다
#   (`⠴⠁⠢⠢⠼⠁⠕⠂`). 「수학 점자」 1호(재추출 3308행) "수식에 사용하는 로마자는 로마자표를 적지 않고 수식의 앞뒤를 두 칸씩
#   띄어 쓴다". 009 gold `즉, 3<t<4이므로` = ⠨⠪⠁⠐⠀⠀⠼⠉⠔⠔⠞⠔⠔⠼⠙⠀⠀⠕⠑⠪⠐⠥ · `(t>0)` = ⠦⠞⠢⠢⠼⠚⠴. 부등호 둘레 로마자는
#   009 gold 수식 꼴 561 : 로마자표 꼴 8(셀 꼴 어림셈)이고 수학 밖은 드물고 엇갈린다(016 `C>B>A` 로마자표 꼴 4) → 수식 지면에서만.
_IOPND = r"(?:\d+(?:\.\d+)?[A-Za-z]?|[A-Za-z](?:\([A-Za-z0-9]\))?)"   # 수 · 계수 붙은 문자 `2x` · 문자 · `f(x)`
_IEXPR = rf"[-−]?{_IOPND}(?:\s*[-+−]\s*{_IOPND})*"
_INEQ = rf"{_IEXPR}(?:\s*[<>]\s*{_IEXPR})+"
_WEAK_MATH_RE = re.compile(
    rf"(?=.*[A-Za-z]){_OPND}\s*[-+−]\s*{_EXPR}"            # 홑 로마자가 든 덧셈·뺄셈 `p-q` · `n-1`(수 범위 `3-4쪽` 제외)
    rf"|\(\s*{_ELEM}(?:\s*,\s*{_ELEM})+\s*\)"           # 괄호 순서쌍 `(x, y)` · `(m, n-1)` · `(4, 3)` · `(8, -1)`
    rf"|{_INEQ}(?:\s*,\s*{_INEQ})*"                       # 부등식 `a>1` · `3<t<4` · `a>0, b>0`
    rf"|(?:{_IOPND}\s*)?\(\s*{_INEQ}\s*\)"               # 괄호 조건 `(t>0)` · `d(d>0)`
)                                                            #   009 gold 수 순서쌍 수식 꼴 50 · 글 꼴 0


def _has_strong(core: str) -> bool:
    """구간이 수식인지 — 강한 신호가 하나라도 있으면 참."""
    core = _GREEK_UNIT_RE.sub("", core)
    if _STRONG.search(core):
        return True
    return any(_LETTER_RE.search(m.group()) for m in _ABS_PAIR_RE.finditer(core))
_FUNCS = ("arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
          "sin", "cos", "tan", "sec", "csc", "cot", "log", "ln", "lim")
# 영어 산문 구간(#1685): 함수 이름이 아닌 소문자 낱말(두 글자 이상)이 끼고 연산 · 관계 기호와 첨자가 없다.
_PROSE_WORD_RE = re.compile(rf"(?<![A-Za-z\\])(?!(?:{'|'.join(_FUNCS)})(?![A-Za-z]))[a-z]{{2,}}(?![A-Za-z])")
_MATH_MARK_RE = re.compile(f"[{re.escape(_BIN_OPS)}^_/|√∑∫±·{_UNI_SCRIPTS}{_UNI_RELATIONS}\\\\]")
_TAGGED_RE = re.compile(r"<!수식>.*?<!/수식>", re.DOTALL)

# 계수분수(1/2x 등)는 인쇄 원문이 세로분수라 gold도 분수형(제7항 1호)으로 적는다.
# 날짜·비율·연도범위(3/4분기·1/4)와·2005/2006)는 뒤에 변수·여는 괄호가 없어 빗금 유지.
_COEF_FRAC_RE = re.compile(r"(?<![\d.)])(\d+)/(\d+)(?=[A-Za-z(])")


def normalize(span: str) -> str:
    r"""평문 수식 표기를 kor_math_rules가 아는 LaTeX으로 맞춘다.

    함수 이름은 명령으로(cos → \cos), 유니코드 첨자는 ^{}·_{}로 바꾼다. 그리스 문자는
    유니코드 그대로 둔다 — convert_latex이 substitute_symbols로 처리한다.
    """
    s = span
    for f in _FUNCS:                      # 긴 이름부터(arcsin이 sin보다 먼저)
        s = re.sub(rf"(?<![A-Za-z\\]){f}(?![A-Za-z])", rf"\\{f}", s)
    s = unicode_scripts_to_latex(s).replace("′", "'").replace("″", "''")
    s = _COEF_FRAC_RE.sub(r"\\frac{\1}{\2}", s)
    return s


# 구간 앞에 붙은 문항·선택지 번호는 수식이 아니다 — 떼어내고 원문에 남긴다.
# 홑따옴표 없는 `.`·`,`도 뗀다: 자모 문항표 "ㄱ. |f(x)|"의 마침표는 표지의 일부라
# 수식에 딸려 들어가면 자모 표지 규칙(ㄱ.→⠿⠁)의 뒤보기가 깨져 `.`가 그대로 남는다.
# 로마 숫자 머리 `(i)` · `(ii)` 도 뗀다 — 009 gold `(i) a>1일 때` = ⠦⠄⠴⠊⠠⠴⠀⠁⠢⠢⠼⠁⠀⠀⠕⠂ (머리는 글, 식만 수식).
# 뒤에 숫자가 붙은 점은 소수점이다(#1973). 번호 마침표로 떼면 `12.5−α` 가 `12.` + 식 `5−α` 로 갈려 수 값이 바뀌었다
#   (⠼⠁⠃⠲⠀⠀⠼⠑⠔⠨⠁). 소수점은 수 안의 ⠲ 다(「한국 점자 규정」 제48항 2105~2107행 `3.14` = ⠼⠉⠲⠁⠙, 수학 제8항 3170 · 3175행
#   `0.17` = ⠼⠚⠲⠁⠛).
# 수 + 빈칸 + 수로 시작하는 구간(`1 9−3=6`)의 앞 수도 번호로 뗀다(#1973). 수식 점자는 구간 안 빈칸을 지우므로 감싸면 두 수가
#   `⠼⠁⠊`(19)로 붙어 수 값이 바뀌었다. 빈칸으로 맞닿은 두 수는 한 수가 아니다(자릿점은 쉼표 ⠂, 제41항 1939행).
_ENUM_HEAD_RE = re.compile(r"^(\(\s*\d+\s*\)|\((?:i{1,3}|iv|vi{0,3})\)|\d+\s*(?:\.(?!\d)|\))|\d+[ \t]+(?=\d)|[①-⑳]|[.,])\s*")


# ★ `\text{한글}` 이 든 LaTeX 은 **통째로 한 구간**이다(2026-09-03).
#   _ATOM 에 한글이 없어서 `\text{득표율}` 이 `\text{` 와 `득표율}` 로 갈렸고,
#   그 결과 수식이 조각나 `\%` · 닫는 중괄호가 그대로 점역되고 `\times` 가 한글 약자
#   '연'으로 나갔다(실측: `득표율} (\%  concc  득표수  유효 투표수  연100`).
#   LaTeX 명령이 든 식은 여기서 먼저 통째로 잡아 쪼개지지 않게 한다.
# ★ 2026-09-07 — 명령 **이름표는 못 쓴다**(원장 R-71). 종전에는 열다섯 개만 적어 뒀는데
#   코퍼스 1,361쪽의 LaTeX 명령 32,224회를 세니 그 밖의 이름이 절반이다
#   (\to 1,460 · \overline 1,234 · \cdots 1,033 · \left/\right 각 1,032 · \pi 867 …).
#   이름표에 없는 명령이 식 **앞머리**에 있으면 구간이 그 뒤에서 시작해, 앞머리가
#   로마자로 점역돼 나간다 — `\overline{\mathrm{PI}}=…` 가 `⠸⠡⠴⠕⠧⠻⠇⠔⠑⠦⠂`(="\overline{"
#   열 셀)로 샜다. 신호는 `_STRONG` 이 이미 쓰는 것으로 통일한다(`\[a-zA-Z]{2,}`).
_LATEX_CMD_RE = re.compile(r"\\[a-zA-Z]{2,}")
_HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")


def _latex_end(s: str, i: int) -> int:
    r"""LaTeX 식이 끝나는 자리. **중괄호 깊이 0에서** 한글·줄바꿈·두 칸을 만나면 끊는다.

    ★ 깊이를 세는 이유 — `\text{득표율}` 처럼 **중괄호 안 한글은 식의 일부**라 끊으면
      안 된다(2026-09-03 주석 참조). 반대로 깊이 0의 한글은 본문이다: 이름표를 넓히면서
      줄 끝까지 삼키게 두면 `\overline{AB}의 길이는` 의 조사 '의' 까지 수식이 먹어
      `̅ABW 길이는` 이 된다(실측). 종전 정규식은 열다섯 개 이름에서만 이 손해를 냈다.
    """
    depth = 0
    while i < len(s):
        ch = s[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
        elif ch == "\n":
            break
        elif depth == 0:
            if _HANGUL.match(ch) or s.startswith("  ", i):
                break
        i += 1
    return i


def _latex_start(s: str, i: int) -> int:
    r"""식의 **앞머리**. 명령 앞에 붙은 수식 원자까지 거슬러 올라간다.

    ★ 명령 자리에서 곧장 열면 식이 두 동강 난다 — `{}_{n}C_{0},\ … ,\ \cdots` 는
      강한 신호가 `\cdots` 하나뿐이라, 거기서부터만 감싸면 앞의 조합 기호가 토큰
      규칙의 강한 신호를 잃어 원문 그대로 나간다(확률과 통계 p0020 실측).
      뒤(`_latex_end`)와 같은 잣대로 앞도 잡는다: 깊이 0의 한글·두 칸에서 멈춘다.
    """
    depth = 0
    while i > 0:
        ch = s[i - 1]
        if ch == "}":
            depth += 1
        elif ch == "{":
            depth = max(0, depth - 1)
        elif depth == 0:
            if ch == "\n" or _HANGUL.match(ch) or not _ATOM_RE.match(ch):
                break
            if s.startswith("  ", i - 2):
                break
        i -= 1
    return i


def _wrap_latex_spans(seg: str) -> str:
    """LaTeX 명령이 든 구간을 통째로 감싼다. 못 잡으면 아래 토큰 규칙이 이어받는다."""
    out: list[str] = []
    i = 0
    for m in _LATEX_CMD_RE.finditer(seg):
        if m.start() < i:                      # 앞 구간이 이미 먹은 자리
            continue
        start = max(i, _latex_start(seg, m.start()))
        end = _latex_end(seg, m.start())
        raw = seg[start:end]
        core = raw.strip()
        out.append(seg[i:start])
        if not core or "<!수식>" in core:
            out.append(raw)
        else:
            # 구간 앞뒤 빈칸은 태그 밖에 둔다(`$…$` 길과 같다, #1973). 종전엔 버려 단순 분수(수학 제11항 단서 재추출
            #   3235~3236행, 두 칸 대상 아님 · 묵자 빈칸대로 한 칸)의 앞 칸이 사라졌다(`값은 \frac{1}{2}이다.` = ⠫⠃⠄⠵⠼⠃⠌⠼⠁…).
            lead, trail = raw[:len(raw) - len(raw.lstrip())], raw[len(raw.rstrip()):]
            out.append(f"{lead}<!수식>{normalize(core)}<!/수식>{trail}")
        i = end
    out.append(seg[i:])
    return "".join(out)


def _wrap_segment(seg: str) -> str:
    # LaTeX 명령이 보이면 그쪽을 먼저 통째로 잡는다 — 한글에서 안 끊긴다.
    if "\\" in seg or "\\text" in seg:
        wrapped = _wrap_latex_spans(seg)
        if "<!수식>" in wrapped:
            # ★ 감싸고 **남은 자리도 토큰 규칙에 넘긴다**(2026-09-07, 원장 R-71).
            #   종전에는 여기서 곧장 돌려줘, 명령보다 **앞에 놓인 식**이 토큰 규칙을
            #   못 타고 통째로 원문으로 샜다 — `{}_{n}C_{0}, … , \cdots` 에서
            #   `\cdots` 부터만 감싸이고 앞의 조합 기호가 `{}_{n}나_{0}` 로 나갔다
            #   (확률과 통계 p0020 실측). 이름표가 좁던 때에는 `_wrap_latex_spans`
            #   자체가 아무것도 못 잡아 전부 토큰 규칙으로 갔기에 안 보이던 자리다.
            out: list[str] = []
            last = 0
            for m in _TAGGED_RE.finditer(wrapped):
                out.append(_wrap_tokens(wrapped[last:m.start()]))
                out.append(m.group())
                last = m.end()
            out.append(_wrap_tokens(wrapped[last:]))
            return "".join(out)
    return _wrap_tokens(seg)


# 띄어 쓴 두 식(#1737) — 수식 원자에 빈칸이 들어 있어 `2×3=6 6÷2=3` 이 한 구간이 됐고, 수식 점자는 구간 안 빈칸을
#   지우므로 `6 6` 이 ⠼⠋⠋(=66)로 붙었다. 연산 기호 없이 **피연산자끼리 빈칸으로만** 맞닿은 자리는 두 식의 경계다.
#   식마다 따로 감싸면 수학 제11항(재추출 3235행) "수식은 앞뒤를 두 칸씩" 대로 두 칸이 선다.
#   함수 이름 뒤(`sin x` · `log 2`)는 한 식이라 안 가른다.
_JUXTA_RE = re.compile(r"(?<=[0-9A-Za-z)\]}′'" + _UNI_SCRIPTS + r"])[ \t]+(?=[0-9A-Za-z√])")
_FUNC_TAIL_RE = re.compile(r"(?<![A-Za-z])(?:sin|cos|tan|sec|csc|cot|log|ln|lim|max|min|exp|det)$")


#   ★ 양쪽 조각이 **둘 다 관계 기호(= < > ≤ ≥ ≠ …)를 가진 완결된 식**일 때만 가른다. 빈칸 곱(`p-2a (x-p-a)` ·
#   `Sn=A n`)과 조건 괄호 · 단위(`8.7 ha`)는 한쪽에 관계 기호가 없어 안 갈린다. 2027 dev · val 글자층에서 이 조건
#   없이 가르면 171줄이 바뀌었고 그 대부분이 빈칸 곱이었다.
#   ★ 오른쪽이 괄호로 시작하면(`an=a+(n-1)d (n=1, 2, 3, …)`) 조건 괄호라 안 가른다. gold 는 한 식으로 두고 한 칸만
#   띄운다(수학 E26-009 p068 `a;n33a58n9#a0d 8n33#a" #b" #c"`). 두 식이면 두 칸이다(p004 `a55#j  a33#j  a99#j`).
_RELATION_RE = re.compile(rf"[=<>≤≥≠≈≡{_UNI_RELATIONS}]")


def _juxta_cuts(core: str) -> list[int]:
    """`core` 에서 관계 기호를 가진 두 식이 빈칸으로만 맞닿은 자리(빈칸 시작 위치)."""
    cand = [m for m in _JUXTA_RE.finditer(core) if not _FUNC_TAIL_RE.search(core[:m.start()])]
    cuts, start = [], 0
    for k, m in enumerate(cand):
        nxt = cand[k + 1].start() if k + 1 < len(cand) else len(core)
        if _RELATION_RE.search(core[start:m.start()]) and _RELATION_RE.search(core[m.end():nxt]):
            cuts.append(m.start())
            start = m.end()
    return cuts


def _wrap_tokens(seg: str) -> str:
    """구분자 없는 수식 토큰을 감싼다(강한 신호가 있을 때만)."""

    def repl(m: re.Match) -> str:
        span = m.group()
        core = span.strip()
        head = ""
        # 한글 낱말 뒤 `−` + 빈칸은 한글 사이 연산이다. 제46항 길(translator._space_hangul_operators)이 `무게-2=3kg` 를
        #   `무게 − 2=3kg` 로 띄워 넘기는데, `−` 가 원자가 된 뒤(#1973) 구간이 그 기호를 머리에 삼켜 식 `−2=3kg`(음수)가
        #   됐다(⠑⠍⠈⠝⠀⠀⠔⠼⠃…). 「한국 점자 규정」 제46항(재추출 2062~2067행) 한글 사이 연산 기호는 앞뒤 한 칸이라 머리로 떼어
        #   종전 꼴로 둔다. 빈칸 없이 붙은 `−3` 은 부호라 식에 둔다(`값은 −2x+3=0이다`, ASCII `-` 와 같은 꼴).
        if core[:1] == "−" and core[1:2].isspace() and "가" <= m.string[:m.start()].rstrip()[-1:] <= "힣":
            k = len(core) - len(core[1:].lstrip())
            head, core = core[:k], core[k:]
        em = _ENUM_HEAD_RE.match(core)
        if em:
            head, core = head + em.group(), core[em.end():]
        if not _has_strong(core) and not (MATH_PAGE.get() and _WEAK_MATH_RE.fullmatch(core)):
            return span
        # 그리스 글자가 낀 영어 산문은 식이 아니다(#1685). 「한국 점자 규정」 제30항(재추출 1508행) 예 `α or β` =
        #   `.a`or`.b`(1637~1638행). 그리스 글자만 보고 구간째 감싸 `\alpha` 명령 뒤 빈칸이 먹히고(`⠨⠁⠕⠗`)
        #   `angle` 이 `∠` 으로 바뀌었다.
        if _PROSE_WORD_RE.search(core) and not _MATH_MARK_RE.search(core):
            return span
        # ★ 피연산자가 구간 **밖 한글**인 연산(#941) — `반지름×3.14이다` 의 `×3.14` 는 수식이 아니라
        #   한글 사이 연산이다(「한글 점자」 제46항 예문, 재추출 2066행). 감싸면 수식 구간 앞뒤에
        #   제11항 두 칸이 붙고 뒤 조사(`이다`)까지 끊겨 `⠀⠀⠡⠼⠉⠲⠁⠙⠀⠀⠕⠊` 가 나갔다.
        #   머리(꼬리)가 연산 기호이고 그 바깥 이웃이 한글 음절이며, 로마자·그리스 글자가 없을 때만 놓아 준다.
        src = m.string
        before = src[:m.start()].rstrip()[-1:]
        after = src[m.end():].lstrip()[:1]
        # 한글 낱말에 붙은 단위 괄호(`신장(m) × 신장(m)` 의 `(m)`)는 낱말의 일부다 — 떼고 본다. 같은 조항 예(재추출 2071행)
        #   `(신장(m) × 신장(m))` = `8',q.78'0m,0`*`,q.78'0m,0,0`(글 괄호 · × 앞뒤 한 칸). 감싸면 `(m) ×` 가 수식이 돼
        #   수식 괄호 ⠦m⠴ 에 앞뒤 두 칸이 붙었다(B-20). 유전자형(`남자(Aa) × 2`)도 같다 — 2027 생명과학 정답은 글 괄호 + 로마자표
        #   꼴 7곳 · 수식 괄호 꼴 0이다.
        gloss = _UNIT_GLOSS_RE.match(span) if not head and "가" <= src[:m.start()][-1:] <= "힣" else None
        bare = core[gloss.end():].lstrip() if gloss else core
        if bare and not _LETTER_RE.search(bare) and (
                (bare[0] in _BIN_OPS and "가" <= before <= "힣")
                or (bare[-1] in _BIN_OPS and "가" <= after <= "힣")):
            return span
        # ★ B-20(#1847) — 숫자에 + · − 첨자만 붙고 한글이 이어지는 꼴(`1⁺⁺등급` · `A⁻ 학점` 의 등급 표시)은 수식이 아니다.
        #   「한국 점자 규정」 제68항 [붙임 2](재추출 2669~2675행) "+나 -가 첨자일 때에는 그 뒤를 한 칸 띄어 쓴다",
        #   예 `1⁺⁺등급, 1⁺등급` = `#a^55`i{7@{b"`#a^5`i{7`. 감싸면 수식 앞뒤 두 칸(제12항)이 붙었다. 글 길이 낸다.
        if re.fullmatch(r"\d+[⁺⁻]+", core) and "가" <= after <= "힣":
            return span
        # 2자 토큰은 아래첨자·이온 전하를 지닌 것과 홑 유전자형(`Xᴬ` · `Iᴮ`, B-22)만 허용(O₂·t₂·H⁺). 그 밖은 3자 임계 유지.
        if len(core) < 3 and not (_SUB_CHARS.search(core) or _ION_CHARS.search(core) or is_genotype(core)):
            return span
        lead = span[:len(span) - len(span.lstrip())]
        trail = span[len(span.rstrip()):]
        cuts = _juxta_cuts(core)
        if cuts:
            # 띄어 쓴 두 식(#1737) — 경계마다 잘라 식마다 따로 감싼다. 구간 전체가 수식으로 판정됐으므로 조각마다
            # 신호를 다시 묻지 않는다(`a>0  a=0  a<0` 의 `a>0` 은 혼자서는 강한 신호가 없다. gold `a55#j  a33#j  a99#j`).
            # 조각이 홑 유전자형이면 그 조각만 유전자형 꼴로 나간다(B-22).
            out, last = [], 0
            for c in cuts + [len(core)]:
                piece = core[last:c]
                out.append(_genotype_pieces(piece) or f"<!수식>{normalize(piece)}<!/수식>")
                if c < len(core):
                    ws = re.match(r"[ \t]+", core[c:]).group()
                    out.append(ws)
                    last = c + len(ws)
            return lead + head + "".join(out) + trail
        return f"{lead}{head}{_genotype_pieces(core) or f'<!수식>{normalize(core)}<!/수식>'}{trail}"

    return _SPAN_RE.sub(repl, seg)


# 유전자형만 든 구간(`(XᵃXᵃ, XᵃY)` · `(AaXᴮY)`)은 괄호 · 쉼표를 글로 두고 유전자형마다 감싼다. 통째로 감싸면 괄호가 수식 괄호
#   ⠦ … ⠴ 가 되고 구간 앞뒤에 두 칸이 붙는데, 글 괄호 안은 붙인다(원장 R-104 (나) · 제54항, B-22).
#   토막 안 빈칸에서는 안 자른다. gold 생명과학 001 은 `Xᴬᴰ Xᵃᵈ` · `Iᴮ i` 처럼 빈칸이 낀 묵자도 한 낱말로 붙여 적는다
#   (`,,x^(,,ad)x^(ad)` · `,i^,bi` 5 : 띄운 꼴 0).
_GENO_SPLIT_RE = re.compile(r"([(),])")
# 괄호 앞 번호(`3(XᴬXᵃBb)`) · 가계도의 곱하기와 번호(`(AaXᴮY) × 4`) · 쉼표 뒤 개체 이름(`XᵃYBb, Q`)은 글로 둔다.
#   개체 이름은 gold 도 글 꼴(로마자표 · 종료표)이다.
_GENO_TEXT_RE = re.compile(r"[\d\s×]+|[A-Z]")


def _genotype_pieces(core: str) -> str | None:
    pieces = _GENO_SPLIT_RE.split(core)
    toks = [p.strip() for p in pieces[0::2] if p.strip()]
    geno = [is_genotype(t) for t in toks]
    if not any(geno) or not all(g or _GENO_TEXT_RE.fullmatch(t) for t, g in zip(toks, geno)):
        return None
    return "".join(p.replace(p.strip(), f"<!수식>{normalize(p.strip())}<!/수식>")
                   if i % 2 == 0 and p.strip() and is_genotype(p.strip()) else p for i, p in enumerate(pieces))


# 위첨자 뒤 가는 빈칸(U+2009)은 글자층에 남은 첨자 폭이다(`Xᴬ \u2009Y` · `Iᴮ \u2009는`). 구간이 거기서 끊겨 유전자형이 쪼개지고
#   (`Xᴬ` · `Y` 가 따로 감싸임) 홑 첨자 토막이 글로 샌다. gold 는 붙여 적는다(`,,x^,ay`). dev · val 9곳, 모두 생명과학 001(B-22).
_SUP_THIN_RE = re.compile(f"(?<=[{''.join(UNI_SUP)}]) ?\u2009")


def wrap(text: str) -> str:
    """본문 문자열 → 평문 수식 구간을 `<!수식>…<!/수식>`로 감싼 문자열.

    이미 태그가 붙은 구간은 그대로 통과시킨다(이중 감쌈 방지).
    """
    text = _SUP_THIN_RE.sub("", text)
    if not text or "<!수식>" not in text and not _SPAN_RE.search(text):
        return text
    out: list[str] = []
    last = 0
    for m in _TAGGED_RE.finditer(text):
        out.append(_wrap_untagged(text[last:m.start()]))
        out.append(m.group())
        last = m.end()
    out.append(_wrap_untagged(text[last:]))
    return "".join(out)


# 기계 태그(`<!밑줄>` · `<!상자2>` …)는 수식 구간에 못 들게 따로 둔다. `<` · `>` 가 수식 원자라 종전에는 `<!밑줄>x=1<!/밑줄>` 이
# `<!밑줄<!수식>>x=1<<!/수식>!/밑줄>` 로 태그를 찢어 태그 글자가 점자로 찍혔다(⠔⠔⠖⠑⠕⠦⠨⠯…).
_ANY_TAG_RE = re.compile(r"<!/?[^<>]*>")


def _wrap_untagged(seg: str) -> str:
    out: list[str] = []
    last = 0
    for m in _ANY_TAG_RE.finditer(seg):
        out.append(_wrap_segment(seg[last:m.start()]))
        out.append(m.group())
        last = m.end()
    out.append(_wrap_segment(seg[last:]))
    return "".join(out)


# ── 화학 반응식의 식 경계(T36 · 원장 C-132) ─────────────────────────────────────────────
# 반응식 한 줄을 수식 라우팅 **앞에서** 두 꼴로 가른다. 화살표 `→` 는 흐름 표기와 겹쳐 _ATOM 에서
# 뺐으므로(위 주석), 그대로 두면 글 경로의 `C + O₂ → CO₂이다` 가 화살표에서 두 식으로 끊긴다.
# · 피연산자가 전부 화학식 = 순수 반응식 → **식 하나**로 감싼다. 과학 점자 제6항(재추출 4423행)
#   예문 `C + O₂ → CO₂이다` = ``,,,C`5`O;#b`3o`CO;#b,'``oi4`(4428행) — 구절표(제4항)·기호 앞뒤 한 칸
#   (제18항 1호)·로마자표 없음이 식 전체에 걸린다.
# · 피연산자에 한글 낱말이 있다 = 반응 도식(`포도당 + O₂ → CO₂ + H₂O`) → 규정이 안 다루는 자리라
#   관행대로 **화학식마다** 따로 감싼다. 2027 생명 gold 화살표 둘레 ⠴ 113 : 36(원장 C-132).
# MinerU 가 도식을 `포도당$+O_{2}$ → $CO_{2}+H_{2}O$` 처럼 쪼개 내므로, 화학식만 든 `$…$` 는
# 먼저 유니코드로 풀어 같은 잣대에 올린다(화살표가 있는 줄만).
_CHEM_TOK = r"\d*(?:[A-Z][a-z]?[₀-₉]*)+(?:[ \t]?[⁰-⁹]*[⁺⁻])?(?:\((?:aq|s|l|g)\))?(?:[ \t]*[↑↓])?"
_CHEM_OPS = "+→⇌⇄←"
# \x02…\x03 = 유니코드로 푼 `$…$`(사슬에 안 들면 원래 LaTeX 로 되돌린다). 사슬 안에서는 빈칸처럼 본다.
_CHEM_CHAIN_RE = re.compile(
    rf"(?<![A-Za-z0-9가-힣₀-₉])\x02?(?:{_CHEM_TOK}|[가-힣]+)"
    rf"(?:[ \t\x02\x03]*[{_CHEM_OPS}][ \t\x02\x03]*(?:{_CHEM_TOK}|[가-힣]+))+\x03?(?![A-Za-z0-9₀-₉⁰-⁹⁺⁻])")
_CHEM_SPLIT_RE = re.compile(rf"[ \t]*([{_CHEM_OPS}])[ \t]*")
_CHEM_ARROW_LATEX = {"→": r"\rightarrow", "⇌": r"\rightleftharpoons", "⇄": r"\rightleftarrows",
                     "←": r"\leftarrow"}
_SUB_DIGIT = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_SUP_DIGIT = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")
_DOLLAR_CHEM_RE = re.compile(r"\$([^$\n]+)\$")


def _is_chem_tok(tok: str) -> bool:
    body = re.sub(r"^\d+|[₀-₉⁰-⁹⁺⁻↑↓ \t]|\((?:aq|s|l|g)\)", "", tok)
    return bool(body) and all(e in _ELEMENTS for e in re.findall(r"[A-Z][a-z]?", body)) \
        and "".join(re.findall(r"[A-Z][a-z]?", body)) == body


def _dollar_to_unicode(m: re.Match) -> str:
    """화학식·`+` 만 든 `$…$` → 유니코드(`$CO_{2}+H_{2}O$` → `CO₂+H₂O`). 그 밖은 그대로."""
    t = re.sub(r"\\(?:mathrm|rm|text)\s*\{([^{}]*)\}", r"\1", m.group(1))
    t = re.sub(r"_\s*\{?\s*(\d+)\s*\}?", lambda k: k.group(1).translate(_SUB_DIGIT), t)
    t = re.sub(r"\^\s*\{?\s*(\d*[+-])\s*\}?", lambda k: k.group(1).translate(_SUP_DIGIT), t)
    t = t.replace(" ", "")
    toks = [x for x in re.split(r"\+", t) if x]
    return t if toks and all(_is_chem_tok(x) for x in toks) else m.group()


def chem_chains(text: str) -> str:
    if not re.search(r"[→⇌⇄←]", text):
        return text
    orig: dict[str, str] = {}
    if "$" in text:
        def _mark(m: re.Match) -> str:
            u = _dollar_to_unicode(m)
            if u == m.group():
                return u
            orig.setdefault(u, m.group())
            return f"\x02{u}\x03"
        text = _DOLLAR_CHEM_RE.sub(_mark, text)

    def repl(m: re.Match) -> str:
        parts = _CHEM_SPLIT_RE.split(m.group().replace("\x02", "").replace("\x03", ""))
        opds, ops = parts[0::2], parts[1::2]
        chem = [o for o in opds if not re.match(r"[가-힣]", o)]
        if (not any(o in "→⇌⇄←" for o in ops) or not all(_is_chem_tok(o) for o in chem)
                or not any(re.search(r"[₀-₉⁺⁻]", o) for o in chem)):
            return m.group()
        if len(chem) < len(opds):              # 한글 낱말이 섞인 도식 — 화학식마다(관행 C-132)
            return "".join((f"<!수식>{normalize(o)}<!/수식>" if o in chem else o)
                           + (f" {ops[i]} " if i < len(ops) else "") for i, o in enumerate(opds))
        # 원소 기호는 \mathrm 으로 — MinerU 꼴과 같게 해야 화학식 판정(_looks_chemical)을 탄다(`Ag⁺ + Cl⁻`)
        latex = " ".join(re.sub(r"[A-Z][A-Za-z]*", lambda k: "\\mathrm{" + k.group() + "}", normalize(o))
                         if i % 2 == 0 else _CHEM_ARROW_LATEX.get(o, o) for i, o in enumerate(parts))
        return f"<!수식>{latex}<!/수식>"        # 순수 반응식 — 식 하나(규정 제6항)

    text = _CHEM_CHAIN_RE.sub(repl, text)
    # 사슬에 안 든 `$…$` 는 원래대로 — 반응식이 아닌 줄(`세포 호흡 → 산물: ㉠, $H_{2}O$`)의 수식 경로를 안 바꾼다
    text = re.sub("\x02([^\x02\x03]*)\x03", lambda k: orig.get(k.group(1), k.group(1)), text)
    return text.replace("\x02", "").replace("\x03", "")   # 사슬이 구간을 반만 먹은 경우의 남은 표지

