# liblouis 를 옮긴 표 파서(LGPL-2.1-or-later)는 실행 파일 안 바이트코드가 아니라 설치본의 .py 파일 그대로 싣고 실행 때 그 파일을
# 읽게 한다. 받는 사람이 고친 판으로 바꿔 끼우면 그대로 돌아야 한다(LGPL-2.1 제6조, #148). 표 파일은 원래 실행 파일 밖 데이터다.
module_collection_mode = {"semojum_braille.encoder.louis_tables": "py"}
