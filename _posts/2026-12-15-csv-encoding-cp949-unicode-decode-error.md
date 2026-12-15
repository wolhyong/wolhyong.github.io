---
layout: post
title: "CSV 파일을 판다스로 열었더니 한글이 깨질 때, 인코딩 후보를 좁히는 순서"
description: "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc0 in position 0은 파일이 깨진 신호가 아니라 인코딩을 잘못 골랐다는 신호입니다. Python 3.12.16과 pandas 3.1.2에서 cp949와 BOM 있는 utf-8, xlsx를 직접 만들어 확인한 결과로, position 숫자가 파일 위치가 아닌 이유와 인코딩을 바꿔도 오류 없이 글자만 깨지는 경우까지 적었습니다."
date: 2026-12-15 09:20:00 +0900
category: python
tags: [python, pandas, encoding, cp949, csv]
level: intermediate
image: "/assets/images/posts/2026-12-15-csv-encoding-thumbnail.jpg"
---

`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc0 in position 0: invalid start byte`

윈도우 엑셀이 흔히 쓰는 방식으로 저장된 사원 목록 CSV를 판다스로 열면 이 한 줄에서 멈춘다. 파일이 깨진 게 아니라, 판다스가 파일을 읽는 기본 인코딩이 utf-8인데 이 파일은 cp949 바이트로 저장되어 있어서다. `encoding='cp949'`를 붙이면 대개 여기서 끝난다.

문제는 그 다음이다. 같은 처방을 다른 파일에 그대로 붙이면 오류 없이 글자만 바뀌어 있을 수 있고, 첫 줄에 찍힌 position 숫자를 파일 안의 위치로 믿으면 엉뚱한 줄을 고치게 된다. 2026년 12월 15일, Python 3.12.16에 pandas 3.1.2와 openpyxl 3.1.5를 설치한 리눅스에서 이 두 경우를 직접 만들어 확인했다. 사원 표 하나(이름, 부서, 입사일, 연봉 네 열에 세 줄)를 cp949, BOM 붙은 utf-8, BOM 없는 utf-8, euc-kr, 그리고 xlsx로 각각 저장해 두고 같은 명령을 돌렸다.

## 첫 줄이 가리키는 바이트부터 본다

```
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc0 in position 0: invalid start byte
```

`0xc0`은 이 파일의 첫 바이트다. cp949에서 '이'는 `c0 cc` 두 바이트이고, '름'이 `b8 a7`이다. 즉 앞 네 바이트가 `c0 cc b8 a7`이면 이 파일은 cp949 계열이다. utf-8로 저장한 한글 음절은 세 바이트를 쓰고 첫 바이트가 `ea`에서 `ed` 사이에 온다. 그래서 utf-8로 읽으려다 첫 바이트에서 바로 걸린 것이다.

파일을 손에 넣으면 코드를 고치기 전에 앞부분을 먼저 떠 본다.

```bash
python3 -c "print(open('사원.csv','rb').read(4))"
# b'\xc0\xcc\xb8\xa7'
```

| 파일 앞부분 | 이것이면 |
| --- | --- |
| `c0 cc b8 a7` | cp949로 저장된 한글. utf-8로 읽으면 position 0에서 멈춘다 |
| `ef bb bf ec` | utf-8에 BOM 세 바이트가 붙은 파일. 엑셀의 CSV UTF-8이 이 모양이다 |
| `ec 9d b4` | BOM 없는 utf-8. 판다스 기본값으로 그냥 읽힌다 |
| `50 4b 03 04` | CSV가 아니라 xlsx, 즉 압축 파일이다 |

![같은 표를 세 가지 형식으로 저장했을 때 파일 앞 네 바이트와 다음에 할 일](/assets/images/posts/2026-12-15-csv-byte-signature.png)

여기서 후보가 셋으로 줄어든다. cp949 계열인지, BOM이 붙었는지, CSV가 아닌지다. 파일 확장자가 `.csv`라고 해서 안이 텍스트라는 보장은 없다는 것도 이 네 바이트에서 드러난다.

## cp949와 euc-kr를 같은 것으로 부르는 습관

검색해서 나오는 글 상당수가 "cp949나 euc-kr 둘 중 하나"라고 적는다. 흔한 한글에서는 실제로 둘 다 통했다. 같은 cp949 파일을 `encoding='euc-kr'`로 읽어도 세 줄 네 열이 그대로 나왔다. 그래서 둘이 같다고 느끼기 쉽다.

갈리는 곳은 cp949에만 있는 글자다. '똠'이 들어간 메모 열을 넣고 다시 읽어 봤다.

```
encoding='euc-kr' -> UnicodeDecodeError: 'euc_kr' codec can't decode byte 0x8c in position 17: illegal multibyte sequence
encoding='cp949'  -> '똠방각하'
```

euc-kr은 KS X 1001에 들어 있는 글자만 담고, cp949는 그 바깥 글자까지 담는 확장이다. 그러니 파일을 만든 쪽이 윈도우라면 cp949를 고르는 편이 안전하다. 반대로 euc-kr로 저장된 파일을 cp949로 읽는 것은 문제가 되지 않는다. 넓은 쪽으로 읽으면 좁은 쪽 내용이 다 들어오기 때문이다.

## 읽는 쪽에서 먼저 할 일

판다스라면 인자를 하나 붙이면 된다.

```python
import pandas as pd

df = pd.read_csv('사원.csv', encoding='cp949')
print(df.shape)          # (3, 4)
print(df.columns.tolist())  # ['이름', '부서', '입사일', '연봉']
```

판다스 없이 표준 csv 모듈로 읽는다면 `open()`에도 같은 인자를 준다. csv 모듈 문서가 요구하는 `newline=''`도 같이 넣는다. 이걸 빼고 따옴표 안에 줄바꿈이 들어간 값을 읽으면 행이 엉뚱하게 갈라질 수 있다.

```python
import csv

with open('사원.csv', newline='', encoding='cp949') as f:
    rows = list(csv.reader(f))
print(rows[0])   # ['이름', '부서', '입사일', '연봉']
```

어느 쪽을 골라야 할지 모르겠으면 추정 도구를 한 번 돌려 본다. requests가 인코딩을 추정할 때 쓰는 charset-normalizer로 확인한 결과는 이랬다.

```
excel_cp949.csv   -> cp949
excel_utf8bom.csv -> utf_8
plain_utf8.csv    -> utf_8
mixed.csv         -> None
```

앞의 세 개는 후보를 좁히는 데 쓸 만하고, 마지막처럼 `None`이 나오면 이 도구도 포기한 파일이라는 뜻이다. 그 경우는 아래에 따로 적었다.

여기서 하지 말아야 할 것이 `encoding_errors`다. 오류를 넘기려고 이 인자를 붙이면 예외가 사라지는 대신 이런 컬럼명이 남는다.

```python
pd.read_csv('사원.csv', encoding='utf-8', encoding_errors='ignore').columns.tolist()
# ['̸', 'μ', 'Ի', 'Unnamed: 3']
```

`replace`를 쓰면 읽지 못한 바이트 자리에 U+FFFD가 들어가고, 우연히 utf-8 규칙에 맞아떨어진 바이트는 다른 글자로 남는다. cp949의 '이'는 `c0 cc`, '름'은 `b8 a7`인데 utf-8 규칙에서는 `cc b8`이 한 글자로 묶여 `̸`(U+0338)이 됐다. 바이트 경계와 글자 경계가 어긋나기 때문이다. 어느 쪽이든 컬럼명이 원래 글자와 달라지고, `ignore` 쪽은 열 하나가 `Unnamed: 3`으로 밀린다. 둘 다 파일을 살리는 옵션이 아니라, 깨진 채로 다음 단계로 넘기는 옵션이다. 읽기용 인코딩이 틀렸다는 신호를 지우는 데 쓰면 안 된다.

## BOM은 판다스가 벗기고 open은 안 벗긴다

엑셀의 CSV UTF-8로 저장한 파일에는 `ef bb bf`, BOM 세 바이트가 앞에 붙는다. 이 파일을 판다스 기본 설정으로 읽으면 컬럼명이 `'이름'`으로 깨끗하게 나왔다. pandas 3.1.2의 C 파서가 BOM을 알아서 처리한다.

같은 파일을 `open()`으로 열면 다르다.

```python
open('엑셀utf8.csv', encoding='utf-8').readline()[:4]
# '\ufeff이름'

csv.DictReader(open('엑셀utf8.csv', encoding='utf-8', newline='')).fieldnames
# ['\ufeff이름', '부서', '입사일', '연봉']
```

컬럼명 첫 글자에 보이지 않는 `\ufeff`가 붙는다. 이어서 `row['이름']`을 부르면 `KeyError: '이름'`이 난다. 눈으로는 '이름'과 똑같이 보이니 원인을 찾기 어렵다. `encoding='utf-8-sig'`로 열면 BOM이 빠진다. 판다스에서도 같은 인자를 쓰면 되지만, 판다스만 쓸 때는 굳이 붙이지 않아도 된다는 것이 이번 실측 결과다.

## position 숫자를 파일 위치로 읽으면 안 되는 이유

섞인 파일을 만들었다. 앞 세 줄은 utf-8, 마지막 한 줄만 cp949로 저장한 134바이트 파일이다. 같은 파일을 두 도구로 읽으면 서로 다른 숫자를 알려 준다.

```
open('mixed.csv', encoding='utf-8').read()
# UnicodeDecodeError: ... position 104 ...   (104번째 바이트는 0xc3)

pd.read_csv('mixed.csv', encoding='utf-8')
# UnicodeDecodeError: ... position 0 ...     (0번째 바이트는 0xec)
```

104는 실제로 cp949 줄이 시작하는 자리이고, 그 자리의 바이트가 `0xc3`이라 앞의 `open()` 결과와 맞는다. 판다스가 말한 0은 파일의 첫 바이트가 아니다.

왜 그런지는 줄을 더 넣어 보면 드러난다. utf-8 여덟 줄 뒤에 cp949 한 줄을 붙인 357바이트 파일로 같은 비교를 했다.

```
open('mixed2.csv', encoding='utf-8').read()
# UnicodeDecodeError: ... position 327 ...
```

```python
try:
    pd.read_csv('mixed2.csv', encoding='utf-8')
except UnicodeDecodeError as e:
    print(e.start, len(e.object), e.object)
# 0 6 b'\xb9\xda\xc1\xf6\xc8\xc6'
```

판다스가 예외에 실어 보낸 바이트는 파일 전체(357바이트)가 아니라 문제가 된 줄 앞부분 6바이트뿐이다. 판다스는 읽은 줄을 따로 디코딩하고, 실패한 줄만 예외에 담는다. 그래서 position은 파일 처음부터가 아니라 그 줄 안에서 다시 센 값이 된다. 숫자가 0으로 찍혔다고 파일 첫 바이트가 수상한 것은 아니라는 뜻이다.

![같은 파일을 open과 판다스로 읽었을 때 오류 position이 가리키는 자리](/assets/images/posts/2026-12-15-csv-position-ruler.png)

바이트 위치를 정확히 알고 싶으면 `open()`으로 읽거나, 아래처럼 원본 바이트에서 직접 찾는 편이 낫다.

```python
raw = open('mixed.csv','rb').read()
print(raw.find(b'\xc3'), len(raw))   # 104 134
```

## 인코딩 문제가 아닌 문장 두 개

같은 화면에 나오는 오류라고 다 인코딩 문제는 아니다. 두 문장은 원인도 처방도 다르다.

첫째, `ParserError`다. 헤더는 두 칸인데 세 번째 줄에 값이 세 개 찍힌 파일을 읽으면 이렇게 나온다.

```
pandas.errors.ParserError: Error tokenizing data. C error: Expected 2 fields in line 3, saw 3
```

이건 인코딩이 아니라 구분자 문제다. 값 안에 쉼표가 들어 있는데 따옴표로 감싸지 않았거나, 탭으로 저장된 파일을 쉼표로 읽었을 때 난다. 탭 파일이면 `sep='\t'`를 준다.

같은 구분자 문제인데 예외가 나지 않는 쪽이 더 고약하다. 헤더가 두 칸인데 첫 데이터 줄에 값이 세 개 있으면, 판다스는 오류 대신 첫 열을 인덱스로 밀어 넣고 나머지를 채운다.

```python
pd.read_csv('쉼표든값.csv', encoding='cp949').to_dict('records')
# [{'이름': '영업', '부서': '1팀'}, {'이름': '개발팀', '부서': nan}]
```

'김민수'가 인덱스로 사라지고 '영업'이 이름 칸에 앉았다. 표 모양은 (2, 2)로 멀쩡하다. 예외가 안 났다고 데이터가 맞는 것은 아니다.

둘째, xlsx를 `read_csv`로 여는 경우다. 앞 네 바이트가 `50 4b 03 04`인 파일을 그대로 읽으면 이렇게 된다.

```
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xcf in position 10: invalid continuation byte
```

압축 파일을 텍스트로 읽으려다 나는 오류라, 인코딩을 cp949로 바꿔도 열리지 않는다. `pd.read_excel('사원.xlsx')`로 바꾸고 openpyxl을 설치해야 한다. 이 환경에서는 `(3, 2)` 모양으로 정상적으로 읽혔다.

## 쓰는 쪽은 읽는 쪽과 다르게 정한다

읽을 때 cp949였더라도 저장은 다르게 잡는 편이 좋다. cp949는 이모지나 일부 특수문자를 담지 못한다.

```python
pd.DataFrame({'메모': ['좋아요 😀']}).to_csv('out.csv', index=False, encoding='cp949')
# UnicodeEncodeError: 'cp949' codec can't encode character '\U0001f600' in position 4
```

이 오류는 읽을 때와 달리 데이터가 사라지기 전에 나므로 다행이다. 대신 저장은 `encoding='utf-8-sig'`로 하는 쪽을 쓴다. 결과 파일 앞에 `ef bb bf`가 붙고, 그 BOM을 보고 엑셀이 utf-8로 인식한다는 것이 이 방식을 쓰는 이유다. 다만 이 환경에 엑셀이 없어서 엑셀이 실제로 그렇게 여는지까지는 확인하지 못했다. 파일 앞 바이트가 BOM으로 시작한다는 것만 확인했다.

읽고 쓰는 절차 자체가 낯설다면 파일 입출력 기본을 다룬 [open과 with, CSV 글](/2023/02/06/python-basic-06-file-io/)이 먼저다. CSV를 고치고 다시 쓰는 쪽은 [CSV와 pickle을 다룬 심화 글](/2023/03/20/python-intermediate-12-file-io-advanced/)에 이어서 나온다. 판다스를 설치하다 `externally-managed-environment`로 막히면 그건 인코딩이 아니라 [다른 오류](/2026/12/07/externally-managed-environment/)이니 그쪽을 보면 된다.

## 오류가 안 나서 더 위험한 쪽

인코딩을 잘못 골랐을 때 예외가 나면 오히려 친절한 경우다. 문제는 통과해 버리는 조합이다. 흔한 컬럼명 20개를 utf-8로 저장한 뒤 cp949로 읽어 봤더니 7개가 오류 없이 읽혔다.

| 원래 글자 | cp949로 읽은 결과 |
| --- | --- |
| 주소 | 二쇱냼 |
| 급여 | 湲됱뿬 |
| 계약 | 怨꾩빟 |
| 결제 | 寃곗젣 |
| 배송 | 諛곗넚 |
| 매출 | 留ㅼ텧 |
| 목표 | 紐⑺몴 |

표에 뜬 한자는 원래 글자가 아니다. utf-8 바이트를 cp949 규칙으로 다시 해석한 결과다. 이 상태로 집계하면 합계는 나오고 컬럼명만 이상해지므로, 한참 뒤에야 알아차리게 된다. 그래서 인코딩을 바꿨을 때는 행과 열 수만 세지 말고 첫 줄의 컬럼명을 눈으로 확인하는 편이 좋다. 위 표의 글자가 하나라도 보이면 인코딩을 다시 잡아야 한다는 신호다.

## 확인한 범위와 확인하지 못한 것

이번에 확인한 것은 Python 3.12.16과 pandas 3.1.2, openpyxl 3.1.5, charset-normalizer 3.5.3에서다. pandas 2.x에서는 BOM 처리나 기본 문자열 타입이 달라질 수 있으니, 위 결과를 그대로 옮겨 적기 전에 `pd.__version__`을 확인하는 편이 좋다.

확인하지 못한 것도 적어 둔다. 윈도우 엑셀이 실제로 어떤 인코딩으로 저장하는지는 이 환경에 엑셀이 없어 확인하지 못했다. 엑셀에서 'CSV(쉼표로 분리)'로 저장한 파일이 cp949인 것은 흔한 이야기지만, 이 글의 실측은 같은 모양이 되도록 직접 cp949로 저장한 파일로 했다. 윈도우처럼 시스템 기본 인코딩이 cp949인 환경에서는 같은 파일이 오류 없이 열려서 문제가 더 늦게 드러난다. 이것도 리눅스에서는 재현할 수 없어 확인하지 못했다.

그리고 인코딩이 한 파일 안에서 진짜로 섞인 경우는 위의 자동 추정으로 해결되지 않는다. charset-normalizer가 `None`을 돌려준 파일이 그렇다. 이때는 파일을 직접 열어 어느 줄부터 깨지는지 보고, 줄 단위로 나눠 읽은 뒤 합치는 수밖에 없다. 앞의 104바이트 찾기도 그 작업의 첫 단계다.
