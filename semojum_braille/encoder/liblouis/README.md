# liblouis 번역표 (변경하지 않은 사본)

이 폴더의 `tables/` 여덟 파일은 [liblouis](https://github.com/liblouis/liblouis) **3.20.0** 판(우분투 `liblouis-data 3.20.0-2ubuntu0.2`)의 번역표를 **한 글자도 고치지 않고** 그대로 옮긴 것이다. 세모점 점역 엔진은 이 표를 읽기만 하고(이 폴더 바로 위의 `louis_tables.py`), 표 내용을 코드로 옮겨 적지 않는다.

표를 읽는 `louis_tables.py` 는 liblouis 3.20.0 C 소스(`compileTranslationTable.c` · `lou_translateString.c` · `pattern.c`) 일부를 파이썬으로 옮긴 것이다. 동적 라이브러리를 부르지는 않지만 **그 파일도 liblouis 를 바탕으로 한 저작물이라 LGPL-2.1-or-later 를 따른다**(파일 머리말에 원 저작권 · 변경 고지). 다른 엔진 코드와 섞지 않은 별도 모듈로 두어 받는 이가 바꾸거나 갈아 끼울 수 있다. 앱 배포본(PyInstaller 묶음)에서도 이 모듈은 실행 파일 안 바이트코드가 아니라 별도 `.py` 파일로 실리고, 엔진은 실행 때 그 파일을 읽는다(엔진 저장소 `NOTICE.md` 「liblouis 구성요소」).

- 라이선스: GNU Lesser General Public License 2.1 또는 그 뒤 판(각 파일 머리말). 전문은 `COPYING.LESSER`.
- 출처: liblouis 3.20.0 `tables/` (https://github.com/liblouis/liblouis/tree/v3.20.0/tables)
- 받는 이는 이 폴더의 파일을 위 라이선스대로 바꾸고 다시 나눌 수 있다. 바꾼 표로 갈아 끼우면 엔진이 그 표를 읽는다.
- 소스 제공: 요청하면 배포일부터 3년 동안, 이 판을 받은 누구에게나 그 판 엔진 전체(이 폴더와 `louis_tables.py` 포함)의 완전한 소스를 실비 이내로 보내 드린다(LGPL-2.1 제6조 (c)). 요청은 누리닷 홈페이지(https://nuridot.com) 문의 창구로 한다. 엔진 소스는 https://github.com/nuridot/braille 의 판 태그마다 있다.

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
