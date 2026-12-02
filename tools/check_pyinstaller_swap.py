"""앱과 같은 꼴(PyInstaller `--onedir --collect-all semojum_braille`)로 엔진을 묶고, 설치본의 `louis_tables.py` 를 고치면
결과가 바뀌는지 본다(LGPL-2.1 제6조 교체 가능성, #148 · NOTICE.md 「liblouis 구성요소」). 표 8개 · 라이선스 전문도 센다.

    pip install . pyinstaller==6.22.3
    python tools/check_pyinstaller_swap.py <작업 폴더>
"""
import subprocess
import sys
from pathlib import Path

WORD, WANT = "citizeness", "⠉⠊⠞⠊⠵⠢⠑⠎⠎"        # 「통일영어점자 규정」 5436행 citiz5ess

work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=True)
entry = work / "swap_entry.py"
entry.write_text("import sys\nfrom semojum_braille.encoder import eng_braille as E\n"
                 f"sys.stdout.buffer.write(E.translate({WORD!r}).encode('utf-8'))\n", encoding="utf-8")
subprocess.run([sys.executable, "-m", "PyInstaller", "-y", "--log-level", "WARN", "--onedir", "--collect-all", "semojum_braille",
                "--distpath", "dist", "--workpath", "build", entry.name], cwd=work, check=True)   # 저장소 사본이 아니라 깐 패키지를 묶는다
app = work / "dist" / "swap_entry"
exe = app / ("swap_entry.exe" if sys.platform == "win32" else "swap_entry")
enc = app / "_internal" / "semojum_braille" / "encoder"


def run() -> str:
    return subprocess.run([str(exe)], check=True, capture_output=True).stdout.decode("utf-8")


assert len(list((enc / "liblouis" / "tables").iterdir())) == 8, "표 8개가 안 실렸다"
assert (enc / "liblouis" / "COPYING.LESSER").is_file(), "라이선스 전문이 안 실렸다"
py = enc / "louis_tables.py"
orig = py.read_bytes()
assert run() == WANT
py.write_bytes(orig + b"\n\ndef translate_word(word):\n    return '\\u283f' * 3\n")
swapped = run()
py.write_bytes(orig)
assert swapped != WANT and "⠿⠿⠿" in swapped, f"설치본 louis_tables.py 를 고쳐도 결과가 안 바뀐다: {swapped}"
assert run() == WANT
sys.stdout.buffer.write(f"교체 확인: {WANT} → {swapped} → {WANT}\n".encode("utf-8"))   # 윈도우 콘솔 cp1252 에서도
