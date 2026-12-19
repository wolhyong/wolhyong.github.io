---
layout: post
title: "코덱스 샌드박스가 안 뜰 때, bwrap 네임스페이스 문구를 읽는 순서"
description: "bwrap: No permissions to create a new namespace 문구는 codex 설정 문제가 아니라 커널이 비특권 사용자 네임스페이스를 막았다는 신호입니다. codex-cli 0.179.0과 리눅스 컨테이너에서 확인한 진단 세 줄, doctor가 초록불인데 실행은 실패하는 이유, 설정 오타가 조용히 넘어가는 자리를 2026-12-19 기준으로 적었습니다."
date: 2026-12-19 09:20:00 +0900
category: chatgpt
tags: [codex-cli, sandbox, bubblewrap, docker, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-19-codex-sandbox-thumbnail.jpg"
---

```
bwrap: No permissions to create a new namespace, likely because the kernel does not allow non-privileged user namespaces. On e.g. debian this can be enabled with 'sysctl kernel.unprivileged_userns_clone=1'.
```

코덱스 CLI를 컨테이너나 CI 안에서 돌리면 만나는 한 줄이다. 이건 codex 설정이 틀렸다는 뜻이 아니라, 지금 돌고 있는 커널이 비특권 사용자 네임스페이스 만들기 자체를 거부했다는 뜻이다. 그래서 `config.toml`을 고치거나 재설치해도 같은 자리로 돌아온다. 확인은 `unshare -Ur true` 한 번이면 되고, 이 환경에서는 `unshare: unshare failed: Operation not permitted`가 나왔다.

확인 기준일은 2026년 12월 19일이다. npm에서 받은 `@openai/codex` 0.179.0(리눅스 x86_64 musl 빌드)을 uid 1000, 커널 6.12.118인 게스트 컨테이너에서 돌렸다. 아래 인용문은 전부 이 환경의 실행 출력에서 그대로 옮겼고, 실행해 보지 못한 부분은 못 했다고 적었다.

## 문구를 세 토막으로 나눠 읽는다

첫 토막은 `bwrap`이다. bubblewrap의 줄임말로, codex가 리눅스에서 파일과 네트워크를 가두는 데 쓰는 도구다. codex 바이너리 자신이 `codex-linux-sandbox`라는 이름으로 불려 그 역할을 한다. 이 환경에서 헬퍼의 도움말은 이렇게 시작했다.

```
CLI surface for the Linux sandbox helper.

Uses bubblewrap for filesystem isolation and seccomp for syscall filtering.
```

두 번째 토막이 진짜 원인이다. `No permissions to create a new namespace`는 bubblewrap이 샌드박스를 세우려고 namespace를 만드는 순간 커널이 거부했다는 말이다. 세 번째 토막, `sysctl kernel.unprivileged_userns_clone=1`은 데비안 계열에서 쓰던 옛 경로다. 이 커널에는 그 파일 자체가 없었다. `/proc/sys/kernel/apparmor_restrict_unprivileged_userns`도 마찬가지였다. 우분투 23.10 이후에서 자주 걸리는 경로인데, 파일이 없으면 그 문제도 아니다. 안내 문구에 적힌 명령을 그대로 붙였는데 `No such file or directory`가 나온다면, 원인은 다른 곳에 있다.

```
$ unshare -Ur true
unshare: unshare failed: Operation not permitted
$ cat /proc/sys/user/max_user_namespaces
0
```

| 확인할 것 | 이 환경의 결과 |
| --- | --- |
| `unshare -Ur true` | 권한 거부, 종료 1 |
| 네임스페이스 최대값 | 0 |
| `CapEff` | 0000000000000000 |
| `Seccomp` | 2 (필터 1개) |

세 줄이 같이 말하는 것은 하나다. 이 컨테이너는 권한을 모두 떼고 seccomp 필터를 건 채로 뜨고, 커널이 허용하는 사용자 네임스페이스 수가 0이다. 즉 codex가 무슨 설정을 들고 오든 bubblewrap은 시작할 수 없다.

## doctor가 초록불이어도 실행은 실패한다

여기서 제일 많이 헛짚는다. `codex doctor`를 돌리면 샌드박스 줄이 이렇게 나온다.

```
✓ sandbox      restricted fs + restricted network · approval OnRequest
```

초록 체크다. 그런데 같은 셸에서 `codex sandbox -- echo hi`를 돌리면 종료 코드 1과 함께 위의 bwrap 문구가 나온다. 재미있는 것은 설정을 바꿔도 이 줄이 따라 움직인다는 점이다. `sandbox_mode = "danger-full-access"`로 두면 doctor는 `⚠ sandbox filesystem unrestricted · network enabled`로 바뀌고, 상세 줄도 `unrestricted fs + enabled network`가 된다. 설정이 말하는 바를 읽어서 보여 준다는 뜻이다. 실행 가능 여부를 시험해서 초록불을 주는 게 아니다.

![설정 읽기, 실제 실행, doctor 점검이 각각 무엇을 보는지 갈라 놓은 도식](/assets/images/posts/2026-12-19-codex-sandbox-three-paths.png)

`codex sandbox` 하위 명령은 설정과도 무관하게 항상 bubblewrap을 감싼다. `danger-full-access`를 넣은 상태에서도 `codex sandbox -- bash -c 'echo ran'`은 같은 문구로 죽었다. 샌드박스를 못 세우면 그 명령은 실행되지 않는다. 이 명령으로 확인할 수 있는 것은 "이 커널에서 샌드박스가 뜨는가" 하나이고, 그 답이 지금은 아니다.

## 샌드박스 실패는 로그인 전에는 보이지 않는다

`codex exec`에서 같은 일이 벌어지는지 보려고 세 모드를 차례로 넘겨 봤다.

```
codex exec -s read-only "hi"
codex exec -s workspace-write "hi"
codex exec -s danger-full-access "hi"
```

셋 다 시작하자마자 `Error: Not logged in. Run codex login or set CODEX_API_KEY.`에서 멈췄다. 모델이 명령을 만들어야 샌드박스가 불리는데, 그 전에 자격 증명에서 막히기 때문이다. `-s` 도움말도 "executing model-generated shell commands"라고 적고 있다. 그래서 이 문제는 설치 직후가 아니라 로그인을 마친 뒤, 파일을 고치라고 시켰는데 아무 일도 안 일어나는 모양으로 처음 드러난다.

값을 틀리면 그 자리에서 걸린다. `-s bogus`를 주면 종료 코드 2와 함께 이 줄이 나온다.

```
error: invalid value 'bogus' for '--sandbox <SANDBOX_MODE>'
  [possible values: read-only, workspace-write, danger-full-access]
```

## 진단 중에 조용히 넘어가는 설정 세 가지

샌드박스 문구를 만나면 대개 설정을 의심하고 `config.toml`을 고친다. 그런데 이 파일은 잘못 적어도 세 가지 반응으로 갈린다.

| 설정 실수 | 평소 실행 | doctor에서 |
| --- | --- | --- |
| 문법 오류 | 즉시 종료 | 같음 |
| 값 오타 | 즉시 종료 | 같음 |
| 모르는 키 | 조용히 진행 | 경고 1건 |

문법 오류는 이렇게 나온다. 파일 경로와 위치가 같이 찍히니 그대로 찾아가면 된다.

```
Error: /path/to/config.toml:2:8: unclosed table, expected `]`
```

값 오타도 친절하다. 가능한 값 세 개를 그대로 알려 준다.

```
Error: unknown variant `bogus`, expected one of `read-only`, `workspace-write`, `danger-full-access`
in `sandbox_mode`
```

문제는 세 번째다. 모르는 키를 넣으면 `codex sandbox`는 조용하다. doctor에서만 `startup warnings 1`과 함께 이 줄이 붙는다.

```
Codex is ignoring 1 unrecognized configuration setting. Check for typos or deprecated settings.
user (/path/to/config.toml): `frobnicate` is ignored.
``` 설정을 고쳤는데 아무 변화가 없다면 doctor를 한 번 돌려 이 줄이 있는지부터 보는 편이 빠르다.

프로필 파일도 같은 함정이 있다. `-p tight`를 주면 `$CODEX_HOME/tight.config.toml`이 사용자 설정 위에 겹쳐 읽힌다. 기본 설정을 `read-only`로 두고 프로필에 `bogus`를 넣자 값 오류로 죽었으니, 파일이 실제로 읽히는 것은 확인했다. 반대로 없는 이름 `-p missing`을 주면 아무 안내 없이 그냥 진행한다. 오타로 다른 프로필을 쓰고 있어도 화면에는 티가 나지 않는다. 공식 문서의 우선순위도 CLI 플래그, 프로젝트 설정, 프로필, 사용자 설정, 클라우드 관리 설정, 시스템 설정, 내장 기본값 순이다. 내가 고친 파일이 위쪽에서 덮이고 있으면 아무리 고쳐도 반영되지 않는다.

## 컨테이너 안에서 계속 쓰려면

길은 세 가지다. 어느 쪽이든 샌드박스를 포기하는 양이 다르다.

첫째, 커널과 컨테이너 설정을 푼다. 이 문구가 오래 알려진 자리이고, 원인이 두 갈래로 보고돼 있다. 버블래프 저장소의 논의(#505)에서는 도커 기본 seccomp 필터가 네임스페이스 생성에 필요한 `clone`과 `unshare`를 막는다는 점을, 같은 논의와 codex 이슈(#16211, 0.117.0에서 WSL2 도커 안에서 같은 문구)에서는 우분투 24.04의 AppArmor 정책이 bwrap의 사용자 네임스페이스 생성을 막는다는 점을 든다. 그래서 현장에서 쓰이는 옵션이 `--security-opt seccomp=unconfined`와 `--security-opt apparmor=unconfined` 두 줄이다. `--privileged`도 같은 문구를 없애지만, 이 환경처럼 필요한 권한만 떼어 둔 곳에서는 너무 넓은 문을 연다.

이 환경의 세 줄이 그 두 갈래 중 어느 쪽인지도 말해 준다. seccomp 필터가 걸려 있고(`Seccomp: 2`), 권한 집합이 비어 있고(`CapEff: 0`), 사용자 네임스페이스 최대값이 0이다. 앞의 두 줄은 컨테이너 실행 옵션 쪽을, 마지막 한 줄은 커널 쪽을 가리킨다. 다만 이 컨테이너는 호스트에 손댈 수 없어 옵션을 바꿔 실제로 풀리는지까지는 확인하지 못했다.

둘째, 이미 바깥에서 격리된 환경이라고 판단되면 샌드박스를 아예 끈다. `--dangerously-bypass-approvals-and-sandbox`가 그 플래그이고, 도움말은 이렇게 경고한다. "Skip all confirmation prompts and execute commands without sandboxing. EXTREMELY DANGEROUS. Intended solely for running in environments that are externally sandboxed". 다만 이 플래그가 실제로 명령을 어떻게 실행하는지는 API 호출이 필요해서 여기서 확인하지 못했다. 확인한 것은 플래그가 존재하고 어떤 문구로 경고하는지까지다.

셋째, codex는 호스트에서 돌리고 컨테이너는 작업 대상으로만 둔다. 호스트에서는 bubblewrap이 정상으로 뜨니 샌드박스 모드 세 가지를 그대로 쓸 수 있다. 컨테이너 안에서 굳이 돌려야 하는 이유가 "도커 이미지에 도구를 다 넣어 뒀다" 정도라면, 이쪽이 설정을 건드리지 않고 끝나는 길이다.

확인한 범위는 리눅스 musl 빌드 0.179.0 하나다. 맥의 Seatbelt, 윈도우 샌드박스, WSL은 이 환경에서 만들 수 없어 재현하지 못했다. 로그인 뒤에 명령을 실행할 때 같은 문구가 뜨는지도 계정이 없어 보지 못했다. 그 단계에서 bwrap 문구가 남는다면 원인은 이 글의 세 줄이고, 다른 문구가 남는다면 샌드박스가 아니라 승인 정책 쪽이다.

같은 도구를 CI에 붙일 때 키를 어디에 두는지는 「codex exec를 CI에 붙일 때 OPENAI_API_KEY를 job 환경변수에 두면 안 되는 이유」(/2026/11/30/codex-exec-ci-api-key-environment/)에 적어 뒀다. 클라이언트마다 막히는 자리가 어떻게 다른지는 「클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다」(/2026/12/13/claude-mcp-three-clients-trust/)에 있다. 코덱스 관련 글은 [ChatGPT 카테고리](/categories/chatgpt/)에서 모아 볼 수 있다.
