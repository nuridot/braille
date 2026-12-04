"""#1949 — 줄 머리 동그라미 숫자 바로 뒤 쌍점 · 쉼표 앞에 칸을 넣지 않는다.

기대값은 「한국 점자 규정」 재추출본 행에서만 가져왔다(`ascii_to_unicode` 기본 = 규정 표기, 백틱은 빈칸).
- 제64항(2566~2567행) 동그라미 숫자 = 수표 + 한 단 내린 숫자: ① `#1` · ② `#2` · ⑦ `#7` · ⑪ `#11`.
- 제51항(2346행) 쌍점의 앞은 붙여 쓰고 뒤는 한 칸 띄운다. 쌍점 `"1`(예 2348~2349행 `일시:` = `o1,o"1`).
- 제49항(2114~2115행) 문장 부호는 「한글 맞춤법」 [부록]대로, 쉼표는 앞말에 붙인다. 쉼표 `"`(제64항 예 2586~2587행 `ㄱ,` = `=a"`).
- 에서 `n,s`(제69항 [붙임 2] 예 2760~2761행 `℃에서` = `0d,c`n,s`), 숫자 뒤 ㅇ 첫소리는 붙인다(제44항 1984행).
"""
import pytest

from semojum_braille.encoder.translator import translate_tagged_text
from braille_ascii import ascii_to_unicode as A


@pytest.mark.parametrize("text,ascii_", [
    ("①: 가", '#1"1`$'),                        # 쌍점 앞 붙임 · 뒤 한 칸
    ("①, ②", '#1"`#2'),                        # 쉼표 앞 붙임
    ("⑦, ⑪에서", '#7"`#11n,s'),                 # 식 번호 둘을 받는 줄 머리
    ("① ㄱ, ㄴ  ② ㄱ, ㄷ", '#1`=a"`=3``#2`=a"`=9'),   # 제64항 예 그대로(번호 뒤 한 칸은 그대로)
])
def test_줄_머리_원문자_뒤_부호는_붙는다(text, ascii_):
    assert translate_tagged_text(text) == A(ascii_)


def test_줄_가운데와_같은_꼴이다():
    """줄 가운데는 고치기 전에도 붙었다. 줄 머리도 같은 셀이어야 한다."""
    assert translate_tagged_text("가 ①, ②") == A("$`") + translate_tagged_text("①, ②")
