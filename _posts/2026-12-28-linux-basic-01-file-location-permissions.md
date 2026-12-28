---
layout: post
title: "리눅스 명령어가 처음인 사람이 먼저 익히는 파일 위치와 권한"
description: "리눅스 명령어가 처음이면 pwd와 ls -l부터 익힌다. 터미널에서 내 위치를 확인하고, ls -l 첫 열 10글자(-rwxr-xr-x)와 chmod 755, 644, 600의 숫자 표기를 읽어 파일과 디렉터리 권한을 바꾸는 순서를 2026-12-28 Linux 6.12.123, coreutils 9.7에서 직접 실행한 출력으로 확인했다."
date: 2026-12-28 09:20:00 +0900
category: linux
tags: [linux, shell, permission, chmod, filesystem, basic]
level: basic
image: "/assets/images/posts/2026-12-28-linux-basic-01-file-location-permissions-thumbnail.jpg"
---

터미널을 처음 열었을 때 커서만 깜빡이고 뭘 쳐야 할지 모르겠다면, `pwd`로 내 위치를 확인하고 `ls -l`로 파일 목록과 권한을 읽는 것부터 시작하면 된다. 리눅스는 모든 파일이 `/` 아래 한 그루 트리에 자리를 잡고 있고, `ls -l` 첫 열의 10글자만 읽을 수 있으면 파일 위치와 권한의 절반은 손에 들어온다.

> **핵심 정리** · 리눅스의 경로는 `/`에서 시작하는 트리 하나로 정해진다. `pwd`와 `cd`로 내 위치를 확인하고 옮기고, `ls -l`의 첫 열 `-rwxr-xr-x`를 종류 한 글자와 소유자·그룹·기타 세 토막으로 끊어 읽는다. 권한은 `r=4, w=2, x=1`로 더해 `chmod 755`처럼 세 자리 숫자로 바꾸고, 디렉터리에서는 `x`가 들어가기라는 점만 다르다.

## 수업 목표

- 터미널을 열고 `pwd`로 내가 어느 폴더에 서 있는지 바로 확인한다.
- `/etc`는 설정, `/home`은 사용자 폴더처럼 디렉터리마다 하는 일이 다르다는 걸 익힌다.
- `ls -l` 한 줄에서 권한 열 글자와 소유자, 그룹을 찾아 읽는다.
- `chmod 755`, `chmod 644`, `chmod 600`이 각각 무슨 권한인지 바로 말할 수 있다.
- 디렉터리에 `x`가 없으면 왜 `cd`가 막히는지, 파일을 지우는 권한이 어디에 있는지 안다.

명령은 모두 2026-12-28에 Linux 6.12.123 컨테이너에서 직접 돌려 봤다. bash 5.2.37, coreutils 9.7이다. 계정 이름을 만들지 않아서 소유자 자리에 `1000`이 찍히는데, 서버라면 이 자리에 내 아이디가 보인다.

## 터미널을 열면 pwd로 내 위치부터 확인한다

프롬프트가 `user@host:~$`처럼 생겼는데 배포판마다 모양이 조금씩 다르다. 어디에 서 있는지 헷갈리면 `pwd`를 쳐 보면 된다. print working directory의 줄임말이고, 지금 서 있는 디렉터리 경로를 한 줄로 내준다.

```bash
$ pwd
/tmp/linux-lab
$ mkdir -p logs/archive && cd logs
$ pwd
/tmp/linux-lab/logs
$ cd ..
$ pwd
/tmp/linux-lab
$ cd logs && cd -
/tmp/linux-lab
$ pwd
/tmp/linux-lab
```

`cd logs`처럼 현재 위치에서 이어 가는 경로를 상대 경로라 하고, `/tmp/linux-lab`처럼 `/`에서부터 다 적는 경로를 절대 경로라 한다. `..`는 한 단계 위, `.`은 지금 디렉터리, `~`는 내 홈 디렉터리를 가리킨다. `cd -`은 직전에 있던 디렉터리로 돌아가며, 위 실행에서도 `logs`에 들어간 직후 `cd -` 한 번으로 `/tmp/linux-lab`에 돌아왔다.

`~/.ssh`나 `/etc/passwd`처럼 점으로 시작하는 이름도 자주 만난다. 이런 파일은 숨김 파일이라 `ls`에 안 나오고, `ls -a`를 붙여야 목록에 끼어든다.

## 리눅스는 /에서 시작하는 한 그루 트리다

윈도우가 `C:`, `D:`처럼 드라이브마다 뿌리를 따로 두는 것과 달리, 리눅스는 `/` 하나가 모든 경로의 출발점이다. USB나 외장 디스크를 꽂아도 `/mnt`나 `/media` 아래에 붙여서 같은 트리 안으로 들인다. 디렉터리마다 무엇을 두는지는 Filesystem Hierarchy Standard(FHS)라는 표준이 정해 두었다.

| 위치 | 무엇을 두는 곳 | 처음 볼 때 기억할 한 줄 |
| --- | --- | --- |
| `/` | 트리의 뿌리 | 모든 절대 경로가 여기서 시작한다 |
| `/etc` | 서버와 프로그램 설정 파일 | 고치기 전에 원본을 백업한다 |
| `/home` | 사용자별 홈 디렉터리 | 내 파일은 보통 여기 아래에 있다 |
| `/usr/bin` | 일반 명령어 실행 파일 | `ls`, `chmod` 같은 명령이 여기 산다 |
| `/var/log` | 시스템과 서비스 로그 | 문제를 찾을 때 가장 먼저 여는 곳 |
| `/tmp` | 임시 파일 | 누구나 쓸 수 있고 재부팅 때 지워질 수 있다 |

참, 이 컨테이너에는 `/home`과 `/var/log`가 없다. 최소 이미지에선 자주 빠지는 폴더다. 어디에 있나 헷갈리면 짐작 대신 `pwd`와 `ls`를 친다.

![리눅스 파일 시스템 트리와 ls -l 권한 10글자 구조](/assets/images/posts/2026-12-28-linux-basic-01-file-location-permissions.png)

## ls 출력에서 첫 열 열 글자가 전부다

파일 몇 개를 만들고 `ls -l`을 쳐 보면 이런 줄들이 나온다.

```text
total 12
-rw-r--r-- 1 1000 1000 23 Dec 28 07:43 hello.txt
drwxr-xr-x 2 1000 1000 40 Dec 28 07:43 logs
-rwxr-xr-x 1 1000 1000 45 Dec 28 07:43 run.sh
-rw------- 1 1000 1000 13 Dec 28 07:43 secret.txt
```

한 줄은 일곱 칸으로 나뉜다. 맨 앞 `-rw-r--r--`가 1번 칸이고, 이 칸만 제대로 읽으면 나머지는 숫자와 이름이다.

| 칸 | 보이는 값과 뜻 |
| --- | --- |
| 1 | `-rw-r--r--` 종류와 권한 아홉 글자 |
| 2 | `1` 하드 링크 수 |
| 3 | `1000` 소유자 |
| 4 | `1000` 그룹 |
| 5 | `23` 크기(바이트). `ls -lh`면 `1.5M` |
| 6 | Dec 28 07:43 마지막 수정 시각 |
| 7 | `hello.txt` 이름 |

첫 글자는 파일 종류다. `-`는 일반 파일, `d`는 디렉터리, `l`은 다른 파일을 가리키는 심볼릭 링크다. 심볼릭 링크를 만들면 `lrwxrwxrwx 1 1000 1000 13 Dec 28 07:43 hostlink -> /etc/hostname`처럼 나오는데, 링크 자체 권한은 늘 `rwxrwxrwx`로 보이고 실제 접근 권한은 가리키는 원본 파일을 따른다.

나머지 아홉 글자는 세 글자씩 세 토막으로 끊는다. `rwxr-xr-x`라면 소유자가 `rwx`, 그룹이 `r-x`, 기타가 `r-x`다. 세 토막이 더해지는 게 아니다. 내가 소유자면 소유자 토막 하나만 보고, 그룹이나 기타 토막은 내가 그 그룹에 속하지 않는 이상 쓰이지 않는다.

`ls -l`의 날짜 칸이 헷갈리면 `stat`으로 정확히 본다. `ls -l`에 보이는 날짜는 마지막으로 내용을 고친 Modify다.

```text
  File: hello.txt
  Size: 23        	Blocks: 8          IO Block: 4096   regular file
Access: (0644/-rw-r--r--)  Uid: ( 1000/ UNKNOWN)   Gid: ( 1000/ UNKNOWN)
Access: 2026-12-28 07:43:31.585427630 +0900
Modify: 2026-12-28 07:43:31.585427630 +0900
Change: 2026-12-28 07:43:31.585427630 +0900
 Birth: 2026-12-28 07:43:31.585427630 +0900
```

`Modify`는 파일 내용이 바뀐 시각, `Change`는 권한이나 소유자 같은 메타데이터가 바뀐 시각이다. `Change`를 만들어진 시각으로 착각하기 쉬운데 생성 시각은 `Birth`다. 같은 출력에 `0644`처럼 네 자리로 적은 권한 값도 함께 보여 주니, `ls -l`의 글자 표기와 숫자 표기를 같이 익힐 수 있다.

## r w x는 파일과 디렉터리에서 뜻이 다르다

| 비트 | 파일에서 | 디렉터리에서 |
| --- | --- | --- |
| `r` | 내용 읽기 | 안의 이름 목록 보기(`ls`) |
| `w` | 내용 고치기 | 파일 만들기, 지우기, 이름 바꾸기 |
| `x` | 실행하기 | 들어가기(`cd`), 경로 통과 |

디렉터리는 `x`가 빠지면 `r`이 있어도 이름만 보여 주고 들어가는 건 막는다. 아래는 디렉터리 하나에 권한을 바꿔 가며 받은 실제 출력이다.

```bash
$ mkdir locked && chmod 000 locked
$ ls locked
ls: cannot open directory 'locked': Permission denied
$ cd locked
cd: locked: Permission denied
$ chmod 600 locked
$ ls locked
$ cd locked
cd: locked: Permission denied
$ mkdir noread && printf 'inside\n' > noread/inner.txt && chmod 444 noread
$ ls noread
inner.txt
$ cd noread
cd: noread: Permission denied
$ mkdir xonly && printf 'inner text\n' > xonly/inner.txt && chmod 111 xonly
$ ls xonly
ls: cannot open directory 'xonly': Permission denied
$ cd xonly && cat inner.txt
inner text
```

결과를 표로 묶으면 이렇다.

| 디렉터리 권한 | ls 목록 | cd 들어가기 |
| --- | --- | --- |
| `000` | Permission denied | Permission denied |
| `600` | 이름만 보임 | Permission denied |
| `444` | 이름만 보임 | Permission denied |
| `111` | Permission denied | 통과, 안 파일 읽기 가능 |
| `755` | 통과 | 통과 |

`000`은 목록도 못 보고 들어가지도 못한다. `600`과 `444`는 이름 목록은 보이지만 `cd`가 막힌다. 반대로 `111`은 목록이 안 보여도 들어가서, 안에 있는 파일 이름을 알고 있으면 내용을 읽을 수 있다. 디렉터리의 `x`는 문을 여는 열쇠이고, `r`은 문 안의 명단을 보는 권한이다.

## chmod 755 644 600은 4 2 1의 덧셈이다

| 숫자 | 권한 글자 | 뜻 |
| --- | --- | --- |
| `7` | `rwx` | 4 + 2 + 1, 전부 |
| `6` | `rw-` | 4 + 2, 읽기와 쓰기 |
| `5` | `r-x` | 4 + 1, 읽기와 실행 |
| `4` | `r--` | 4, 읽기만 |
| `0` | `---` | 아무것도 없음 |

`chmod`는 세 자리 숫자를 소유자, 그룹, 기타 순서로 받는다. `755`는 소유자에게 `rwx`를, 그룹과 기타에게 `r-x`를 주고, `644`는 소유자에게 `rw-`, 나머지에게 `r--`를 준다. `600`은 소유자만 읽고 쓰게 두고 그룹과 기타는 아무것도 못 하게 막는다.

기호 표기도 같은 일을 한다.

```bash
$ chmod 644 hello.txt && ls -l hello.txt
-rw-r--r-- 1 1000 1000 23 Dec 28 07:43 hello.txt
$ chmod u+x hello.txt && ls -l hello.txt
-rwxr--r-- 1 1000 1000 23 Dec 28 07:43 hello.txt
$ chmod u-x,go-r hello.txt && ls -l hello.txt
-rw------- 1 1000 1000 23 Dec 28 07:43 hello.txt
$ chmod a+r hello.txt && ls -l hello.txt
-rw-r--r-- 1 1000 1000 23 Dec 28 07:43 hello.txt
```

`u`는 소유자, `g`는 그룹, `o`는 기타, `a`는 셋 다다. `+`는 더하고 `-`는 빼고 `=`는 그 권한만 남긴다. 지금 권한에서 하나만 바꿀 때는 기호 표기가 편하고, 결과를 딱 지정할 때는 숫자가 분명하다.

새 파일과 디렉터리의 권한은 `umask`가 정한다.

```bash
$ umask
0022
$ mkdir dir_a && touch file_a && ls -ld dir_a && ls -l file_a
drwxr-xr-x 2 1000 1000 40 Dec 28 07:43 dir_a
-rw-r--r-- 1 1000 1000 0 Dec 28 07:43 file_a
$ (umask 027; mkdir dir_b; touch file_b; ls -ld dir_b; ls -l file_b)
drwxr-x--- 2 1000 1000 40 Dec 28 07:43 dir_b
-rw-r----- 1 1000 1000 0 Dec 28 07:43 file_b
```

디렉터리는 `777`에서, 일반 파일은 `666`에서 umask에 적힌 자리를 빼는 셈이다. umask 022면 디렉터리 `755`, 파일 `644`가 되고, umask 027이면 디렉터리 `750`, 파일 `640`이 된다.

여기서 처음에 걸리는 함정이 하나 있다. 누구에게 적용할지 적지 않은 `chmod +x`는 umask가 막아 둔 자리에는 `x`를 붙이지 않는다. 같은 명령이 umask 022인 셸에서는 `-rwxr-xr-x`(755)가 됐지만, 077인 셸에서는 `-rwxr--r--`(744), 027이면 `-rwxr-xr--`(754)가 됐다. `755`를 원하면 `chmod 755 run.sh`처럼 숫자로 적는 편이 확실하다.

## 파일을 지우는 권한은 디렉터리에 있다

읽기만 되는 파일은 못 지울 것 같지만 지워진다.

```bash
$ printf 'read only\n' > readonly.txt && chmod 444 readonly.txt && ls -l readonly.txt
-r--r--r-- 1 1000 1000 10 Dec 28 07:43 readonly.txt
$ rm readonly.txt
$ echo $?
0
```

파일 삭제는 파일 내용을 고치는 일이 아니라 그 이름을 디렉터리에서 떼어 내는 일이다. 파일 권한이 `444`여도 그 파일이 든 디렉터리에 `w`가 있으면 지워진다. 그래서 아무나 쓸 수 있는 `/tmp`에는 스티키 비트라는 안전장치가 붙어 있다.

```bash
$ ls -ld /tmp
drwxrwxrwt 3 0 0 60 Dec 28 07:43 /tmp
```

마지막 글자 `t`가 스티키 비트다. 누구나 들어가고 쓸 수 있지만 남이 만든 파일은 그 소유자나 root만 지울 수 있다.

소유자를 바꾸는 건 root 권한이 있어야 한다. 일반 사용자로 `chown`을 쳐 보면 이렇게 막힌다.

```bash
$ chown 65534 hello.txt
chown: changing ownership of 'hello.txt': Operation not permitted
```

업로드 폴더나 웹 루트처럼 여러 파일에 권한을 한꺼번에 바꿔야 할 때는 `-R`을 쓰는데, 이때 `chmod -R 777`을 습관처럼 치면 위험하다.

```bash
$ chmod -R 777 site && ls -ld site site/uploads && ls -l site/index.html
drwxrwxrwx 3 1000 1000 80 Dec 28 07:43 site
drwxrwxrwx 2 1000 1000 40 Dec 28 07:43 site/uploads
-rwxrwxrwx 1 1000 1000 0 Dec 28 07:43 site/index.html
```

업로드 폴더와 실행 파일이 모두 `rwxrwxrwx`가 됐다. 서버에서 이렇게 두면 취약점 하나로 공격자가 파일을 고치고 실행할 수 있게 된다. 정적 파일은 `644`, 디렉터리와 실행 파일은 `755`가 보통의 출발점이다.

## Permission denied가 나오면 세 줄만 확인한다

| 증상 | 원인과 먼저 할 일 |
| --- | --- |
| `./run.sh` 실행 → 종료 126 | 파일에 x 없음. `chmod +x` 또는 `bash` |
| `cd` → Permission denied | 디렉터리에 x 없음. `chmod 755` |
| `ls` → cannot open directory | 디렉터리에 r 없음. `chmod 755` |
| `touch` → Permission denied | 디렉터리에 w 없음. `chmod u+w` |
| `chown` → Operation not permitted | root만 가능. `sudo chown` |

실행 권한이 없는 스크립트를 `./noexec.sh`로 부르면 `./noexec.sh: Permission denied`로 끝나고 종료 코드가 126이었다. 같은 파일을 `bash noexec.sh`로 부르면 `x` 없이도 `hello from run.sh`가 찍혔다. 반대로 명령 자체가 없을 때는 127이 나온다. `claude` 명령어가 없다는 127 오류는 [클로드 코드 설치 후 claude 명령어가 없을 때](/2026/12/25/claude-code-install-command-not-found/)에서 PATH와 함께 다뤘다.

`Permission denied`를 만났다고 바로 `sudo`를 붙이지 않는다. 먼저 `ls -l`로 소유자와 권한을 보고, `id`로 내 계정과 그룹을 확인한다. 내 파일이면 `chmod`로 고치면 되고, 시스템 파일이면 `sudo`로 열어 고친다. `sudo chmod 777`까지 가는 일은 거의 없다.

## 오늘 폴더 하나로 직접 따라 해 보기

눈으로만 읽으면 금방 잊는다. 새 터미널에서 아래 순서를 그대로 쳐 보면 이 글의 개념이 한 줄로 이어진다.

```bash
mkdir -p /tmp/linux-lab/logs
cd /tmp/linux-lab
pwd
printf 'first line\nsecond line\n' > hello.txt
printf 'token=abc123\n' > secret.txt
chmod 644 hello.txt
chmod 600 secret.txt
ls -l
chmod u+x hello.txt
ls -l hello.txt
stat hello.txt
ls -ld /tmp
umask
```

`ls -l` 출력에서 `hello.txt`의 `rw-`가 `rwx`로 바뀐 것, `secret.txt`의 `rw-------`, `stat`의 `Change`와 `Modify`, `/tmp` 끝의 `t`, `umask`의 `0022`를 하나씩 찾아보면 된다. 다 끝나면 `cd ..`로 나와 `rm -rf /tmp/linux-lab`로 실습 폴더를 지운다.

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> chmod 777로 하면 안 되나요?</strong></summary>

당장 오류는 사라지지만 그 파일을 이 컴퓨터의 누구나 읽고, 고치고, 실행할 수 있게 된다. 서버의 웹 루트나 업로드 폴더를 `777`로 두면 취약점 하나로 실행 코드를 심어도 막을 장치가 없다. 디렉터리와 스크립트는 `755`, 일반 파일은 `644`, 비밀 파일은 `600`이 출발점이다.

</details>

<details markdown="1">
<summary><strong>Q> chmod +x랑 chmod 755는 뭐가 다른가요?</strong></summary>

다르다. `chmod +x`는 기존 권한에 `x`만 더하는 기호 표기이고, 누구에게 적용할지 적지 않으면 umask가 막은 자리에는 붙이지 않는다. umask 077인 셸에서 `chmod 644` 파일에 `chmod +x`를 하면 `744`가 됐다. `chmod 755`는 소유자 `rwx`, 그룹 `r-x`, 기타 `r-x`로 세 토막을 한 번에 지정한다.

</details>

<details markdown="1">
<summary><strong>Q> ls -l 첫 글자 d는 뭐고 -는 뭔가요?</strong></summary>

`-`가 일반 파일, `d`가 디렉터리, `l`이 심볼릭 링크다. 링크는 `rwxrwxrwx`로 찍혀도 원본 파일의 권한을 따른다.

</details>

<details markdown="1">
<summary><strong>Q> WSL이나 맥에서도 똑같이 되나요?</strong></summary>

`pwd`, `ls -l`, `chmod`, `umask`는 WSL과 macOS에도 있다. 다만 이 글의 숫자는 리눅스 컨테이너에서 받은 출력이라, WSL에서 윈도우 드라이브를 붙인 `/mnt/c` 아래에서는 권한 표시와 `chmod` 결과가 윈도우 쪽 설정을 따르며 다를 수 있다. macOS는 기본 umask와 한글 파일 이름 처리에서 차이가 날 수 있다. 헷갈리면 `umask`와 `ls -l`로 그 환경의 값을 직접 확인하는 게 빠르다.

</details>

## 오늘 다룬 명령어를 표로 묶으면

| 명령어 | 하는 일과 이 글의 예 |
| --- | --- |
| `pwd` | 현재 디렉터리의 절대 경로, `/tmp/linux-lab` |
| `cd` | 다른 디렉터리로 이동, `cd ..`와 `cd -` |
| `ls -l` | 종류와 권한, 소유자, 크기, 시각. `-rwxr-xr-x run.sh` |
| `stat` | 시각과 권한을 자세히. `0644/-rw-r--r--` |
| `chmod` | 권한 바꾸기. `chmod 600 secret.txt` |
| `umask` | 새 파일과 폴더의 기본 권한. `0022`에서 `644`, `755` |
| `chown` | 소유자와 그룹 바꾸기. root만 변경 가능 |

이 글은 [Linux 카테고리](/categories/linux/)에 이어지는 시리즈의 첫 편이다. 프로그램이 홈 디렉터리 어디에 캐시를 두는지 보려면 [Playwright 실행 파일이 없다는 오류](/2026/12/10/playwright-executable-doesnt-exist-path/) 글에서 경로를 찾는 방법을 볼 수 있다.

2026-12-28 기준으로 확인했다. FHS 배치는 [Filesystem Hierarchy Standard](https://refspecs.linuxfoundation.org/fhs.shtml) 문서를 참고했다.

## 다음 수업

다음 `linux` 2강은 파일을 직접 다루는 명령어다. `cp`와 `mv`로 복사하고 옮기고, `rm`과 `rm -rf`가 얼마나 위험한지, `find`와 `grep`으로 찾는 법을 같은 실습 폴더에서 해 본다. 지우기 전에 뭘 확인할지도 같이 다룬다.
