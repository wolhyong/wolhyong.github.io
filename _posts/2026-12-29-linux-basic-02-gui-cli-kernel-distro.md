---
layout: post
title: "리눅스 서버에 화면이 없는 이유, GUI 없이 도는 계층 구조와 리눅스 종류가 많은 까닭"
description: "리눅스 서버에 화면(GUI)이 없는 이유를 커널, GNU 사용자 공간, 셸과 TTY, 디스플레이 서버(X11·Wayland), 데스크톱 환경의 계층으로 풀어낸다. 2026-12-29 Debian 13 헤드리스 컨테이너에서 tty, DISPLAY, Xorg, /usr/bin의 명령 348개를 직접 확인했고, 같은 커널 위에서 우분투·데비안·민트·칼리·아치·페도라·알파인이 갈리는 기준을 공식 문서로 비교했다."
date: 2026-12-29 09:20:00 +0900
category: linux
tags: [linux, gui, tty, wayland, x11, distro, basic]
level: basic
image: "/assets/images/posts/2026-12-29-linux-basic-02-gui-cli-kernel-distro-thumbnail.jpg"
---

리눅스 서버에 모니터를 꽂지 않아도 되는 이유는 화면을 그리는 일이 운영체제의 심장이 아니라 맨 위에 얹는 선택 층이기 때문이다. 커널과 셸만 있어도 명령을 받고 파일을 다루고 네트워크를 여는 일은 전부 된다. GUI는 그 위에 X11이나 Wayland 디스플레이 서버, 그리고 GNOME이나 KDE 같은 데스크톱 환경을 더 올려야 비로소 생긴다. 같은 커널 하나를 두고 우분투·데비안·민트·칼리·아치·페도라·알파인이 따로 노는 것도 이 계층을 어떤 부품으로 조립하느냐가 다르기 때문이다.

> **핵심 정리** · 리눅스는 하드웨어, 커널, GNU 사용자 공간, 셸과 TTY, 디스플레이 서버, 데스크톱 환경이 층으로 쌓인 시스템이다. 서버와 컨테이너는 위의 두 층을 빼고 돌리고, 이 글의 헤드리스 컨테이너에서도 DISPLAY도 Xorg도 없이 `/usr/bin`의 명령 348개가 그대로 동작했다. 배포판 차이는 커널이 아니라 같은 커널 위에 무엇을 묶고 어떤 패키지 관리자와 릴리스 주기로 관리하느냐에서 나온다.

## 수업 목표

- 화면 없는 리눅스에서 무엇이 계속 도는지 명령으로 확인한다.
- 하드웨어부터 데스크톱 환경까지 여섯 층의 하는 일을 말할 수 있다.
- X11과 Wayland에서 누가 서버이고 누가 클라이언트인지 구분한다.
- 서버와 컨테이너가 GUI를 빼는 이유를 메모리, 보안, 자동화로 설명한다.
- 우분투, 데비안, 민트, 칼리, 아치, 페도라, 알파인이 갈리는 기준을 안다.

명령은 모두 2026-12-29에 커널 6.12.123-guest-1.2, Debian GNU/Linux 13 (trixie) 사용자 공간이 올라간 헤드리스 컨테이너에서 직접 실행했다. bash 5.2.37이고 `/bin/sh`는 dash를 가리킨다.

## 화면이 없어도 리눅스는 명령을 받고 일을 한다

이 컨테이너에 정말 화면이 없는지 확인하는 명령이다. 커널이 무엇인지, 사용자 공간이 어느 배포판인지, 세션이 화면에 붙어 있는지 차례로 보여 준다.

```bash
$ uname -a
Linux workspace 6.12.123-guest-1.2 #1 SMP Sun Dec 20 14:58:58 UTC 2026 x86_64 GNU/Linux
$ cat /proc/version
Linux version 6.12.123-guest-1.2 (runner@runnervmdxvd2) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP Sun Dec 20 14:58:58 UTC 2026
$ head -4 /usr/lib/os-release
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
NAME="Debian GNU/Linux"
VERSION_ID="13"
VERSION="13 (trixie)"
$ tty
not a tty
$ echo "DISPLAY=[$DISPLAY]"
DISPLAY=[]
```

보통 배포판 이름은 `/etc/os-release`에 쓴다. 이 샌드박스에는 그 파일이 없어서 패키지가 같이 넣는 `/usr/lib/os-release`를 읽었다. 화면과 관련된 변수와 실행 파일도 하나씩 확인했다.

```bash
$ echo "WAYLAND_DISPLAY=[$WAYLAND_DISPLAY] XDG_SESSION_TYPE=[$XDG_SESSION_TYPE]"
WAYLAND_DISPLAY=[] XDG_SESSION_TYPE=[]
$ echo $TERM
dumb
$ ls /usr/share/xsessions /usr/share/wayland-sessions
ls: cannot access '/usr/share/xsessions': No such file or directory
ls: cannot access '/usr/share/wayland-sessions': No such file or directory
$ which Xorg Xwayland startx gnome-shell plasmashell systemctl
$
```

`which`는 아무것도 찍지 않았다. X11 서버인 Xorg도, X 응용 프로그램을 Wayland 위에서 돌리는 Xwayland도, 데스크톱 껍데기인 gnome-shell과 plasmashell도, 서비스 관리자 systemctl도 이 환경에는 없다. 그런데도 명령 도구는 멀쩡하다.

```bash
$ ls /usr/bin | wc -l
348
$ ls /usr/bin | grep -E "^(apt|bash|cat|curl|dash|dpkg|ls)$"
apt
bash
cat
curl
dash
dpkg
ls
$ ls -l /bin/sh
lrwxrwxrwx. 1 0 0 4 Feb  4  2025 /bin/sh -> dash
$ ls /lib/modules
ls: cannot access '/lib/modules': No such file or directory
$ ls /dev
fd full null ptmx pts random shm stderr stdin stdout tty urandom zero
$ cat /proc/fb
$
$ cat /proc/self/cgroup
0::/shell
```

`/usr/bin`에는 명령이 348개 있고, 패키지 관리자 apt와 dpkg, 셸 bash와 dash, curl이 모두 들어 있다. 반면 `/dev`에는 `tty`, `ptmx`, `pts`만 보이고 프레임버퍼 `fb0`이나 그래픽 장치 `dri`는 없다. `/proc/fb`도 비어 있다. `/lib/modules`가 없는 이유는 컨테이너가 호스트 커널을 나눠 쓰기 때문이다.

| 확인한 것 | 이 환경의 출력과 뜻 |
| --- | --- |
| `tty` | not a tty, 터미널 장치에 붙지 않은 세션 |
| `$DISPLAY` | 빈 값, X11 화면 서버 주소 없음 |
| `$WAYLAND_DISPLAY` | 빈 값, Wayland 컴포지터 소켓 없음 |
| `$XDG_SESSION_TYPE` | 빈 값, x11도 wayland도 아님 |
| xsessions | 파일 없음, 세션 목록 자체가 없음 |
| Xorg·Xwayland | 출력 없음, 디스플레이 서버 없음 |
| /proc/fb | 빈 값, 프레임버퍼 장치 없음 |
| `/usr/bin` | 348개, 화면 없이도 명령 348개 |

라이브러리 폴더에는 X11과 Wayland 클라이언트 라이브러리가 24개 남아 있다. 화면 서버나 컴포지터가 없어도 응용 프로그램이 화면 서버에 말을 거는 데 쓰는 부품은 설치되어 있는 것이다.

```bash
$ ls /usr/lib/x86_64-linux-gnu | grep -c -E "libX11|libwayland|libxcb"
24
```

서버나 컴포지터가 없으면 아무리 라이브러리가 있어도 그릴 곳이 없다. 유리창을 만드는 도구는 있어도 건물이 없는 셈이다. 실제로 화면에 무언가를 띄우려면 그 프로그램은 `DISPLAY`나 `WAYLAND_DISPLAY`가 가리키는 서버에 연결을 시도하고, 주소가 비어 있으면 거기서 멈춘다.

## 리눅스는 하드웨어부터 화면까지 여섯 겹으로 쌓인다

![리눅스 계층 구조와 화면 없는 컨테이너 실측값](/assets/images/posts/2026-12-29-linux-basic-02-gui-cli-kernel-distro.png)

| 층 | 하는 일 | 화면 없이도 돌아가나 |
| --- | --- | --- |
| 하드웨어 | CPU, 메모리, 디스크, 네트워크 카드 | 있음 |
| 커널 | 프로세스와 메모리 관리, 장치 드라이버, 입력 | 있음 |
| GNU 사용자 공간 | ls, cat 같은 기본 도구, 패키지 관리자, init | 있음 |
| 셸과 TTY | 명령을 읽어 실행, ssh도 pty로 이 층에 붙는다 | 있음 |
| 디스플레이 서버 | X11의 Xorg 또는 Wayland 컴포지터 | 선택 |
| 데스크톱 환경 | GNOME, KDE Plasma, Cinnamon, Xfce와 기본 앱 | 선택 |

데비안 공식 소개의 도입부는 운영체제가 뭔지를 이렇게 풀어 둔다. 컴퓨터를 돌아가게 하는 기본 프로그램과 도구 묶음이고, 그 한가운데가 커널이다. 기본 도구의 상당수는 GNU 프로젝트에서 왔고, 그래서 이름이 GNU/Linux다. 데비안에는 70,000개가 넘는 패키지가 APT와 함께 딸려 온다. 이 소개는 운영체제를 탑에 비유하는데, 바닥이 커널이고 그 위가 기본 도구, 맨 위가 응용 프로그램이라는 그림이다. 그 탑 어디에도 화면은 필수 층으로 끼어 있지 않다.

커널은 하드웨어와 프로세스, 메모리, 디바이스를 다룬다. 그래픽과 관련해서는 화면 장치를 다루는 DRM/KMS와 입력 장치를 다루는 evdev 같은 장치 인터페이스를 제공한다. Wayland 공식 문서도 입력 이벤트가 커널의 evdev 드라이버를 거쳐 올라온다고 설명한다. 커널이 해 주는 일은 여기까지이고, 창을 그리고 배치하는 일은 모두 사용자 공간의 프로그램이 맡는다.

1강에서 다룬 `pwd`, `ls -l`, `chmod`가 모두 GNU 사용자 공간의 프로그램이다. ls, cat, cp 같은 기본 명령, 패키지를 설치하는 apt와 dpkg, 부팅 때 서비스를 켜는 init, 셸도 이 층에 있다. 텍스트만 주고받기 때문에 화면 서버는 필요 없다. 348개 명령이 화면 없이 돌아간 이유가 여기에 있다.

## 커널은 하나, 그 위를 조립하는 방식이 배포판마다 다르다

커널 원본은 kernel.org에 있다. 2026-12-29에 열어 보니 맨 위 최신 라인이 7.4(12월 20일), stable이 7.3.11(12월 23일), longterm은 6.18.71(12월 23일)과 6.12.123(12월 19일)이 나란히 걸려 있었다. 지금 이 컨테이너의 6.12.123-guest-1.2도 이름부터 그 longterm 6.12.123을 닮았다. 커널 내려받는 곳은 한 군데인데 배포판이 수십 개인 건, 커널 위에 무엇을 올리고 기본값을 어떻게 잡느냐를 저마다 다르게 조립하기 때문이다.

커널은 gcc 13.3.0(Ubuntu 13.3.0-6ubuntu2~24.04.1)으로 빌드됐다고 `/proc/version`에 적혀 있는데 사용자 공간은 Debian GNU/Linux 13(trixie)이다. 커널과 사용자 공간이 따로 컴파일되어 합쳐진다는 단서다. 컨테이너가 호스트 커널을 빌려 데비안 이미지만 얹는 것도 그래서 된다.

배포판을 가르는 기준은 크게 넷이다.

| 기준 | 무엇이 갈리나 |
| --- | --- |
| 패키지 관리자 | apt(데비안·우분투), dnf(페도라), pacman(아치), apk(알파인) |
| 릴리스 주기 | 데비안 고정판, 아치 롤링, 우분투 6개월 중간판과 LTS |
| 기본 화면 | 민트 Cinnamon, 페도라 Workstation GNOME, 아치 기본 없음 |
| 쓰임새 | 알파인 컨테이너, 칼리 보안 진단, 우분투 서버 |

패키지 관리자가 다르면 명령이 다르다. 우분투에서 `apt install`로 설치하던 것을 페도라에서는 `dnf install`, 아치에서는 `pacman -S`, 알파인에서는 `apk add`로 한다. 같은 커널을 쓰는데 명령이 안 먹히는 이유가 대개 여기 있다. 커널과 배포판을 구분하지 않아 생기는 혼란이다.

## 셸과 TTY는 화면 없이 사람이 앉는 자리다

화면이 없으면 사람은 어디에 앉나. 그 자리가 셸과 TTY다. 커널 문서 첫 줄은 TTY를 "직렬 장치를 전부 맡는 계층, 의사 터미널(PTY) 같은 가상 장치까지 포함해서"라고 적어 둔다. 모니터와 키보드를 직렬 선으로 묶던 텔레타이프 장치 이름이 지금도 텍스트 입출력 계층 이름으로 남았다. 서버에 모니터가 없어도 시리얼 콘솔을 비상구로 남겨 두는 이유도 이 계층이 있어서다.

이 컨테이너에서 `tty`가 `not a tty`라고 답한 것은 명령이 터미널 장치에 직접 붙지 않고 파이프로 전달됐기 때문이다. 반면 SSH로 서버에 들어가면 원격 접속이 의사 터미널을 하나 열어 주고, 그 안에서 `tty`를 치면 `/dev/pts/0` 같은 이름이 찍힌다. 모니터 없이도 키보드처럼 명령을 받는 창구가 생기는 것이다. 브라우저가 없는 SSH 세션에서 로그인 코드를 묻는 도구 이야기는 [안티그래비티 CLI 설치 후 로그인, SSH와 CI에서 agy가 멈추는 자리](/2026/12/26/antigravity-cli-login-ssh-headless/)에서 다뤘다.

셸은 그 TTY 위에서 명령을 읽고 해석하는 프로그램이다. GNU 프로젝트의 설명을 빌리면 Bash는 "GNU 프로젝트의 셸, Bourne Again SHell"이고, POSIX 셸 표준을 따르는 sh 호환 셸이다. 데비안은 `/bin/sh`를 dash에 연결해 두었고 이 컨테이너도 `/bin/sh -> dash`였다. bash와 dash가 함께 있는 것은 이상한 일이 아니다. 스크립트의 `#!/bin/sh`는 가벼운 dash로, 사람이 직접 치는 대화형 셸은 기능이 많은 bash로 쓰는 것이 데비안의 기본값이다.

터미널 종류를 알려 주는 `TERM` 변수도 이 층의 이야기다. 이 샌드박스에서는 `dumb`이었는데, 화면 제어 기능이 전혀 없는 파이프에 가깝다는 뜻이다. SSH로 붙은 진짜 터미널에서는 보통 `xterm-256color` 같은 값이 찍히고, 그래야 색과 커서 위치를 다룰 수 있다. `SHELL` 변수도 마찬가지라서 지금 내 셸이 무엇인지 확인할 때는 `echo $SHELL`과 `echo $0`을 같이 보는 편이 정확하다.

## X11과 Wayland는 화면을 만지는 일만 떼어낸 층이다

창과 화면 그리기는 커널 밖의 프로그램이 맡는다. 오래 쓰인 것이 X 윈도 시스템이고, X.Org는 X 윈도 시스템의 오픈 소스 구현을 제공한다. X11에서 화면과 키보드, 마우스를 쥔 쪽은 서버다. 창을 띄우려는 응용 프로그램은 클라이언트다. 웹 서버와 반대 방향이라 헷갈리기 쉽다.

Wayland 공식 아키텍처 문서는 입력 이벤트가 거치는 길을 따라간다. X11에서는 커널이 evdev 드라이버로 이벤트를 받아 X 서버에 넘기고, X 서버가 해당 창을 찾아 클라이언트에 보낸다. 클라이언트는 화면을 바꾸려고 다시 X 서버에 그려 달라고 요청한다. X 서버는 요청을 드라이버에 넘기고 바뀐 영역(damage)을 컴포지터에 알리며, 컴포지터가 다시 합성한다. 그 합성마저 X 서버를 거쳐야 하고, 창을 회전하거나 확대한 변환을 X 서버가 알지 못하니 어느 창에 이벤트를 줄지 판단하기 어렵다.

Wayland는 가운데 X 서버를 걷어 낸다. Wayland 공식 문서는 Wayland를 "X11 윈도우 시스템 프로토콜과 아키텍처를 대체하는 것"이라고 소개하고, Wayland 서버를 컴포지터라고 부른다. 컴포지터는 입력 이벤트를 커널에서 받아 자기 장면 그래프로 어느 창에 줄지 고르고, 클라이언트는 미리 정해진 버퍼에 직접 렌더링한 뒤 어느 부분을 다시 그렸는지만 컴포지터에 알린다. 컴포지터가 그 요청을 모아 화면을 합성하고 KMS에 페이지 플립을 요청한다. Xorg처럼 모두가 공유하는 Wayland 서버 하나가 있는 것이 아니라, 데스크톱 환경마다 자기 컴포지터를 들고 나온다는 점도 문서가 강조한다. Wayland 메시지를 XML 프로토콜에서 C 언어 API로 옮겨 주는 `libwayland`는 메시지의 인코딩과 디코딩만 맡고 실제 구현은 각 컴포지터와 툴킷 쪽에 있다.

| 궁금한 점 | X11 | Wayland |
| --- | --- | --- |
| 화면을 가진 쪽 | X 서버(Xorg) | 컴포지터 |
| 앱이 하는 일 | 그려 달라고 요청 | 직접 그려 바뀐 영역만 알림 |
| 창 관리 | 윈도 매니저가 따로 | 컴포지터가 함께 |
| 원격 출력 | 프로토콜에 포함 | 기본에는 없음 |

둘 다 커널 위의 사용자 공간 프로그램이다. 그래서 X 서버가 죽어도 커널과 텍스트 콘솔은 살아 있다. 화면이 얼으면 Ctrl+Alt+F3 같은 가상 터미널로 옮겨 로그인하고 서비스를 고칠 수 있는 것이 이 분리 덕분이다.

## 데스크톱 환경은 디스플레이 서버 위에 얹는 생활용 꾸러미다

디스플레이 서버 위에 올라가는 것이 데스크톱 환경이다. GNOME 공식 소개는 GNOME이 1997년에 시작됐고 약 120개 소프트웨어 모듈을 유지한다고 밝힌다. 그 구성요소는 "시스템 인터페이스, 디스플레이 시스템, 창 관리, 입력 처리, 시스템 설정과 동작"에 기본 앱과 개발 플랫폼을 더한 것이다. KDE Plasma는 KDE 쪽 데스크톱, Cinnamon은 리눅스 민트가 직접 개발하는 데스크톱이며 민트 다운로드 페이지는 Cinnamon 에디션을 가장 인기 있는 판이라고 적는다. Xfce는 기능을 덜어 내고 가볍게 만든 데스크톱이고, MATE는 GNOME 2를 이어가는 고전형이다.

페도라 Workstation 기본 데스크톱은 GNOME이다. Spins에는 Xfce, Cinnamon, MATE, i3, Sway, LXQt 판이 있다. 민트는 Cinnamon, Xfce, MATE 에디션과 데비안 기반 LMDE를 낸다. 칼리 기본 이미지는 Xfce이고 GNOME 이미지도 있다.

아치 공식 소개는 GUI 설정 도구를 제공하지 않는다고 밝힌다. 대부분의 시스템 설정을 셸에서 텍스트 파일을 고쳐 한다고 적어 두었다. 셸이 지금도 리눅스의 기본 설정 도구인 셈이다.

지금 어떤 세션으로 돌고 있는지 궁금하면 데스크톱에서 `echo $XDG_SESSION_TYPE`을 쳐 보면 된다. Xorg 위면 `x11`, Wayland 컴포지터 위면 `wayland`가 찍힌다. 아무 값도 안 나오면 화면 세션이 아니라는 뜻이고, 서버나 컨테이너에서는 그게 정상이다.

## 서버와 컨테이너가 화면을 빼는 이유는 비용과 사고를 줄이기 위해서다

서버와 컨테이너가 GUI를 기본으로 안 넣는 이유는 여럿이다. 디스플레이 서버와 컴포지터, 데스크톱 환경, 테마와 트레이 앱까지 올리면 메모리와 CPU를 먼저 잡아먹고 부팅 때 뜨는 서비스도 늘어난다. 화면 볼 사람이 없는 서버에서는 그 몫이 그냥 낭비다.

보안 면에서도 기본으로 켜 두는 것을 줄이는 편이 유리하다. 패키지와 프로세스가 적으면 점검할 코드와 노출되는 통로가 적어진다. 보안 배포판인 칼리조차 "기본값으로 네트워크 서비스를 꺼 두는 systemd 훅"을 넣는다고 문서에 적어 둔다. 공격 표면을 줄이는 일이 얼마나 기본적인지 보여 주는 예다.

자동화도 크다. 셸은 명령을 받아 실행하고 종료 코드로 성공과 실패를 알려 준다. 사람이 창을 클릭할 필요가 없으니 cron이나 systemd 타이머로 밤마다 백업을 돌리고, 로그를 잘라 내고, 실패하면 실패 코드를 남기는 일을 스크립트 한 줄로 맡길 수 있다. 모니터가 있든 없든 결과와 종료 코드만 남기면 되는 일이다.

원격 관리도 자연스러워진다. 데이터센터나 클라우드의 서버 앞에 앉아 있을 사람이 없으니 관리자는 SSH로 들어가 셸을 쓴다. SSH 접속이 안 되면 시리얼 콘솔로 들어가는 비상구를 남겨 두는데, 이것도 화면 없이 텍스트로만 동작한다. 컨테이너는 더 간다. 알파인 공식 소개는 musl libc와 busybox를 써서 "컨테이너는 8MB를 넘지 않고 디스크 최소 설치도 약 130MB"라고 밝힌다. 이미지가 작으면 배포하고 내려받는 비용이 줄고 시작 속도도 빨라진다. 이 글의 컨테이너도 화면 없는 헤드리스 환경에서 apt, curl, bash를 그대로 썼다.

임베디드 장비는 모니터가 없다. 공유기, 스위치, 산업용 장비에 들어가는 리눅스는 셸과 장치 제어 프로그램이면 충분하다. 알파인 소개에도 얇은 메일 서버 컨테이너나 임베디드 스위치가 예로 나온다.

## 같은 커널 위에 배포판이 많은 까닭은 조립 설명서가 달라서다

| 배포판 | 기반과 패키지 관리자, 기본 화면, 주 용도 |
| --- | --- |
| 우분투 | 데비안 기반, apt, 데스크톱 GNOME, 서버 CLI, 클라우드 |
| 데비안 | 독립, apt, 설치 때 고르는 GNOME, 오래 버티는 서버 |
| 민트 | 우분투 LTS와 데비안, apt, Cinnamon·MATE·Xfce, 데스크톱 |
| 칼리 | 데비안 Testing, apt, Xfce, 허가받은 보안 진단 |
| 아치 | 독립, pacman, 기본 화면 없음, 최신 패키지 |
| 페도라 | 독립, dnf, Workstation GNOME, 서버 CLI |
| 알파인 | 독립, apk와 OpenRC, 기본 화면 없음, 컨테이너 |

표 밖의 이야기도 조금 보자. 데비안은 stable, testing, unstable 세 갈래를 함께 굴린다. 2026-12-29에 공식 배포 페이지를 보면 stable은 13 trixie이고, 13.0이 2025-08-09에 나온 뒤 13.8이 2026-11-21에 배포됐다. testing은 forky, unstable은 sid다. 수명은 5년이고 앞 3년이 전체 지원, 뒤 2년이 장기 지원(LTS)이다. 우분투 서버는 LTS판에 표준 보안 업데이트를 기본 5년 주고 6개월마다 중간판을 내놓는다. 아치는 롤링 릴리스라 새 버전을 다시 깔 필요 없이 계속 올리면 되고, 공식 저장소 밖에 49,000개가 넘는 빌드 스크립트가 든 AUR이 있다. 알파인은 초기화 시스템도 systemd가 아닌 OpenRC다.

우분투는 데비안 기반이고, 민트는 우분투 LTS와 데비안(LMDE) 기반이며 패키지를 약 30,000개 제공한다. 칼리는 공식 문서에 데비안 Testing을 기반으로 한다고 적혀 있고, 보안 감사 도구 수백 개를 얹었다. 데비안이 70,000개가 넘는 패키지를 쌓아 둔 덕에 그 위에 목적별 판을 올리기 쉬웠다. 아치, 페도라, 알파인은 따로 독립 계보를 이룬다.

## 리눅스 종류를 고를 때 화면보다 먼저 보는 것

| 하고 싶은 일 | 먼저 볼 배포판 | 까닭 |
| --- | --- | --- |
| 윈도우에서 갈아타는 데스크톱 | 리눅스 민트 | Cinnamon, MATE, Xfce 세 가지 맛 |
| 클라우드와 서버 | 우분투 서버, 데비안 | 5년 LTS와 안정판, CLI 중심 |
| 최신 소프트웨어, 설치 공부 | 아치, 페도라 | 롤링과 최신 패키지, 아치는 셸에서 직접 조립 |
| 컨테이너와 초소형 장비 | 알파인 | 8MB 컨테이너, apk와 OpenRC |
| 허가받은 보안 진단 | 칼리 | 데비안 Testing 기반의 보안 도구 |

공식 문서가 칼리를 리눅스 입문자나 범용 데스크톱 사용자에게 권하지 않는다. 보안 진단은 본인 소유이거나 서면으로 허가받은 시스템에서만 실습한다. 허가된 대상의 취약점을 점검하는 도구이지 남의 시스템을 들여다보는 도구가 아니다.

## 오늘 컨테이너에서 화면 유무를 직접 확인해 보기

새 터미널이나 컨테이너 안에서 아래 명령을 그대로 쳐 보면 이 글의 값이 한 번에 나온다.

```bash
uname -r
cat /proc/version
tty
echo "DISPLAY=[$DISPLAY] WAYLAND_DISPLAY=[$WAYLAND_DISPLAY] XDG_SESSION_TYPE=[$XDG_SESSION_TYPE]"
ls /usr/share/xsessions 2>&1
which Xorg Xwayland startx 2>&1
ls /usr/bin | wc -l
ls -l /bin/sh
ls /dev
cat /proc/fb
```

`tty`가 `not a tty`인지, `DISPLAY`와 `WAYLAND_DISPLAY`가 비었는지, `xsessions`가 없다고 나오는지, 그래도 `/usr/bin`의 명령 수가 수백 개인지 세어 보면 된다. 데스크톱에서 같은 명령을 쳤을 때 `XDG_SESSION_TYPE`에 `x11`이나 `wayland`가 찍히면 그 순간 화면 세션 위에 앉아 있는 것이다. 컨테이너에서 GUI를 붙이려면 X 서버나 Wayland 컴포지터, 세션 목록 파일, 해당 응용 프로그램을 따로 설치해야 하고, 서버 용도라면 그럴 이유가 거의 없다.

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> GUI가 없으면 리눅스도 아닌 게 아닌가요?</strong></summary>

아니다. 리눅스 커널과 GNU 사용자 공간, 셸은 화면 없이도 완전히 동작한다. 이 글의 헤드리스 컨테이너에서도 apt, dpkg, curl, bash가 그대로 돌았다. 오히려 서버와 컨테이너에서는 GUI를 빼는 쪽이 기본값이다. GUI는 맨 위에 선택으로 얹는 층이다.

</details>

<details markdown="1">
<summary><strong>Q> GUI 없는 서버에 데스크톱을 나중에 설치할 수 있나요?</strong></summary>

설치할 수 있다. 배포판마다 데스크톱 환경 패키지가 따로 있다. 다만 디스플레이 서버와 데스크톱 환경, 기본 앱까지 딸려 와 메모리와 부팅 시간이 늘고 패키지도 불어난다. 화면 관리가 필요 없다면 SSH와 셸로 충분하다.

</details>

<details markdown="1">
<summary><strong>Q> 리눅스 배포판은 왜 이렇게 많나요?</strong></summary>

커널은 하나여도 그 위에 올리는 사용자 공간, 패키지 관리자, 기본 데스크톱, 릴리스 주기, 기본 설정은 얼마든지 다르게 조립된다. 데비안의 70,000개 패키지 위에 우분투와 칼리가 서고, 민트는 우분투 LTS를 다시 감싼다. 하는 일이 다르면 기본값도 달라야 하니 판이 갈린다.

</details>

<details markdown="1">
<summary><strong>Q> 지금 X11인지 Wayland인지 어떻게 확인하나요?</strong></summary>

데스크톱 터미널에서 `echo $XDG_SESSION_TYPE`을 쳐 보면 된다. `x11`이면 Xorg 세션, `wayland`면 컴포지터 세션이다. 값이 비어 있으면 SSH 세션이거나 컨테이너처럼 화면 세션에 앉지 않은 상태다.

</details>

<details markdown="1">
<summary><strong>Q> 칼리 리눅스, 그냥 설치해서 써도 되나요?</strong></summary>

공식 문서부터 일상용 데스크톱으로는 권하지 않는다고 적어 둔다. 데비안 Testing 기반에 보안 진단 도구를 얹은 특수 목적 판이고, 기본으로 켜 두는 서비스도 최소로 줄여 놓았다. 모의해킹이나 보안 점검은 본인 소유이거나 허가받은 환경에서만 하자.

</details>

## 오늘 다룬 층과 용어를 표로 묶으면

| 용어 | 한 줄 설명 |
| --- | --- |
| 커널 | 프로세스, 메모리, 장치 드라이버를 다루는 운영체제의 중심 |
| GNU 사용자 공간 | ls, cat, apt, init 같은 기본 도구 묶음 |
| 셸 | 명령을 읽고 실행하는 프로그램, bash와 dash |
| TTY | 텍스트 입출력을 맡는 커널 계층, SSH는 pty를 연다 |
| 디스플레이 서버 | 화면과 입력을 맡는 사용자 공간 프로그램, Xorg와 Wayland 컴포지터 |
| 데스크톱 환경 | GNOME, KDE Plasma, Cinnamon, Xfce 같은 생활용 꾸러미 |
| 배포판 | 커널 위에 사용자 공간과 패키지 관리자를 묶어 내놓은 판 |

이 글은 [Linux 카테고리](/categories/linux/) 시리즈의 두 번째 편이다. 1강 [리눅스 명령어가 처음인 사람이 먼저 익히는 파일 위치와 권한](/2026/12/28/linux-basic-01-file-location-permissions/)에서 다룬 `pwd`, `ls -l`, `chmod`도 이 글의 GNU 사용자 공간 층에서 돌아가는 명령이다. 로그인 없는 SSH 세션에서 브라우저를 부르지 못해 막히는 이야기는 [안티그래비티 CLI 설치 후 로그인, SSH와 CI에서 agy가 멈추는 자리](/2026/12/26/antigravity-cli-login-ssh-headless/)를 보면 된다.

2026-12-29 기준으로 확인했다. 공식 문서는 [kernel.org](https://www.kernel.org/), [TTY 문서](https://www.kernel.org/doc/html/latest/driver-api/tty/index.html), [Wayland 소개](https://wayland.freedesktop.org/), [Wayland 아키텍처](https://wayland.freedesktop.org/architecture.html), [X.Org](https://www.x.org/wiki/), [GNU Bash](https://www.gnu.org/software/bash/), [데비안 소개](https://www.debian.org/intro/about), [데비안 릴리스](https://www.debian.org/releases/), [우분투 서버](https://ubuntu.com/server), [리눅스 민트 소개](https://linuxmint.com/about.php), [민트 다운로드](https://linuxmint.com/download.php), [칼리란 무엇인가](https://www.kali.org/docs/introduction/what-is-kali-linux/), [칼리의 데비안 관계](https://www.kali.org/docs/policy/kali-linux-relationship-with-debian/), [아치 소개](https://archlinux.org/about/), [페도라](https://fedoraproject.org/), [알파인 소개](https://alpinelinux.org/about/), [GNOME 소개](https://www.gnome.org/about/)를 참고했다.

## 다음 수업

1강 끝에서는 다음 편으로 `cp`, `mv`, `rm`, `find`, `grep` 같은 파일 명령어를 예고했지만, 심화 커리큘럼 순서에 따라 2강은 화면 없는 리눅스와 계층 구조부터 다뤘다. 다음 `linux` 3강은 파일시스템 계층(FHS) 지도다. `/etc`는 설정, `/var`는 변하는 데이터, `/usr`는 프로그램, `/proc`과 `/sys`는 커널이 보여 주는 가짜 파일이라는 식으로 디렉터리마다 무엇이 들어 있고 왜 함부로 지우면 안 되는지 실제 컨테이너 출력으로 살펴본다.
