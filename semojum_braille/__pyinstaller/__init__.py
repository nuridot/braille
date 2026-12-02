"""PyInstaller 가 이 패키지를 묶을 때 쓸 훅 폴더(진입점 `pyinstaller40` · `hook-dirs`, pyproject.toml).

앱 빌드 명령(`--collect-all semojum_braille`)을 고치지 않아도 이 폴더의 훅이 걸린다(#148, NOTICE.md 「liblouis 구성요소」).
"""
import os


def get_hook_dirs() -> list[str]:
    return [os.path.dirname(__file__)]
