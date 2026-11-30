# liblouis 번역표 (변경하지 않은 사본)

이 폴더의 `tables/` 여덟 파일은 [liblouis](https://github.com/liblouis/liblouis) **3.20.0** 판(우분투 `liblouis-data 3.20.0-2ubuntu0.2`)의 번역표를 **한 글자도 고치지 않고** 그대로 옮긴 것이다. 세모점 점역 엔진은 이 표를 읽기만 하고(`app/ai/braille/louis_tables.py`), 표 내용을 코드로 옮겨 적지 않는다.

표를 읽는 `louis_tables.py` 는 liblouis 3.20.0 C 소스(`compileTranslationTable.c` · `lou_translateString.c` · `pattern.c`) 일부를 파이썬으로 옮긴 것이다. 동적 라이브러리를 부르지는 않지만 **그 파일도 liblouis 를 바탕으로 한 저작물이라 LGPL-2.1-or-later 를 따른다**(파일 머리말에 원 저작권 · 변경 고지). 다른 엔진 코드와 섞지 않은 별도 모듈로 두어 받는 이가 바꾸거나 갈아 끼울 수 있다. 앱 사이드카 · 공개 저장소로 옮겨 배포하기 전에는 대표 · 법무 확인을 거친다(B-23 독립 검토 2026-11-30).

- 라이선스: GNU Lesser General Public License 2.1 또는 그 뒤 판(각 파일 머리말). 전문은 `COPYING.LESSER`.
- 출처: liblouis 3.20.0 `tables/` (https://github.com/liblouis/liblouis/tree/v3.20.0/tables)
- 받는 이는 이 폴더의 파일을 위 라이선스대로 바꾸고 다시 나눌 수 있다. 바꾼 표로 갈아 끼우면 엔진이 그 표를 읽는다.

## 파일 · 저작권

| 파일 | 저작권(파일 머리말 그대로) | SHA-256 앞 16자 |
|---|---|---|
| `en-ueb-g2.ctb` | Copyright (C) 2004-2008 ViewPlus Technologies, Inc. www.viewplus.com · Copyright (C) 2004-2006 JJB Software, Inc. www.jjb-software.com · Copyright (C) 2016 American Printing House for the Blind, Inc. www.aph.org · Copyright (C) 2016 Joseph Lee <joseph.lee22590@gmail.com> · Copyright (C) 2019-2021 RNIB, www.rnib.org.uk | `ce547d27df589c82` |
| `en-ueb-g1.ctb` | Copyright (C) 2004-2008 ViewPlus Technologies, Inc. www.viewplus.com · Copyright (C) 2004-2006 JJB Software, Inc. www.jjb-software.com · Copyright (C) 2016 American Printing House for the Blind, Inc. www.aph.org · Copyright (C) 2016 Joseph Lee <joseph.lee22590@gmail.com> · Copyright (C) 2021 RNIB, www.rnib.org.uk | `ab543c3cfed02d83` |
| `en-ueb-chardefs.uti` | Copyright (C) 1999-2006 by The BRLTTY Team · Copyright (C) 2004-2006 ViewPlus Technologies, Inc. www.viewplus.com · Copyright (C) 2004-2006 JJB Software, Inc. www.jjb-software.com · Copyright (C) 2016 American Printing House for the Blind, Inc. www.aph.org · Copyright (C) 2020 RNIB, www.rnib.org.uk | `ed2239ad0ecc0eec` |
| `en-ueb-math.ctb` | Copyright (C) 2016 American Printing House for the Blind, Inc. www.aph.org | `d4fa2926bdc0e46f` |
| `braille-patterns.cti` | Copyright (C) 2010, 2011 DocArch <http://www.docarch.be>. | `5e24558303fa6db1` |
| `spaces.uti` | Copyright (C) 2010 by JJB Software, Inc. www.jjb-software.com | `6334c06caaef1a81` |
| `latinLetterDef6Dots.uti` | Copyright (C) 2012-2014 Mesar Hameed <mesar.hameed@gmail.com> | `644b8b0c9a49ec88` |
| `latinUppercaseComp6.uti` | Copyright (C) 2021 Bert Frees <bertfrees@gmail.com> | `d777e0ab7c0c7a0c` |
