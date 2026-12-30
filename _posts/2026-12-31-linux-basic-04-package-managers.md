---
layout: post
title: "리눅스 패키지 관리자, apt 명령어와 dpkg deb부터 rpm dnf pacman apk까지"
description: "리눅스 패키지 관리자는 저장소 목록과 서명을 확인하고 의존성까지 맞춰 설치한 뒤 기록을 남긴다. 데비안·우분투의 apt와 dpkg, 페도라·RHEL의 dnf와 rpm, 아치의 pacman, 알파인의 apk, 그리고 snap·flatpak·AppImage를 비교했다. 2026-12-31 Debian 13 컨테이너에서 .deb 두 개를 직접 빌드해 의존성 실패와 복구, dpkg -V 변조 탐지, Debian trixie InRelease 140,420바이트의 서명 구조까지 실행한 출력으로 확인했다."
date: 2026-12-31 09:30:00 +0900
category: linux
tags: [linux, apt, dpkg, package, rpm, basic]
level: basic
image: "/assets/images/posts/2026-12-31-linux-basic-04-package-managers-thumbnail.jpg"
---

리눅스 패키지 관리자는 프로그램을 하나씩 손으로 풀지 않는다. 저장소 목록을 받아 서명과 해시를 확인하고, 의존성까지 계산해 설치한 다음 어느 파일이 어디로 갔는지 DB에 남긴다. 데비안과 우분투는 `.deb`에 dpkg·apt, 페도라와 RHEL 계열은 `.rpm`에 rpm·dnf, 아치는 pacman, 알파인은 apk를 쓴다. 2026-12-31 이 컨테이너에서 의존성이 걸린 `.deb` 두 개를 직접 빌드해 설치가 막혔다 풀리는 과정을 찍어 보겠다.

> **핵심 정리** · 패키지 관리자는 저장소 목록 검증, 의존성 해결, 다운로드와 해시 확인, 설치 기록을 맡는다. dpkg와 rpm은 파일을 풀고 DB에 적는 일만 하고 의존성은 계산하지 않는다. apt와 dnf가 의존성을 풀어 이들을 부른다. 여기서 `appdemo`가 `libdemo (>= 1.1)`을 요구하게 해 보니 `dpkg -i`는 exit 1로 멈추며 상태를 `iU`로 남겼고, `libdemo 1.1`을 깐 뒤 `dpkg --configure -a`를 돌려 `ii`가 됐다. Debian trixie의 `InRelease`는 140,420바이트짜리 PGP 서명 문서였고 그 안에 `Packages.xz`의 SHA-256 해시가 들어 있었다.

## 수업 목표

- 저장소 목록 검증, 의존성 해결, 다운로드와 해시 확인, 설치 기록이라는 네 가지 일을 나눠 본다.
- dpkg·rpm과 apt·dnf가 어디서 갈리는지 본다.
- 데비안, 레드햇, 아치, 알파인의 형식과 도구를 비교한다.
- `.deb`를 빌드해 `iU`에서 `ii`로 돌아오는 과정과 `dpkg -V`를 재현한다.
- snap, flatpak, AppImage와 저장소 서명 사슬을 짚는다.

이 글의 명령은 모두 2026-12-31 컨테이너에서 돌렸다. 커널 6.12.123-guest-1.2에 Debian 13(trixie), dpkg 1.22.22(amd64), apt 3.0.4(amd64)이고 `id -u`는 1000이다. 다만 이 이미지에는 `/var/lib/dpkg`와 `/etc/apt`가 없다. dpkg 바이너리는 있어도 관리 DB가 빈 상태다.

## 패키지 관리자는 저장소, 의존성, 설치, 기록을 맡는다

`apt install`이나 `dnf install`은 명령 하나로 끝나 보이지만, 속을 열면 단계가 넷이다. 저장소 인덱스를 받아 서명과 해시를 검증하고, 요구 패키지와 버전 제약을 풀어 설치 순서를 정하고, 내려받은 파일을 디스크에 풀고, 어느 패키지가 무슨 파일을 깔았는지 DB에 적는다.

어디까지 한 프로그램이 맡느냐에 따라 도구가 갈린다. 데비안의 `dpkg`와 RPM 계열의 `rpm`은 파일 풀기와 DB 기록까지만 한다. 다른 패키지를 알아서 받아 주지 않는다. 그래서 요구 패키지가 없으면 `dpkg -i`나 `rpm -i`는 풀기만 하고 설정을 못 끝낸다. `apt`와 `dnf`가 목록을 받고 의존성을 푼 다음 `dpkg`나 `rpm`을 부른다. 아치의 `pacman`과 알파인의 `apk`는 목록 관리부터 설치까지 한 실행 파일에 넣었고, 대신 동기화 DB와 로컬 DB를 따로 둔 구조는 같다.

저장소에서 제일 먼저 받는 건 패키지가 아니라 목록이다. 패키지 이름, 버전, 의존 관계, 파일 크기, `.deb`나 `.rpm`의 해시가 목록에 적혀 있다. 이 목록이 서명과 함께 갱신돼야 그 안의 해시로 내려받은 파일을 검증할 수 있다. `apt update`나 `dnf makecache`가 설치가 아니라 목록 갱신인 이유이고, 서명이 안 맞으면 설치 단계로 넘어가지 못한다.

## 배포판마다 패키지 형식과 도구가 다르다

![패키지 관리자 네 갈래와 저장소 서명 검증 사슬](/assets/images/posts/2026-12-31-linux-basic-04-package-managers.png)

리눅스라도 배포판이 정한 패키지 형식과 도구가 다르고, 한 배포판 안에서도 낮은 단계와 높은 단계를 나눠 둔다.

| 계열 | 형식과 도구 |
| --- | --- |
| 데비안, 우분투, 리눅스 민트 | `.deb` · 낮은 단계 `dpkg`, 높은 단계 `apt` |
| 페도라, RHEL, Rocky, AlmaLinux | `.rpm` · 낮은 단계 `rpm`, 높은 단계 `dnf`(페도라는 `dnf5`) |
| 아치, 엔데버OS, Manjaro | `.pkg.tar.zst` · `pacman` |
| 알파인 | `.apk` · `apk-tools`의 `apk` |
| 데스크톱 앱 유통 | `snap`, `flatpak`, `AppImage` |

데비안 계열은 우분투와 리눅스 민트까지 `.deb`를 쓴다. 우분투는 데비안 Testing에서 갈라져 나와 6개월마다 새 버전을 낸다. 페도라에서 출발한 RHEL, Rocky Linux, AlmaLinux는 `.rpm`과 dnf를 쓰고, 아치는 롤링 릴리스라 저장소가 계속 바뀌므로 항상 전체 업그레이드를 하는 규칙을 둔다. 알파인은 musl libc와 BusyBox를 쓰는 초경량 배포판이고 Docker 이미지의 기본 리눅스로 자주 쓰이며, 패키지 관리자도 그만큼 작은 apk다.

맨 아래 줄의 snap, flatpak, AppImage는 패키지 형식이 아니다. 저장소 밖에서 데스크톱 앱을 배포하거나 격리해 실행하려고 만든 유통 방식이고, `.deb`이나 `.rpm`을 대신하지 않는다.

## apt와 dpkg는 도구가 아니라 두 단계다

apt가 설치 상태를 읽는 곳은 dpkg와 같다. `apt-config dump`를 찍어 보면 `Dir::State::status`가 `/var/lib/dpkg/status`를 가리키고, 목록을 쌓는 `/var/lib/apt/lists`와 `.deb` 캐시 `/var/cache/apt/archives`도 보인다.

```bash
$ apt --version
apt 3.0.4 (amd64)
$ apt-config dump | grep -E '^(Dir::State|Dir::Cache|Dir::Etc)(::(lists|archives|status|sourcelist|sourceparts))? '
Dir::State "var/lib/apt";
Dir::State::lists "lists/";
Dir::State::status "/var/lib/dpkg/status";
Dir::Cache "var/cache/apt";
Dir::Cache::archives "archives/";
Dir::Etc "etc/apt";
Dir::Etc::sourcelist "sources.list";
Dir::Etc::sourceparts "sources.list.d";
```

apt 명령은 이름이 비슷해 헷갈리는데 하는 일이 다르다. `apt update`는 저장소 목록만 새로 받고 설치된 패키지는 건드리지 않는다. `apt upgrade`는 설치된 패키지를 올리되 기존 패키지를 지우는 일은 하지 않고, 그러면 안 풀리는 패키지는 보류된다. 이걸 지우면서 전체를 올리는 게 `apt full-upgrade`다.

| 명령 | 하는 일 |
| --- | --- |
| `apt update` | 저장소 목록만 새로 받는다. 설치된 패키지는 그대로다 |
| `apt upgrade` | 설치된 패키지를 올린다. 기존 패키지는 지우지 않는다 |
| `apt full-upgrade` | 필요하면 기존 패키지를 지우며 전체를 올린다 |
| `apt install` | 패키지나 로컬 `.deb`를 의존성까지 챙겨 설치한다 |
| `apt remove` | 패키지를 지운다. 설정 파일은 남긴다 |
| `apt purge` | 패키지와 설정 파일을 함께 지운다 |
| `apt autoremove` | 더 이상 필요 없는 의존성 패키지를 지운다 |
| `apt-mark hold` | 패키지 버전을 고정해 업그레이드를 막는다 |

apt는 사람이 대화형으로 쓰라고 만든 도구다. 셸 스크립트나 Dockerfile에서는 출력 형식이 안정적인 `apt-get`을 쓰라고 매뉴얼이 적는다. 컨테이너 이미지를 만들 때는 `apt-get update && apt-get install -y --no-install-recommends <패키지> && rm -rf /var/lib/apt/lists/*`처럼 한 레이어에 묶어 쓰는 게 보통이고, 목록을 남기면 이미지가 그만큼 커진다.

저장소 주소는 데비안 전통 방식이면 `/etc/apt/sources.list`에 `deb http://... trixie main`처럼 한 줄로 쓴다. 우분투 24.04 LTS부터 기본인 deb822 형식은 `/etc/apt/sources.list.d/` 아래 `.sources` 파일에 `Types: deb`, `URIs:`, `Suites:`, `Components:`를 나눠 적는다. 제3자 저장소는 키를 `/etc/apt/keyrings/`에 두고 `Signed-By=`로 그 저장소에만 묶는 게 요즘 권장 방식이다. 예전의 `apt-key`는 데비안 13(trixie)에서 제거됐다.

## .deb를 직접 빌드해서 dpkg로 설치해 봤다

격리 루트 `/workspace/work/whio-1231/pkglab/root` 안에서만 설치했다. 아래에서 `D`는 `dpkg --root=$R --admindir=$R/var/lib/dpkg --force-not-root --force-script-chrootless`를 줄인 것이다. 실제 데비안이나 우분투라면 `sudo dpkg -i`와 같다.

라이브러리 역할을 할 `libdemo 1.0-1`부터 만들었다. `DEBIAN/control`에 이름, 버전, 아키텍처, 설명을 적고 `DEBIAN/md5sums`에 파일 해시를 넣은 뒤 `dpkg-deb --build`로 묶는다.

```bash
$ cat libdemo_1.0-1_all/DEBIAN/control
Package: libdemo
Version: 1.0-1
Architecture: all
Maintainer: Lab <lab@example.invalid>
Section: libs
Priority: optional
Description: demo library for dpkg lab

$ cat libdemo_1.0-1_all/DEBIAN/md5sums
2542b79651fab56d0ebfff75a0fdf7be  usr/share/libdemo/version.txt

$ dpkg-deb --root-owner-group --build libdemo_1.0-1_all libdemo_1.0-1_all.deb
dpkg-deb: building package 'libdemo' in 'libdemo_1.0-1_all.deb'.
```

`.deb`을 열어 보면 컨트롤 아카이브와 데이터 아카이브가 따로 들어 있다. `dpkg-deb --info`는 컨트롤 영역의 크기와 필드를 보여 주고, `--ctrl-tarfile`과 `--fsys-tarfile`은 두 아카이브의 내용을 목록만 뽑아 보여 준다.

```bash
$ dpkg-deb --info libdemo_1.0-1_all.deb
 new Debian package, version 2.0.
 size 844 bytes: control archive=400 bytes.
     160 bytes,     7 lines      control
      64 bytes,     1 lines      md5sums
 Package: libdemo
 Version: 1.0-1
 Architecture: all
 ...

$ dpkg-deb --ctrl-tarfile libdemo_1.0-1_all.deb | tar -tf -
./
./control
./md5sums

$ dpkg-deb --fsys-tarfile libdemo_1.0-1_all.deb | tar -tf -
./
./usr/
./usr/share/
./usr/share/libdemo/
./usr/share/libdemo/version.txt

$ head -c 8 libdemo_1.0-1_all.deb | od -An -tx1
 21 3c 61 72 63 68 3e 0a
```

첫 8바이트 `21 3c 61 72 63 68 3e 0a`는 ASCII로 `!<arch>`다. `.deb`가 `ar` 아카이브 안에 `debian-binary`, `control.tar.*`, `data.tar.*`를 담은 구조라는 말이다. 이 컨테이너에는 `ar` 명령이 없어서 `dpkg-deb` 옵션으로 확인했다. `.deb` 파일 자체에는 전자 서명이 없다. 저장소 목록에 적힌 해시로 검증하는 구조라, 인터넷에서 받은 `.deb`를 `dpkg -i`로 바로 깔면 그 검증을 건너뛰게 된다.

그다음이 `appdemo 2.0-1`인데, `control`에 `Depends: libdemo (>= 1.1)`를 넣어 두었다. 이걸 먼저 깔아 보는 게 실험의 핵심이다.

```text
Package: appdemo
Version: 2.0-1
Architecture: all
Depends: libdemo (>= 1.1)
```

```bash
$ $D -i appdemo_2.0-1_all.deb; echo "exit=$?"
Selecting previously unselected package appdemo.
Unpacking appdemo (2.0-1) ...
dpkg: dependency problems prevent configuration of appdemo:
 appdemo depends on libdemo (>= 1.1); however:
  Package libdemo is not installed.

dpkg: error processing package appdemo (--install):
 dependency problems - leaving unconfigured
Errors were encountered while processing:
 appdemo
exit=1
```

dpkg는 파일을 푸는 데까지는 성공했지만 의존성이 없어 설정 단계를 못 끝냈다. 이 상태에서 `/var/lib/dpkg/status`에는 `Status: install ok unpacked`가 적히고 `dpkg -l`의 앞 두 글자는 `iU`가 된다. 조건을 채우려고 `libdemo 1.0-1`을 깔고 `dpkg --configure -a`를 돌려도 `>= 1.1`이 아니라서 다시 막힌다.

```bash
$ $D -l | tail -1
iU  appdemo        2.0-1        all          demo app for dpkg lab

$ $D -i libdemo_1.0-1_all.deb && $D --configure -a; echo "exit=$?"
Setting up libdemo (1.0-1) ...
dpkg: dependency problems prevent configuration of appdemo:
 appdemo depends on libdemo (>= 1.1); however:
  Version of libdemo on system is 1.0-1.

dpkg: error processing package appdemo (--configure):
 dependency problems - leaving unconfigured
exit=1

$ $D -i libdemo_1.1-1_all.deb && $D --configure -a; echo "exit=$?"
Unpacking libdemo (1.1-1) over (1.0-1) ...
Setting up libdemo (1.1-1) ...
Setting up appdemo (2.0-1) ...
exit=0

$ $D -l | tail -2
ii  appdemo        2.0-1        all          demo app for dpkg lab
ii  libdemo        1.1-1        all          demo library for dpkg lab
```

`libdemo 1.1-1`을 1.0-1 위에 덮어 설치하는 줄은 `Unpacking libdemo (1.1-1) over (1.0-1)`이다. 이 과정은 `/var/log/dpkg.log`에 `install`, `status half-installed`, `status unpacked`, `configure`, `status installed`, `upgrade` 같은 상태 전이로 시간과 함께 남는다. DB가 깨졌을 때 어디서 멈췄는지 읽는 줄이다.

```bash
$ tail -4 $R/var/log/dpkg.log
2026-12-31 07:43:29 upgrade libdemo:all 1.0-1 1.1-1
2026-12-31 07:43:29 status unpacked libdemo:all 1.1-1
2026-12-31 07:43:29 status half-configured libdemo:all 1.1-1
2026-12-31 07:43:29 status installed libdemo:all 1.1-1

$ ls $R/var/lib/dpkg/info
appdemo.list
appdemo.md5sums
format
libdemo.list
libdemo.md5sums
```

`dpkg -l` 맨 앞 두 글자가 다음에 할 일을 알려 준다. 첫 글자는 원하는 상태(`i` 설치, `r` 제거, `p` 완전 제거), 두 번째는 현재 상태다. 자주 보는 조합만 골랐다.

| 앞 두 글자 | 상태와 다음에 할 일 |
| --- | --- |
| `ii` | 설치와 설정이 끝났다. 그대로 둔다 |
| `iU` | 풀었지만 설정하지 못했다. 의존 패키지를 설치한 뒤 `dpkg --configure -a` |
| `iF` 또는 `iH` | 설정 실패 또는 설정 도중 중단. `dpkg --configure -a` 뒤 로그 확인 |
| `rc` | 패키지는 지웠고 설정 파일만 남았다. `apt purge <패키지>` |
| `pn` | 패키지가 설치된 적 없거나 완전히 지워졌다 |

`dpkg -r`과 `dpkg -P`는 설정 파일을 남기느냐 마느냐에서 갈린다. `/etc/confdemo.conf`를 `conffiles`로 등록한 `confdemo` 패키지로 확인했다. `-r`로 지우면 패키지는 사라져도 파일은 남고 상태가 `rc`가 된다. `-P`로 한 번 더 지우면 파일까지 사라진다.

```bash
$ $D -i confdemo_1.0-1_all.deb
$ echo "mode=edited" > $R/etc/confdemo.conf
$ $D -r confdemo
Removing confdemo (1.0-1) ...
$ $D -l confdemo | tail -1
rc  confdemo       1.0-1        all          demo conffile package
$ ls $R/etc/confdemo.conf
$R/etc/confdemo.conf
$ $D -P confdemo
Purging configuration files for confdemo (1.0-1) ...
$ $D -l confdemo
dpkg-query: no packages found matching confdemo
```

`dpkg -V`는 설치된 파일의 해시를 DB에 적힌 값과 대조한다. 설치 직후에는 아무 출력 없이 exit 0이고, `/usr/share/libdemo/version.txt`를 바꿔 놓으면 아래처럼 차이를 찍는다. 출력은 rpm 검증 형식을 빌려온 9글자이고 여기서 다섯 번째 글자 `5`가 해시 불일치다. 매뉴얼은 이 검사를 무결성 확인일 뿐 보안 검증으로 쓰지 말라고 못 박는다.

```bash
$ $D -V libdemo; echo "exit=$?"
exit=0

$ echo tampered > $R/usr/share/libdemo/version.txt
$ $D -V libdemo
??5??????   /usr/share/libdemo/version.txt
```

버전 비교도 문자열이 아니라 알고리즘이 따로 있다. `1.10`이 `1.2`보다 큰 것도, 물결표가 붙은 `1.0~rc1`이 정식 `1.0`보다 앞서는 것도 이 규칙 덕분이다. 콜론 앞의 에포크(`2:1.0`)는 뒤 버전이 작아도 우선한다.

```bash
$ dpkg --compare-versions 1.10 gt 1.2 && echo yes
yes
$ dpkg --compare-versions 1.0~rc1 lt 1.0 && echo yes
yes
$ dpkg --compare-versions 2:1.0 gt 1:9.0 && echo yes
yes
```

깨진 `.deb`은 dpkg가 설치 전에 거부한다. 앞 500바이트만 잘라 만든 파일은 `dpkg-deb`가 `unexpected end of file`로 실패하고, 텍스트 파일을 `.deb`인 척 넘기면 `is not a Debian format archive`가 나온다. 둘 다 exit 1이고 DB에는 아무것도 남지 않았다.

## rpm과 dnf도 낮은 단계와 높은 단계가 나뉜다

RPM 계열은 `.rpm`을 다루는 `rpm`과 저장소·의존성을 맡는 `dnf`로 나뉜다. `rpm` 매뉴얼은 `-i`를 "업그레이드 상황을 고려하지 않고 새 패키지를 설치하는 특별한 용법"으로 보고 보통은 `-U`를 쓰라고 적는다. 의존성은 확인만 하고 다른 패키지를 받아 오지 않는다. 확인까지 끄는 옵션이 `--nodeps`라서 시스템이 깨진 뒤가 아니면 쓸 일이 없다.

`rpm`은 조회와 검증에 자주 쓴다. `rpm -q bash`로 버전을, `-qi`로 설명과 빌드 날짜를, `-ql`로 설치한 파일 목록을, `-qf /usr/bin/bash`로 파일 소유자를, `-qa`로 전체 목록을 본다. `rpm -V bash`는 설치된 파일이 패키지 원래 해시와 맞는지 검사하고 `rpm -K`는 패키지의 GPG 서명을 확인한다. 풀기 전에 내용을 보려면 `rpm -qlp file.rpm`, `rpm -qip file.rpm`처럼 `p`를 붙인다.

RPM의 설치 기록은 rpmdb에 쌓인다. 전통적인 자리는 `/var/lib/rpm`이었고, 페도라 36부터 `/usr/lib/sysimage/rpm`으로 옮겨 `/var/lib/rpm`은 심볼릭 링크가 됐다. 요즘 rpmdb는 `rpmdb.sqlite` 하나로 관리된다. 스냅샷 롤백을 하려고 시스템 상태를 담은 DB를 `/usr` 아래로 모은 결과다.

`dnf`는 rpm을 부르기 전에 저장소 목록을 받고 의존성을 푼다. 설정은 `/etc/dnf/dnf.conf`, 저장소 정의는 `/etc/yum.repos.d/`의 `.repo` 파일, 캐시는 `/var/cache/dnf`에 둔다. `install`, `remove`, `upgrade`, `search`, `info`, `provides`, `history`, `autoremove`, `clean`, `check` 같은 명령이 있고, `dnf history undo 12`처럼 지난 트랜잭션을 되돌릴 수 있다. `dnf install ./app.rpm`은 로컬 rpm을 받으면서 저장소의 의존성까지 채운다. 충돌을 풀려면 기존 패키지를 지워야 할 때는 `--allowerasing`을 붙인다.

페도라의 기본 도구는 DNF5로 넘어가고 있다. fedora 위키 변경 제안에 41을 기준으로 DNF5를 기본으로 삼는 내용이 있고, dnf5 문서도 dnf5 명령 체계를 안내한다. RHEL, Rocky Linux, AlmaLinux는 예전처럼 dnf 명령을 쓰고, yum 명령은 dnf로 이어지는 별칭으로 남아 있다.

## 아치의 pacman은 굴러가는 배포판의 규칙을 따른다

아치의 `pacman`은 libalpm 위에서 돌고, 저장소의 동기화 DB와 내 컴퓨터의 로컬 DB를 따로 둔다. 동기화 DB는 `/var/lib/pacman/sync`에 저장소마다 gzip tar 아카이브로 있고 패키지 설명·의존성·해시가 들어 있다. 로컬 DB는 `/var/lib/pacman/local/` 아래 패키지-버전 디렉터리로 있고 `files` 파일에 설치 파일 목록이 적힌다. 내려받은 패키지는 `/var/cache/pacman/pkg/`에 쌓이고 저장소는 `/etc/pacman.conf`와 `/etc/pacman.d/mirrorlist`로 정한다.

명령은 앞에 붙는 기호로 역할이 갈린다. `-S` 설치, `-Syu` 목록 갱신과 전체 업그레이드, `-R` 제거, `-Rns` 의존성과 설정 파일까지 제거, `-Q` 설치된 패키지 조회, `-Qo /usr/bin/bash` 파일 소유자 확인, `-Qs` 설치된 패키지 검색, `-Ss` 저장소 검색, `-Sc` 캐시 비우기다.

아치가 다른 배포판과 갈리는 지점은 부분 업그레이드를 금지한다는 점이다. 아치 위키의 시스템 유지보수 문서는 "절대 `pacman -Sy`를 단독으로 쓰지 말고 항상 `pacman -Syu`를 쓰라"고 적고, `pacman -Sy package_name`도 `-Syu package_name` 대신 쓰지 말라고 경고한다. 저장소의 공유 라이브러리 버전이 올라간 상태에서 목록만 새로 받아 특정 패키지만 설치하면, 이미 깔린 다른 프로그램이 예전 라이브러리를 찾다 `cannot open shared object file`로 멈춘다. 이때는 라이브 USB로 부팅해 `pacman -Syu`를 끝내거나 `/var/cache/pacman/pkg/`에 남은 이전 패키지로 되돌린다.

공식 저장소에 없는 패키지는 AUR(Arch User Repository)에 `PKGBUILD`라는 빌드 설명서로 올라온다. AUR은 완성된 바이너리 창고가 아니라 사용자가 올린 `PKGBUILD` 모음이다. 직접 `git clone`으로 받아 내용을 읽고 `makepkg -si`로 빌드해야 한다. `yay`나 `paru` 같은 도우미는 편의 도구일 뿐 공식 도구가 아니다. `PKGBUILD`는 그냥 빌드 스크립트라 읽지 않고 실행하면 내 컴퓨터에서 그대로 돈다. 패키지 서명은 `/etc/pacman.conf`의 `SigLevel`과 `pacman-key`로 관리한다.

## 알파인의 apk는 작은 컨테이너를 위해 설계됐다

알파인의 패키지 관리자는 `apk-tools`에 들어 있는 `apk`다. 저장소는 `/etc/apk/repositories`에 한 줄씩 적고 `main`, `community`, `testing` 세 갈래가 있다. 안정 릴리스에는 `main`과 `community`가 있고 `testing`은 엣지에서만 쓴다. 내가 직접 설치한 패키지 목록은 `/etc/apk/world`에 적히며, 이 파일을 손으로 고친 뒤 `apk add`를 인자 없이 실행해 상태를 맞추는 방식도 된다.

`apk add`로 설치하고 `apk del`로 지운다. 지울 때 그 패키지 때문에 딸려온 의존성 가운데 더 이상 안 쓰는 것까지 자동으로 치워 주는 게 기본이다. `apk search`는 저장소를, `apk info`는 패키지 정보를 검색하고, `apk update`는 인덱스를 다시 받는다. 다만 캐시가 4시간마다 무효화될 때 자동으로 갱신되니 매번 부를 필요는 없다. `apk upgrade`는 사실상 `apk update` 뒤에 설치된 패키지를 모두 올리는 두 단계를 한 번에 한다.

설정 파일을 다루는 태도도 특징적이다. apk는 내가 고친 `/etc` 아래 파일을 발견하면 새 버전을 `파일명.apk-new`로 놓고 보존한다. `update-conf`로 차이를 비교해 합치거나 버린다. 데비안 conffile 프롬프트처럼 물어보지 않고 나중에 처리하라고 미뤄 두는 쪽이다. Dockerfile에서는 `apk add --no-cache <패키지>`처럼 캐시를 남기지 않는 옵션을 붙여 쓴다.

## snap, flatpak, AppImage는 저장소 밖의 유통 방식이다

이 셋은 패키지 형식이 아니라 앱을 담아 배포하고 실행하는 방식이다. 데스크톱에서 배포판 저장소에 없는 최신 앱을 쓰거나 앱끼리, 앱과 시스템 사이를 격리하고 싶을 때 쓴다.

snap은 Canonical이 만든 스토어 생태계다. 스냅은 읽기 전용 squashfs 이미지로 `/var/lib/snapd/snaps`에 받고 `/var/lib/snapd/snap/<이름>`에 마운트된다. 이 마운트를 systemd mount 유닛으로 관리하는 `snapd` 데몬이 늘 떠 있어야 한다. 격리 수준은 `strict`, `classic`, `devmode` 셋이다. 대부분은 `strict`로 AppArmor, seccomp, namespaces를 써서 파일·네트워크·장치 접근을 최소로 막고, 필요한 권한은 interface로 연결한다. `classic`은 전통 패키지처럼 시스템을 그대로 쓰는 대신 스토어 심사와 `--classic` 옵션이 필요하다. `devmode`는 개발용이라 경고만 남긴다. `snap info --verbose <이름>`의 `confinement:` 줄이나 `snap list`의 Notes 열에서 확인한다. snapd는 우분투와 대부분의 우분투 맛보기, KDE Neon, Manjaro 등에 기본 설치되지만 리눅스 민트처럼 일부러 빼는 배포판도 있다.

flatpak은 배포판과 무관한 데스크톱 앱 전용 프레임워크다. 앱은 `org.gnome.Calculator`처럼 세 부분짜리 역순 도메인 ID를 갖고 `org.freedesktop.Platform`, `org.gnome.Platform` 같은 런타임을 공유한다. 저장소는 `flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo`처럼 `.flatpakrepo` 파일로 추가하는데 이 파일에 저장소 주소와 GPG 키가 함께 들어 있다. 설치된 앱과 런타임은 `/var/lib/flatpak`이나 `~/.local/share/flatpak`에 OSTree 저장소로 놓인다. 앱은 샌드박스에서 돌고 파일·네트워크 접근은 `--filesystem=` 권한과 포털로 통제된다.

AppImage는 "앱 하나가 파일 하나"를 밀어붙인 형식이다. 필요한 라이브러리를 대부분 안에 넣은 단일 실행 파일이고 설치가 없다. `chmod +x my.AppImage` 후 `./my.AppImage`로 실행한다. 대신 시스템 FUSE가 필요하고 배포판마다 라이브러리와 커널 차이로 실행이 거부될 수 있다. 자동 업데이트는 앱이 따로 구현하지 않는 한 없고, 샌드박스도 기본으로 걸리지 않는다.

| 방식 | 핵심과 주의점 |
| --- | --- |
| snap | squashfs 이미지와 `snapd` 데몬. strict 격리와 자동 갱신. 데몬이 없으면 실행 불가 |
| flatpak | 런타임을 공유하는 샌드박스 앱. Flathub를 흔히 쓰고 권한을 따로 부여한다 |
| AppImage | 단일 파일, 설치 없음. FUSE 의존, 자동 갱신과 샌드박스 없음 |

## 저장소 서명은 목록에서 패키지까지 사슬로 이어진다

apt가 저장소를 믿는 방법은 서명이다. 데비안 저장소의 `InRelease`를 받아 보면 140,420바이트이고 `-----BEGIN PGP SIGNED MESSAGE-----`로 시작한다. `Suite: stable`, `Version: 13.8`, `Codename: trixie`, `Acquire-By-Hash: yes`가 있고 `SHA256:` 절에 `main/binary-amd64/Packages.xz`의 해시 `be3d7d96…`와 크기 9,679,304가 적혀 있다.

```bash
$ curl -sS -o InRelease https://deb.debian.org/debian/dists/trixie/InRelease
$ wc -c InRelease
140420 InRelease
$ head -8 InRelease
-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA256

Origin: Debian
Label: Debian
Suite: stable
Version: 13.8
Codename: trixie
$ grep 'main/binary-amd64/Packages.xz' InRelease | tail -1
 be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412  9679304 main/binary-amd64/Packages.xz
```

apt는 이 `InRelease`의 PGP 서명을 배포판이 신뢰하도록 지정된 키링(`/usr/share/keyrings/debian-archive-keyring.gpg`)으로 확인한다. 서명이 맞으면 그 안의 해시로 받은 `Packages.xz`를 검증해 목록으로 푼다. 목록에는 패키지마다 `.deb` 크기와 SHA-256 해시가 적혀 있어서 `.deb`를 받으면 그 해시와 대조한 뒤 설치한다. `Acquire-By-Hash: yes`는 목록 파일을 해시 이름으로도 받게 해서, 목록이 갱신되는 도중에 받아 해시가 어긋나는 사고를 줄인다. 예전에는 `Release`와 `Release.gpg`를 따로 썼는데 지금은 `InRelease` 하나에 본문과 서명을 함께 담는다.

키 관리도 바뀌었다. 제3자 저장소 키는 `/etc/apt/keyrings/`에 두고 `.sources`나 `.list`의 `Signed-By=`로 묶는다. 우분투 문서는 `apt-key`를 권장하지 않는다고 적고, 데비안 위키는 `apt-key`가 데비안 13(trixie)에서 빠졌다고 한다. RPM은 패키지 GPG 서명을 `rpm -K`나 `gpgcheck=1`로 확인하고, pacman은 `SigLevel`과 `pacman-key`, apk는 `/etc/apk/keys`의 공개 키를 쓴다.

저장소 서명은 이 저장소 관리자가 목록과 패키지를 승인했다는 뜻이지, 패키지에 악성 코드가 없다는 뜻이 아니다. 제3자 저장소를 추가해 그 키를 신뢰하면 그 관리자가 넣은 패키지도 내 시스템에 들어온다. 출처가 분명한 저장소만 추가하고, 키는 저장소별로 묶어 두는 게 낫다.

## 막혔을 때 보는 증상별 복구표

패키지 관리자에서 자주 만나는 실패는 의존성보다 잠금 파일과 중단된 트랜잭션이다. 화면에 뜬 메시지로 바로 할 일을 고를 수 있게 묶었다.

| 화면에 뜨는 증상 | 원인과 복구 |
| --- | --- |
| apt 잠금 오류 | "Could not get lock /var/lib/dpkg/lock-frontend"가 뜬다. 다른 apt나 dpkg, unattended-upgrades가 도는 중이니 ps aux로 확인하고 끝날 때까지 기다린다. 잠금 파일을 지우기 전에 fuser로 잡은 프로세스가 없는지 본다 |
| 의존성 설정 실패 | "dependency problems prevent configuration"이 나온다. 의존 패키지가 없다는 뜻이니 apt --fix-broken install을 돌리거나 부족한 패키지를 설치한 뒤 dpkg --configure -a를 돌린다 |
| iU나 iF 상태 | dpkg -l에서 본다. 풀렸지만 설정이 끝나지 않았다. dpkg --configure -a 뒤에도 안 되면 /var/log/dpkg.log와 /var/lib/dpkg/status를 본다 |
| rc 상태 | dpkg -l에서 본다. 패키지는 지웠고 설정만 남았다. apt purge로 치운다 |
| kept back 패키지 | apt upgrade가 의존성 때문에 업그레이드를 보류했다. apt list --upgradable와 apt full-upgrade -s로 미리 보고 결정한다 |
| NO_PUBKEY 오류 | 저장소 키가 없거나 서명이 맞지 않는다. 키를 /etc/apt/keyrings/에 넣고 Signed-By=로 연결한다. 출처를 모르는 저장소라면 지운다 |
| 공유 라이브러리 오류 | 아치에서 cannot open shared object file 메시지가 뜬다. 부분 업그레이드로 라이브러리가 어긋났으니 pacman -Syu로 전체 업그레이드를 끝내거나 캐시의 이전 패키지로 되돌린다 |
| snapd 실패 | systemctl status snapd로 데몬 상태를 보고, snap list와 snap connections로 마운트와 권한 연결을 확인한다 |

잠금 파일을 지우는 건 복구가 아니다. 실행 중인 프로세스가 중복 설치를 막으려고 잡아 둔 표지라서, 프로세스가 살아 있는데 파일만 지우면 두 설치가 같은 DB를 동시에 쓰며 `status` 파일이 어긋난다. `ps aux | grep -E 'apt|dpkg|unattended'`와 `fuser`로 누가 잡고 있는지 먼저 본다. 정말 멈춘 프로세스라면 그걸부터 치우고, 재부팅됐다면 `sudo dpkg --configure -a`와 `sudo apt --fix-broken install`로 이어 붙인다.

## 터미널, 데스크톱, 컨테이너에서 쓰임이 다르다

서버와 헤드리스 컨테이너에는 소프트웨어 센터가 없다. SSH나 TTY에서 `apt`, `dnf`, `pacman`, `apk`를 직접 친다. 이런 환경에서 패키지 관리자는 설치 도구보다 보안 업데이트 도구에 가깝다. 우분투 서버의 `unattended-upgrades`, RHEL 계열의 `dnf-automatic`이 정기적으로 보안 패키지를 깔아 주고, 관리자는 `apt list --upgradable`나 `dnf updateinfo`로 바뀌는 내용을 본다.

데스크톱에서는 같은 도구를 CLI로 쓰지 않고 GUI 소프트웨어 센터로 감싸 쓴다. 우분투는 소프트웨어 센터에서 snap과 deb를 함께 다루고, 리눅스 민트는 deb 중심에 Flatpak을 더하며 snap을 기본으로 쓰지 않는다. GNOME 소프트웨어와 KDE Discover는 Flatpak 앱을 주로 보여 준다. 저장소 앱과 Flatpak 앱이 같은 프로그램의 다른 버전으로 공존할 수 있으니 어느 쪽에서 설치했는지 확인하는 습관이 필요하다.

컨테이너 안에서 패키지 관리자는 빌드 도구가 된다. Ubuntu나 Debian 기반 Dockerfile은 `apt-get`을, Alpine 기반은 `apk`를 쓴다. 목록 갱신과 설치를 한 `RUN` 레이어에 묶고 캐시를 지워야 이미지가 가볍다. 돌아가는 컨테이너에 설치한 패키지는 이미지에 남지 않는다. Dockerfile을 고쳐 다시 빌드해야 하는 이유다. 임베디드 쪽은 알파인의 apk나 Ubuntu Core의 snap처럼 읽기 전용 시스템에서 업데이트를 트랜잭션으로 처리한다.

## 오늘 실습을 그대로 따라 하기

일반 데비안이나 우분투에서 아래 순서로 치면 이 글의 `.deb` 실험을 그대로 재현할 수 있다. 격리 루트에서 해 보려면 `sudo dpkg --root=/tmp/root --admindir=/tmp/root/var/lib/dpkg --force-not-root ...`처럼 옵션을 붙인다.

```bash
mkdir -p demo/DEBIAN demo/usr/share/demo
cat > demo/DEBIAN/control <<'EOF'
Package: demo
Version: 1.0-1
Architecture: all
Maintainer: Lab <lab@example.invalid>
Description: demo package
EOF
echo hello > demo/usr/share/demo/hello.txt
dpkg-deb --root-owner-group --build demo demo_1.0-1_all.deb
dpkg-deb --info demo_1.0-1_all.deb
dpkg-deb -x demo_1.0-1_all.deb ./extract
sudo apt install ./demo_1.0-1_all.deb
dpkg -l demo
dpkg -L demo
dpkg -V demo
dpkg --compare-versions 1.10 gt 1.2 && echo "1.10이 1.2보다 크다"
```

세 가지를 보면 된다. `dpkg-deb --info`가 control과 data 아카이브를 따로 보여 주는지, `apt install ./demo_1.0-1_all.deb`가 의존성까지 챙겨 dpkg를 부르는지, `dpkg -V demo`가 설치 직후 조용히 exit 0으로 끝나는지다. `demo`가 깐 파일 하나를 고치고 `dpkg -V demo`를 다시 돌리면 `??5??????`가 찍힌다.

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> 리눅스 패키지 관리자는 왜 여러 가지인가요?</strong></summary>

배포판마다 형식과 정책이 다르다. 데비안 계열은 `.deb`에 dpkg·apt, 레드햇 계열은 `.rpm`에 rpm·dnf, 아치는 pacman, 알파인은 apk다. 한 배포판 안에도 낮은 단계와 높은 단계가 나뉘고, 데스크톱 앱은 snap, flatpak, AppImage로 따로 배포한다.

</details>

<details markdown="1">
<summary><strong>Q> apt update와 apt upgrade는 어떻게 다른가요?</strong></summary>

`apt update`는 저장소의 패키지 목록만 새로 받는다. 설치된 프로그램은 바뀌지 않는다. `apt upgrade`는 새 목록을 보고 설치된 패키지를 올린다. 기존 패키지를 지워야 풀리는 업그레이드는 보류되는데, 이때가 `apt full-upgrade`다. `update`로 목록을 갱신하고 `upgrade`나 `full-upgrade`로 올리면 된다.

</details>

<details markdown="1">
<summary><strong>Q> dpkg 명령이 의존성 문제로 멈춥니다</strong></summary>

dpkg는 의존성을 계산해 다른 패키지를 받아 오지 않는다. 파일만 풀고 요구 패키지가 없으면 `iU`로 남는다. `sudo apt --fix-broken install`을 돌리거나 `sudo apt install ./파일.deb`로 다시 설치하면 apt가 의존성을 채운다. 이미 풀린 패키지는 의존성이 채워진 뒤 `sudo dpkg --configure -a`로 설정을 끝낸다.

</details>

<details markdown="1">
<summary><strong>Q> snap, flatpak, AppImage는 패키지와 어떻게 다른가요?</strong></summary>

일반 패키지는 배포판 저장소의 라이브러리를 같이 쓰며 시스템에 설치된다. snap은 squashfs 이미지를 snapd 위에서 격리해 돌리고 자동으로 갱신한다. flatpak은 런타임을 공유하는 샌드박스 앱이다. AppImage는 설치 없이 실행하는 단일 파일이지만 자동 갱신과 샌드박스가 기본으로 없다. 셋 다 배포판 저장소 밖에서 앱을 배포하려고 만든 방식이다.

</details>

## 오늘 다룬 도구와 출처

이 글은 [Linux 카테고리](/categories/linux/) 시리즈의 네 번째 편이다. 2강 [리눅스 서버에 화면이 없는 이유, GUI 없이 도는 계층 구조와 리눅스 종류가 많은 까닭](/2026/12/29/linux-basic-02-gui-cli-kernel-distro/)에서 GUI 없는 서버와 배포판의 갈래를 봤고, 3강 [리눅스 디렉토리 구조와 FHS, /etc /var /usr /proc /sys /dev에 실제로 뭐가 들어 있나](/2026/12/30/linux-basic-03-fhs-directory-map/)에서 `/var/lib/dpkg`와 `/var/cache/apt`가 왜 그 자리에 있는지 다뤘다. 다음 `linux` 5강은 프로세스와 systemd, 로그다.

2026-12-31에 확인했다. 외부 출처는 [데비안 정책 매뉴얼 패키지 관계](https://www.debian.org/doc/debian-policy/ch-relationships.html), [dpkg 매뉴얼](https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html), [apt 매뉴얼](https://manpages.debian.org/trixie/apt/apt.8.en.html), [우분투 제3자 저장소 문서](https://documentation.ubuntu.com/server/explanation/software/third-party-repository-usage/), [데비안 SecureApt 위키](https://wiki.debian.org/SecureApt), [데비안 저장소 형식](https://wiki.debian.org/DebianRepository/Format), [DNF 명령 레퍼런스](https://dnf.readthedocs.io/en/latest/command_ref.html), [DNF5 문서](https://dnf5.readthedocs.io/en/latest/), [RPM 매뉴얼](https://rpm-software-management.github.io/rpm/manual/), [페도라 DNF5 전환 제안](https://fedoraproject.org/wiki/Changes/ReplaceDnfWithDnf5), [아치위키 pacman](https://wiki.archlinux.org/title/Pacman), [아치위키 시스템 유지보수](https://wiki.archlinux.org/title/System_maintenance), [아치위키 AUR](https://wiki.archlinux.org/title/Arch_User_Repository), [알파인 apk 안내서](https://docs.alpinelinux.org/user-handbook/0.1a/Working/apk.html), [snap 격리 문서](https://snapcraft.io/docs/explanation/security/snap-confinement/), [Flatpak 소개](https://docs.flatpak.org/en/latest/introduction.html), [AppImage 개념](https://docs.appimage.org/introduction/concepts.html)을 참고했다.
