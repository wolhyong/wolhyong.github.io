---
layout: post
title: "systemctl journalctl, 리눅스 프로세스 확인과 systemd 서비스 로그 추적"
description: "리눅스에서 서비스가 죽었을 때는 systemctl status로 상태와 종료 코드를 보고 journalctl -u로 그 유닛의 로그를 좁혀 원인을 찾는다. ps와 top, /proc, ss로 프로세스를 확인하고 SIGTERM 15와 SIGKILL 9가 남기는 종료 코드 143과 137, 좀비와 고아, PID 1의 역할을 다뤘다. 2027-01-01 Debian 13 컨테이너에서 procps 4.0.4와 systemd 257로 시그널을 보내고 실제 journal 파일을 만들어 journalctl 출력까지 확인했다."
date: 2027-01-01 09:30:00 +0900
category: linux
tags: [linux, systemd, systemctl, journalctl, process, basic]
level: basic
image: "/assets/images/posts/2027-01-01-linux-basic-05-process-systemd-logs-thumbnail.jpg"
---

리눅스에서 서비스가 안 뜰 때는 `systemctl status demo-api`로 상태와 마지막 종료 코드를 보고, 이어서 `journalctl -u demo-api -b -p warning --no-pager`로 그 유닛의 로그만 잘라 본다. `status=1/FAILURE`면 프로그램이 스스로 1을 내고 끝난 것이고, `code=killed, signal=KILL`이나 종료 코드 137은 SIGKILL(9)로 강제 종료됐다는 뜻이다. 2027-01-01 이 컨테이너에서 procps 4.0.4와 systemd 257을 꺼내 프로세스를 직접 띄우고 시그널을 보내 봤고, journal 파일을 하나 만들어 journalctl로 읽은 출력까지 확인해 보겠다.

> **핵심 정리** · `ps -ef`와 `ps aux`, `top`은 모두 `/proc`을 읽어 만든 화면이다. SIGTERM(15)은 잡거나 무시할 수 있고 기본 동작으로 끝나면 셸 종료 상태가 128+15=143이다. SIGKILL(9)과 SIGSTOP(19)은 잡을 수 없어 강제 종료는 137로 남는다. systemd는 유닛 파일의 `[Unit]`, `[Service]`, `[Install]` 세 섹션을 읽고, 서비스의 표준 출력과 오류를 journald로 모아 `journalctl -u <유닛>`으로 보여 준다. 이 컨테이너처럼 systemd가 PID 1이 아니면 `systemctl`은 `System has not been booted with systemd as init system (PID 1). Can't operate.`로 거절한다.

## 수업 목표

- 프로세스 목록을 `ps`, `top`, `ss`, `pgrep`으로 읽고 `/proc/<pid>`에서 상태와 한계를 확인한다.
- 시그널 번호와 128+N 종료 코드, trap과 무시, SIGKILL의 차이를 실행 출력으로 구분한다.
- 좀비와 고아 프로세스, PID 1과 systemd가 거두는 구조를 본다.
- systemd 유닛 파일의 세 섹션과 `Type`, `Restart`, `TimeoutStopSec`이 실패를 다루는 방식을 익힌다.
- `journalctl` 옵션과 신뢰 필드(`_SYSTEMD_UNIT`)를 읽고 장애 원인을 좁힌다.
- 컨테이너, WSL, 알파인처럼 systemd가 없거나 직접 켜야 하는 환경과의 차이를 짚는다.

이 글의 명령은 2027-01-01 이 컨테이너에서 돌렸다. 커널은 6.12.123-guest-1.2, `id -u`는 1000이고 `/proc/self/cgroup`은 `0::/shell`이다. 이미지 안에 procps와 systemd가 없어서 Debian 13 trixie 저장소의 같은 패키지(procps 4.0.4-9, systemd 257.13-1~deb13u1)를 작업 폴더로 풀어 `LD_LIBRARY_PATH`를 걸고 실행했다. 이 컨테이너의 PID 1 자리는 systemd가 아니고 `/proc/1`조차 보이지 않는다. 그래서 `systemctl`은 실제로 동작하지 않았고, journalctl 출력은 `systemd-journal-remote`로 14개 항목짜리 진짜 journal 파일(`demo.journal`)을 만들어 그 파일을 읽어서 얻었다. 긴 출력은 일부 줄만 옮겼고 그 사실을 본문에 적었다.

## 리눅스 프로세스는 PID와 부모 자식으로 이어진다

프로그램을 실행하면 커널은 프로세스마다 번호(PID)를 붙이고, 그 프로세스를 만든 부모의 번호(PPID)를 함께 기록한다. 셸이 `sleep 400`을 띄우면 셸이 부모이고 sleep이 자식이다. 새 프로그램을 띄우는 일은 보통 `fork()`로 자식을 복제한 다음 `execve()`로 다른 실행 파일을 덮어씌우는 두 단계로 이뤄진다. 부팅 직후 커널이 손수 띄우는 첫 프로세스는 PID 1이고, systemd를 쓰는 배포판에서는 그 자리에 `/sbin/init`을 가리키는 systemd가 앉는다. systemd가 없으면 OpenRC의 init이나 다른 init이 앉는다.

![리눅스 프로세스 확인에서 systemd 유닛과 journalctl 로그 추적까지 이어지는 지도](/assets/images/posts/2027-01-01-linux-basic-05-process-systemd-logs.png)

아래는 이 컨테이너에서 `sleep 400` 두 개, python3 프로세스 두 개, 간이 HTTP 서버 하나를 띄운 직후에 `ps -ef`로 찍은 목록이다. 도구가 감싼 셸 줄은 잘라냈다.

```text
UID        PID  PPID  C STIME TTY          TIME CMD
1000         4     3  0 07:57 ?        00:00:00 bash lab/psdemo.sh
1000         5     4  0 07:57 ?        00:00:00 sleep 400
1000         6     4  0 07:57 ?        00:00:00 sleep 400
1000         7     4  0 07:57 ?        00:00:00 python3 -c import time; time.sleep(400)
1000         8     4  3 07:57 ?        00:00:00 python3 -m http.server 18081 --bind 127.0.0.1
```

세 번째 열 PPID가 전부 4를 가리키는 게 보인다. 스크립트를 돌린 bash의 PID가 4이고, 그 밑에 다섯 프로세스가 매달렸다. `TTY`의 `?`는 조종 터미널이 없다는 뜻으로, 데몬이나 백그라운드 작업에 흔히 붙는다. `C`는 최근 CPU 사용 비율, `TIME`은 지금까지 쓴 CPU 시간의 합이다.

터미널에서 사람이 보기에는 `ps aux`가 더 익숙하다. `ps aux`는 BSD 스타일로 메모리와 상태 열을 더 보여 주고, `ps -ef`는 유닉스 스타일로 PPID를 보여 준다. 둘 다 같은 `/proc`을 읽는다.

```text
USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
1000         8  3.7  0.4  31696 19532 ?        S    07:57   0:00 python3 -m http.server 18081 --bind 127.0.0.1
1000         7  0.0  0.2  14908  9064 ?        S    07:57   0:00 python3 -c import time; time.sleep(400)
1000         5  0.0  0.0   4444  1924 ?        S    07:57   0:00 sleep 400
1000         6  0.0  0.0   4444  1920 ?        SN   07:57   0:00 sleep 400
```

VSZ는 가상 메모리 크기, RSS는 실제로 물리 메모리에 올라온 크기다. 웹 서버 프로세스는 VSZ 31,696kB에 RSS 19,532kB였고 sleep은 RSS 1.9MB 남짓이었다. `%CPU` 열은 지금 그 순간의 사용률이 아니라 프로세스가 시작한 뒤 쓴 CPU 시간을 경과 시간으로 나눈 평균이다. 순간 사용률은 top이 더 잘 보여 준다. `%MEM`은 전체 물리 메모리 중 RSS 비율이다.

STAT 열의 첫 글자는 프로세스 상태다. `ps` 매뉴얼에 적힌 기호를 2열 표로 묶으면 이렇다.

| 기호 | 뜻 |
| --- | --- |
| `R` | 실행 중이거나 실행 대기열에 있다 |
| `S` | 이벤트를 기다리며 잠들 수 있다. 시그널로 깨운다 |
| `D` | 보통 입출력을 기다리는 잠 못 드는 대기 |
| `T` | 작업 제어 시그널로 멈췄다 |
| `t` | 디버거가 추적하느라 멈췄다 |
| `Z` | 이미 끝났지만 부모가 거두지 않은 좀비 |
| `I` | 커널의 유휴 스레드 |
| `X` | 죽은 상태. 2.6 이후 보기 어렵다 |

여기서 `S` 뒤에 `N`이 붙은 건 nice 값을 줘서 우선순위가 밀린 프로세스다. `nice -n 5`로 띄운 6번만 `SN`이었지, 나머지는 그냥 `S`였다. NI 열도 6번만 5로 찍혔다. `s`나 `+` 같은 꼬리표도 자주 보는데, `s`는 세션 리더, `+`는 포그라운드 그룹이라는 말이다.

## ps와 top에서 멈춘 자리와 우선순위를 읽는 법

기본 열 말고 원하는 열만 골라 볼 수도 있다. `wchan`은 프로세스가 커널의 어느 함수에서 잠들어 있는지 보여 주고, `psr`은 마지막으로 실행된 CPU 번호다. 방금 띄운 프로세스들에 이 옵션을 걸면 이렇게 나왔다.

```text
  PID  PPID STAT  NI PRI PSR WCHAN                  COMMAND
    2     1 S      0  19   1 do_wait                sh
    4     3 S      0  19   3 do_wait                bash
    5     4 S      0  19   2 hrtimer_nanosleep      sleep
    6     4 SN     5  14   1 hrtimer_nanosleep      sleep
    7     4 S      0  19   3 hrtimer_nanosleep      python3
    8     4 S      0  19   2 do_poll.constprop.0    python3
   13     4 R      0  19   1 -                      ps
```

sleep은 `hrtimer_nanosleep`에서, HTTP 서버는 `do_poll.constprop.0`에서 기다린다. 둘 다 `S`인데 자는 이유가 다르다는 걸 wchan이 드러낸다. NI는 nice 값, PRI는 커널이 계산한 우선순위다. nice 0인 프로세스는 PRI 19, nice 5를 준 프로세스는 PRI 14로 내려갔다. nice 값을 올리면 우선순위가 낮아지고, 반대로 내리려면 권한이 필요하다. 같은 실험에서 nice 10짜리 sleep에 `renice -n 15`는 성공했지만 `renice -n -5`는 `Permission denied`로 exit 1이었고, 실시간 정책을 주는 `chrt -f 10 -p`는 `Operation not permitted`로 막혔다. 일반 사용자는 낮추기만 할 수 있다.

부모 자식 관계를 들여쓰기로 보여 주는 `ps -ef --forest`도 있다. 같은 목록을 이렇게 보여 준다.

```text
1000         4     3  0 07:57 ?        00:00:00      \_ bash lab/psdemo.sh
1000         5     4  0 07:57 ?        00:00:00          \_ sleep 400
1000         6     4  0 07:57 ?        00:00:00          \_ sleep 400
1000         7     4  0 07:57 ?        00:00:00          \_ python3 -c import time; time.sleep(400)
1000         8     4  3 07:57 ?        00:00:00          \_ python3 -m http.server 18081 --bind 127.0.0.1
```

이름으로 찾을 때는 `ps -ef | grep sleep`보다 `pgrep`이 편하다. `pgrep -a sleep`은 PID와 명령줄을 함께 보여 주고 자기 자신은 결과에 넣지 않는다. `pidof python3`은 실행 파일 이름이 정확히 맞는 프로세스의 PID만 공백으로 늘어놓았고, 여기서는 58 하나가 나왔다. 종료할 때 쓰는 `pkill`은 이름 일부만 맞아도 잡으므로 먼저 `pgrep -a`로 후보를 보고 `pkill -x`(정확히 일치)나 `pkill -f`(전체 명령줄)로 범위를 정하는 편이 안전하다.

top은 화면을 몇 초마다 새로 그리는 도구다. `top -b -n 1`을 쓰면 한 번만 찍고 끝나서 파일로 남기기 좋다. 이 컨테이너에서 찍은 앞부분이다.

```text
top - 07:52:19 up 12:29,  0 users,  load average: 0.00, 0.05, 0.07
Tasks:   7 total,   1 running,   4 sleeping,   0 stopped,   2 zombie
%Cpu(s):  0.0 us,  0.0 sy,  0.0 ni,100.0 id,  0.0 wa,  0.0 hi,  0.0 si,  0.0 st
MiB Mem :   3929.5 total,   2928.1 free,   1014.6 used,    255.6 buff/cache
MiB Swap:      0.0 total,      0.0 free,      0.0 used.   2914.9 avail Mem

  PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
    2 1000      20   0    2672   1808   1696 S   0.0   0.0   0:00.00 sh
    4 1000      20   0    5920   3632   3288 S   0.0   0.1   0:00.01 bash
```

load average 세 숫자는 각각 1분, 5분, 15분 동안 실행 대기했거나 실행 중이던 프로세스 수의 평균이고 `/proc/loadavg`에 있다. Tasks 줄은 R, S, T, Z 상태별 개수다. 앞 절의 고아 프로세스 실험 직후에 찍은 화면이라 zombie 2가 눈에 띈다. CPU 줄의 `wa`는 입출력 대기, `st`는 가상화에 뺏긴 비율이다. `%CPU`는 ps와 달리 최근 측정 구간의 사용률이라 순간적으로 튀는 프로세스를 찾는 데 낫다. top 안에서 `P`는 CPU순, `M`은 메모리순 정렬, `k`는 PID를 물어 시그널 전송, `r`은 nice 변경, `q`는 종료다. htop은 같은 `/proc` 데이터를 색과 마우스로 그려 주는 별도 프로그램이고 기본 설치가 아닌 경우가 많다. 없는 서버에서는 top과 ps로 충분하다.

## /proc과 ss로 프로세스의 실체를 확인한다

`ps`와 `top`이 보여 주는 값의 원본은 `/proc/<pid>` 디렉터리다. 프로세스 하나를 띄워 두고 안을 열면 이렇다.

```text
cmdline: sleep 120
/proc/64/cwd -> /workspace/work/whio-0101
/proc/64/exe -> /usr/bin/sleep
State:	S (sleeping)
PPid:	4
Uid:	1000	1000	1000	1000
VmSize:	    4444 kB
VmRSS:	    1996 kB
Threads:	1
limits Max open files 1024 4096 files
wchan: hrtimer_nanosleep  oom_score_adj: 0
```

`cmdline`은 인자를 NUL로 이어 붙인 파일이라 `tr '\0' ' '`로 읽었다. `exe`는 실행 파일을 가리키는 심볼릭 링크이고, 패키지를 올리면서 실행 파일을 바꿔치기하면 `(deleted)`가 붙는다. `cwd`는 작업 디렉터리다. `status`에는 State, PPid, Uid, Threads, VmRSS, VmSize, 시그널 마스크 등이 들어 있고, `limits`에는 `ulimit -a`로 보던 자원 한계가 프로세스별로 적혀 있다. `oom_score_adj`는 메모리가 부족할 때 OOM killer가 누구를 먼저 죽일지 정하는 가중치다.

어느 프로세스가 8080 포트를 잡고 있는지는 `ss -ltnp`로 찾는다. 이 컨테이너에서 파이썬 HTTP 서버를 18080에 띄우고 친 출력이다.

```text
State  Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
LISTEN 0      0          127.0.0.1:46245      0.0.0.0:*
LISTEN 0      0          127.0.0.1:34597      0.0.0.0:*
LISTEN 0      0          127.0.0.1:18080      0.0.0.0:*    users:(("python3",pid=58,fd=3))
```

이 샌드박스에서는 ss가 첫 줄에 `Cannot open netlink socket: Protocol not supported` 경고를 냈지만 `/proc/net/tcp`를 읽어 `pid=58,fd=3`까지 찾아냈다. PID가 나오면 `/proc/58/fd/3`이 그 소켓이고, 같은 PID에 `kill -TERM 58`을 보내면 된다. 다른 사용자의 프로세스라면 `-p`에 PID가 안 보일 수 있다.

`kill`은 프로세스를 죽이는 명령이 아니라 시그널을 보내는 명령이다. `kill -0 <pid>`는 시그널을 보내지 않고 존재와 권한만 확인한다. 살아 있으면 exit 0, 이미 끝난 PID에는 `No such process`와 함께 exit 1이 나왔다.

## 시그널은 종료를 요청하거나 강제하는 약속이다

시그널마다 번호, 이름, 기본 동작이 정해져 있다. 기본 동작은 종료(Term), 무시(Ign), 코어 덤프를 남기고 종료(Core), 정지(Stop), 재개(Cont) 중 하나다. `signal(7)`은 SIGKILL과 SIGSTOP만은 잡거나 막거나 무시할 수 없다고 못 박는다. 나머지 시그널은 프로그램이 핸들러로 받아서 뒷처리를 하거나, 아예 무시하도록 바꿀 수 있다.

이 컨테이너에서 sleep 프로세스에 시그널을 하나씩 보내고 종료 상태를 읽어 봤다. 파이썬 `subprocess`로 띄운 자식은 기본 처리를 그대로 물려받으므로 셸이 보는 값(128+시그널 번호)을 그대로 비교할 수 있다.

| 시그널 | 번호와 셸 종료 상태 |
| --- | --- |
| SIGTERM | 15, 기본 동작 Term, 종료 상태 143 |
| SIGKILL | 9, 잡을 수 없음, 종료 상태 137 |
| SIGINT | 2, Ctrl+C, 종료 상태 130 |
| SIGHUP | 1, 터미널 끊김, 종료 상태 129 |
| SIGQUIT | 3, Ctrl+\\, 종료 상태 131 |
| SIGSEGV | 11, 잘못된 메모리 접근, 종료 상태 139 |
| SIGABRT | 6, abort, 종료 상태 134 |
| SIGUSR1 | 10, 사용자 정의, 종료 상태 138 |

실제 원본 출력은 이런 모양이다.

```text
SIGTERM  15  Popen rc= -15  shell $?=143
SIGINT    2  Popen rc=  -2  shell $?=130
SIGHUP    1  Popen rc=  -1  shell $?=129
SIGQUIT   3  Popen rc=  -3  shell $?=131
SIGSEGV  11  Popen rc= -11  shell $?=139
SIGABRT   6  Popen rc=  -6  shell $?=134
SIGUSR1  10  Popen rc= -10  shell $?=138
SIGKILL   9  Popen rc=  -9  shell $?=137
```

128+N 규칙은 bash 매뉴얼이 "명령이 N번 시그널로 종료되면 종료 상태는 128+N"이라고 적어 둔 관례다. 그래서 137만 보고 SIGKILL로 죽었다는 건 알 수 있지만, 누가 보냈는지는 그 숫자만으로 알 수 없다. 사람이 `kill -9`를 쳤을 수도 있고, systemd가 종료 시간 초과 뒤 보냈을 수도 있고, 커널 OOM killer가 골랐을 수도 있다.

멈추고 재개하는 시그널은 상태가 그대로 드러난다. sleep 300을 띄운 뒤 `kill -STOP`을 보내면 `ps`의 STAT이 `T`, `/proc/<pid>/status`의 State가 `T (stopped)`가 됐고, `kill -CONT`를 보내면 다시 `S`로 돌아왔다. SIGKILL로 끝내면 셸에 `Killed` 줄이 찍히고 wait 상태가 137이었다.

```text
started: sleep pid=20
   20 S    sleep
State:	S (sleeping)
after kill -STOP:
   20 T    sleep
State:	T (stopped)
after kill -CONT:
   20 S    sleep
kill -0 exit=0
SIGTERM  wait status=143
SIGKILL  wait status=137
kill to dead pid exit=1
```

## trap을 걸면 SIGTERM에 시간을 벌 수 있다

SIGTERM을 받았을 때 바로 죽지 않고 저장하고 닫고 끝내는 코드를 넣을 수 있다. bash에서는 `trap`으로 핸들러를 건다. 반대로 핸들러를 비워 두면 SIGTERM을 무시한다. 두 아이를 띄워 똑같이 SIGTERM을 보내 봤다.

```bash
#!/bin/bash
trap 'echo "[child] SIGTERM handler ran, cleaning up"; exit 0' TERM
echo "[child] ready pid=$$"
while true; do sleep 1; done
```

```text
[child] ready pid=42
[child] SIGTERM handler ran, cleaning up
trapped child: shell $? = 0
[child] TERM ignored pid=44
ignore child alive after SIGTERM: True
then SIGKILL: shell $? = -9
```

핸들러를 건 아이는 문구를 찍고 exit 0으로 끝났다. `trap '' TERM`으로 무시한 아이는 SIGTERM 뒤에도 살아 있었고, SIGKILL을 보내자 그때야 파이썬 쪽 반환값이 -9, 셸로 치면 137로 끝났다. SIGKILL은 핸들러가 실행될 틈을 주지 않는다. 그래서 `kill`의 기본 시그널이 SIGTERM인 것이고, SIGTERM을 먼저 보내고 기다린 뒤에도 살아 있을 때만 SIGKILL을 쓰는 순서가 권장된다. PID 1은 커널이 핸들러를 등록한 시그널만 전달하므로 함부로 `kill -9 1`을 해도 init이 죽지 않는다. PID 1을 죽이는 사고는 보통 그 아래 서비스 종료나 커널 패닉으로 이어진다.

systemd도 같은 순서로 서비스를 멈춘다. `systemd.kill(5)`에 따르면 기본 `KillSignal=`은 SIGTERM이고, 보낸 직후에는 정지된 프로세스까지 깨우도록 SIGCONT를 늘 함께 보낸다. `KillMode=`의 기본값은 `control-group`이라 유닛의 cgroup에 남은 자식 프로세스까지 전부 SIGTERM을 받는다. 그 뒤 `TimeoutStopSec=`이 지나면 `FinalKillSignal=`(기본 SIGKILL)로 다시 끊는다. 이 컨테이너에 풀린 Debian systemd 패키지의 `/etc/systemd/system.conf`에는 기본값이 `#DefaultTimeoutStopSec=90s`로 적혀 있었다. `systemctl stop`이 90초 가까이 안 끝나는 서비스가 있다면 SIGTERM 핸들러가 멈춘 것이니 그 시간 안에 뒷처리를 끝내고 exit 하도록 고치는 편이 낫다. `KillMode=process`나 `none`은 자식이 유닛 밖으로 새어 나가므로 권장되지 않는다.

D 상태 프로세스는 이 순서로도 잘 안 죽는다. 입출력을 기다리는 커널 대기라 SIGKILL조차 전달되지 않고, 디스크나 네트워크 파일시스템이 응답을 돌려줄 때까지 남는다. 좀비(Z)는 이미 죽은 프로세스라 시그널을 보낼 대상이 아니다. `kill -9`로 안 죽는 것처럼 보이면 STAT부터 확인해야 한다.

## 좀비와 고아, PID 1이 거두는 구조

자식이 끝나도 부모가 `wait()`로 종료 코드를 가져가지 않으면 프로세스 표에 껍데기만 남는다. 그게 좀비다. 파이썬에서 자식을 낳아 `os._exit(7)`로 바로 끝내고, 부모는 wait를 하지 않은 채 놔뒀다.

```text
zombie child pid=47, /proc/47/stat[2] state=Z
Name:	python3 | State:	Z (zombie) | PPid:	46 | Threads:	1
after waitpid, /proc/47 exists: False
grandchild pid=49 ppid after parent exit=1
```

`waitpid` 전에는 `/proc/47/stat`의 상태가 Z였고 `status`에도 `Z (zombie)`가 찍혀 있었다. `waitpid`를 부르자 `/proc/47` 폴더가 사라졌다. 좀비는 CPU도 메모리도 쓰지 않지만 PID와 표 한 칸을 계속 물고 있다. 부모가 방치하면 쌓여서 PID가 고갈된다. 해결은 부모가 wait를 하게 고치거나 부모를 재시작하는 것이고, 이미 죽은 프로세스에 `kill -9`는 통하지 않는다.

부모가 먼저 죽으면 남은 자식은 고아가 되고, PID 1이 새 부모가 된다. 위에서 손자 프로세스가 1초 뒤에 깨어나 자기 부모를 물었더니 `ppid after parent exit=1`로 나왔다. systemd가 PID 1인 일반 리눅스에서는 systemd가 이 고아들을 거둔다. 그런데 컨테이너에서 PID 1이 셸이나 앱 자체면 wait를 하지 않아 고아가 좀비로 남을 수 있다. 컨테이너를 만들 때 PID 1에 작은 init을 두거나, 앱이 자식을 제대로 거두도록 해야 하는 이유다. 이 글을 쓰는 컨테이너에서도 실험 직후 top의 Tasks 줄에 zombie 2가 찍혔다.

전통적인 데몬은 터미널에서 떨어지려고 두 번 fork하고 `setsid()`로 새 세션을 만든다. systemd 서비스는 그렇게 하지 않는다. `Type=simple`이나 `Type=exec`로 띄운 서비스는 터미널 없이 포그라운드로 돌면서 표준 출력을 journald로 넘긴다. `nohup ./app &`로 띄운 프로세스는 systemd가 관리하지 않아 `systemctl status`에 안 잡히고, `systemctl restart`를 하면 같은 포트에 두 개가 뜨는 사고가 난다. 서버에서 `nohup`은 임시 조치로만 쓰고 서비스로 등록하는 편이 낫다.

## systemd 유닛 파일은 세 섹션으로 나뉜다

systemd는 유닛 파일을 어디서 찾을까. `systemd-analyze unit-paths`가 보여 주는 탐색 경로는 이렇다.

```text
/etc/systemd/system
/run/systemd/system
/usr/local/lib/systemd/system
/usr/lib/systemd/system
```

앞에 있을수록 우선순위가 높다. 배포판 패키지가 설치하는 유닛은 `/usr/lib/systemd/system`에 두고, 관리자가 직접 만든 유닛이나 덮어쓸 유닛은 `/etc/systemd/system`에 둔다. 이 컨테이너의 systemd 데비안 패키지에도 `dpkg-db-backup.timer`와 `fstrim.timer`, `apt-daily.timer` 같은 유닛이 `/usr/lib/systemd/system`에 들어 있었다. 패키지가 깐 유닛을 직접 고치면 업데이트 때 덮어써지므로 `systemctl edit <유닛>`으로 드롭인을 만든다. `systemctl edit`는 `/etc/systemd/system/<유닛>.d/override.conf`를 열어 주고, `systemctl cat <유닛>`은 원본과 드롭인을 합쳐 보여 준다.

가장 흔한 서비스 유닛의 모양은 이렇다. 이 글에서 예로 드는 `demo-api.service`는 장애 추적 연습용으로 만든 실제 파일이다.

```ini
[Unit]
Description=Demo API server
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
Type=simple
User=demo
Group=demo
WorkingDirectory=/opt/demo-api
EnvironmentFile=-/etc/demo-api/env
ExecStart=/usr/local/bin/demo-api --config /etc/demo-api/config.yaml
Restart=on-failure
RestartSec=5
TimeoutStopSec=15
KillSignal=SIGTERM
StandardOutput=journal
SyslogIdentifier=demo-api

[Install]
WantedBy=multi-user.target
```

`[Unit]`에는 그 유닛의 설명과 다른 유닛과의 순서·의존을 적는다. `After=network-online.target`은 네트워크가 준비된 뒤에 시작하라는 순서 조건이고 `Wants=`는 네트워크 유닛을 함께 띄우자는 약한 요구다. `Requires=`는 필수 요구라 실패하면 이 유닛도 실패하고, `Wants=`는 실패해도 이 유닛은 계속 간다. `After=`와 `Want=`을 같이 쓰는 이유는 순서만 정해 주는 `After=`에 의존을 얹기 위해서다. 재시작 폭주를 막는 `StartLimitIntervalSec=`과 `StartLimitBurst=`도 `[Unit]` 섹션에 적는다. `systemd.unit(5)`가 이 둘을 유닛 공통 설정으로 둔다.

`[Service]`는 프로세스를 어떻게 띄우고 감시할지 정한다. `ExecStart=`는 반드시 절대 경로여야 하고 `$HOME` 같은 셸 변수 확장이나 파이프, 리다이렉트를 해 주지 않는다. 셸 문법이 필요하면 `ExecStart=/bin/sh -c '...'`로 감싼다. 환경 변수는 `Environment=`나 `EnvironmentFile=`로 넘기고, 파일 이름 앞의 `-`는 파일이 없어도 실패로 보지 말라는 뜻이다. `User=`와 `Group=`을 주면 그 계정 권한으로 프로세스를 시작하고, `WorkingDirectory=`가 작업 디렉터리가 된다. `StandardOutput=journal`은 Debian 기본값이 이미 journal이다. `/etc/systemd/system.conf`에 `#DefaultStandardOutput=journal`과 `#DefaultStandardError=inherit`가 기본값으로 적혀 있었다.

`[Install]`은 `systemctl enable`이 부팅 시 자동 시작을 등록할 때 쓰는 섹션이다. `WantedBy=multi-user.target`이면 `enable` 시 `/etc/systemd/system/multi-user.target.wants/` 아래에 그 유닛의 심볼릭 링크가 생긴다. `start`는 지금 실행, `enable`은 다음 부팅 때 실행이라는 차이가 있다. 둘 다 하려면 `systemctl enable --now demo-api`다. `[Install]`이 없으면 `enable`은 대상을 못 찾아 실패한다. GUI가 없는 서버의 기본 목표는 `multi-user.target`, 데스크톱은 `graphical.target`이고 `systemctl get-default`와 `systemctl set-default`으로 본다. 이 둘은 서로 배타적인 계층이 아니라 graphical이 multi-user를 포함해 그 위에 GUI 유닛을 얹는 구조다.

새 유닛 파일을 만들거나 기존 파일을 고친 뒤에는 `systemctl daemon-reload`를 한 번 쳐 줘야 한다. systemd가 디스크에서 유닛 정의를 다시 읽는 계기가 이 명령뿐이라, `restart`만 해서는 옛 설정이 그대로 남는다.

템플릿 유닛도 있다. `app@.service`라는 파일 하나를 두고 `app@api`처럼 인스턴스 이름을 붙여 여러 개를 띄우고, 유닛 안에서는 `%i`로 인스턴스 이름을 받는다. 경로를 인스턴스 이름으로 쓰려면 슬래시와 공백을 이스케이프해야 한다. `systemd-escape --template=app@.service "/var/lib/app/my dir"`를 치면 `app@-var-lib-app-my\x20dir.service`가 나왔다.

조건(Condition)은 시작할지 말지를 조용히 가르는 장치다. Debian 패키지에 들어 있는 `fstrim.timer`를 열면 이런 줄이 있다.

```ini
[Timer]
OnCalendar=weekly
AccuracySec=1h
Persistent=true
RandomizedDelaySec=100min
```

그 위 `[Unit]`에는 `ConditionVirtualization=!container`와 `ConditionPathExists=!/etc/initrd-release`가 붙어 있다. 이 컨테이너에서 `systemd-detect-virt`를 치면 `container-other`가 나온다. 조건이 맞지 않으면 유닛은 실패가 아니라 "condition이 false라 건너뜀"이 된다. 컨테이너에서 디스크 트림 타이머가 안 도는 이유를 `systemctl status fstrim.timer`의 Condition 줄에서 확인할 수 있다.

## Type과 Restart는 서비스 실패를 다루는 방식이다

`Type=`은 systemd가 언제 이 서비스가 "시작됐다"고 볼지 정한다. 이 차이가 로그와 장애 대응을 가른다.

| Type 값 | 시작됐다고 보는 시점 |
| --- | --- |
| `simple` | fork 직후. exec 성공 전이라 실행 파일이 없어도 시작 성공으로 본다 |
| `exec` | execve까지 성공한 직후. 실행 파일이 없으면 시작이 실패한다 |
| `oneshot` | 메인 프로세스가 끝났을 때. 작업이 한 번 돌고 마는 서비스에 쓴다 |
| `forking` | ExecStart 프로세스가 fork하고 부모가 종료했을 때. 전통 데몬용 |
| `notify` | 프로세스가 sd_notify로 READY=1을 보낼 때. 준비 완료 시점을 앱이 직접 알린다 |
| `dbus` | 지정한 D-Bus 이름을 차지했을 때 |
| `idle` | 활성 작업이 없을 때까지 기다렸다가 시작한다 |

기본값은 `simple`이다. 하지만 `systemd.service(5)`는 요즘은 `exec`를 권한다. `simple`은 실행 파일이 망가졌거나 실행 권한이 없어도 `systemctl start`가 성공으로 끝나기 때문이다. `oneshot`은 `Restart=always`와 `Restart=on-success`를 쓸 수 없다. 한 번 일하고 끝나는 유닛에 항상 재시작을 걸면 끝없이 다시 도는 것처럼 보이기 때문이다.

`Restart=`는 서비스가 어떻게 끝났을 때 다시 띄울지 정한다. 기본은 `no`다. `on-failure`는 0이 아닌 종료 코드, 시그널 종료, 타임아웃, 워치독 만료 때 다시 띄우고, 정상 종료(0, 그리고 oneshot이 아닌 서비스에서는 SIGHUP, SIGINT, SIGTERM, SIGPIPE)에는 다시 띄우지 않는다. `on-success`는 반대로 정상 종료에만, `always`는 관리자가 `systemctl stop`한 경우를 빼고 항상 다시 띄운다. 긴 서비스에는 `on-failure`가 권장되고, 스스로 끝나는 배치에는 `on-abnormal`이 권할 만하다. `RestartSec=`는 다시 띄우기 전 대기 시간이고 기본은 100ms다. systemd 254부터는 `RestartSteps=`와 `RestartMaxDelaySec=`로 지수 대기열을 만들 수 있다. 매뉴얼 예시로 `RestartSec=10s`, `RestartSteps=4`, `RestartMaxDelaySec=160s`이면 간격이 10초, 20초, 40초, 80초, 160초로 늘어난다.

systemd는 죽는 서비스를 영원히 띄우지 않는다. 일정 시간 안에 시작 횟수가 한도를 넘으면 `start-limit-hit`으로 실패 상태에 두고 그만둔다. 이 컨테이너의 `/etc/systemd/system.conf`에 `DefaultStartLimitIntervalSec=10s`, `DefaultStartLimitBurst=5`가 주석으로 적혀 있다. 카운터를 지우는 명령은 `systemctl reset-failed demo-api`이고, 원인을 고치지 않은 채 `start`만 반복하면 바로 다시 막힌다.

systemctl이 보여 주는 실패 문구는 종료 코드와 결과를 줄여 놓은 것이다. `systemctl status`와 `journalctl`에 나타나는 대표 문구를 매뉴얼의 표와 함께 묶으면 이렇다.

| 화면의 문구 | 뜻과 다음에 볼 것 |
| --- | --- |
| `status=1` FAILURE | 프로그램이 스스로 exit 1을 냈다. 애플리케이션 로그를 본다 |
| `status=2~7` | LSB 정의 일반 코드. 2 잘못된 인자, 4 권한 부족, 5 미설치, 6 미설정, 7 실행 중 아님 |
| `status=200` CHDIR | WorkingDirectory로 이동하지 못했다. 경로와 권한을 본다 |
| `status=203` EXEC | 실행 파일이 없거나 실행 권한이 없다. ExecStart 경로와 shebang을 본다 |
| `status=204` MEMORY | 메모리가 부족해 실행 준비에 실패했다 |
| `status=217` USER | User= 계정을 찾지 못했다. 오타나 미생성 계정을 본다 |
| `status=226` NAMESPACE | 마운트나 IPC 같은 네임스페이스 설정 실패. ProtectSystem 등을 본다 |
| `signal=TERM` | code=killed. SIGTERM으로 끝났다. 정상 정지나 타임아웃일 수 있다 |
| `signal=KILL` | code=killed. SIGKILL로 끝났다. 종료 상태 137. 타임아웃이나 OOM을 의심한다 |
| result `timeout` | 시작이나 정지 제한 시간을 넘겼다 |
| result `start-limit-hit` | 재시작 한도를 넘겼다. 원인 수정 후 reset-failed |
| result `oom-kill` | cgroup 메모리 한도에 걸려 커널이 죽였다 |

200번대 코드는 LSB가 구현용으로 남겨 둔 구역을 systemd가 실행 준비 실패에 쓰는 것이다. 203은 실행 파일 문제, 217은 계정 문제처럼 앞의 세 자리만 봐도 어디를 볼지 반쯤 정해진다.

## 타이머와 조건을 오프라인에서 확인한다

cron 대신 systemd 타이머를 쓰는 서버가 늘었다. 타이머는 같은 이름의 `.service`를 깨우고, 실행 로그가 자동으로 journald에 남는다. `OnCalendar=`은 벽시계 시각을 적는다. `systemd-analyze calendar`로 해석 결과와 다음 실행 시각을 미리 볼 수 있다.

```text
Normalized form: *-*-* 03:00:00
    Next elapse: Sat 2027-01-02 03:00:00 KST
       (in UTC): Fri 2027-01-01 18:00:00 UTC
       From now: 19h left

  Original form: Mon..Fri 09:00
Normalized form: Mon..Fri *-*-* 09:00:00
    Next elapse: Fri 2027-01-01 09:00:00 KST
       From now: 1h 7min left

  Original form: daily
Normalized form: *-*-* 00:00:00
    Next elapse: Sat 2027-01-02 00:00:00 KST
```

`daily`가 `*-*-* 00:00:00`으로 풀리는 게 보인다. `every 5 minutes` 같은 문장은 받지 않는다. `systemd-analyze calendar "every 5 minutes"`는 `Failed to parse calendar specification 'every 5 minutes': Invalid argument`로 exit 1이었다. 타이머 시간은 `systemd-analyze timespan "1h 30min"`으로 바꿔 볼 수 있고, 결과는 `5400000000`마이크로초였다.

Debian이 깔아 두는 타이머도 이 문법을 쓴다. `apt-daily.timer`는 `OnCalendar=*-*-* 6,18:00`에 `RandomizedDelaySec=12h`, `Persistent=true`를 붙여 하루 두 번 패키지 목록 갱신을 예약한다. `Persistent=true`는 타이머가 꺼져 있던 사이에 놓친 실행이 있으면 켜진 직후 따라잡게 해 준다. `dpkg-db-backup.timer`는 `OnCalendar=daily`와 `Persistent=true`로 매일 dpkg DB를 백업한다. 같은 시각에 수백 대 서버가 몰리지 않게 `RandomizedDelaySec=`로 무작위로 흩고, `AccuracySec=`로 얼마까지 늦춰도 되는지 허용한다. 타이머는 `systemctl list-timers --all`로 다음 실행과 마지막 실행을 본다.

유닛 파일을 적용하기 전에 문법을 미리 검사하는 도구가 `systemd-analyze verify`다. 그런데 이 컨테이너에는 `/run/systemd`가 없고 만들 권한도 없어서 이 명령은 `Failed to create directory '/run/systemd/': No such file or directory`만 뱉고 끝났다. verify 실행 결과 대신 이 절의 문법은 systemd 257 매뉴얼과 패키지에 들어 있던 실제 유닛 파일로 확인했다.

## journald는 표준 출력과 커널 로그를 한 자리에 모은다

systemd-journald는 서비스의 표준 출력·오류, `/dev/log`로 오는 syslog 메시지, 커널 링 버퍼(`/dev/kmsg`), 감사 로그를 한 저널에 모은다. 서비스가 특별히 syslog 코드를 쓰지 않아도 `echo`나 로그 라이브러리가 stdout으로 내보낸 줄이 journald로 들어가고, journald가 거기에 출처 정보를 붙인다. 서비스를 `StandardOutput=append:/var/log/app.log`처럼 파일로 돌릴 수도 있지만 기본은 journal이다.

journal 항목에는 사용자가 쓴 필드와 journald가 붙인 필드가 섞여 있다. `MESSAGE=`, `PRIORITY=`, `SYSLOG_IDENTIFIER=`, `CODE_FILE=`, `CODE_LINE=` 같은 필드는 프로그램이 보낸 값이다. 밑줄(`_`)로 시작하는 필드는 다르다. `systemd.journal-fields(7)`는 "밑줄로 시작하는 필드는 journal이 암묵적으로 붙이는 신뢰 필드이고 클라이언트 코드가 바꿀 수 없다"고 적는다. `_PID=`, `_UID=`, `_GID=`, `_COMM=`, `_EXE=`, `_CMDLINE=`, `_SYSTEMD_UNIT=`, `_SYSTEMD_CGROUP=`, `_BOOT_ID=`가 여기 해당한다. 그래서 `SYSLOG_IDENTIFIER=sshd`라고 적힌 줄이 있어도 `_EXE=`가 다른 프로그램이면 그건 sshd가 남긴 기록이 아니다. 사고 조사에서 `-o verbose`로 신뢰 필드를 같이 봐야 하는 이유다.

`PRIORITY=`는 syslog의 우선순위를 그대로 쓴다. 숫자가 작을수록 심각하다.

| 숫자와 이름 | 뜻 |
| --- | --- |
| 0 `emerg` | 시스템이 사용 불가 |
| 1 `alert` | 즉각 조치가 필요 |
| 2 `crit` | 치명적 오류 |
| 3 `err` | 오류 |
| 4 `warning` | 경고 |
| 5 `notice` | 정상이지만 중요한 사건 |
| 6 `info` | 정보 |
| 7 `debug` | 디버그 |

저장 위치는 두 갈래다. `/run/log/journal`은 tmpfs(메모리)라 재부팅하면 사라지고, `/var/log/journal`은 디스크라 재부팅을 넘겨 남는다. `journald.conf`의 `Storage=` 기본값은 `auto`이고, `/var/log/journal` 디렉터리가 있으면 영구, 없으면 메모리로 간다. 이 컨테이너에 풀린 Debian 257.13 패키지의 `/etc/systemd/journald.conf`도 `#Storage=auto`가 주석 처리된 기본값이었고, 패키지에 `/var/log/journal` 디렉터리는 없었다. Arch 리눅스는 systemd 패키지가 `/var/log/journal`을 포함해 설치 직후부터 영구 저장이라는 차이가 있다. 데비안 패키지는 `/usr/lib/systemd/journald.conf.d/syslog.conf`로 `ForwardToSyslog=yes`를 덮어써, rsyslog가 함께 돌면 저널을 syslog 소켓으로도 넘긴다. 그래서 데비안과 우분투에서는 `/var/log/syslog`와 `journalctl`이 같은 메시지를 다른 모양으로 볼 수 있다.

용량은 `journald.conf(5)`에 따라 `SystemMaxUse=`가 파일시스템의 10%, `SystemKeepFree=`가 15%이고 각각 계산값이 4G로 잘린다. 파일 하나의 상한 `SystemMaxFileSize=`는 `SystemMaxUse`의 8분의 1(최대 128M)이라 보통 7개 회전 파일이 남는다. 줄이려면 `journalctl --disk-usage`로 보고 `journalctl --vacuum-size=500M`이나 `--vacuum-time=2weeks`를 돌린다. 설정은 `/etc/systemd/journald.conf`나 `/etc/systemd/journald.conf.d/*.conf`에서 바꾸고 `systemctl restart systemd-journald`로 반영한다.

이 컨테이너에는 journald가 없어서 `journalctl -u ssh`가 이렇게 끝났다.

```text
No journal files were found.
-- No entries --
```

그래서 `systemd-journal-remote`를 써서 journal 파일을 손수 만들었다. export 형식은 `KEY=value` 한 줄씩, 항목 사이는 빈 줄로 떼는 텍스트다. 시각 두 개(`__REALTIME_TIMESTAMP`, `__MONOTONIC_TIMESTAMP`)와 `_BOOT_ID`, `_SYSTEMD_UNIT`, `_PID`, `_UID`, `_COMM`, `SYSLOG_IDENTIFIER`, `PRIORITY`, `MESSAGE`를 넣은 14개 항목을 흘려보내 `demo.journal`을 얻었고, 크기는 8,388,608바이트, `--verify` 결과는 `PASS`였다. 서버에서 journald가 실시간으로 쌓는 일을 여기서는 파일로 재현한 것이다.

## journalctl로 유닛의 실패를 좁힌다

`journalctl`은 아무 옵션 없이 치면 syslog와 닮은 short 형식으로 보여 준다. `demo.journal`에서 `demo-api.service` 관련 항목만 골라 보자.

```bash
journalctl --file=demo.journal -u demo-api.service --no-pager -o short-precise
```

```text
Jan 01 02:14:03.112000 web-01 systemd[1]: Started demo-api.service - Demo API server.
Jan 01 02:14:03.480000 web-01 demo-api[4212]: [INFO] listening on 0.0.0.0:8080 workers=2
Jan 01 02:14:04.019000 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:09.030000 web-01 demo-api[4212]: Retrying database connection (attempt 2 of 5)
Jan 01 02:14:34.112000 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:34.114000 web-01 demo-api[4212]: Fatal: dependency database.service not ready after 30s
Jan 01 02:14:34.220000 web-01 systemd[1]: demo-api.service: Main process exited, code=exited, status=1/FAILURE
Jan 01 02:14:34.223000 web-01 systemd[1]: demo-api.service: Failed with result 'exit-code'.
Jan 01 02:14:37.225000 web-01 systemd[1]: demo-api.service: Scheduled restart job, restart counter is at 1.
Jan 01 02:14:37.410000 web-01 systemd[1]: Started demo-api.service - Demo API server.
Jan 01 02:15:07.800000 web-01 systemd[1]: demo-api.service: Start request repeated too quickly.
Jan 01 02:15:07.801000 web-01 systemd[1]: Failed to start demo-api.service - Demo API server.
Jan 01 02:15:07.803000 web-01 systemd[1]: demo-api.service: Failed with result 'start-limit-hit'.
```

`-u`는 그 유닛이 남긴 로그 뿐 아니라 PID 1이 그 유닛에 대해 남긴 메시지도 함께 보여 준다. 그래서 프로그램의 ERROR 줄과 systemd의 "Main process exited" 줄이 한 흐름에 붙어 나온다. 여기서 읽을 것은 세 가지다. 02:14:04에 DB 연결이 거절됐고, 프로그램이 30초를 버티다 exit 1로 끝났으며(`status=1/FAILURE`), 5초 뒤 재시작(`restart counter is at 1`)한 뒤 다시 실패해 02:15:07에 `Start request repeated too quickly`와 `start-limit-hit`으로 멈췄다. `journalctl`만 보면 "왜 exit 1이었는지"까지는 안 나온다. 그건 프로그램이 stdout으로 남긴 ERROR 줄이 알려 준다. 로그 설계의 핵심은 systemd가 남기는 종료 코드와 애플리케이션이 남기는 원인 문장을 둘 다 남기는 것이다.

경고 이상만 보고 싶으면 `-p warning`을 붙인다. `-p`는 지정한 등급과 그보다 심각한 등급을 모두 보여 주므로 warning(4)이면 0부터 4까지 나온다. 아래는 같은 파일에서 뽑은 것이다.

```text
Jan 01 02:14:04 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:09 web-01 demo-api[4212]: Retrying database connection (attempt 2 of 5)
Jan 01 02:14:34 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:34 web-01 demo-api[4212]: Fatal: dependency database.service not ready after 30s
Jan 01 02:14:34 web-01 systemd[1]: demo-api.service: Failed with result 'exit-code'.
Jan 01 02:14:37 web-01 systemd[1]: demo-api.service: Scheduled restart job, restart counter is at 1.
Jan 01 02:15:07 web-01 systemd[1]: demo-api.service: Start request repeated too quickly.
Jan 01 02:15:07 web-01 systemd[1]: Failed to start demo-api.service - Demo API server.
Jan 01 02:15:07 web-01 systemd[1]: demo-api.service: Failed with result 'start-limit-hit'.
```

`Retrying` 줄은 `PRIORITY=4`라 warning에 걸렸다. 회색 지대의 재시도 문구를 남기려면 등급을 의도적으로 warning으로 두면 된다.

시간으로 좁힐 때는 `--since`와 `--until`을 쓴다. 장애가 난 시각 전후 1분만 자르면 이렇게 8줄로 줄어든다.

```bash
journalctl --file=demo.journal --no-pager --since "2027-01-01 02:14:00" --until "2027-01-01 02:14:35"
```

```text
Jan 01 02:14:03 web-01 systemd[1]: Started demo-api.service - Demo API server.
Jan 01 02:14:03 web-01 demo-api[4212]: [INFO] listening on 0.0.0.0:8080 workers=2
Jan 01 02:14:04 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:09 web-01 demo-api[4212]: Retrying database connection (attempt 2 of 5)
Jan 01 02:14:34 web-01 demo-api[4212]: [ERROR] db connect failed: dial tcp 10.0.4.12:5432: connect: connection refused
Jan 01 02:14:34 web-01 demo-api[4212]: Fatal: dependency database.service not ready after 30s
Jan 01 02:14:34 web-01 systemd[1]: demo-api.service: Main process exited, code=exited, status=1/FAILURE
Jan 01 02:14:34 web-01 systemd[1]: demo-api.service: Failed with result 'exit-code'.
```

부팅 단위로 보려면 `-b`를 쓴다. `-b`는 현재 부팅, `-b -1`은 직전 부팅, `-b -2`는 그 전 부팅이다. 직전 부팅 기록은 저널이 `/var/log/journal`에 영구 저장일 때만 남으므로, 메모리 저장으로 돌고 있으면 `-b -1`은 찾을 게 없다. `--list-boots`는 저널에 들어 있는 부팅 목록을 보여 준다. 여기서는 `/proc/sys/kernel/random/boot_id` 값을 `_BOOT_ID=`에 넣었더니 이렇게 나왔다.

```text
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 2e3c58fe7ae349d8a161c0de368a15ab Fri 2027-01-01 02:13:40 KST Fri 2027-01-01 02:15:07 KST
```

PID로 좁힐 때는 filter 문법으로 `_PID=4212`를 인자에 그냥 쓴다. `journalctl _PID=4212 -n 2`는 그 프로세스가 남긴 최근 두 줄을 보여 줬다. 필드 이름은 대소문자를 구분하고, 같은 필드를 여러 번 쓰면 OR, 다른 필드를 나란히 쓰면 AND, `+`는 앞뒤 조건을 OR로 묶는다. `-t sshd`는 `SYSLOG_IDENTIFIER=`를 거르는 옵션이고 `-k`는 커널 메시지만 본다. `-r`은 최신이 위로 오게 뒤집고, `-g`는 MESSAGE 안에서 정규식 검색을 한다. `-g "Fatal|start-limit"`로 치니 Fatal 줄과 start-limit-hit 줄만 나왔다. `-F SYSLOG_IDENTIFIER`는 이 저널에 어떤 식별자가 있는지 값 목록을 보여 줬다.

```text
demo-api
systemd
sshd
```

출력 형식을 바꾸면 필드 전체를 볼 수 있다. `-o verbose`는 항목 하나를 필드 이름과 값으로 모두 펼치고, `-o json`은 같은 내용을 JSON 한 줄로 준다.

```bash
journalctl --file=demo.journal --no-pager -o verbose -n 1
```

```text
Fri 2027-01-01 02:15:07.803000 KST [s=a6a9e1554a4b4eef9a86a0a284b39059;i=e;b=2e3c58fe7ae349d8a161c0de368a15ab;m=1cdd6af52d78;t=663f12a469d78;x=4567846a821c9b9e]
    _BOOT_ID=2e3c58fe7ae349d8a161c0de368a15ab
    _TRANSPORT=journal
    _HOSTNAME=web-01
    _SYSTEMD_SLICE=system.slice
    _UID=0
    _GID=0
    _SYSTEMD_UNIT=demo-api.service
    _SYSTEMD_CGROUP=/system.slice/demo-api.service
    _PID=1
    SYSLOG_IDENTIFIER=systemd
    PRIORITY=3
    MESSAGE=demo-api.service: Failed with result 'start-limit-hit'.
```

`-o json`은 각 항목을 JSON 한 줄로 뽑는다. 키는 `MESSAGE`, `PRIORITY`, `SYSLOG_IDENTIFIER` 같은 기본 필드, `_SYSTEMD_UNIT`, `_PID`, `_UID`, `_GID`, `_BOOT_ID`, `_HOSTNAME`, `_TRANSPORT`, `_SYSTEMD_CGROUP`, `_SYSTEMD_SLICE` 같은 신뢰 필드, `__CURSOR`, `__MONOTONIC_TIMESTAMP`, `__REALTIME_TIMESTAMP`, `__SEQNUM`, `__SEQNUM_ID`다. 밑줄 두 개짜리 셋은 journal 파일이 매기는 위치와 시각이다. 카탈로그가 없어서 `-x`를 줘도 줄이 그대로였고, `--utc`를 주면 `2026-12-31T17:15:07+00:00`처럼 UTC로 찍힌다.

자주 쓰는 옵션을 표로 묶으면 이렇다.

| 옵션 | 하는 일 |
| --- | --- |
| `-u 유닛` | 그 유닛의 로그와 유닛에 대한 systemd 메시지 |
| `-b` / `-b -1` | 이번 부팅 / 직전 부팅 |
| `-p warning` | warning 이상(0부터 4까지) |
| `--since` / `--until` | 시각 범위. `today`, `"1 hour ago"`도 받는다 |
| `-n 50` / `-f` | 최근 50줄 / 새 줄 따라가기 |
| `-t 이름` | 보낸 주체의 식별자 이름으로 거르기 |
| `-k` | 커널 메시지만(dmesg에 해당) |
| `_PID=4212` | 필드 값으로 거르기. `-u`도 내부적으로 필드 조건이다 |
| `-g 패턴` | MESSAGE에서 정규식 검색 |
| `-o verbose` / `-o json` | 모든 필드 보기 / JSON 출력 |
| `-r` | 최신 항목이 위로 |
| `--disk-usage` | 저널이 쓰는 용량 |
| `--vacuum-size` | 500M처럼 크기를 주면 그 아래로 오래된 저널 삭제 |
| `--verify` | journal 파일 손상 검사 |
| `-F 필드` | 그 필드에 들어 있는 값 목록 |

일반 사용자는 기본적으로 자기 세션 로그와 일부 시스템 로그만 본다. 시스템 전체 저널을 보려면 root이거나 `systemd-journal` 그룹에 넣는다. `journalctl`을 파이프나 스크립트에서 쓸 때는 `--no-pager`를 붙여야 less가 끼어들지 않는다.

장애가 났을 때 실제로 치는 순서는 이렇게 된다.

1. `systemctl --failed`로 실패한 유닛을 찾는다. 여기에 없으면 아직 살아 있는데 응답만 없는 서비스일 수 있다.
2. `systemctl status demo-api --no-pager`로 `Active:`와 `Main PID:`, 마지막 몇 줄, 종료 코드(`status=1/FAILURE`, `signal=KILL`)를 본다. status는 최근 10줄만 보여 준다.
3. `journalctl -u demo-api -b -p warning --no-pager`로 전체 기간의 경고 이상을 본다. 부팅 직후라면 `-b`를 붙인다.
4. 사고 시각을 알면 `--since "2027-01-01 02:14:00" --until "2027-01-01 02:14:35"`로 자르고, 특정 프로세스가 의심되면 `_PID=`로 좁힌다.
5. 출처가 의심스러우면 `-o verbose`로 `_SYSTEMD_UNIT`, `_PID`, `_EXE`를 확인한다.
6. `start-limit-hit`이면 원인을 고친 뒤 `systemctl reset-failed demo-api` → `systemctl start demo-api`. `systemctl restart`는 reset-failed를 대신해 주지 않는다.

## cgroup v2와 OOM killer, 137을 봤을 때

systemd는 유닛마다 cgroup을 하나씩 배정하고 그 안에서 프로세스를 관리한다. `/proc/self/cgroup`이 `0::/shell` 한 줄인 것은 컨트롤러가 여러 계층으로 나뉘던 cgroup v1이 아니라 단일 계층인 cgroup v2를 쓴다는 표시다. `/proc/cgroups`의 모든 컨트롤러도 `hierarchy`가 0으로 나왔다. systemd 아래에서 유닛의 cgroup은 보통 `/sys/fs/cgroup/system.slice/demo-api.service/` 같은 경로에 잡히고, `systemctl status demo-api`가 보여 주는 Memory와 CPU, Tasks가 이 디렉터리의 계정 파일에서 나온다. 전체 유닛의 자원 사용량을 top처럼 보는 `systemd-cgtop`도 있다.

유닛 파일의 자원 설정은 커널 문서가 정한 cgroup v2 파일에 그대로 대응한다. `systemd.resource-control(5)`에 따르면 `MemoryHigh=`는 memory.high로 메모리를 압박하며 줄이고, `MemoryMax=`는 memory.max로 단단한 상한이며 넘으면 그 cgroup 안에서 OOM killer가 돈다. `CPUQuota=50%`는 cpu.max에 50000/100000으로 적히고, `TasksMax=`는 pids.max에 들어간다. 커널 cgroup v2 문서는 memory.max에 대해 "메모리 사용이 한도에 닿고 줄일 수 없으면 그 cgroup에서 OOM killer가 불린다"고 적고, `memory.events`의 `oom_kill`은 그 cgroup에서 OOM killer가 죽인 프로세스 수를 센다. pids.max는 그 cgroup에서 만들 수 있는 태스크 수의 상한이다.

137은 SIGKILL의 흔적이지만 보낸 쪽은 여러 곳일 수 있다. 관리자가 `kill -9`를 쳤을 수도, systemd가 정지 타임아웃 뒤에 보냈을 수도, kernel OOM killer가 선택했을 수도 있다. 137이라는 값만으로는 셋이 갈리지 않는다. OOM이라면 `journalctl -k -b --no-pager`에 `Killed process 4212 (demo-api)`처럼 이름과 PID가 찍히고 `CONSTRAINT_MEMCG` 제약 줄이 같이 나온다. systemd는 유닛 결과에 `oom-kill`을 남긴다. 컨테이너의 `--memory` 상한도 마찬가지라 앱이 아무 로그 없이 137로 죽으면 커널 로그와 `memory.events`를 확인한다.

## 컨테이너와 WSL과 알파인은 무엇이 다른가

여기까지는 systemd가 PID 1로 도는 보통 리눅스 서버의 이야기다. 그런데 systemd가 없는 리눅스도 있고, 있어도 아직 안 켜진 환경이 있다.

systemd가 PID 1 자리에 없으면 `systemctl`은 bus에 붙지도 못하고 실패한다. 실제로 친 결과다.

```text
System has not been booted with systemd as init system (PID 1). Can't operate.
Failed to connect to system scope bus via local transport: Host is down
systemctl exit=1
```

`systemctl --user`는 사용자 버스가 없어 다른 문구로 실패했다.

```text
Failed to connect to user scope bus via local transport: $DBUS_SESSION_BUS_ADDRESS and $XDG_RUNTIME_DIR not defined
```

Docker나 Podman 컨테이너는 이미지의 ENTRYPOINT나 CMD가 PID 1이 된다. 그래서 앱 컨테이너 안에는 systemd가 없는 경우가 대부분이고, 로그는 앱이 stdout으로 뱉어 `docker logs`나 `kubectl logs`가 받는다. 컨테이너 안에서 systemd를 꼭 쓰려면 `/sbin/init`을 PID 1로 띄우고 `/run`을 tmpfs로 마운트하는 등 부팅에 필요한 배치를 해야 하고, 이미지에 systemd가 들어 있어야 한다. 알파인 기반 이미지에는 없다. 컨테이너에서 systemd가 없다고 해서 cgroup이 없는 건 아니다. 컨테이너 자체가 부모 쪽 cgroup에 들어가 있어 메모리와 CPU 한도는 커널이 그대로 건다.

알파인 리눅스는 systemd 대신 OpenRC를 쓴다. OpenRC에서는 `rc-service sshd start`, `rc-service networking stop`, `rc-service chronyd status`로 서비스를 다루고, `rc-status`로 현재 런레벨 서비스 상태를 보고, `rc-update add sshd default`로 부팅 시 자동 시작을 등록한다. `systemctl`과 `journalctl`이 없으니 로그는 `/var/log/messages`와 `dmesg`를 본다. 컨테이너 이미지 크기를 줄이려는 사람이 많아 알파인을 쓰지만, 데비안용 systemd 유닛 파일과 `journalctl` 명령을 그대로 가져다 쓸 수는 없다는 점을 먼저 알아야 한다. Void 리눅스는 runit, Devuan은 sysvinit처럼 systemd를 빼고 가는 배포판도 있다.

윈도우의 WSL 2는 최근 버전에서 systemd를 지원한다. 마이크로소프트 문서에 따르면 WSL 버전 0.67.6 이상에서 `/etc/wsl.conf`에 `[boot]` 아래 `systemd=true`를 적고 `wsl.exe --shutdown`으로 재시작하면 systemd가 돈다. 최신 우분투를 `wsl --install`로 깔면 systemd가 기본이라고 문서는 말한다. WSL 1이나 예전 WSL에서는 systemd가 없어 위의 "not booted with systemd" 메시지를 보게 된다. GUI가 있는 데스크톱 배포판(우분투 데스크톱, 리눅스 민트, 페도라 워크스테이션, 칼리)도 PID 1은 systemd이고 graphical.target까지 올라가며, 같은 systemd 유닛과 journalctl을 쓴다. 다만 데스크톱에서는 `systemctl --user`로 로그인 세션의 유닛을 따로 다루는 일이 많다. 사용자 유닛은 `~/.config/systemd/user/`에 두고 `systemctl --user enable --now`로 켜며, 로그아웃 뒤에도 돌게 하려면 `loginctl enable-linger 사용자`를 쓴다.

배포판별 차이를 한 표로 묶으면 이렇다.

| 환경 | init과 로그 |
| --- | --- |
| 우분투, 데비안, 페도라, RHEL, 록키, 알마, 아치, 민트, 칼리, NixOS | systemd가 PID 1. `systemctl`, `journalctl` |
| 알파인 | OpenRC. `rc-service`, `rc-update`, `rc-status`. `/var/log/messages`, `dmesg` |
| Void, Devuan | runit 또는 sysvinit. systemd 명령 없음 |
| Docker, Podman 컨테이너 | 이미지 ENTRYPOINT가 PID 1. 보통 systemd 없음. 표준 출력을 `docker logs`로 |
| WSL 2 | `/etc/wsl.conf`에 `systemd=true`로 켜면 systemd PID 1. 기본은 꺼진 경우가 있음 |
| WSL 1 | systemd 없음 |

## 사람들이 자주 묻는 질문

<details markdown="1">
<summary><strong>Q> systemctl status의 status=1/FAILURE와 code=killed, signal=TERM은 무슨 차이인가요?</strong></summary>

`status=1/FAILURE`는 프로그램이 스스로 종료 코드 1을 내고 끝났다는 뜻이다. `code=killed, signal=TERM`은 프로그램이 SIGTERM(15) 시그널로 끝났다는 뜻이고, 셸이 보는 숫자로는 143이다. 뒤의 문구는 systemd가 프로세스의 종료를 커널이 시그널로 처리했다고 본 것이다. 프로그램 로그에 원인이 찍혀 있으면 첫 번째, 없이 뚝 끊겼다면 두 번째를 의심한다. `signal=KILL`이면 137이고 타임아웃이나 OOM이 흔하다.

</details>

<details markdown="1">
<summary><strong>Q> journalctl -u 했는데 "No journal files were found"가 나옵니다</strong></summary>

그 호스트에 journal 파일이 없거나 지금 계정이 읽지 못하는 경우다. 컨테이너처럼 systemd-journald가 돌지 않는 환경이 대표적이다. 일반 서버라면 root이거나 `systemd-journal` 그룹으로 실행해 보고, `journalctl --disk-usage`로 저널이 0B인지 확인한다. 0B면 journald가 안 돌거나 `Storage=none`이다. `systemctl status systemd-journald`로 상태를 보고 `/etc/systemd/journald.conf`의 `Storage=`를 확인한다. 재부팅 뒤 로그가 사라졌다면 `/var/log/journal` 디렉터리가 없어 `/run/log/journal` 메모리 저장으로 갔을 가능성이 크다.

</details>

<details markdown="1">
<summary><strong>Q> 서비스가 repeated too quickly 메시지를 내고 안 뜹니다</strong></summary>

`StartLimitIntervalSec=` 시간 안에 `StartLimitBurst=`번을 넘겨 시작해서 systemd가 재시도를 포기했다는 뜻이고 결과는 `start-limit-hit`이다. 먼저 `journalctl -u 유닛 -b -p warning`으로 왜 죽는지 원인을 고친다. 그다음 `systemctl reset-failed 유닛`으로 실패 횟수를 지우고 `systemctl start 유닛`을 한다. 재시작이 너무 빨라 원인이 안 보이면 `RestartSec=`을 늘리거나 `RestartSteps=`와 `RestartMaxDelaySec=`로 간격을 늘려 잡는다.

</details>

<details markdown="1">
<summary><strong>Q> 컨테이너에서 systemctl이 not booted with systemd 오류로 안 됩니다</strong></summary>

컨테이너의 PID 1이 systemd가 아니어서 systemctl이 붙을 버스가 없다는 뜻이다. 컨테이너 안에서 systemd를 쓰려면 이미지에 systemd를 넣고 `/sbin/init`을 PID 1로 띄우는 설정을 따로 해야 한다. 그렇지 않으면 컨테이너에서는 `docker logs`나 `kubectl logs`로 로그를 보고, 프로세스는 `ps`와 `/proc`으로 확인한다. 호스트에서 이 컨테이너를 돌보고 있다면 서비스 관리는 호스트의 systemctl이 맡는다.

</details>

## 오늘 다룬 도구와 출처

[Linux 카테고리](/categories/linux/)의 다섯 번째 글이고, 3강 [리눅스 디렉토리 구조와 FHS](/2026/12/30/linux-basic-03-fhs-directory-map/)에서 `/proc`, `/run`, `/var/log`의 자리를, 4강 [리눅스 패키지 관리자](/2026/12/31/linux-basic-04-package-managers/)에서 패키지가 두는 유닛 파일과 journald 설정 위치를 다뤘다. 다음 6강에서는 파이프와 grep, sed, awk로 로그를 걸러 보겠다.

2027-01-01에 확인했다. 외부 출처는 [systemd.service(5)](https://manpages.debian.org/trixie/systemd/systemd.service.5.en.html), [systemctl(1)](https://manpages.debian.org/trixie/systemd/systemctl.1.en.html), [journalctl(1)](https://manpages.debian.org/trixie/systemd/journalctl.1.en.html), [systemd.exec(5)](https://manpages.debian.org/trixie/systemd/systemd.exec.5.en.html), [systemd.kill(5)](https://manpages.debian.org/trixie/systemd/systemd.kill.5.en.html), [systemd.unit(5)](https://manpages.debian.org/trixie/systemd/systemd.unit.5.en.html), [systemd.timer(5)](https://manpages.debian.org/trixie/systemd/systemd.timer.5.en.html), [systemd.time(7)](https://manpages.debian.org/trixie/systemd/systemd.time.7.en.html), [systemd.journal-fields(7)](https://manpages.debian.org/trixie/systemd/systemd.journal-fields.7.en.html), [journald.conf(5)](https://manpages.debian.org/trixie/systemd/journald.conf.5.en.html), [systemd.resource-control(5)](https://manpages.debian.org/trixie/systemd/systemd.resource-control.5.en.html), [systemd-cgtop(1)](https://manpages.debian.org/trixie/systemd/systemd-cgtop.1.en.html), [signal(7)](https://manpages.debian.org/trixie/manpages/signal.7.en.html), [proc_pid_status(5)](https://manpages.debian.org/trixie/manpages/proc_pid_status.5.en.html), [ps(1)](https://manpages.debian.org/trixie/procps/ps.1.en.html), [top(1)](https://manpages.debian.org/trixie/procps/top.1.en.html), [bash(1)](https://manpages.debian.org/trixie/bash/bash.1.en.html), [커널 cgroup v2 문서](https://docs.kernel.org/admin-guide/cgroup-v2.html), [journal export 형식](https://systemd.io/JOURNAL_EXPORT_FORMATS/), [ArchWiki systemd](https://wiki.archlinux.org/title/Systemd), [ArchWiki journal](https://wiki.archlinux.org/title/Journal), [알파인 OpenRC 안내서](https://docs.alpinelinux.org/user-handbook/0.1a/Working/openrc.html), [WSL의 systemd 문서](https://learn.microsoft.com/en-us/windows/wsl/systemd)를 참고했다.
