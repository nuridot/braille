"""#148 — 앱이 PyInstaller 로 묶을 때 liblouis 파서(LGPL-2.1-or-later)를 .py 파일로 싣는 훅이 살아 있는지.

훅 키가 실제 모듈 이름과 어긋나면 훅이 조용히 안 걸리고 파서가 실행 파일 안 바이트코드로 들어가 바꿔 끼울 수 없게 된다(NOTICE.md).
"""
import importlib
import runpy
from pathlib import Path

from semojum_braille.__pyinstaller import get_hook_dirs


def test_훅_키는_있는_모듈이고_py_로_싣는다():
    (d,) = get_hook_dirs()
    mode = runpy.run_path(str(Path(d) / "hook-semojum_braille.py"))["module_collection_mode"]
    assert mode == {"semojum_braille.encoder.louis_tables": "py"}
    for name in mode:
        importlib.import_module(name)


def test_표와_라이선스_전문이_파서_옆에_있다():
    from semojum_braille.encoder import louis_tables
    lib = Path(louis_tables.__file__).with_name("liblouis")
    assert (lib / "COPYING.LESSER").is_file() and len(list((lib / "tables").iterdir())) == 8
