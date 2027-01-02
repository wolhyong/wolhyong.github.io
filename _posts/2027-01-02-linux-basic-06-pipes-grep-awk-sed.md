---
layout: post
title: "grep awk sed, 리눅스 파이프와 리다이렉션으로 로그를 거르고 합산하고 치환하기"
description: "리눅스에서 로그를 다룰 때는 grep으로 줄을 거르고 awk로 필드를 골라 합산하고 sed로 문자열을 바꾼다. 파이프와 리다이렉션, 2>&1과 tee, grep -E와 -P, awk 배열 집계, sed -E와 -i.bak, xargs -0, 서브셸 변수 소실과 버퍼링, GNU와 BSD sed 차이까지 2027-01-02 이 컨테이너에서 GNU grep 3.11, GNU sed 4.9, mawk 1.3.4, gawk 5.2.1로 260줄 access.log와 140줄 app.log를 직접 처리한 출력으로 확인했다."
date: 2027-01-02 09:30:00 +0900
category: linux
tags: [linux, grep, awk, sed, pipeline, basic]
level: basic
image: "/assets/images/posts/2027-01-02-linux-basic-06-pipes-grep-awk-sed-thumbnail.jpg"
---

리눅스에서 로그를 읽을 때 기본은 `grep`으로 원하는 줄만 남기고, `awk`로 열을 골라 세거나 합산하고, `sed`로 문자열을 바꾸는 세 도구를 파이프 `|`로 잇는 것이다. `grep -E '" 5[0-9]{2} ' access.log | awk '{n++; b+=$10} END {print n, b}'`처럼 앞 명령의 표준 출력이 다음 명령의 표준 입력으로 흐르고, 결과를 파일로 받을 때는 `>`와 `>>`, 오류까지 한 파일에 담을 때는 `2>&1`, 화면과 파일에 동시에 남길 때는 `tee`를 쓴다. 2027-01-02 이 컨테이너에서 실습용 access.log 260줄과 app.log 140줄로 직접 돌린 출력을 옮겼다.

> **핵심 정리** · 키보드 입력이 0번, 화면 출력이 1번, 오류가 2번이다. `|`는 왼쪽의 1번을 오른쪽의 0번에 붙이는데 2번은 끼지 않는다. 그래서 `false | true`의 `$?`는 0이고, `set -o pipefail`을 켜야 1이 된다. 리다이렉션은 왼쪽부터 읽어서 `> out 2>&1`은 오류까지 out으로 가지만 `2>&1 > out` 순서로 쓰면 오류는 원래 화면으로 튄다. grep은 기본이 BRE이고 `-E`가 ERE, `-P`가 PCRE라 `\d`는 `-P`에서만 숫자다. awk는 공백으로 칸을 나눠 `$9`, `$10`을 쓰고 `-F,`로 쉼표를 구분자로 바꾸며 END 블록에서 합계를 낸다. sed는 `-i` 없이는 화면에만 찍고, `-i.bak`처럼 백업 확장자를 붙이는 방식이 GNU와 BSD가 다르다.

## 수업 목표

- 파이프 기호가 왼쪽 명령의 표준 출력을 오른쪽 표준 입력으로 넘기는 동안 표준 오류는 따라가지 않는다는 점을 echo와 ls로 확인한다.
- grep의 -n, -v, -c, -i, -o, -r, -E, -P를 access.log와 app.log에 걸어 보고 종료 코드 0, 1, 2를 구분한다.
- awk의 필드 $1부터 $NF와 NR, -F, -v를 익히고 배열로 상태 코드와 지역별 금액을 합산한다.
- sed의 주소와 -n, -E, 캡처 그룹, -i 백업으로 설정 파일을 바꾸고 diff로 검증한다.
- xargs와 find -print0으로 공백 있는 파일 이름을 처리하고, 서브셸에서 변수가 사라지는 함정을 피한다.
- 파이프 출력이 블록 버퍼링으로 늦게 보일 때 grep, stdbuf, gawk, mawk에서 각각 무엇을 붙이는지 확인한다.

명령은 2027-01-02 이 컨테이너에서 돌렸다. 커널 6.12.123-guest-1.2, bash 5.2.37, GNU grep 3.11, GNU sed 4.9, GNU xargs 4.10.0이었고 `awk`는 mawk 1.3.4(20250131)였다. gawk 5.2.1은 /usr/bin에 없어서 Debian 13 trixie 패키지를 작업 폴더에 풀어 비교에만 썼다. 로그는 실습용 표본이다. access.log 260줄은 combined 형식이고, app.log 140줄은 `2027-01-02T07:00:00.510+09:00 ERROR order-api ...` 모양이며, orders.csv는 24행, app.conf는 설정 파일이다. 출력이 길면 잘라 옮겼고 그 사실을 본문에 적었다.

## 파이프는 앞 명령의 표준 출력을 뒤 명령의 표준 입력으로 넘긴다

터미널에서 프로그램이 기본으로 쓰는 통로는 세 개다. 키보드나 앞 명령의 출력이 들어오는 표준 입력이 0번, 화면으로 나가는 표준 출력이 1번, 오류 메시지가 나가는 표준 오류가 2번이다. 파이프 기호는 왼쪽 명령의 1번을 오른쪽 명령의 0번에 연결한다. 그래서 `grep`이 남긴 줄이 `awk`의 입력이 되고, `awk`가 찍은 합계가 다시 `sort`의 입력이 된다.

```bash
$ printf 'banana\napple\ncherry\n' | sort | head -2
apple
banana
$ printf '  Hello Linux  \n' | tr -s ' ' | cut -d' ' -f2
Hello
$ echo "hello world" | tr 'a-z' 'A-Z'
HELLO WORLD
```

printf로 만든 세 줄은 파이프를 타고 sort에서 apple, banana로 바뀌었고 head가 두 줄에서 끊었다. 양쪽에 공백이 붙은 Hello Linux 줄은 tr -s ' '에서 공백이 한 칸씩으로 줄고, cut -d' ' -f2가 두 번째 칸인 Hello만 꺼낸다. hello world를 tr 'a-z' 'A-Z'에 넘긴 결과는 HELLO WORLD였다.

![표준 입력과 출력이 grep 필터, awk 집계, sed 치환으로 흐르는 파이프라인 도식](/assets/images/posts/2027-01-02-linux-basic-06-pipes-grep-awk-sed.png)

파이프라인의 종료 상태는 마지막 명령의 것을 본다. `false`가 실패해도 뒤의 `true`가 0으로 끝나면 `$?`는 0이다. bash에서는 `PIPESTATUS` 배열에 각 명령의 상태가 남고, `set -o pipefail`을 켜면 하나라도 실패할 때 파이프라인 전체가 0이 아닌 값으로 끝난다.

```bash
$ false | true; echo "status=$? PIPESTATUS=${PIPESTATUS[*]}"
status=0 PIPESTATUS=1 0
$ set -o pipefail; false | true; echo "status=$?"
status=1
```

스크립트에서 `grep ... | sort | head`처럼 쓰고 성공 여부를 `$?`로 판단하면 앞의 `grep`이 실패했는지 놓치기 쉽다. cron이나 systemd 유닛에서 파이프를 쓴다면 `set -o pipefail`을 붙이는 편이 안전하다. bash에서는 `|&`로 표준 오류까지 오른쪽으로 넘길 수 있고, `<`로 파일을 읽으면 파이프보다 나중에 적용되어 파이프의 입력을 덮어쓴다.

```bash
$ echo "hello from stdin" | cat < /dev/null
$
```

위 명령은 아무것도 찍지 않는다. `cat`에 파이프로 넣은 `hello from stdin`이 `/dev/null`로 바뀌었기 때문이다.

## 리다이렉션은 표준 출력과 오류를 어디로 보낼지 정한다

파이프가 명령과 명령을 잇는다면 리다이렉션은 명령의 통로를 파일로 돌린다. `>`는 파일을 새로 만들거나 내용을 비우고, `>>`는 뒤에 붙인다. `<`는 파일을 표준 입력으로 읽는다. `wc -l < out.txt`처럼 쓰면 파일 이름 없이 줄 수만 나온다.

```bash
$ printf 'first\n' > out.txt
$ printf 'second\n' >> out.txt
$ cat out.txt
first
second
$ wc -l < out.txt
2
```

오류는 `2>`로 따로 받는다. 없는 파일을 `ls`로 보면 표준 출력은 비고 표준 오류에 메시지가 찍히며 종료 코드는 2다.

```bash
$ ls /no-such-file 2> err.txt; echo "ls exit=$?"
ls exit=2
$ cat err.txt
ls: cannot access '/no-such-file': No such file or directory
```

표준 출력과 오류를 한 파일에 모으려면 `> both.txt 2>&1`처럼 `2>&1`을 뒤에 쓴다. `2>&1`은 지금 1번이 가리키는 곳으로 2번을 복제하라는 뜻이라 순서가 중요하다. 아래처럼 `2>&1`을 먼저 쓰면 오류는 원래 화면인 captureA.txt로 가고, 표준 출력만 orderA.txt로 간다. `ls`는 오류만 냈으므로 orderA.txt는 비어 있다.

```bash
$ bash -c 'ls /no-such-file 2>&1 > orderA.txt' > captureA.txt 2>&1
$ cat orderA.txt
$ head -1 captureA.txt
ls: cannot access '/no-such-file': No such file or directory
```

bash에서는 `&>`로 둘 다 한 번에 보내고 `2>/dev/null`로 오류를 버리거나 `|&`로 오류까지 파이프에 넘길 수 있다. `ls /no-such-file |& sed 's/^/ERR: /'`는 `ERR: ls: cannot access '/no-such-file': No such file or directory`를 찍는다. 화면에도 보여 주고 파일에도 남기려면 `tee`를 쓴다.

```bash
$ printf 'a\nb\nc\n' | tee tee.txt | wc -l
3
$ cat tee.txt
a
b
c
$ printf 'd\n' | tee -a tee.txt >/dev/null; cat tee.txt
a
b
c
d
```

`tee`는 입력을 파일과 표준 출력 양쪽에 쓰고 `-a`는 이어 붙인다. 파이프라인 중간에 끼워 넣으면 다음 명령으로 가는 데이터를 망치지 않고 파일에 사본을 남길 수 있다. `sudo tee /etc/app.conf >/dev/null`처럼 권한이 필요한 파일에 리다이렉션 대신 쓰는 용도로도 자주 쓴다. `sudo echo ... > /etc/app.conf`는 리다이렉션이 sudo보다 먼저 실행되어 권한 오류가 나기 때문이다.

| 기호 | 하는 일 |
| --- | --- |
| `>` | 파일을 새로 쓰고 기존 내용을 지운다 |
| `>>` | 파일 끝에 이어 붙인다 |
| `<` | 파일을 표준 입력으로 읽는다 |
| `2>` | 표준 오류만 파일로 보낸다 |
| `2>&1` | 표준 오류를 지금의 표준 출력이 가리키는 곳으로 보낸다 |
| `&>` | 표준 출력과 표준 오류를 같이 파일로 보낸다 |
| `2>/dev/null` | 표준 오류를 버린다 |
| `tee` | 표준 출력과 파일에 동시에 쓴다 |

## grep으로 원하는 줄만 남긴다

access.log는 웹 서버의 combined 형식으로 실습용 260줄을 만들었다. 한 줄은 이런 모양이다.

```text
203.0.113.5 - - [02/Jan/2027:07:00:03 +0900] "GET /api/orders/1051?expand=items HTTP/1.1" 200 2382 "-" "curl/8.11.1"
```

이 로그에서 9번째 칸이 상태 코드, 10번째 칸이 응답 바이트다. 그냥 `grep '500'`을 하면 경로에 500이 들어간 줄이나 바이트 수 500까지 걸릴 수 있어서, 아래처럼 앞뒤에 공백을 붙인 `' 500 '`로 찾았다. 실제로 세어 보면 15줄이 나온다.

```bash
$ grep -c ' 500 ' access.log
15
$ grep -n ' 500 ' access.log | head -2
63:203.0.113.17 - - [02/Jan/2027:07:05:19 +0900] "POST /api/orders HTTP/1.1" 500 336 "-" "python-requests/2.32.3"
70:198.51.100.23 - - [02/Jan/2027:07:05:55 +0900] "GET /api/orders HTTP/1.1" 500 339 "https://wolhyong.github.io/" "curl/8.11.1"
$ grep -vc ' 200 ' access.log
119
$ grep -cE '" (404|500) ' access.log
38
```

`-v`는 반대로 일치하지 않는 줄을 남기고 `-c`는 개수만 찍는다. `grep -v ' 200 ' access.log | wc -l`을 돌려도 119로 같았는데, `-v`와 `-c`를 합친 `-vc`가 한 번에 세어 준다. `-E`는 확장 정규식이라 `(404|500)`처럼 괄호로 여러 값을 묶는다.

| 옵션 | 하는 일 |
| --- | --- |
| `-n` | 줄 번호를 앞에 붙인다 |
| `-v` | 일치하지 않는 줄만 남긴다 |
| `-c` | 일치한 줄 수만 출력한다 |
| `-i` | 대소문자를 무시한다 |
| `-w` | 단어 단위로 일치한다 |
| `-F` | 정규식이 아니라 고정 문자열로 찾는다 |
| `-o` | 일치한 부분만 출력한다 |
| `-E` | 확장 정규식 ERE로 찾는다 |
| `-P` | Perl 호환 정규식 PCRE로 찾는다 |
| `-r` | 디렉터리를 재귀 검색한다 |
| `-l` | 일치하는 파일 이름만 출력한다 |
| `-m N` | N줄을 찾으면 멈춘다 |
| `-A N`과 `-B N` | 일치한 줄의 뒤나 앞 N줄을 함께 출력한다 |
| `--include=GLOB` | 재귀 검색에서 파일 이름을 제한한다 |

옵션을 실제 로그에 걸어 보면 이렇게 나온다. app.log의 오류 등급은 대문자 `ERROR`라서 소문자 `error`로는 0줄이고 `-i`를 붙여야 14줄이다. `-r`은 줄 번호와 파일 이름을 붙여 주고, `-oP`의 전방 lookbehind는 `GET ` 뒤의 경로만 뽑는다.

```bash
$ grep -c 'error' app.log
0
$ grep -ci 'error' app.log
14
$ grep -rl 'connection refused' app.log
app.log
$ grep -rn --include='*.log' ' 503 ' tree | head -2
tree/access.log:62:198.51.100.23 - - [02/Jan/2027:07:05:14 +0900] "GET /health HTTP/1.1" 503 226 "-" "curl/8.11.1"
tree/access.log:65:203.0.113.5 - - [02/Jan/2027:07:05:30 +0900] "GET /health HTTP/1.1" 503 151 "-" "Googlebot/2.1 (+http://www.google.com/bot.html)"
$ grep -oP '(?<=GET )\S+' access.log | head -3
/api/orders/1051?expand=items
/api/search?q=awk
/api/login
$ grep -c -e ' 500 ' -e ' 502 ' -e ' 503 ' access.log
32
$ printf ' 500 \n 503 \n' > pats.txt
$ grep -c -f pats.txt access.log
21
$ grep -m2 ' 500 ' access.log
203.0.113.17 - - [02/Jan/2027:07:05:19 +0900] "POST /api/orders HTTP/1.1" 500 336 "-" "python-requests/2.32.3"
198.51.100.23 - - [02/Jan/2027:07:05:55 +0900] "GET /api/orders HTTP/1.1" 500 339 "https://wolhyong.github.io/" "curl/8.11.1"
```

`-e`를 여러 번 주면 패턴을 여러 개 넣을 수 있고, `-f`는 패턴을 파일에서 한 줄에 하나씩 읽는다. `-m`은 정한 줄 수를 찾는 즉시 멈춘다. 문맥을 보려면 `grep -n -B1 -A1 ' 503 ' access.log`처럼 쓰는데, 이 로그는 실패가 몰린 구간이라 앞뒤 한 줄까지 전부 5xx였다.

grep은 찾았는지에 따라 0, 1, 2를 돌려준다. 0은 찾음, 1은 못 찾음, 2는 정규식이 틀렸거나 파일을 못 읽은 것이다. 스크립트에서 `grep -q`를 if 조건에 쓰면서 1과 2를 똑같이 실패로 보면, 오타를 낸 정규식이 '일치 없음'처럼 조용히 지나간다. 위에서 `grep -q '['`가 2로 끝난 것을 기억해 둔다.

```bash
$ grep -q ' 500 ' access.log; echo "found exit=$?"
found exit=0
$ grep -q ' 999 ' access.log; echo "not found exit=$?"
not found exit=1
$ grep -q '[' access.log 2>&1; echo "bad regex exit=$?"
grep: Invalid regular expression
bad regex exit=2
```

-E는 ERE라 `\d`를 숫자로 안 읽고 글자 d로 읽는다. 숫자는 `[0-9]`나 `[[:digit:]]`로 찾고, `\d`나 lookbehind가 필요할 때만 `-P`를 쓴다. Debian grep(1) 매뉴얼은 `-P`를 PCRE로 소개하면서 `-z`와 함께 쓸 때 실험적이라고 적어 둔다. POSIX에는 `-P`가 없어서 BusyBox에서 거절되면 `-E`와 `[0-9]`로 바꿔 쓴다.

```bash
$ echo 'latency 138ms' | grep -E '\d+ms'; echo "-E \d exit=$?"
-E \d exit=1
$ echo 'latency 138ms' | grep -P '\d+ms'
latency 138ms
$ echo 'latency 138ms' | grep -E '[0-9]+ms'
latency 138ms
$ echo 'abc 123' | grep -E '[[:digit:]]+'
abc 123
```

## awk는 공백으로 나뉜 열을 다루는 언어다

awk는 파일을 한 줄씩 읽으면서 공백으로 나눈 칸을 `$1`, `$2`처럼 이름 붙인다. 줄 전체는 `$0`, 칸 수는 `NF`, 지금까지 읽은 줄 번호는 `NR`이다. `BEGIN` 블록은 첫 줄을 읽기 전에, `END` 블록은 마지막 줄 뒤에 한 번 돈다.

```bash
$ head -2 access.log | awk '{print $1, $7, $9}'
203.0.113.5 /api/orders/1051?expand=items 200
192.0.2.8 /api/search?q=awk 429
$ awk '{print NF}' access.log | sort -n | uniq -c
    111 12
     53 13
     50 15
     46 17
```

필드 수가 12에서 17로 다른 건 User-Agent 탓이다. `$NF`는 바이트가 아니다.

```bash
$ awk '{print $1, $NF}' access.log | head -3
203.0.113.5 "curl/8.11.1"
192.0.2.8 (+http://www.google.com/bot.html)"
198.51.100.23 x64)"
```

이런 로그에서 `$NF`를 쓰면 안 되고, 위치가 고정된 `$9`와 `$10`을 써야 한다. 상태 코드와 바이트는 요청 문자열 앞에 있어서 뒤의 공백에 영향을 받지 않는다. User-Agent 전체가 필요하면 `awk -F'"' '{print $6}' access.log`처럼 따옴표를 구분자로 넘겨 6번째 조각을 꺼낸다.

조건은 패턴과 블록으로 쓴다. `NR==1`은 첫 줄, `END`는 마지막 줄 뒤다. 상태 코드별 개수는 배열에 키로 세고 END에서 출력한다. awk의 for-in 순서는 정해져 있지 않아서 `sort -n`을 뒤에 붙였다.

```bash
$ awk 'NR==1 {print "first:", $7} END {print "last line:", NR}' access.log
first: /api/orders/1051?expand=items
last line: 260
$ awk '{c[$9]++} END {for (s in c) print s, c[s]}' access.log | sort -n
200 141
201 14
304 17
401 13
403 12
404 23
429 8
500 15
502 11
503 6
```

5xx만 골라 평균 바이트를 내려면 조건과 누적을 한 블록에 넣는다. `-v min=500`처럼 셸 변수를 awk 변수로 넘길 수 있다. `$9+0`은 필드 값을 숫자로 강제한다.

```bash
$ awk -v min=500 '$9+0 >= min {print $4, $5, $7, $9}' access.log | head -4
[02/Jan/2027:07:05:02 +0900] /api/orders/1042 502
[02/Jan/2027:07:05:14 +0900] /health 503
[02/Jan/2027:07:05:19 +0900] /api/orders 500
[02/Jan/2027:07:05:22 +0900] /api/orders/1042 502
$ awk '$9 ~ /^5/ {n++; bytes+=$10} END {printf "5xx=%d avg_bytes=%.1f\n", n, bytes/n}' access.log
5xx=32 avg_bytes=294.3
$ awk '$10 ~ /^[0-9]+$/ {sum+=$10; n++} END {printf "n=%d sum=%d avg=%.1f\n", n, sum, sum/n}' access.log
n=260 sum=1178631 avg=4533.2
```

바이트 칸이 `-`로 찍히는 서버도 있다. 그런 로그에서는 `$10 ~ /^[0-9]+$/`처럼 숫자로 생긴 줄만 골라 세야 평균이 망가지지 않는다. 이 표본은 304 응답도 0으로 적혀 있어 260줄 모두 숫자였다.

문자열과 숫자 비교는 다르다. 필드 값은 원래 문자열이지만 산술 연산을 하거나 숫자가 섞이면 숫자로 다룬다. `print $9 "0"`은 이어 붙이기라 2000이 되고 `print $9 + 0`은 덧셈이라 200이 된다. `BEGIN {print ("100" > "20"), (100 > 20)}`은 문자열끼리 비교할 때 `"100"`이 `"20"`보다 앞에 있어 0, 숫자끼리는 100이 커서 1을 찍는다.

```bash
$ awk '{print $9 "0"}' access.log | head -2
2000
4290
$ awk '{print $9 + 0}' access.log | head -2
200
429
$ awk 'BEGIN {print ("100" > "20"), (100 > 20)}'
0 1
```

경로에서 쿼리스트링을 떼고 많이 요청된 순으로 보려면 `sub`로 `?` 뒤를 지우고 센다. `%4d`는 네 자리로 맞춰 정렬하고 `%s`는 문자열을 그대로 찍는다.

```bash
$ awk '{p=$7; sub(/\?.*/, "", p); c[p]++} END {for (p in c) printf "%4d %s\n", c[p], p}' access.log | sort -rn | head -6
  42 /api/orders
  30 /api/search
  19 /api/orders/1042
  18 /static/app.js
  17 /favicon.ico
  14 /robots.txt
```

쉼표로 구분된 CSV는 `-F,`로 칸을 나눈다. orders.csv 24행을 지역별로 묶어 건수와 금액 합계, failed 건수를 END에서 한꺼번에 찍었다. `NR>1`로 첫 헤더 줄을 건너뛰고, 실패가 없는 지역에서 빈 값이 찍히지 않도록 `f[r]+0`을 썼다.

```bash
$ awk -F, 'NR>1 {sum[$2]+=$3; n[$2]++; if ($4=="failed") f[$2]++} END {for (r in sum) printf "%-8s %2d건 %7d원 failed=%d\n", r, n[r], sum[r], f[r]+0}' orders.csv | sort
busan     5건  459000원 failed=1
daegu     4건  311000원 failed=1
gyeonggi  5건  830000원 failed=0
seoul    10건 1016000원 failed=1
$ awk -F, 'NR>1 && $4=="paid" {s+=$3; c++} END {printf "paid %d건 %d원\n", c, s}' orders.csv
paid 18건 2150000원
```

이 컨테이너에서 `awk`는 mawk 1.3.4였다. 위 문법은 mawk에서 다 돌아갔지만 gawk 전용 함수는 없다. 같은 식을 gawk로 돌리려고 `gensub`와 `asort`를 쓰면 mawk는 함수가 없다고 거절한다. Debian 저장소의 gawk 5.2.1 패키지를 풀어 돌리면 `gensub(/a/,"b","g","banana")`가 `bbnbnb`, `asort(a)`가 정렬된 배열 수 2를 냈다. 데비안 계열 컨테이너에는 mawk가 기본인 경우가 많고 페도라나 RHEL 계열은 gawk가 기본인 경우가 많다. 배포판을 옮겨 다니는 스크립트라면 POSIX awk 문법과 `[0-9]` 같은 기본 정규식만 쓰고, gawk 전용 함수는 `gawk --version`을 확인한 뒤 쓰는 편이 안전하다.

## sed는 줄을 골라 바꾸고 필요하면 파일을 직접 고친다

sed는 스트림 편집기다. 파일을 한 줄씩 읽어 명령을 적용하고 기본으로 모든 줄을 표준 출력에 찍는다. `-n`을 붙이면 `p` 명령이 붙은 줄만 찍는다. 줄 번호는 1부터 센다.

```bash
$ sed -n '63p' access.log
203.0.113.17 - - [02/Jan/2027:07:05:19 +0900] "POST /api/orders HTTP/1.1" 500 336 "-" "python-requests/2.32.3"
$ sed -n '/ 503 /p' access.log | head -2
198.51.100.23 - - [02/Jan/2027:07:05:14 +0900] "GET /health HTTP/1.1" 503 226 "-" "curl/8.11.1"
203.0.113.5 - - [02/Jan/2027:07:05:30 +0900] "GET /health HTTP/1.1" 503 151 "-" "Googlebot/2.1 (+http://www.google.com/bot.html)"
```

echo 'grep grep grep'에 s/grep/GREP/를 걸면 맨 앞 하나만 GREP로 바뀌고, g를 붙여야 셋 다 바뀐다. 마찬가지로 s/./-/는 첫 글자만 -, s/\./-/g는 점 세 개를 모두 바꾼다. 점은 정규식에서 아무 글자나 맞기 때문에 점 자체를 바꾸려면 백슬래시를 앞에 붙인다.

```bash
$ echo 'grep grep grep' | sed 's/grep/GREP/'
GREP grep grep
$ echo 'grep grep grep' | sed 's/grep/GREP/g'
GREP GREP GREP
$ echo 'a.b.c' | sed 's/./-/'
-.b.c
$ echo 'a.b.c' | sed 's/\./-/g'
a-b-c
```

`-E`로 괄호를 묶으면 `\1`, `\2` 같은 역참조를 쓸 수 있다. `02/Jan/2027`을 `2027-Jan-02`로 뒤집거나, access.log 앞에서 IP와 상태 코드, 바이트만 남길 때 유용하다. 찾는 문자열에 `/`가 들어가면 `s#...#...#`처럼 구분자를 바꾸면 이스케이프가 줄어든다.

```bash
$ echo '02/Jan/2027' | sed -E 's#([0-9]{2})/([A-Za-z]{3})/([0-9]{4})#\3-\2-\1#'
2027-Jan-02
$ head -3 access.log | sed -E 's/^([0-9.]+) .*" ([0-9]{3}) ([0-9]+) .*/\1 \2 \3/'
203.0.113.5 200 2382
192.0.2.8 429 147
198.51.100.23 401 180
```

이 정규식은 처음에 한 번 틀렸다. 처음에는 `.*"([0-9]{3})`로 썼더니 세 줄이 하나도 바뀌지 않고 원래 줄이 그대로 나왔다. 로그에는 `HTTP/1.1" 200`처럼 따옴표 다음에 공백이 있어서 `"([0-9]{3})`가 맞지 않았고, `" ([0-9]{3})`로 공백을 넣자 원하는 세 값만 남았다. 로그 정규식은 따옴표와 공백 하나까지 그대로 맞춰야 한다.

&는 맞은 부분을 통째로 다시 끌어다 쓰는 기호다. port = 5432에서 숫자만 골라 [5432]로 감쌀 때 s/[0-9]+/[&]/를 썼다. \1은 첫 괄호 그룹을 가리키고, /api/를 /v2/로 바꿀 때는 슬래시를 이스케이프하지 않으려고 s|/api/|/v2/|로 구분자를 바꿨다.

```bash
$ echo 'port = 5432' | sed -E 's/[0-9]+/[&]/'
port = [5432]
$ echo '/api/orders/1042' | sed 's|/api/|/v2/|'
/v2/orders/1042
```

주소를 붙이면 특정 범위만 고를 수 있다. `/^#/d`는 주석 줄을 지우고 `/^$/d`는 빈 줄을 지운다. `sed -n '/^\[database\]/,/^\[/{/^\[/!p}'`는 `[database]`부터 다음 `[` 구간까지에서 대괄호로 시작하는 줄만 빼고 찍는다.

```bash
$ sed '/^#/d;/^$/d' app.conf
[database]
host = db-old.internal
port = 5432
pool_size = 5
[server]
listen = 10.0.4.12:8080
debug = true
[log]
level = INFO
path = /var/log/order-api/app.log
$ sed -n '/^\[database\]/,/^\[/{/^\[/!p}' app.conf | head -4
host = db-old.internal
port = 5432
pool_size = 5
```

파일을 직접 고치려면 `-i`를 붙이는데, 백업을 남기려면 `-i.bak`처럼 확장자를 붙인다. 그러면 원본이 .bak으로 복사되고 본 파일만 바뀐다. 미리 `cp app.conf deploy/app.conf`로 복사해 둔 뒤 `-e`로 host, debug, level 세 치환을 한 줄에 넣었다. deploy 폴더의 복사본만 바꿨기 때문에 원본 app.conf는 그대로다. 아래 diff를 보면 바뀐 세 줄 말고는 손댄 곳이 없다.

```bash
$ sed -i.bak -E -e 's/^host = db-old\.internal$/host = db-new.internal/' -e 's/^debug = true$/debug = false/' -e 's/^level = INFO$/level = WARN/' deploy/app.conf
$ ls -1 deploy/
app.conf
app.conf.bak
$ diff -u --label deploy/app.conf.bak --label deploy/app.conf deploy/app.conf.bak deploy/app.conf
--- deploy/app.conf.bak
+++ deploy/app.conf
@@ -1,13 +1,13 @@
 # order-api 설정 (2027-01-02)
 [database]
-host = db-old.internal
+host = db-new.internal
 port = 5432
 pool_size = 5
 
 [server]
 listen = 10.0.4.12:8080
-debug = true
+debug = false
 
 [log]
-level = INFO
+level = WARN
 path = /var/log/order-api/app.log
$ grep -nE '^(host|debug|level)' deploy/app.conf
3:host = db-new.internal
9:debug = false
12:level = WARN
```

sed에서도 `\d`는 숫자가 아니다. GNU sed 4.9의 `-E`에서 `s/\d+/NUM/g`는 `\d`를 글자 `d`로 읽어 `def`의 `d`를 바꿔 버렸다. 숫자를 바꾸려면 `[0-9]`나 `[[:digit:]]`를 쓴다.

```bash
$ echo 'abc 123 def' | sed -E 's/[0-9]+/NUM/g'
abc NUM def
$ echo 'abc 123 def' | sed -E 's/\d+/NUM/g'
abc 123 NUMef
```

`-i`의 백업 확장자 처리 방식은 GNU sed와 BSD sed가 다르다. GNU sed(1) 매뉴얼은 `-i[SUFFIX]`로 적고 "edit files in place (makes backup if SUFFIX supplied)"이라고 설명한다. 확장자 없이 `-i`만 쓰면 백업을 만들지 않고, `-i.bak`처럼 붙여 써야 .bak이 생긴다. FreeBSD sed(1)는 사용법을 `[ -i extension ]`으로 적는다. 확장자가 별도 인수라서 맥이나 BSD에서는 `sed -i '' 's/a/b/' file`처럼 빈 확장자를 따로 넘기거나 `sed -i .bak 's/a/b/' file`처럼 띄어 써야 한다. GNU 형식인 `sed -i 's/a/b/' file`을 BSD sed에 그대로 치면 `s/a/b/`를 확장자로 먹고 스크립트로 읽을 파일을 잘못 잡는다. 양쪽에서 통하는 안전한 표기는 `sed -i.bak 's/.../.../' file`이고, 백업이 필요 없으면 임시 파일에 쓴 뒤 `mv`로 바꾸는 편이 낫다.

## xargs는 표준 입력을 명령의 인자로 바꾼다

파이프로 넘긴 값은 인자가 아니라 표준 입력이다. `grep`은 파일 이름을 인자로 받기 때문에 `find` 결과를 `grep`에 넘기려면 `xargs`가 표준 입력을 쪼개 명령의 인자로 붙여 준다. `-n 2`는 두 개씩 묶어 한 번에 넘기라는 뜻이다.

```bash
$ printf '1\n2\n3\n4\n5\n' | xargs -n 2 echo
1 2
3 4
5
$ printf 'a\nb\nc\n' | xargs
a b c
$ printf '' | xargs echo | wc -l
1
$ printf '' | xargs -r echo | wc -l
0
```

입력이 비어도 GNU xargs는 기본으로 명령을 한 번 실행한다. `echo`는 인자 없이도 빈 줄을 찍으므로 `wc -l`이 1이 된다. GNU findutils의 `-r`이나 `--no-run-if-empty`를 붙이면 아무것도 실행하지 않아 0이 된다.

파일 이름에 공백이 있으면 기본 xargs가 그 공백을 구분자로 쓴다. `files/order report 1.log`가 `files/order`, `report`, `1.log`로 찢어져 grep이 없는 파일을 찾다가 오류를 낸다. `find -print0`은 경로 끝을 NUL 문자로 찍고 `xargs -0`은 NUL을 구분자로 읽는다. 이렇게 짝을 맞추면 공백이 든 이름도 한 인자로 들어간다.

```bash
$ find files -type f -name '*.log' | sort
files/invoice_2.log
files/order report 1.log
$ find files -type f -name '*.log' | xargs grep -l 'ERROR'; echo "exit=$?"
grep: files/order: No such file or directory
grep: report: No such file or directory
grep: 1.log: No such file or directory
files/invoice_2.log
exit=123
$ find files -type f -name '*.log' -print0 | xargs -0 grep -l 'ERROR'; echo "exit=$?"
files/order report 1.log
files/invoice_2.log
exit=0
$ find files -type f -name '*.log' -print0 | xargs -0 -I{} sh -c 'printf "%s: " "{}"; grep -c ERROR "{}"'
files/order report 1.log: 1
files/invoice_2.log: 1
```

xargs는 기본적으로 공백뿐 아니라 따옴표도 특별히 다룬다. 입력에 작은따옴표가 하나 들어가면 짝이 없다고 멈춘다. 파일 이름에서 나오는 위험을 없애려면 `-0`을 쓰고, 줄 단위 입력이라면 GNU xargs의 `-d '\n'`으로 구분자를 직접 정하면 공백과 따옴표를 일반 글자로 본다. xargs가 실행한 명령이 1부터 125 사이의 값으로 실패하면 xargs 전체는 123으로 끝난다. 위의 실패한 실행에서 `exit=123`이 나온 이유다.

```bash
$ printf "it's\n" | xargs echo; echo "exit=$?"
xargs: unmatched single quote; by default quotes are special to xargs unless you use the -0 option
exit=1
$ printf 'files/order report 1.log\nfiles/invoice_2.log\n' | xargs -d '\n' -I{} grep -H ERROR "{}"
files/order report 1.log:ERROR disk full
files/invoice_2.log:ERROR timeout
```

## 파이프 안 while read에서 변수가 사라지는 이유

파이프 오른쪽 명령은 서브셸에서 돌기 때문에 while 루프 안에서 바꾼 변수 값이 루프 밖에서 사라질 수 있다. 아래에서 `count=0`으로 시작해 세 줄을 읽었는데도 파이프 밖에서는 0이다. 루프 안의 `count`는 서브셸의 복사본이다. 프로세스 교체 `< <(...)`로 입력을 리다이렉션하면 루프가 현재 셸에서 돌아 3이 남는다. `mapfile`도 프로세스 교체와 같이 쓰면 배열이 현재 셸에 남는다.

```bash
$ count=0
$ printf 'a\nb\nc\n' | while read -r line; do count=$((count+1)); done
$ echo "after pipe while: count=$count"
after pipe while: count=0
$ count=0
$ while read -r line; do count=$((count+1)); done < <(printf 'a\nb\nc\n')
$ echo "after process substitution: count=$count"
after process substitution: count=3
$ mapfile -t arr < <(printf 'alpha\nbeta\n'); echo "mapfile n=${#arr[@]} first=${arr[0]}"
mapfile n=2 first=alpha
```

bash의 `lastpipe` 옵션을 켜면 job control이 꺼져 있을 때 마지막 파이프 구성요소를 현재 셸에서 돌린다. 스크립트에서는 대개 job control이 꺼져 있어 이 방법도 3을 낸다. 다만 터미널 대화형 셸처럼 job control이 켜져 있으면 통하지 않으므로, 스크립트에서는 프로세스 교체나 `mapfile`이 더 분명하다.

```bash
$ shopt -s lastpipe
$ count=0
$ printf 'a\nb\nc\n' | while read -r line; do count=$((count+1)); done
$ echo "with lastpipe: count=$count"
with lastpipe: count=3
```

줄 수만 세면 되면 while 루프보다 awk의 END가 빠르고 서브셸 걱정도 없다. `cat access.log | awk 'END {print NR}'`와 `awk 'END {print NR}' access.log` 모두 260을 찍는다. 파이프로 cat을 붙이는 건 취향 차이고 결과는 같았다.

## 버퍼링 때문에 실시간 로그 추적이 늦게 보인다

`tail -f`로 로그를 보면서 grep을 걸면 새 줄이 바로 안 보이고 한참 뒤에 몰아서 나올 때가 있다. 파이프로 넘어간 출력은 터미널이 아니라서 stdio가 몇 KB를 모은 뒤에야 내보내기 때문이다. 그래서 0.5초마다 한 줄씩 찍는 slow.sh를 만들어 파이프 끝에 닿는 시각을 쟀다.

```text
$ bash slow.sh | grep line
  +1.51s  line 1
  +1.51s  line 2
  +1.51s  line 3
$ bash slow.sh | grep --line-buffered line
  +0.00s  line 1
  +0.50s  line 2
  +1.00s  line 3
$ bash slow.sh | stdbuf -oL grep line
  +0.00s  line 1
  +0.50s  line 2
  +1.00s  line 3
```

아무 옵션 없는 grep은 마지막 줄까지 다 나온 1.51초에 세 줄을 한꺼번에 뱉었다. `--line-buffered`를 붙이거나 `stdbuf -oL`로 출력을 줄 단위로 바꾸면 0.00초, 0.50초, 1.00초에 한 줄씩 도착했다.

awk도 같은 문제가 있다. 이 컨테이너 기본 awk인 mawk 1.3.4는 `awk '{print; fflush()}'`로도 +1.51초에 몰아서 나왔다. mawk(1) 매뉴얼을 보면 `-W interactive`가 표준 출력을 버퍼링하지 않고 표준 입력을 줄 단위로 읽는다고 적혀 있다. `-W interactive`를 붙이자 세 줄이 제때 찍혔다. 같은 파이프를 따로 풀어 둔 gawk 5.2.1로 돌리면 `fflush()`가 통했다. mawk에서 `fflush()`만으로 늦었던 까닭은 출력 버퍼가 아니라 파이프로 들어오는 입력을 큰 덩어리로 읽는 쪽이었다.

```text
$ bash slow.sh | mawk -W interactive '{print}'
  +0.00s  line 1
  +0.50s  line 2
  +1.00s  line 3
$ bash slow.sh | gawk '{print; fflush()}'
  +0.00s  line 1
  +0.50s  line 2
  +1.00s  line 3
```

실무에서는 `tail -f app.log | grep --line-buffered ERROR`처럼 `--line-buffered`를 붙이고, awk로 실시간 집계를 할 때는 gawk의 `fflush()`나 mawk의 `-W interactive`를 쓴다. `stdbuf -oL`은 C 라이브러리 stdio를 쓰는 프로그램에는 통하지만 mawk에는 걸어도 +1.51초 그대로였다.

## 정규식은 BRE와 ERE와 PCRE가 다르게 해석한다

grep의 기본은 BRE다. `+`나 `?`는 보통 글자로 취급해서 `grep 'a+b'`는 `ab`를 찾지 못하고 `grep 'a\+b'`로 써야 한다. `-E`나 sed의 `-E`는 ERE라서 `a+b`가 그대로 통한다. `.`은 어느 모드에서든 아무 글자 하나와 맞으므로 점 자체를 찾을 때는 `\.`로 이스케이프하거나 `grep -F`로 정규식 해석을 끈다.

```bash
$ echo ab | grep 'a\+b'
ab
$ echo ab | grep 'a+b'; echo "BRE + exit=$?"
BRE + exit=1
$ echo ab | grep -E 'a+b'
ab
$ echo 'a.b' | grep 'a.b'
a.b
$ echo 'aXb' | grep 'a.b'
aXb
$ echo 'aXb' | grep 'a\.b'; echo "escaped dot exit=$?"
escaped dot exit=1
$ printf 'a.b\naXb\n' | grep -F 'a.b'
a.b
```

자주 헷갈리는 표기만 모으면 이렇다.

| 표기 | 어디서 통하나 |
| --- | --- |
| `\d`, `\w`, `\s` | PCRE인 `grep -P`에서만 숫자와 글자, 공백이다. ERE에서는 `d`, `w`, `s` 글자로 읽는다 |
| `[0-9]`, `[[:digit:]]` | BRE와 ERE, awk, sed 어디서나 통하는 숫자 클래스다 |
| `\.` | 점 자체를 찾을 때 쓴다. `grep -F 'a.b'`도 같은 효과다 |
| 괄호와 세로줄 묶음 | ERE에서는 괄호와 세로줄을 그대로 쓰고, BRE에서는 괄호와 세로줄 앞에 백슬래시를 붙여 쓴다 |
| `+`, `?`, `{n}` | ERE와 awk의 수량자다. GNU BRE에서는 `\+`, `\?`, `\{n\}`처럼 이스케이프한다 |
| `(?<=GET )` | PCRE의 전방 lookbehind라서 `grep -P`에서만 통한다 |

괄호와 세로줄은 `grep -E`에서 그대로 쓰면 묶음이 된다. `(ab|cd)`가 그 예다. 기본 BRE에서 같은 모양을 쓰면 괄호와 세로줄이 글자로 취급되고, 묶음으로 쓰려면 이들 앞에 백슬래시를 붙여야 한다.

## access.log와 app.log로 장애 구간 좁히기

이제 access.log와 app.log를 파이프로 이어 붙여 장애 구간을 찾는다. 먼저 5xx가 어느 분에 몰렸는지 세었다. `$4`의 `[02/Jan/2027:07:05:19`를 `:`로 split하면 `t[2]`가 시, `t[3]`이 분이라 둘을 `t[2]":"t[3]`으로 합쳐 분 단위 키를 만들었다.

```bash
$ awk '{split($4,t,":"); all[t[2]":"t[3]]++} $9>=500 {err[t[2]":"t[3]]++} END {for (m in all) printf "%s %d/%d\n", m, err[m]+0, all[m]}' access.log | sort | sed -n '5,9p'
07:04 0/13
07:05 9/11
07:06 13/13
07:07 10/10
07:08 0/11
```

전체 5xx 32건이 07:05, 07:06, 07:07 세 분에 모두 들어 있었다. 같은 세 분의 요청은 11건, 13건, 10건으로 합계 34건이고 그중 32건이 실패했다. 07:04과 07:08에는 실패가 0건이다. 구간을 확실히 좁혔다.

다음은 5xx의 바이트 합계와 IP별, 경로별 분포다.

```bash
$ grep -E '" 5[0-9]{2} ' access.log | awk '{n++; bytes+=$10} END {printf "%d건 %d bytes\n", n, bytes}'
32건 9417 bytes
$ grep -E '" 5[0-9]{2} ' access.log | awk '{c[$1]++} END {for (ip in c) print c[ip], ip}' | sort -rn
8 203.0.113.90
7 203.0.113.5
6 198.51.100.23
5 192.0.2.8
4 198.51.100.44
2 203.0.113.17
$ grep -E '" 5[0-9]{2} ' access.log | awk '{p=$7; sub(/\?.*/,"",p); c[p]++} END {for (p in c) print c[p], p}' | sort -rn
15 /api/orders
11 /api/orders/1042
6 /health
```

특정 IP 한 곳이 아니라 여러 IP에서 고르게 실패했고, 실패 경로는 `/api/orders`, `/api/orders/1042`, `/health` 세 곳에 몰려 있다. 클라이언트 한 곳의 문제가 아니라 서버 쪽 장애를 먼저 의심할 수 있는 모양이다.

app.log에서는 ERROR 14건을 메시지별로 나눈다. `$2`가 등급이고, 줄 전체에 대해 `/connection refused/` 같은 정규식을 조건으로 걸었다.

```bash
$ awk '$2=="ERROR" {if (/connection refused/) a++; else if (/deadline exceeded/) b++; else if (/timeout/) c++; total++} END {printf "refused=%d deadline=%d timeout=%d total=%d\n", a, b, c, total}' app.log
refused=6 deadline=4 timeout=4 total=14
$ grep ' ERROR ' app.log | sed -n '1p;$p' | cut -c1-115
2027-01-02T07:00:00.510+09:00 ERROR order-api [req=0000] order handler failed: context deadline exceeded token=sk_t
2027-01-02T07:01:24.350+09:00 ERROR order-api [req=0122] connection refused host=db.internal:5432 token=sk_test_51N
```

첫 ERROR는 `context deadline exceeded`, 마지막 ERROR는 `connection refused`다. app.log는 07:00부터 07:01 사이에 만든 별도 표본이라 access.log의 07:05 장애와 시간대가 다르다. 실제 서버라면 5강에서 다룬 `journalctl -u`와 이 파이프라인을 같이 써서 같은 시각의 로그를 맞춰 본다.

마지막으로 로그 안의 토큰을 지운 사본을 sed로 만든다. 원본 app.log는 그대로 두고 새 파일로 뺐다. `[^ ]+`는 공백이 아닌 글자가 하나 이상 이어진다는 뜻이라 `token=` 뒤의 값을 줄 끝까지 잡는다.

```bash
$ sed -E 's/token=[^ ]+/token=[REDACTED]/g' app.log > app.redacted.log
$ wc -l app.log app.redacted.log
  140 app.log
  140 app.redacted.log
  280 total
$ grep -c 'sk_test_' app.redacted.log; echo "exit=$?"
0
exit=1
$ grep -c 'token=\[REDACTED\]' app.redacted.log
140
```

140줄이 그대로 남았고 `sk_test_` 문자열은 0줄, `token=[REDACTED]`가 140줄이다. `grep -c`는 0건일 때 0을 찍고 종료 코드 1을 낸다.

## 자주 걸리는 실패 메시지와 해결

지금까지 실행에서 직접 만난 메시지와 함정을 모았다. 증상이 같아 보여도 종료 코드와 원인이 다르니 첫 줄보다 뒤쪽 원인을 먼저 본다.

| 증상 | 원인과 해결 |
| --- | --- |
| Invalid regular expression 오류에 종료 코드 2 | 괄호나 대괄호가 안 닫혔다. grep -F로 고정 문자열을 찾거나 여는 대괄호를 이스케이프한다 |
| grep -E의 \d가 아무것도 못 찾음 | ERE에는 \d가 없다. [0-9]나 -P의 \d로 바꾼다 |
| sed -E에서 \d가 def의 d를 바꿈 | sed ERE에서도 \d는 글자 d다. [0-9]를 쓴다 |
| macOS나 BSD에서 sed -i 형식이 깨짐 | BSD sed는 -i 뒤에 백업 확장자를 별도 인수로 받는다. 맥은 sed -i ''를 쓰고, 양쪽에서 통하는 sed -i.bak 뒤에는 .bak을 지운다 |
| xargs: unmatched single quote 오류 | 입력에 따옴표가 있다. find -print0과 xargs -0으로 NUL 구분을 쓴다 |
| files/order: No such file or directory | xargs가 공백 있는 파일 이름을 쪼갰다. -print0과 -0 또는 -d '\n'을 쓴다 |
| 파이프 while 뒤 count가 0 | 오른쪽 while이 서브셸에서 돌았다. 프로세스 교체나 mapfile을 쓴다 |
| tail -f와 grep이 늦게 나옴 | 파이프 출력이 블록 버퍼링된다. grep --line-buffered, stdbuf -oL, gawk는 fflush(), mawk는 -W interactive를 쓴다 |
| awk: function gensub never defined | mawk에는 gawk 전용 함수가 없다. POSIX 함수로 바꾸거나 gawk를 쓴다 |
| uniq -c 결과가 이상하게 나옴 | uniq는 붙어 있는 줄만 센다. 반드시 sort 뒤에 쓴다 |
| cmd 2>&1 > out에서 오류가 화면으로 감 | 리다이렉션이 왼쪽부터 적용된다. > out 2>&1 순서로 쓴다 |
| access.log에서 $NF가 바이트 수가 아님 | User-Agent 공백 때문에 필드 수가 12에서 17로 변한다. $10을 쓴다 |

같은 200이 앞뒤에 흩어져 있으면 uniq -c가 따로 세어 버린다. 아래 첫 출력이 1 200, 1 429, 1 401, 2 200인 이유다. sort를 먼저 거치면 141 200, 23 404, 17 304, 15 500처럼 값끼리 모인다.

```bash
$ cut -d' ' -f9 access.log | uniq -c | head -4
      1 200
      1 429
      1 401
      2 200
$ cut -d' ' -f9 access.log | sort | uniq -c | sort -rn | head -4
    141 200
     23 404
     17 304
     15 500
```

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> grep -E와 grep -P는 무엇이 다른가요?</strong></summary>

`-E`는 POSIX 확장 정규식 ERE라서 `(a|b)`와 `[0-9]+` 같은 문법을 쓴다. `-P`는 GNU grep이 PCRE를 붙인 것이라 `\d`, `\s`, `(?<=GET )` 같은 문법이 통한다. 이 컨테이너의 GNU grep 3.11에서는 `echo 'latency 138ms' | grep -P '\d+ms'`가 일치하고 `-E '\d+ms'`는 아무것도 찾지 못했다. Debian grep(1) 매뉴얼은 `-P`를 PCRE로 적으면서 `-z`와 함께 쓸 때 실험적이라고 밝힌다. POSIX에는 `-P`가 없으니 배포판을 가리지 않는 스크립트에는 `-E`와 `[0-9]`를 쓴다.

</details>

<details markdown="1">
<summary><strong>Q> awk에서 $1이 안 먹고 엉뚱한 값이 나옵니다</strong></summary>

awk는 기본으로 스페이스, 탭, 줄바꿈을 구분자로 본다. 쉼표로 나뉜 CSV라면 `-F,`가 필요하다. `awk -F, '{print $1}' orders.csv`는 `order_id`, `1001`처럼 나뉘지만 `-F,`를 빼면 한 줄 전체가 `$1`에 들어간다. 값 안에 공백이 있어서 칸이 밀린다면 `-F'"'`나 `-F'\t'`처럼 실제 구분자를 넘기고, `$NF` 대신 고정된 칸 번호를 쓰자.

</details>

<details markdown="1">
<summary><strong>Q> sed -i로 고칠 때 원본은 어디에 남나요</strong></summary>

sed로 파일을 고친 뒤 .bak이 안 보이는 건 sed 종류마다 -i 문법이 달라서다. GNU sed는 -i.bak처럼 확장자를 붙이고, BSD는 -i 뒤에 다음 인수를 확장자로 받는다. 그래서 BSD에서 sed -i .bak 's/a/b/' file이나 sed -i.bak 's/a/b/' file처럼 써야 .bak이 생긴다. GNU에 -i ''를 쓰면 빈 스크립트를 넘긴 꼴이라 오류가 난다. sed --version으로 먼저 구분하자.

</details>

<details markdown="1">
<summary><strong>Q> tail -f로 grep을 돌릴 때 --line-buffered를 언제 켜야 하나요</strong></summary>

`grep`은 표준 출력이 파이프나 파일이면 버퍼에 모았다가 내보낸다. `grep --line-buffered ERROR`나 `stdbuf -oL grep ERROR`, `stdbuf -o0 grep ERROR`를 쓰면 줄이 들어올 때마다 찍힌다. awk는 gawk에서 `fflush()`를 넣고, mawk 1.3.4에서는 `mawk -W interactive`를 쓴다. `tail -f` 자체는 파일에 추가된 줄을 바로 읽지만 뒤에 붙는 필터가 버퍼링하면 늦어 보인다.

</details>

## 오늘 다룬 도구와 출처

[Linux 카테고리](/categories/linux/)의 여섯 번째 글이고, 3강 [리눅스 디렉토리 구조와 FHS](/2026/12/30/linux-basic-03-fhs-directory-map/)에서 `/var/log`가 로그를 두는 자리인 이유를, 5강 [systemctl journalctl](/2027/01/01/linux-basic-05-process-systemd-logs/)에서 서비스 실패 로그를 좁히는 법을 다뤘다. 이번 6강은 그 로그를 grep, awk, sed, xargs로 가공하는 도구를 다뤘다. 다음 7강에서는 `/etc/passwd`와 `/etc/shadow`, `sudoers`, SUID와 SGID, `setfacl`로 사용자와 권한을 다룬다.

2027-01-02에 확인했다. 외부 출처는 [grep(1) Debian 매뉴얼](https://manpages.debian.org/trixie/grep/grep.1.en.html), [sed(1) Debian 매뉴얼](https://manpages.debian.org/trixie/sed/sed.1.en.html), [mawk(1) Debian 매뉴얼](https://manpages.debian.org/trixie/mawk/mawk.1.en.html), [xargs(1) Debian 매뉴얼](https://manpages.debian.org/trixie/findutils/xargs.1.en.html), [bash(1) Debian 매뉴얼](https://manpages.debian.org/trixie/bash/bash.1.en.html), [tee(1) Debian 매뉴얼](https://manpages.debian.org/trixie/coreutils/tee.1.en.html), [FreeBSD sed(1)](https://man.freebsd.org/cgi/man.cgi?query=sed&sektion=1), [POSIX Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html), [Debian mawk 패키지](https://packages.debian.org/trixie/mawk), [Debian gawk 패키지](https://packages.debian.org/trixie/gawk)를 참고했다.
