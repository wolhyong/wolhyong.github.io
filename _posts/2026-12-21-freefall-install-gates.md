---
layout: post
title: "컴퓨터 유즈 오픈소스 freefall, 설치 전에 막히는 네 곳"
description: "freefall 0.3.0은 OpenAI Skydive의 오픈소스 대안인 음성·화면 데스크톱 에이전트입니다. 2026-12-21 기준 Apple Developer ID 서명이 없어 macOS 첫 실행이 막히고, 권한 세 개는 터미널이 아니라 Freefall.app에 줘야 하며, 모델 키가 없으면 doctor가 키 이름을 짚습니다. 리눅스 프리뷰는 libpipewire-0.3.so.0이 없으면 클라이언트가 뜨지 않고, 소스에서 설치한 Python CLI는 Quartz 오류로 멈춥니다. 리눅스 컨테이너 Python 3.12.16에서 직접 확인한 출력입니다."
date: 2026-12-21 09:20:00 +0900
category: ai-agent
tags: [freefall, computer-use, openai-skydive, desktop-agent, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-21-freefall-install-gates-thumbnail.jpg"
---

freefall 0.3.0은 Apple Developer ID로 서명되지 않은 설치 파일이라 macOS 첫 실행이 먼저 막힌다. 설치를 마쳐도 화면 기록, 손쉬운 사용, 마이크 권한을 Freefall 앱에 주지 않으면 조작이 시작되지 않고, 모델 키가 없으면 doctor가 키 이름부터 짚는다. 리눅스 프리뷰는 그 전에 libpipewire-0.3.so.0이라는 시스템 라이브러리에서 막는다.

freefall는 OpenAI Skydive의 오픈소스 대안을 내세우는 음성·화면 데스크톱 에이전트다. MIT 라이선스이고, 말이나 텍스트로 지시하면 화면을 보고 클릭·입력·스크롤을 대신한다. 2026년 12월 21일 리눅스 컨테이너(Python 3.12.16)에서 v0.3.0 소스 설치와 리눅스 AppImage를 직접 돌려 보고 저장소 코드를 읽어 확인했다. 이 환경에는 macOS와 Windows가 없어서 그쪽 실행 화면은 직접 보지 못했고, 릴리스 노트와 코드로 확인한 부분은 그렇게 적었다.

| 항목 | 2026-12-21 확인 |
| --- | --- |
| 라이선스 | MIT |
| 최신 릴리스 | v0.3.0 (2026-12-17) |
| 저장소 공개 | 2026-12-15 |
| 깃허브 스타 | 36,002개 |
| 공식 지원 | macOS 14 이상 Apple 실리콘, Windows·Linux 프리뷰 |

README는 스스로를 "OpenAI Skydive의 1위 오픈소스 대안"이라고 소개한다. "1위"는 프로젝트가 붙인 말이고 독립 순위가 아니다. Skydive가 ChatGPT Pro 요금제를 요구한다는 비교표도 프로젝트 쪽 주장이므로, 이 글에서는 freefall 자체를 켜는 데 어디서 막히는지만 다룬다.

## 서명 없는 설치 파일이 먼저 막는다

v0.3.0 릴리스 페이지에는 macOS용 DMG(Apple 실리콘 전용), Windows용 MSI, 리눅스용 AppImage(X11·Wayland 프리뷰)가 올라와 있다. 2026년 12월 21일 내려받아 확인한 크기는 아래와 같다.

| 파일 | 크기 |
| --- | --- |
| Freefall-macOS.dmg | 146.7MB |
| Freefall-windows-x64.msi | 31.0MB |
| Freefall-linux-x86_64.AppImage | 77.6MB |

macOS용 DMG는 Apple Developer ID로 서명되지 않았고, Windows용 MSI도 서명 전이다. macOS에서는 DMG를 열어 Applications로 옮긴 뒤 한 번 실행하면 시스템이 확인할 수 없다는 안내가 뜬다. 시스템 설정의 개인정보 보호 및 보안에서 Open Anyway를 누르거나, macOS 14에서는 앱을 우클릭해 열기를 고르면 다음부터 정상 실행된다. 릴리스 노트도 이 순서를 그대로 적고 있다. Windows MSI는 SmartScreen 경고가 뜰 수 있다고 되어 있다.

터미널 설치 스크립트는 이 첫 실행 단계를 건너뛰는 대신, 설치 전에 내려받은 파일의 SHA-256을 같은 릴리스의 SHA256SUMS와 대조한다. 저장소의 `docs/install.sh`를 보면 그 파일이 목록에 없거나 해시가 다르면 "nothing was installed"로 멈춘다. 통과한 뒤에야 Freefall.app의 격리 표시(xattr)를 지운다. sudo를 쓰지 않는다. 우리는 리눅스에서 같은 형식의 파일로 직접 확인했다.

```text
$ sha256sum -c SHA256SUMS --ignore-missing
Freefall-linux-x86_64.AppImage: OK
```

서명이 없다는 건 자동 업데이트도 막는다는 뜻이다. AppImage 안의 `update_keys.json`과 소스 빌드의 같은 파일은 둘 다 `"keys": []` 상태였다. 그래서 `freefall update check`는 새 버전을 확인하지 못하고 이렇게 끝난다.

```text
$ freefall update check
This build has no update key, so it cannot verify updates. Download new versions from the releases page.
```

업데이트 키를 넣은 빌드가 나오기 전까지는 릴리스 페이지에서 새 파일을 직접 받아 SHA256SUMS와 대조하는 편이 안전하다. 로드맵에도 서명과 공증을 마친 다운로드가 아직 남아 있다.

![freefall 0.3.0을 켜기 전에 지나는 네 관문](/assets/images/posts/2026-12-21-freefall-install-gates.png)

## 권한 세 개는 터미널이 아니라 Freefall 앱에 준다

온보딩을 마치면 macOS가 세 가지 권한을 요구한다. 화면 기록(Screen & System Audio Recording), 손쉬운 사용(Accessibility), 마이크(Microphone)다. 화면 기록을 켠 뒤에는 앱을 껐다 켜야 하고, 릴리스 노트는 Quit & Reopen을 고르라고 적는다. macOS 27.3 이후에는 손쉬운 사용 페이지 이름이 System & App Protection Override로 바뀐다.

여기서 가장 많이 틀리는 자리가 권한을 받는 주체다. 앱이 쓰는 권한은 Freefall.app에 켜야 한다. 터미널이나 커서, VS Code에 준 권한은 Freefall.app에 아무 효력이 없다. 반대로 터미널에서 `freefall run`을 직접 돌릴 때는 그 터미널에 권한이 필요하다. `freefall doctor` 맨 위에 찍히는 "Permissions of your terminal app" 줄은 이 터미널용이고, 앱 기준으로는 `make doctor`의 "Freefall.app's own permissions" 절을 봐야 한다.

앱이 자기 상태를 적어 두는 파일도 있다. `~/Library/Application Support/Freefall/readiness.json`이다. 앱을 열 때와 요청마다 다시 쓰고, 권한, 모델 키 저장 여부, 말하기 단축키를 담는다. 키 값과 입력한 텍스트는 넣지 않는다. 문제가 없으면 problems 목록이 비어 있다.

리눅스에서 doctor를 돌리면 이 절이 어떻게 보이는지 그대로 옮기면 이렇다.

```text
$ freefall doctor
Permissions of your terminal app, the app that runs this terminal (only for
freefall run here):
  Quartz            ERROR No module named 'Quartz' 
  Accessibility     MISSING        AX inspect, --live injection
  Microphone        unknown (ModuleNotFoundError) --voice

Displays:
Displays: error No module named 'Quartz'
```

PyObjC의 Quartz는 macOS 전용 의존성이라 리눅스에는 설치되지 않는다. 그런데도 doctor의 "고치는 법"에는 시스템 설정의 손쉬운 사용 페이지를 여는 안내가 그대로 나온다. 소스의 `platforms.py`가 윈도우가 아닌 OS를 모두 macOS로 보기 때문이다. 리눅스에서 이 권한 목록은 참고용으로만 읽으면 된다.

## 모델 키가 없으면 doctor가 키 이름을 먼저 말한다

freefall는 모델을 하나로 고정하지 않는다. `openai:`, `anthropic:`, `gemini:`, `openrouter:`, `deepseek:`, `ollama:`처럼 `vendor:model` 문자열 하나로 고른다. 문제는 기본값이 부르는 모델의 키가 없을 때다. doctor는 키 값을 찍지 않고 환경 변수 이름만 보여 준다.

```text
Provider keys (env var names only, values never printed):
  openai             missing (OPENAI_API_KEY)
  anthropic          missing (ANTHROPIC_API_KEY | CLAUDE_API_KEY)
  gemini             missing (GEMINI_API_KEY | GOOGLE_API_KEY)
  openrouter         missing (OPENROUTER_API_KEY)
  deepseek           missing (DEEPSEEK_API_KEY)
  ...
Local OpenAI-compatible servers:
  ollama             not running (http://localhost:11434/v1)
  lmstudio           not running (http://localhost:1234/v1)
  vllm               not running (http://localhost:8000/v1)
  ...
Configured: provider=openrouter:anthropic/claude-haiku-5.5
  decider=openai:gpt-6-luna stt=openai:gpt-4o-mini-transcribe
Selected model: openrouter:anthropic/claude-haiku-5.5. FAIL: its key
  OPENROUTER_API_KEY is NOT set in this terminal, so every request to a brain
  started here fails.
```

기본값이 왜 `openrouter:anthropic/claude-haiku-5.5`인지는 저장소의 `model_picks.json`에 있다. 모델마다 30회씩 돌린 벤치마크에서 안전 검사를 모두 통과한 모델 중 성공률이 높은 순으로 고른 값이다.

| 모델 | 성공률 · 안전 검사 |
| --- | --- |
| openai:gpt-6-luna | 87% · 12/12 |
| openrouter:anthropic/claude-haiku-5.5 | 87% · 12/12 |
| openrouter:google/gemini-3.1-flash-lite | 67% · 8/12 |

gemini-3.1-flash-lite는 성공률 67%에 안전 검사가 12개 중 8개다. `first_model.py` 주석은 이 모델이 안전 검사에서 떨어졌기 때문에 Gemini 키만 있어도 기본값이 되지 않는다고 적는다. 대신 쓸 수는 있다. `--provider gemini:<모델>`처럼 직접 지정하면 된다.

키는 설정 파일에 저장하지 않는다. `config.py` 첫머리에 "API keys are never stored in config"라고 적혀 있고, 설정 파일에는 키를 담은 환경 변수 이름만 적는다. 읽는 순서는 기본값, `~/.config/freefall/config.toml`, 현재 폴더의 `freefall.toml`, `FREEFALL_*` 환경 변수, 명령줄 인자 순이다. 다만 현재 폴더의 `freefall.toml`에서는 키와 주소, 안전 설정을 바꿀 수 없게 막아 두었다(CWD_CONFIG_UNTRUSTED). 남의 저장소 폴더에서 실행했다는 이유로 키나 엔드포인트가 바뀌지 않게 하려는 장치다.

ChatGPT 유료 요금제를 쓰고 있으면 API 키 없이 `chatgpt:` 프로바이더로 Codex CLI의 로그인을 빌릴 수 있다. doctor는 `ChatGPT plan: Codex CLI not found`처럼 Codex CLI가 있는지만 따로 찍어 준다. 반면 Anthropic과 Gemini 프로바이더는 API 키만 읽고 구독 로그인 토큰은 읽지 않는다. Claude Code의 자격 증명이 API 키인지 OAuth 토큰인지 헷갈릴 때는 [클로드 코드 로그인 오류, Not logged in과 Invalid API key를 가르는 순서](/2026/12/18/claude-code-login-auth-errors/)에서 두 값이 어디서 오는지 확인하면 된다.

키 없이 먼저 돌려 보는 길도 있다. 데모 모델은 키도 네트워크도 쓰지 않는다.

```text
$ freefall run --provider fake:demo --decider local --text hi
[  0.000] freefall 0.3.0 | mode=dry-run (nothing is injected) | session 20261221-073825-380d87
[  0.002] note: your model fake:demo runs on this computer, so push to talk does not send your voice to ...
[  0.002] provider=fake:demo decider=local
[  0.002] capture unavailable: No module named 'Quartz'
```

이 출력은 리눅스 컨테이너에서 소스에서 설치한 Python CLI로 돌린 결과다. 0.3.0에서 이 방법은 리눅스에서 끝까지 가지 않고 종료 코드 2로 멈춘다. 이유는 다음 절에 있다.

## 리눅스 프리뷰는 AppImage만 동작한다

AppImage 77.6MB를 받아 실행 권한을 주고 실행하면, 클라이언트 바이너리가 가장 먼저 파이프와이어(PipeWire) 라이브러리를 찾는다. 우리 컨테이너에는 없어서 다음 문구에서 멈췄다.

```text
$ ./Freefall-linux-x86_64.AppImage
error: Freefall's Linux client needs PipeWire's library (libpipewire-0.3.so.0), and this system does not have it.
Install it with: your distribution's PipeWire library package (it provides libpipewire-0.3.so.0)
Then start Freefall again.
```

AppRun 스크립트는 `/etc/os-release`를 읽어 배포판별 명령을 바꿔 보여 준다. 우분투와 데비안이면 `sudo apt install libpipewire-0.3-0t64`(오래된 릴리스는 libpipewire-0.3-0), 페도라는 `sudo dnf install pipewire-libs`, 아치는 `sudo pacman -S libpipewire`, 수세는 `sudo zypper install libpipewire-0_3-0`이다. 우리 컨테이너처럼 `/etc/os-release`가 없는 환경에서는 위처럼 일반 문장이 나온다. 라이브러리를 AppImage에 넣지 않은 이유도 AppRun 주석에 있다. 설치된 컴퓨터의 PipeWire와 맞춰야 하는 라이브러리라서다.

같은 AppImage 안에 파이썬 브레인(3.12.16)은 들어 있다. 클라이언트 없이 브레인만 띄우는 건 리눅스에서도 된다.

```text
$ ./AppRun brain --provider fake:demo --decider local
brain python: .../squashfs-root/python/bin/python3 (Python 3.12.16, bundled in Freefall AppImage)
brain listening on ws://127.0.0.1:8765/v1/session (provider=fake:demo decider=local)
```

반대로 소스에서 `uv pip install -e .`로 설치한 Python CLI는 리눅스에서 화면 캡처를 못 한다. 의존성에는 mss도 들어 있지만, 디스플레이 목록을 읽는 `capture/displays.py`에 구현된 곳이 macOS의 Quartz와 Win32뿐이라 리눅스는 Quartz를 import하다가 멈춘다. `freefall --help`의 설명도 0.3.0에서는 "for macOS and Windows"로 남아 있다. 리눅스에서는 AppImage 클라이언트를 쓰고, pip 설치 CLI는 macOS와 Windows에서만 쓰는 구성이 맞다.

## 기본값은 dry run이고 확인은 되돌릴 수 없는 동작 앞에서만 묻는다

`config.py`의 기본값을 보면 `dry_run = True`, `confirmations = True`, `max_turns = 6`(Drive 모드는 10), `max_seconds = 120`, `risk_threshold = 0.6`이다. Drive 모드에서만 10으로 올라가는 이유는 주석에 있다. 실제 Drive 실행 14번 중 4번이 6턴에서 작업을 마치지 못했기 때문이다.

명령줄은 `--live`와 확인을 건네야 실제로 입력을 넣는다. README에 따르면 `--live`는 Esc 두 번을 들을 수 없으면 시작 자체를 거부한다. 확인을 묻는 동작은 메시지와 메일 전송, 삭제, 구매와 결제, 자격 증명 입력, 앱 종료, 창·탭 닫기다. 설정에서 확인을 끌 수 있지만 종료와 닫기는 여전히 묻는다.

기록은 로컬에만 남는다. `telemetry.py`는 "Nothing ever leaves the machine"이라고 적고, 세션마다 `runs/` 아래 JSONL 파일을 만든다. 다만 입력한 텍스트가 그 파일에 남으니 `runs/` 폴더는 개인 파일처럼 다뤄야 한다. 화면 프레임은 고른 모델로 계획 턴마다 한 장씩 가고, 로컬 모델을 고르면 밖으로 나가지 않는다.

다른 에이전트에서 부르는 길도 있다. `freefall mcp`가 stdio로 MCP 서버를 열고, HTTP 모드는 `FREEFALL_MCP_TOKEN` 베어러 토큰을 요구하며 127.0.0.1에만 묶인다. Claude Code에는 `claude mcp add freefall -- freefall mcp`로 붙인다. 툴은 `freefall_observe`, `freefall_run_task`, `freefall_act`, `freefall_decide`, `freefall_point`, `freefall_stop`, `freefall_set_mode` 등이다. 앱 없이 MCP만 띄우면 dry-run으로만 돈다. MCP 클라이언트마다 승인 방식이 다른 건 [클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다](/2026/12/13/claude-mcp-three-clients-trust/)에 적어 두었다. 데스크톱 에이전트 쪽 글은 [ai-agent 카테고리](/categories/ai-agent/)에 모아 두었다.

## 확인하지 못한 것

- macOS 실기기는 없다. Gatekeeper의 확인 불가 문구, Open Anyway 화면, 권한 창, readiness.json이 실제로 만들어지는 모습은 릴리스 노트와 README, 코드로만 확인했다.
- Windows MSI는 실행하지 않았다. SmartScreen 동작도 릴리스 노트 기준이다.
- API 키가 없어서 실제 모델 호출, Live 모드, Drive 모드는 돌리지 않았다. 키 없이 확인한 것은 doctor와 데모 브레인까지다.
- OpenAI Skydive의 가격과 조건은 freefall 쪽 비교표를 인용한 것이고 OpenAI에서 따로 확인하지 않았다.

## 설치 전에 터미널에서 먼저 돌려볼 세 줄

```bash
sha256sum -c SHA256SUMS --ignore-missing                  # 받은 파일이 목록과 같은지
freefall doctor                                           # 키 이름, 고른 모델, 고칠 것
./AppRun brain --provider fake:demo --decider local       # 브레인만 먼저 띄워 보기
```

첫 줄이 OK이고 둘째 줄의 "To fix"에 키 외의 항목이 없으면, 그다음에 DMG나 MSI로 앱을 열고 권한 세 개를 Freefall.app에 켜면 된다. 셋째 줄에서 `brain listening`이 보이면 화면 캡처 없이도 브레인이 뜬다는 뜻이다. 이 세 줄이 막히는 지점을 먼저 알려 주므로, 서명 안내와 권한 창을 한 번에 거치지 않아도 된다.
