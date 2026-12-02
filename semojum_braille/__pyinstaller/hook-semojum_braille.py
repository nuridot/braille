# liblouis 를 옮긴 표 파서(LGPL-2.1-or-later)는 실행 파일 안 바이트코드가 아니라 설치본의 .py 파일 그대로 싣고 실행 때 그 파일을
# 읽게 한다. 받는 사람이 고친 판으로 바꿔 끼우면 그대로 돌아야 한다(LGPL-2.1 제6조, #148). 표 파일은 원래 실행 파일 밖 데이터다.
module_collection_mode = {"semojum_braille.encoder.louis_tables": "py"}
# onedir 전제다. onefile 로 묶으면 .py 가 실행 때마다 임시 폴더에 풀려 고친 판을 남길 수 없다(교체 가능성이 깨진다).
# 실제 빌드로 확인: tools/check_pyinstaller_swap.py (윈도우 CI).
