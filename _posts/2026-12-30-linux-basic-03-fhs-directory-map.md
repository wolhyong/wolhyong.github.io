---
layout: post
title: "리눅스 디렉토리 구조와 FHS, /etc /var /usr /proc /sys /dev에 실제로 뭐가 들어 있나"
description: "리눅스 디렉토리 구조는 FHS 3.0이 정한 한 그루 트리다. /etc는 설정, /var는 변하는 데이터, /usr는 읽기 전용 프로그램, /proc과 /sys와 /dev는 디스크를 차지하지 않는 가상 파일시스템이다. 2026-12-30 Debian 13 컨테이너에서 ls -la /, stat /proc/meminfo, df -T, findmnt, /bin과 /usr/bin의 inode를 직접 확인한 출력과 함께 디렉토리마다 건드리면 안 되는 이유와 복구 체크포인트를 덧붙였다."
date: 2026-12-30 09:30:00 +0900
category: linux
tags: [linux, fhs, filesystem, proc, directory, basic]
level: basic
image: "/assets/images/posts/2026-12-30-linux-basic-03-fhs-directory-map-thumbnail.jpg"
---

리눅스 디렉토리 구조는 `/` 하나에서 시작하는 나무 한 그루이고, 갈래마다 하는 일은 FHS(Filesystem Hierarchy Standard) 3.0이 정해 둔다. 설정은 `/etc`, 시간이 지나며 변하는 데이터는 `/var`, 배포판이 깔아 둔 프로그램과 라이브러리는 `/usr`에 모은다. 반면 `/proc`과 `/sys`, `/dev`는 디스크에 파일이 있는 게 아니라 커널이 메모리에서 그때그때 만들어 보여 주는 가상 파일시스템이다. 2026-12-30 이 컨테이너에서 직접 돌린 출력으로 지도를 읽어 보겠다.

> **핵심 정리** · FHS 3.0은 `/` 아래에 `bin`, `boot`, `dev`, `etc`, `lib`, `media`, `mnt`, `opt`, `run`, `sbin`, `srv`, `tmp`, `usr`, `var` 열네 개 디렉터리를 요구한다. `/etc`는 정적인 설정, `/var`는 로그·캐시·상태처럼 변하는 데이터, `/usr`는 읽기 전용 프로그램과 라이브러리, `/proc`·`/sys`·`/dev`는 디스크를 차지하지 않는 가상 파일시스템이다. 이 컨테이너에서 `stat /proc/meminfo`의 크기는 0이었는데 읽으면 54줄이 나왔고, `/bin/ls`와 `/usr/bin/ls`는 inode 31934995로 같은 파일이었다.

## 수업 목표

- FHS 3.0이 `/` 아래에 두라고 정한 열네 개 디렉터리와 각각의 하는 일을 구분한다.
- `/etc`는 설정, `/var`는 변하는 것, `/usr`는 프로그램이라는 나눔의 기준을 정적·가변으로 풀어 설명한다.
- `/proc`, `/sys`, `/dev`가 디스크를 쓰지 않는다는 점을 `stat`과 `df` 값으로 직접 확인한다.
- 우분투·민트 데스크톱의 `/home/<사용자>`와 SSH 서버의 `/srv`, `/var/log`, `/etc`가 어떻게 다른 쓰임인지 비교한다.
- 잘못 건드리면 곤란한 경로와, 사고가 났을 때 되돌리는 순서를 익힌다.

명령은 모두 2026-12-30에 커널 6.12.123-guest-1.2, Debian GNU/Linux 13 (trixie) 사용자 공간이 올라간 컨테이너에서 실행했다. bash 5.2.37, coreutils 9.7이고 `id`는 `uid=1000 gid=1000`이었다.

## FHS 3.0은 한 그루 트리에 이름을 붙인 표준이다

![FHS 한 그루 지도와 디스크에 남는 파일시스템, 메모리에서 만드는 가상 파일시스템](/assets/images/posts/2026-12-30-linux-basic-03-fhs-directory-map.png)

FHS 문서는 유닉스 계열 운영체제에서 파일과 디렉터리를 어디에 둘지 정한 요구사항과 지침이다. 목적은 소프트웨어와 사용자 모두가 설치 파일 위치를 예측하게 하는 것이다. 3.0은 2015년 6월 3일 리눅스 재단이 내놓았고, 지금은 freedesktop.org가 2026-11-20 게시일, 버전 3.0으로 같은 문서를 올려 둔다.

FHS는 먼저 파일을 두 축으로 나눈다. 여러 호스트가 같이 쓸 수 있는 공유 파일인지, 관리자가 손대지 않으면 그대로 있는 정적 파일인지다. 성격이 다른 파일은 다른 디렉터리에 두라는 게 출발점이고, 정적 파일은 읽기 전용 매체에 놓을 수 있으며 백업 주기도 가변 파일과 달라도 된다.

| 구분 | 디렉터리 |
| --- | --- |
| 정적 · 공유 가능 | `/usr`, `/opt` |
| 정적 · 공유 불가 | `/etc`, `/boot` |
| 가변 · 공유 가능 | `/var/mail`, `/var/spool/news` |
| 가변 · 공유 불가 | `/var/run`, `/var/lock` |

이 구분 덕분에 `/var`가 생겼다. 옛날 유닉스 계층에는 변하는 파일도 `/usr`과 `/etc` 아래에 섞여 있었는데, 그걸 `/var`로 옮기고 나서야 `/usr`을 읽기 전용으로 마운트할 수 있게 됐다. FHS가 `/` 아래에 요구하는 디렉터리는 열넷이다.

| 경로 | 하는 일 |
| --- | --- |
| `bin` | 필수 사용자 명령 |
| `boot` | 부트 로더의 정적 파일 |
| `dev` | 장치 파일 |
| `etc` | 호스트별 시스템 설정 |
| `lib` | 필수 공유 라이브러리와 커널 모듈 |
| `media` | 이동식 매체 마운트 지점 |
| `mnt` | 파일시스템 임시 마운트 지점 |
| `opt` | 추가 응용 소프트웨어 패키지 |
| `run` | 실행 중인 프로세스에 관한 데이터 |
| `sbin` | 필수 시스템 명령 |
| `srv` | 이 시스템이 제공하는 서비스 데이터 |
| `tmp` | 임시 파일 |
| `usr` | 두 번째로 큰 계층 |
| `var` | 가변 데이터 |

`/home`, `/root`, `/lib<qual>`은 해당 서브시스템이 있으면 두는 선택 항목이다. FHS는 응용 프로그램이 `/` 아래에 새 디렉터리를 만들지 못하게 한다. 루트 파티션은 부팅하고 복구할 만큼만 작게 유지해야 하고, `/usr`, `/opt`, `/var`는 다른 파티션에 있어도 되도록 설계돼 있다.

## 이 컨테이너에서 루트 디렉터리를 직접 열어 봤다

이 글을 쓰는 컨테이너의 `/`를 그대로 찍어 봤다.

```bash
$ ls -la /
total 24
drwxr-xr-x   12    0    0  240 Dec 30 07:44 .
drwxr-xr-x   12    0    0  240 Dec 30 07:44 ..
drwxr-xr-x.   2    0    0 6541 Jan  1  2026 bin
drwxr-xr-x    4    0    0  300 Dec 30 07:44 dev
drwxr-xr-x    4    0    0  100 Dec 30 07:44 etc
drwxr-xr-x.   1    0    0   96 Jan  1  2026 lib
drwxr-xr-x.   2    0    0   59 Jan  1  2026 lib64
drwxr-xr-x    3    0    0   60 Dec 30 07:44 opt
dr-xr-xr-x  105    0    0    0 Dec 30 07:44 proc
drwxrwxrwt    2    0    0   40 Dec 30 07:44 tmp
drwxr-xr-x.   1    0    0   92 Jan  1  2026 usr
drwx------.  49 1000 1000 4096 Dec 30 07:10 workspace
```

FHS가 요구하는 열네 개 중 여기 보이는 건 `bin`, `dev`, `etc`, `lib`, `opt`, `tmp`, `usr` 일곱 개다. `/proc`도 있지만 이건 필수 열네 개에 들지 않고 리눅스 부록에서 다루는 가상 파일시스템이다. 없는 쪽에서 `/var`, `/srv`, `/run`, `/sys`를 물어보면 이렇다.

```bash
$ ls -ld /var /srv /run /sys
ls: cannot access '/var': No such file or directory
ls: cannot access '/srv': No such file or directory
ls: cannot access '/run': No such file or directory
ls: cannot access '/sys': No such file or directory
```

`/sbin`, `/boot`, `/media`, `/mnt`도 없고 선택 항목인 `/home`, `/root`, `/lib32`도 없다. 데비안 13 사용자 공간을 얹었지만 루트를 최소로 줄인 샌드박스라 FHS가 요구하는 디렉터리 대부분을 덜어 냈다. `/etc`에는 `pickle`, `resolv.conf`, `ssl` 세 항목뿐이고, `/var`가 없으니 `/var/lib/dpkg`도 없다. `dpkg -S /usr/bin/ls`는 "no path found matching pattern"만 돌려준다. 실제 데비안이라면 `ls`가 coreutils 패키지에서 왔다는 답이 나올 자리다.

마운트 상태는 `df -T`로 봤다.

```bash
$ df -T / /usr /proc /sys /dev /run /tmp
df: /sys: No such file or directory
df: /run: No such file or directory
Filesystem     Type    1K-blocks  Used Available Use% Mounted on
tmpfs          tmpfs        1024     4      1020   1% /
overlay        overlay   1992552   964   1870348   1% /usr
proc           proc            0     0         0    - /proc
tmpfs          tmpfs        1024     0      1024   0% /dev
tmpfs          tmpfs      131072     0    131072   0% /tmp
```

`/`는 1,024K짜리 tmpfs에 4K를 쓰고 있고, `/tmp`는 128M, `/dev`는 1M짜리 tmpfs다. `/usr`은 overlay로 1,992,552K 중 964K로 잡히는데 `du -sh /usr`는 982M가 나온다. 이미지가 여러 겹으로 쌓여 사용량 계산이 일반 디스크와 다르게 보이는 것이다.

```bash
$ findmnt -no TARGET,FSTYPE,SOURCE /usr
/usr overlay overlay[/usr]
$ findmnt -no TARGET,FSTYPE,SOURCE /proc
/proc proc proc
```

사용자 데이터가 사는 곳은 `/home`이 아니라 ext4 디스크(`/dev/vdd2`)를 붙인 700 권한 `/workspace`다. 보통 리눅스의 `/home` 자리를 여기서는 `/workspace`가 대신한다.

## /etc는 설정 파일만 두는 자리다

FHS는 `/etc`를 호스트별 시스템 설정이라고 부른다. 설정 파일은 프로그램의 동작을 제어하는 로컬 파일이고, 정적이어야 하며 실행 파일이면 안 된다. `/etc` 아래에 바이너리를 둘 수 없다는 요구사항도 있다. 보통 서버의 `/etc`에는 계정 정보 `/etc/passwd`와 `/etc/group`, 비밀번호 해시 `/etc/shadow`, 호스트 이름표 `/etc/hosts`, 부팅 때 마운트할 `/etc/fstab`, SSH 서버 설정 `/etc/ssh/sshd_config`, 로컬 서비스 유닛 `/etc/systemd/system`이 산다. 데스크톱에는 X 윈도 시스템 설정을 두는 `/etc/X11`이 선택 항목으로 있다. 이 샌드박스의 `/etc`는 초라하다.

```bash
$ ls /etc
pickle
resolv.conf
ssl
$ cat /usr/lib/os-release
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
NAME="Debian GNU/Linux"
VERSION_ID="13"
```

`/etc/os-release`는 없고 패키지가 제공하는 `/usr/lib/os-release`만 남아 있다. 데비안은 배포판 이름표를 `/usr/lib/os-release`에 두고 `/etc/os-release`를 거기로 이어 두는데, 이 샌드박스에서는 그 링크가 잘렸다. 2강에서 적었듯 컨테이너는 호스트 커널을 빌리기 때문에 `/usr/lib/os-release`는 Debian 13인데 `/proc/version`에는 우분투 gcc로 빌드된 커널이라고 적혀 있다.

`/etc`에서 사고가 나는 이유는 대개 권한과 소유자다. `/etc`는 root 소유 755이고 내 계정은 uid 1000이다. `chmod -R 777 /etc`처럼 편하려고 권한을 열면 SSH 개인 키 권한 검사가 실패해 접속이 막히고, `sudoers`가 느슨해져 권한 상승 통로가 열린다. 설정을 바꾸기 전에 복사본을 남기고 `/etc` 전체를 git으로 관리해 두면 되돌리기 쉽다.

## /var는 시간이 지나며 변하는 데이터가 가는 곳이다

`/var`는 variable의 줄임말이다. FHS는 여기에 스풀, 관리·로깅 데이터, 일시적이고 임시적인 파일처럼 변하는 데이터를 둔다. `/var`은 `/usr`을 읽기 전용으로 마운트할 수 있게 하려고 만든 계층이라, 운영 중에 쓰이는 것은 전부 여기로 온다. FHS가 요구하는 이름은 `cache`, `lib`, `local`, `lock`, `log`, `opt`, `run`, `spool`, `tmp` 아홉 개다.

| 경로 | 들어 있는 것 |
| --- | --- |
| `/var/log` | 시스템과 서비스 로그. FHS는 `messages`, `wtmp`, `lastlog`를 예로 든다 |
| `/var/lib` | 패키지 DB(`/var/lib/dpkg`), apt 상태, 데이터베이스처럼 상태가 남는 것 |
| `/var/cache` | 다시 만들 수 있는 캐시. `/var/cache/apt`가 대표적이다 |
| `/var/spool` | 처리 대기열. 인쇄 작업, 메일 큐 같은 것 |
| `/var/tmp` | 재부팅 뒤에도 남는 임시 파일 |
| `/var/run` | 예전 자리. 지금은 `/run`으로 가는 심볼릭 링크로 두는 게 허용된다 |

이 샌드박스에는 `/var`가 아예 없어서 로그도 패키지 DB도 없다. 서버처럼 로그를 쌓고 패키지를 관리하는 상태가 아니다.

서버에서 `/var`가 사고의 중심이 되는 건 거의 늘 용량이다. 로그와 캐시는 아무도 지우지 않으면 계속 커진다. 디스크가 100%가 되면 서비스가 새 파일을 못 만들고, `/tmp`에 임시 파일을 못 써서 응용 프로그램이 멈추고, `/var`에 PID 파일을 못 써서 서비스가 시작하지 못한다. `du -xh --max-depth=1 /var | sort -h | tail`로 큰 폴더부터 찾고, `journalctl --disk-usage`와 `journalctl --vacuum-size=200M`처럼 도구가 제공하는 비우는 명령을 쓰는 편이 안전하다. 실행 중인 서비스가 열어 둔 로그 파일을 그냥 `rm`하면 파일 핸들이 남아 디스크 공간이 바로 돌아오지 않는다. 이럴 때는 `truncate -s 0`으로 비우거나 서비스를 재시작한다. 데스크톱에서는 `/var`를 신경 쓸 일이 적고, 사용자 앱 캐시는 보통 `/home/<사용자>/.cache`로 나간다.

## /usr는 프로그램 본진이고 /bin은 그 별칭이다

`/usr`은 FHS에서 두 번째로 큰 계층이다. 공유 가능하고 읽기 전용이며, 호스트별이거나 시간에 따라 변하는 정보는 다른 곳에 둔다. FHS가 요구하는 이름은 `bin`, `lib`, `local`, `sbin`, `share` 다섯 개이고, `include`, `libexec`, `src`, `lib<qual>`은 선택 항목이다.

```bash
$ ls /usr
bin
games
include
lib
lib64
libexec
local
sbin
share
src
$ ls /usr/bin | wc -l
348
$ du -sh /usr
982M	/usr
```

`/usr/bin`에는 명령이 348개 있고, `/usr/share`에는 패키지 문서와 쉘 자동완성, 아키텍처와 무관한 데이터가 들어간다. 화면 없는 컨테이너인데도 X11 폴더가 남아 있는 것은 2강에서 본 것처럼 클라이언트 라이브러리가 패키지에 딸려 있기 때문이다. `/usr/local`은 FHS가 설치 직후 비어 있어야 한다고 한 자리인데, 여기에는 기본 뼈대 디렉터리만 있다. `/lib/modules`와 `/usr/lib/modules`는 둘 다 없다. 컨테이너가 호스트 커널을 나눠 쓰기 때문이다.

`bin`과 `usr/bin`의 관계는 따로 짚을 만하다. 예전 리눅스는 `/bin`, `/sbin`, `/lib`, `/lib64`를 `/usr` 아래의 같은 이름과 따로 두었다. 빠르고 작은 디스크에 필수 도구를 얹어 느린 `/usr` 파티션을 마운트하려는 이유였다. 지금은 initramfs가 부팅 초반에 `/usr`까지 마운트하니 그 이유가 사라졌고, 페도라 같은 배포판은 usr-merge를 끝내고 `/bin → /usr/bin`, `/sbin → /usr/sbin`, `/lib → /usr/lib`, `/lib64 → /usr/lib64` 심볼릭 링크를 둔다. 스크립트가 어느 경로를 부르든 같은 파일을 실행하게 하려는 것이다.

```bash
$ ls -ld /bin /sbin /lib /lib64 2>&1
ls: cannot access '/sbin': No such file or directory
drwxr-xr-x. 2 0 0 6541 Jan  1  2026 /bin
drwxr-xr-x. 1 0 0   96 Jan  1  2026 /lib
drwxr-xr-x. 2 0 0   59 Jan  1  2026 /lib64
```

`/sbin`은 없지만 `/bin`과 `/lib`, `/lib64`은 있는 이 샌드박스는 그 병합을 심볼릭 링크 대신 마운트로 해 둔 모양이다.

```bash
$ readlink /bin /sbin /lib /lib64; echo rc=$?
rc=1
$ stat -c '%i %n' /bin/ls /usr/bin/ls /lib /usr/lib /lib64 /usr/lib64
31934995 /bin/ls
31934995 /usr/bin/ls
14 /lib
14 /usr/lib
13 /lib64
13 /usr/lib64
```

`readlink` 출력이 비었다. `/bin`은 링크가 아니라 디렉터리라는 말이다. 그런데 inode를 보면 `/bin/ls`도 `/usr/bin/ls`도 31934995다. `/lib`과 `/usr/lib`, `/lib64`와 `/usr/lib64`도 각각 14와 13으로 같다. `findmnt`는 `/bin`이 `/usr/bin` 자리에 overlay를 겹쳐 올린 것이라고 보여 준다. 앱 하나가 두 이름으로 불릴 뿐, 실행되는 파일은 하나다. `ls /bin | wc -l`과 `ls /usr/bin | wc -l`이 둘 다 348인 까닭이 여기 있다.

`/usr`을 직접 고치면 패키지 업데이트나 재설치 때 덮어써진다. 직접 설치할 일이 있으면 `/usr/local`이나 `$HOME/.local`을 쓴다.

## /opt와 /srv는 패키지와 서비스에 따로 이름을 붙이는 자리

`/opt`는 추가 응용 소프트웨어 패키지를 설치하는 자리다. FHS는 패키지가 `/opt/<package>` 아래에 정적 파일을 두게 하고, 변하는 데이터는 `/var/opt`, 호스트별 설정은 `/etc/opt`로 보낸다. 이 샌드박스의 `/opt`에는 `pickle-cli` 하나가 들어 있다. `/usr/bin`의 348개 명령과 섞이지 않고 자기 폴더에서 관리되는 추가 패키지의 예다. 데스크톱에서는 상용 소프트웨어가 `/opt/google/chrome`처럼 자기 이름으로 폴더를 만드는 경우가 흔하다.

`/srv`는 이 시스템이 제공하는 서비스의 데이터를 두는 곳이다. FHS는 웹이나 FTP, rsync처럼 읽기·쓰기 데이터와 스크립트를 한 트리에 모아 둘 자리로 `/srv`를 들고, 데이터 구조를 밖에 드러내지 않는 서비스라면 `/var/lib`에 두라고 한다. 이 샌드박스에는 `/srv`가 없다. 서버에서는 `/srv/www`처럼 사이트 데이터를 두거나 배포판 패키지가 정해 둔 `/var/www`를 쓰기도 하는데, `/var/www`는 FHS가 정한 이름이 아니라 패키지가 정한 기본값이다. `/usr/local`은 관리자가 직접 설치한 소프트웨어 자리이고, `/opt`는 배포판이나 벤더가 자기 패키지를 통째로 얹는 자리라 주인이 다르다.

## /proc과 /sys는 디스크에 없는 커널의 파일이다

리눅스 커널 문서는 `/proc`을 "실행 중인 리눅스 시스템에 대한 정보를 제공하는 의사(pseudo) 파일시스템"이라고 소개하고, FHS도 리눅스 부록에서 프로세스와 시스템 정보를 다루는 사실상의 표준 방법이라고 적는다. `/sys`는 FHS가 요구하는 열네 개에 들지 않고, 커널 문서가 커널 데이터 구조와 속성, 서로의 연결을 사용자 공간에 내보내는 RAM 기반 파일시스템이라고 설명한다.

말보다 `stat /proc/meminfo`를 보는 게 빠르다.

```bash
$ stat /proc/meminfo
  File: /proc/meminfo
  Size: 0         	Blocks: 0          IO Block: 1024   regular empty file
Device: 0,41	Inode: 4026531896  Links: 1
Access: (0444/-r--r--r--)  Uid: (    0/ UNKNOWN)   Gid: (    0/ UNKNOWN)
Access: 2026-12-30 07:44:49.856678791 +0900
Modify: 2026-12-30 07:44:49.856678791 +0900
Change: 2026-12-30 07:44:49.856678791 +0900
 Birth: -
```

크기도 블록도 0이고 파일 종류는 "regular empty file"인데, 읽으면 내용이 나온다. 커널이 읽는 순간에 만들어 주기 때문이다.

```bash
$ stat -c '%s' /proc/version; wc -c < /proc/version; wc -l /proc/meminfo
0
177
54 /proc/meminfo
$ head -4 /proc/meminfo
MemTotal:        4023792 kB
MemFree:         3002612 kB
MemAvailable:    3008464 kB
Buffers:           40836 kB
$ cat /proc/version
Linux version 6.12.123-guest-1.2 (runner@runnervmdxvd2) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP Sun Dec 20 14:58:58 UTC 2026
```

`/proc/version`의 `stat` 크기는 0이지만 `wc -c`는 177바이트다. `/proc/meminfo`는 0바이트로 잡히는데 54줄이 들어 있다. 그래서 `du -sh /proc`도 0이고 `df -T /proc`은 Used가 0에 사용률이 `-`로 나온다. 백업할 것도, 지워서 용량을 확보할 것도 없다.

`/proc` 아래 숫자 디렉터리는 실행 중인 프로세스의 PID마다 하나씩 생긴다. 안의 `status`와 `cmdline`, `fd`를 읽으면 그 프로세스가 어떤 명령으로 떴고 무엇을 열었는지 보인다. `head -3 /proc/self/status`는 `Name: head`처럼 자기 이름을 찍고, `ps`와 `top`, 데스크톱 시스템 모니터도 이 `/proc`을 읽는다. `/proc/sys` 아래에는 커널 매개변수가 파일 이름으로 걸려 있어서 `cat /proc/sys/kernel/osrelease`가 `6.12.123-guest-1.2`를 돌려준다. root로 쓰면 커널 동작이 바로 바뀌고 재부팅에 초기화되니, 영구값은 `/etc/sysctl.d`에 적는다. `/proc`이나 `/sys`에 `rm`이나 `chmod`를 해도 용량은 줄지 않고 커널 인터페이스만 건드리게 된다. 이 샌드박스는 `/proc`을 `hidepid=invisible` 옵션으로 마운트해 다른 프로세스 정보를 가려 두었다.

`/sys`는 이 샌드박스에 마운트돼 있지 않아 직접 찍지 못했다. 보통 리눅스라면 `/sys/class`에서 장치 분류를, `/sys/kernel/osrelease`에서 커널 버전을, `/sys/class/net/<인터페이스>`에서 네트워크 장치 상태를 읽는다.

## /dev와 /tmp와 /run은 켜져 있는 동안의 자리다

`/dev`는 장치 파일을 두는 곳이다. FHS는 특수 파일 또는 장치 파일이 있는 위치라고 짧게 적는다.

```bash
$ ls /dev
fd
full
null
ptmx
pts
random
shm
stderr
stdin
stdout
tty
urandom
zero
```

`/dev/null`은 `crw-rw-rw-`에 주 번호 1, 부 번호 3짜리 character special file이고, `/dev/zero`는 1, 5, `/dev/tty`는 5, 0이다. `/dev/ptmx`는 `pts/ptmx`를 가리키는 심볼릭 링크다. `/dev/pts`는 devpts 파일시스템, `/dev/shm`은 64M짜리 tmpfs다. 보통 리눅스에서는 커널이 `devtmpfs`로 장치 파일을 만들고 udev가 이름을 관리한다. 디스크에 저장된 파일이 아니라서 `stat` 크기는 보통 0이고, 장치 노드를 지우거나 바꾸면 장치를 못 쓰게 된다.

`/tmp`는 임시 파일을 두는 자리다. FHS는 프로그램이 `/tmp`의 파일이 다음 호출에도 남는다고 가정하면 안 된다고 못 박고 부팅 때 지우기를 권장한다. 이 샌드박스의 `/tmp`는 `drwxrwxrwt` 권한 1777에 tmpfs 128M으로 잡혀 있다. 누구나 쓸 수 있지만 남의 파일은 지울 수 없게 sticky bit가 붙은 것이다. `/var/tmp`는 반대로 재부팅 사이에 남아야 하는 임시 파일을 두는 곳이고, 부팅 때 지우면 안 된다.

`/run`은 부팅 이후 지금까지의 시스템 상태를 담는 자리다. FHS는 부팅 과정에서 내용을 반드시 비워야 한다고 적는다. PID 파일은 원래 `/etc`에 있다가 `/run`으로 옮겨졌고 `/run/crond.pid`처럼 `<프로그램>.pid`를 쓴다. 옛 이름 `/var/run`은 `/run`을 가리키는 심볼릭 링크로 두는 게 허용된다. 이 샌드박스에는 `/run`이 없어 데몬이 PID 파일을 쓸 자리도 없다. 데스크톱에서는 사용자 세션마다 `/run/user/<UID>`가 열리고, 응용 프로그램은 소켓과 임시 파일을 XDG 규격에 따라 그곳에 둔다.

## 데스크톱과 헤드리스 서버는 같은 지도를 다르게 쓴다

우분투나 리눅스 민트 데스크톱을 켜면 사용자는 거의 `/home/<사용자>` 안에서 산다. 반면 SSH로만 들어가는 서버에는 `/home`에 사람이 거의 없고, 일하는 자리는 `/etc`, `/var`, `/srv`로 옮겨 간다.

데스크톱에서 `/home/<사용자>` 아래 설정은 XDG Base Directory 규격을 따른다. `XDG_CONFIG_HOME`을 비워 두면 기본값 `$HOME/.config`, `XDG_DATA_HOME`은 `$HOME/.local/share`, `XDG_STATE_HOME`은 `$HOME/.local/state`, `XDG_CACHE_HOME`은 `$HOME/.cache`다. 직접 설치한 프로그램은 `$HOME/.local/bin`에 두고, 시스템 기본값은 `/etc/xdg`와 `/usr/share`에서 읽는다. `XDG_RUNTIME_DIR`은 로그인한 사용자만 읽고 쓸 수 있는 0700 권한이어야 한다고 규격에 적혀 있다. 앱 설정은 `~/.config`, 앱 데이터는 `~/.local/share`, 캐시는 `~/.cache`에 쌓이고, 테마와 아이콘, 글꼴 같은 공용 자산은 `/usr/share`, 창 서버 설정은 `/etc/X11`을 본다.

헤드리스 서버는 다르다. 서비스 설정은 `/etc/nginx`, `/etc/ssh/sshd_config`처럼 `/etc` 아래에 모이고, 로그는 `/var/log`, 서비스 데이터는 `/srv`나 `/var/lib`, 패키지 상태는 `/var/lib/dpkg`나 `/var/lib/apt`에 있다. root의 홈 `/root`은 다른 사용자와 공유하지 않는 자리다. 서버에서는 X11 파일을 볼 일이 없고, `/usr`은 읽기 전용으로 둔다.

| 구분 | 데스크톱과 헤드리스 서버 |
| --- | --- |
| 설정 | `~/.config` ↔ 서버는 거의 없음, `/etc` |
| 앱 데이터 | `~/.local/share` ↔ `/var/lib` |
| 로그 | `journalctl` ↔ `/var/log` |
| 서비스 | 없음 ↔ `/srv`·`/var/lib` |
| 화면 | `/etc/X11`·`~/.config` ↔ 없음 |

## 건드리면 안 되는 자리와 사고 복구 체크포인트

디렉터리 이름을 외우는 것보다 어디를 손대면 안 되는지 아는 게 먼저다. FHS 트리에서 사고가 나는 자리는 대개 같은 곳이다.

| 만진 자리 | 벌어지는 일과 되돌리기 |
| --- | --- |
| `/usr`, `/lib` 삭제 | 동적 로더가 사라져 `ls`도 못 쓴다. 복구 모드에서 재설치 |
| `/etc` 권한 열기 | SSH 키·sudoers가 노출된다. `/etc` 백업에서 복원 |
| `passwd`, `shadow` 삭제 | 로그인이 막힌다. 복구 모드에서 백업 복원 |
| `/var/log` 삭제 | 로그만 사라진다. `mkdir /var/log` 뒤 서비스 재시작 |
| `/var/lib/dpkg` 손상 | apt가 패키지를 못 관리한다. 백업 복원, 재설치 |
| `/tmp`·`/run`에 저장 | 재부팅에 사라진다. `/var/lib`·`/srv`로 옮긴다 |
| `/proc/sys` 변경 | 커널 동작이 바뀐다. `sysctl -w`, 영구값은 `/etc/sysctl.d` |

복구 순서는 이렇게 잡는다. `df -T`로 찬 파일시스템을 보고 `df -i`로 inode를 확인한 뒤, `du -xh --max-depth=1 /var | sort -h | tail`로 큰 폴더를 찾는다. 지우기 전에 `lsof`나 `fuser`로 실행 중인 서비스가 그 파일을 잡고 있는지 본다. `/etc`를 고칠 때는 원본을 `.bak`으로 남기거나 git에 커밋해 두고, 부팅이 안 되는 사고는 복구 모드나 라이브 USB에서 `chroot`로 들어가 되돌린다. 패키지 파일이 바뀌었는지 궁금하면 `dpkg -V`로 검사하고, 망친 패키지는 `apt install --reinstall <패키지>`로 다시 얹는다. `rm -rf /`나 `rm -rf /usr`를 root로 실행하면 되돌릴 수 없는 상태가 되니 연습 삼아서도 치지 말자.

## 오늘 컨테이너에서 직접 확인해 보기

새 터미널이나 컨테이너에서 아래 명령을 그대로 쳐 보면 이 글의 값을 한 번에 재현할 수 있다.

```bash
ls -la /
ls -ld /var /srv /run /sys 2>&1
df -T / /usr /proc /dev /tmp
stat /proc/meminfo
stat -c '%s %F %n' /proc/meminfo /proc/version /dev/null /tmp
wc -c < /proc/version
head -4 /proc/meminfo
readlink /bin /lib /lib64
stat -c '%i %n' /bin/ls /usr/bin/ls
ls /etc /usr /opt /dev
du -sh /proc /usr
```

확인할 지점은 세 가지다. `stat /proc/meminfo`의 크기가 0인데 `head -4`로 내용이 나오는지, `stat -c '%i'`가 `/bin/ls`와 `/usr/bin/ls`에 같은 번호를 찍는지, `df -T`가 `/proc`의 사용률을 `-`로 내놓는지다. 데스크톱에서 같은 명령을 돌리면 `/home`과 `/run`이 보이고 `/sys`가 마운트돼 있을 것이다.

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> 리눅스 디렉토리 구조는 다 외워야 하나요?</strong></summary>

외울 필요는 없다. `/etc`는 설정, `/var`는 변하는 데이터, `/usr`는 프로그램, `/home`은 사용자, `/proc`·`/sys`·`/dev`는 가상 파일시스템이라는 큰 갈래만 기억하면 된다. 나머지 하위 경로는 `man hier`와 FHS 문서에서 찾는다.

</details>

<details markdown="1">
<summary><strong>Q> /bin과 /usr/bin은 뭐가 다른가요?</strong></summary>

FHS 3.0은 `/bin`을 부팅과 복구에 필요한 필수 명령 자리로 둔다. 최근 배포판은 usr-merge로 `/bin`을 `/usr/bin` 심볼릭 링크로 바꿔 둘을 같은 곳으로 만든다. 이 컨테이너는 심볼릭 링크 대신 같은 overlay를 겹쳐 inode가 같았다. 어느 쪽이든 `/bin/ls`와 `/usr/bin/ls`는 같은 파일이다.

</details>

<details markdown="1">
<summary><strong>Q> /proc는 용량이 0이라는데 왜 내용이 읽히나요?</strong></summary>

`/proc`은 디스크에 저장된 파일이 아니라 커널이 읽는 순간 메모리에서 만들어 주는 가상 파일시스템이기 때문이다. `stat` 크기가 0이고 `df` 사용량도 0이지만 `cat /proc/meminfo`는 현재 메모리 상태를 그대로 찍어 준다. 백업하거나 지워서 공간을 확보할 대상이 아니다.

</details>

<details markdown="1">
<summary><strong>Q> /tmp와 /var/tmp는 어떻게 다른가요?</strong></summary>

`/tmp`는 부팅 때 비우기를 권장하는 임시 자리이고, `/var/tmp`는 재부팅 뒤에도 남아야 하는 임시 파일을 두는 곳이다. 둘 다 영구 저장소는 아니다. 남겨야 할 데이터라면 `/var/lib`나 `/srv`, 사용자 데이터라면 `/home`에 둔다.

</details>

## 오늘 다룬 경로와 출처

이 글은 [Linux 카테고리](/categories/linux/) 시리즈의 세 번째 편이다. 1강 [리눅스 명령어가 처음인 사람이 먼저 익히는 파일 위치와 권한](/2026/12/28/linux-basic-01-file-location-permissions/)에서 `/` 트리와 `ls -l`, `chmod`를 다뤘고, 2강 [리눅스 서버에 화면이 없는 이유, GUI 없이 도는 계층 구조와 리눅스 종류가 많은 까닭](/2026/12/29/linux-basic-02-gui-cli-kernel-distro/)에서 헤드리스 컨테이너와 계층 구조를 봤다. 다음 `linux` 4강은 패키지 관리자다.

2026-12-30 기준으로 확인했다. 공식 문서는 [FHS 3.0 freedesktop.org 판](https://specifications.freedesktop.org/fhs/latest/index.html), [FHS 3.0 원문](https://refspecs.linuxfoundation.org/FHS_3.0/fhs/index.html), [FHS 3.0 배포 페이지](https://refspecs.linuxfoundation.org/fhs.shtml), [systemd의 usr 병합 근거](https://systemd.io/THE_CASE_FOR_THE_USR_MERGE), [리눅스 커널 /proc 문서](https://www.kernel.org/doc/html/latest/filesystems/proc.html), [sysfs 문서](https://www.kernel.org/doc/html/latest/filesystems/sysfs.html), [XDG 베이스 디렉터리 규격](https://specifications.freedesktop.org/basedir-spec/latest/), [UAPI.9 Linux File System Hierarchy](https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/), [hier(7) 매뉴얼](https://man7.org/linux/man-pages/man7/hier.7.html)을 참고했다.
