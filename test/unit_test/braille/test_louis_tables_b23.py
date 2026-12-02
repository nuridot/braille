"""B-23(P-21 (라), 대표 결정 2026-11-27) — 영어 낱말 약자를 liblouis en-ueb-g2 표로 낸다.

표는 `louis_tables.py` 옆 `liblouis/tables/` 에 고치지 않은 사본으로 두고 `louis_tables` 가 읽는다(LGPL-2.1+). 기대값은
「통일영어점자 규정」 규정서(`통일영어점자 규정_UEB2013.txt`) 행의 ASCII 점자를 `braille_ascii` 로 바꾼 것이다.
"""
import hashlib
import logging
import re
from pathlib import Path

import pytest

from semojum_braille.encoder import eng_braille as E
from semojum_braille.encoder import louis_tables
from semojum_braille.encoder.translator import translate_tagged_text
from braille_ascii import ascii_to_unicode as A

_DIR = Path(louis_tables.__file__).with_name("liblouis")


@pytest.mark.parametrize("word,ascii_", [
    ("happiness", "happi;s"),        # 10.10.2 규정서 5679행
    ("congruity", "3gru;y"),         # 5677행
    ("chieftainess", "*iefta9ess"),  # 10.8.4 5435행
    ("citizeness", "citiz5ess"),     # 5436행 (우리 규칙은 ness 로 줄였다)
    ("heatheness", "h1!ness"),       # 5437행 (같음)
    ("captainess", "capta9ess"),     # 10.10.2 But 5686행 (liblouis 는 ness 로 줄인다, 우리 규칙으로 돌림)
    ("hoity", "hoity"),              # 10.8.3 5428 · 9783행 hoity-toity (붙임표 앞뒤를 따로 옮긴다)
    ("toity", "toity"),
    ("cons", "3s"),                  # 10.6.4 4873 · 9936행 mod cons
])
def test_규정서_낱말(word, ascii_, monkeypatch):
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    assert E.translate_word(word) == A(ascii_)


def test_기본은_liblouis_표_되돌리기는_ENG_ENGINE_rules(monkeypatch):
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    monkeypatch.setattr(E, "_louis_word", lambda w: "⠿")
    assert E.translate_word("knowledge") == "⠿"
    assert E.translate_word("7th") != "⠿" and E.translate_word("WHO") != "⠿"   # 표 파서 범위 밖 · 대문자 약어
    assert E.translate_word("knowledge", ebae=True) != "⠿"                     # 옛 EBAE 되짚기
    monkeypatch.setenv("ENG_ENGINE", "rules")
    assert E.translate_word("knowledge") != "⠿"


def test_표_파일은_고치지_않은_사본이다():
    """README 표의 SHA-256 앞 16자와 파일이 같아야 한다. 표를 고치면 LGPL 저작물 수정이 되어 README · 출처를 다시 써야 한다."""
    rows = re.findall(r"^\| `([^`]+)` \|.*\| `([0-9a-f]{16})` \|$", (_DIR / "README.md").read_text(encoding="utf-8"), re.M)
    assert len(rows) == 8
    for name, head in rows:
        assert hashlib.sha256((_DIR / "tables" / name).read_bytes()).hexdigest()[:16] == head, name
    assert (_DIR / "COPYING.LESSER").read_text(encoding="utf-8").lstrip().startswith("GNU LESSER GENERAL PUBLIC LICENSE")


def test_동적_라이브러리를_안_쓴다():
    src = Path(louis_tables.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(ctypes|louis)\b", src, re.M)


@pytest.mark.parametrize("text", ["중국어 병음 lǜ 는 초록이다.", "Ǻngstrom 단위"])
def test_표에_없는_악센트_글자는_우리_규칙으로(text, monkeypatch):
    """B-23 독립 검토 1: 표가 정의하지 않은 악센트 16자(ǕǖǗǘǙǚǛǜǞǟǺǻȪȫȬȭ)에서 번역 전체가 ValueError 로 죽었다."""
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    on = translate_tagged_text(text)
    monkeypatch.setenv("ENG_ENGINE", "rules")
    assert on == translate_tagged_text(text)


def _broken_table():
    raise IndexError("깨진 표")


@pytest.mark.parametrize("break_it", ["빠짐", "깨짐"])
def test_표를_못_읽으면_한_번_경고하고_우리_규칙(break_it, monkeypatch, caplog):
    """검토 3: 엔진을 옮기며 표 폴더가 빠지면 영어 낱말마다 FileNotFoundError 였다. 재검토: 깨진 표의 IndexError 도."""
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    monkeypatch.setattr(louis_tables, "_TABLE", None)
    if break_it == "빠짐":
        monkeypatch.setattr(louis_tables, "TABLE_DIR", "/없는/자리")
    else:
        monkeypatch.setattr(louis_tables, "get_table", _broken_table)
    monkeypatch.setattr(E, "_LOUIS_BROKEN", [])
    E._louis_word.cache_clear()
    try:
        with caplog.at_level(logging.WARNING):
            assert E.translate_word("citizeness") == E._render_modified(E._translate_word_rules("citizeness")) != A("citiz5ess")
            E.translate_word("heatheness")
        assert sum("liblouis 표" in r.getMessage() for r in caplog.records) == 1
    finally:
        E._louis_word.cache_clear()


def test_되돌리기_스위치는_캐시_뒤에도_먹는다(monkeypatch):
    """검토 4: `ENG_ENGINE` 이 `translate` 캐시 열쇠 밖이라 한 번 점역한 글은 스위치를 바꿔도 그대로였다."""
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    on = E.translate("citizeness")                 # 규정서 5436행 citiz5ess(liblouis 쪽이 맞음)
    monkeypatch.setenv("ENG_ENGINE", "rules")
    assert on == A("citiz5ess") and E.translate("citizeness") != on


def test_표_파서가_없는_판도_우리_규칙으로(monkeypatch):
    """엔진 저장소는 법무 확인 전까지 `louis_tables` 를 안 옮길 수 있다(B-23 검토 2). 없으면 영어가 죽지 않고 우리 규칙이다."""
    import sys
    monkeypatch.delenv("ENG_ENGINE", raising=False)
    import semojum_braille.encoder as pkg
    monkeypatch.setitem(sys.modules, "semojum_braille.encoder.louis_tables", None)    # import 가 ImportError 를 낸다
    monkeypatch.delattr(pkg, "louis_tables", raising=False)
    monkeypatch.setattr(E, "_LOUIS_BROKEN", [])
    E._louis_word.cache_clear()
    try:
        # 두 길이 갈리는 낱말: liblouis citiz5ess(규정서 5436행) · 우리 규칙 ness 약자
        assert E.translate_word("citizeness") == E._render_modified(E._translate_word_rules("citizeness")) != A("citiz5ess")
        assert E._LOUIS_BROKEN
    finally:
        E._louis_word.cache_clear()


def test_include_는_표_폴더_밖과_순환을_열지_않는다(tmp_path, monkeypatch):
    """braille#149 검토 낮음 1: 표 안 `include` 이름이 `../` · 절대 경로면 표 폴더 밖 파일을 열고, 순환이면 끝없이 돌았다."""
    (tmp_path / "a.ctb").write_text("include b.ctb\n", encoding="utf-8")
    (tmp_path / "b.ctb").write_text("include a.ctb\n", encoding="utf-8")
    (tmp_path / "out.ctb").write_text("include ../x.ctb\n", encoding="utf-8")
    monkeypatch.setattr(louis_tables, "TABLE_DIR", str(tmp_path))
    for name, msg in (("a.ctb", "circular"), ("out.ctb", "outside"), (str(_DIR / "tables" / "spaces.uti"), "outside")):
        with pytest.raises(ValueError, match=msg):
            louis_tables.Table(name)
