# 라이선스

이 저장소는 **MIT 와 Apache License 2.0 중 받는 쪽이 고르는** 이중 라이선스다.
`LICENSE-MIT` · `LICENSE-APACHE` 둘 다 저장소에 있다.

## 기여

따로 밝히지 않는 한, 기여한 것도 같은 두 라이선스로 받는다. 예외는 아래 「liblouis 구성요소」 두 경로다. 그 경로에
기여한 것은 LGPL-2.1-or-later 로 받는다.

## ⚠ 의존 라이선스 — 배포 전에 확인해야 하는 것 둘

우리 라이선스와 별개로 **의존이 걸린다.** 실측(2026-09-29, 설치된 `dist-info/METADATA` · braillify 는 2026-10-09 다시 잼):

| 의존 | 라이선스 | |
|---|---|---|
| `pydantic` · `pydantic-core` | MIT | 문제 없다 |
| `kiwipiepy` | **LGPL v3** | 아래 ① |
| `braillify` | **Apache-2.0**(파이썬 휠에는 표기 · 고지 파일 없음) | 아래 ② |

**① `kiwipiepy` 가 LGPL v3 다.**
별도 패키지로 설치해 임포트하는 꼴은 대체로 문제가 없다고 본다. 그러나 **사이드카를 한 덩어리
실행 파일로 묶으면**(PyInstaller 등) LGPL 의 "받는 사람이 그 라이브러리를 바꿔 끼울 수 있어야
한다" 는 조항이 걸린다. 그래서 `[kiwi]` 를 **선택 의존**으로 두고 기본 설치에서 뺀다.
기본은 낱말 목록(`kor_words.json`, 0.38MB)을 쓴다.
★ 실측으로도 낱말 목록이 낫다 — 12권 중 8권에서 이기고 순이득 +204 대 +149 다.

**② `braillify` 는 Apache License 2.0 이다(2026-10-09 다시 잼, #15 · Semojum/AI#1255).**
PyPI 메타데이터와 설치본 `METADATA` 의 라이선스 칸은 비어 있다. 09-29 판은 이 칸만 보고 "없다" 고 적었다.
그러나 같은 `dist-info` 의 `sboms/python.cyclonedx.json`, crates.io 의 braillify 2.0.1, 원 저장소
github.com/dev-five-git/braillify 의 `LICENSE` · `NOTICE` 가 모두 Apache-2.0 이다. 비어 있는 것은 파이썬
바인딩 패키지(`packages/python`) 표기뿐이다.

- 이 저장소는 braillify 를 품지 않고 `pyproject.toml` 에 의존으로 적기만 한다. 공개는 재배포가 아니다.
- **앱에 실어 배포하는 시점에 걸린다.** 사이드카를 묶어 내면 braillify 를 재배포하는 셈이다. Apache-2.0 은
  그때 라이선스 사본과 NOTICE 내용을 함께 실으라고 한다(4조 (a) · (d)). 휠에는 그 파일이 없어 **이 패키지에
  실었다**(#32): `semojum_braille/third_party/braillify-2.0.1/LICENSE` 는 원 저장소 2.0.1 판(태그 커밋 9d29f32)의
  루트 `LICENSE` 그대로다. 앱이 site-packages 를 통째로 실으면 같이 나간다.
- 2.0.1 판에는 `NOTICE` 가 없다. `NOTICE` 는 2.2.0 판부터 있고 한자 읽기(Unihan) · CMU 발음 사전 자료 고지를
  담는다. 판을 올리면 그 판의 `LICENSE` · `NOTICE` 를 `third_party/braillify-<판>/` 에 새로 받아 둔다. 묶은 판과
  폴더 이름이 어긋나면 `test/test_sidecar.py` 가 실패한다.
- 쓰는 범위와 의존 크기는 Semojum/AI#1255 에 적었다.

## liblouis 구성요소 (LGPL-2.1-or-later)

아래 두 경로는 **MIT · Apache-2.0 밖**이고 GNU Lesser General Public License 2.1 또는 그 뒤 판을 따른다(2026-12-01, #148).

| 경로 | 무엇 |
|---|---|
| `semojum_braille/encoder/louis_tables.py` | liblouis 3.20.0 C 소스(`compileTranslationTable.c` · `lou_translateString.c` · `pattern.c`) 일부를 파이썬으로 옮긴 영어 UEB 표 파서. 원 저작권 · 변경 고지는 파일 머리말 |
| `semojum_braille/encoder/liblouis/` | liblouis 3.20.0 번역표 8개(`tables/`, 한 글자도 고치지 않은 사본) · 라이선스 전문 `COPYING.LESSER` · 출처와 저작권자 목록 `README.md` |

- 출처: https://github.com/liblouis/liblouis (v3.20.0). 저작권자는 `liblouis/README.md` 표와 각 파일 머리말 그대로다.
- 다른 엔진 코드와 섞지 않은 별도 모듈이다. 동적 라이브러리(`liblouis.so` · ctypes)는 부르지 않는다. 표나 파서가 없거나 못
  읽으면 엔진이 한 번 경고하고 우리 규칙으로 영어 약자를 낸다.
- 받는 쪽이 이 두 경로의 파일을 고쳐 갈아 끼울 수 있게 했다. 엔진은 실행 때 그 파일을 읽는다. 앱이 PyInstaller 로 엔진을
  묶을 때(onedir)도 파서가 실행 파일 안 바이트코드가 아니라 `.py` 파일로 실리도록 이 패키지에 훅을 넣었다
  (`semojum_braille/__pyinstaller/`, 진입점 `pyinstaller40`). 리눅스 실빌드와 윈도우 CI 빌드(`tools/check_pyinstaller_swap.py`)로
  확인했고, 앱 설치본 확인은 앱 판 올림 때 한다. onefile 로 묶으면 파일이 실행 때마다 임시 폴더에 풀려 이 성질이 깨진다.
- 휠에는 `COPYING.LESSER` 가 라이선스 파일로 함께 실린다(`pyproject.toml` `license-files`).
- 소스 제공: 이 저장소의 태그마다 두 경로를 포함한 엔진 전체의 완전한 소스가 있다. 이와 별도로, 요청하면 배포일부터
  3년 동안, 그 판을 받은 누구에게나 그 판 엔진 전체(두 경로 포함)의 완전한 소스를 실비 이내로 보내 드린다
  (LGPL-2.1 제6조 (c)). 요청은 누리닷 홈페이지(https://nuridot.com) 문의 창구로 한다.
- `java/` · `ts/` 포팅에는 파서를 옮기지 않는다. 옮기면 그 파일에도 같은 표기를 단다.

## 데이터 파일의 출처

이 저장소의 **코드**는 위의 두 라이선스(MIT 또는 Apache-2.0) 중 받는 쪽이 골라 쓴다.
다만 아래 데이터 파일은 바깥 자료에서 만들었다. **그 파일들에는 위 두 라이선스가 미치지
않는다.** 가져다 쓰려는 쪽은 각 출처를 직접 확인해야 한다.

| 파일 | 무엇 | 출처 · 만든 법 |
|---|---|---|
| `semojum_braille/encoder/regulations.json` | 점자 규정 · 지침 조항 340건(조항 글 14,187자). 그중 101건은 검색 전용(`supported: false`)이라 점역 근거로 쓰지 않는다 | 「한국 점자 규정」(문화체육관광부고시 제2024-0005호) 268건(검색 전용 음악 점자 81 · [부록 2] 국제음성기호 3 포함) · 「점자 도서 제작 지침」(국립장애인도서관, 2025 개정) 42건 · 「시각장애학생용 점자교과서 및 교수학습 자료 제작 지침」(국립특수교육원, 2025년도 개정. 파일 안에서는 「점자 자료 제작 지침」) 30건(검색 전용 17 포함)에서 조항 번호 · 이름 · 조항 글을 옮겼다. 조항 글은 대부분 원문 그대로다. 고시는 저작권법 제7조에 따라 보호받지 못하는 저작물이다. 다만 「한국 점자 규정」 가운데 4건은 같은 책 [부록 1] 외국어 점자에서, 3건은 [부록 2] 국제음성기호 점자에서 왔고, 두 부록에는 "문화체육관광부의 고시 사항이 아닙니다" 라고 적혀 있다. 지침 둘은 공공기관 발간물이므로 **공공누리 표시를 확인하고** 쓴다. AI 저장소 정본에는 「통일영어점자 규정」(ICEB) 64건이 더 있는데 이 사본에는 싣지 않는다(아래). |
| `semojum_braille/decoder/kor_words.json` | 한국어 낱말 27,790개 | 2027학년도 EBS 수능특강 12권(영어 교재를 뺀 묵자 1,355쪽)에서 **기계로 뽑은 낱말 목록**이다. 두 번 이상 나온 두 음절 이상 한글 덩어리만 남겼다(`tools/build_word_list.py`). 낱말만 담고 문맥 · 순서 · 문장은 담지 않아 원문을 되살릴 수 없다. 역점역이 "이 점형 묶음이 한국어 낱말인가"를 판정하는 데만 쓴다. |
| `semojum_braille/decoder/kor_syllable_freq.json` | 한글 음절 빈도표(1,435종) | 같은 수능특강 묵자에서 영어 교재까지 넣어 13권 1,361쪽의 한글 음절 1,010,173개를 셌다. 음절과 횟수만 담는다. 역점역이 한글로 읽은 줄이 한국어다운지 매기는 데만 쓴다. |
| `semojum_braille/decoder/braille_syllable_map.json` · `braille_special_rev.json` | 점형 → 음절 · 자모 역대응표 | braillify(Apache-2.0)의 점역 출력을 뒤집어 만들었다. 음절 11,173개(낱말 속에서만 나오는 꼴 12개 포함)와 동그라미 숫자 · 온표 자모 39개다. |
| `semojum_braille/encoder/symbol_table.json` | 기호 → 점형 대응표(302개) | 「한국 점자 규정」(한글 · 수학 · 과학 점자)의 기호 점형을 옮겼다. 지침 둘은 쓰지 않았다. |

### 「통일영어점자 규정」(ICEB) 조항을 싣지 않는 까닭

AI 저장소 정본 조항표에는 *The Rules of Unified English Braille, Second Edition 2013*(International Council on English Braille)의
Section 10 약자 64항(`ICEB-UEB-…`, 조항 번호 · 이름 · 첫 문장)이 더 있다. 그 조항 글은 **CC BY-NC-ND 2.5 AU**(저작자 표시 · 비영리 ·
변경 금지)로 배포된다. 이 엔진은 상용 앱에 실려 나가므로 동기화 도구가 그 64항을 빼고 옮긴다(`tools/sync_from_ai.py`
`REGULATION_DROP_PREFIXES`, 2026-10-26). 점역 코드는 이 번호로 근거를 달지 않아 빼도 동작은 같다.

### 우리가 만든 것과 아닌 것

- **코드 · 규칙 구현 · 시험 · 문서**는 우리가 썼다. 두 라이선스로 받는다. 시험 기대값 일부는 규정
  예문이나 교재 점자본에서 따온 낱말 · 짧은 구절이다. 영어 시험 일부는 「통일영어점자 규정」(ICEB, CC BY-NC-ND 2.5 AU)의
  예를 기대값으로 쓴다. 시험은 패키지에 실리지 않는다.
- **규정 조항 그 자체**는 우리 것이 아니다. 위 세 문서를 보라.
- **낱말 목록 · 빈도표**는 우리가 뽑았지만 재료가 남의 교재다. 낱말 · 음절의 모음일 뿐 교재의
  표현을 담지 않는다고 보지만, 상업적으로 재배포하려는 쪽은 스스로 확인하는 편이 안전하다.
