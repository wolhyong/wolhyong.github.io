---
layout: post
title: "안티그래비티 CLI 설치 후 로그인, SSH와 CI에서 agy가 멈추는 자리"
description: "안티그래비티 CLI(agy) 1.6.4를 리눅스에서 설치해 직접 받은 문구로 로그인 막힘을 갈랐다. 터미널 없는 곳에서 agy를 부르면 bubbletea TTY 오류가 종료 코드 0으로 찍히고, 로그인 없이 agy -p를 부르면 인증 주소를 띄운 뒤 60초를 기다려 authentication timed out으로 끝난다. SSH 세션에서는 remote SSH session detected 문구와 함께 코드 직접 입력으로 바뀌고, GEMINI_API_KEY는 settings.json의 modelProvider를 같이 넣어야 먹는다. 2026-12-26 확인."
date: 2026-12-26 09:20:00 +0900
category: gemini
tags: [antigravity-cli, agy, oauth, ssh, headless, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-26-antigravity-cli-login-ssh-headless-thumbnail.jpg"
---

`agy --version`까지 찍히는데 그다음에서 멈춘다면, 안티그래비티 CLI는 로그인을 부르는 자리에 따라 다른 문구를 남긴다. 브라우저가 있는 데스크톱 터미널, SSH 원격, 터미널이 없는 CI, API 키를 쓰는 경우가 각각 다른 자리에서 막힌다. 표에서 화면에 남은 문구를 먼저 찾고 오른쪽으로 가면 된다.

| 화면에 남는 문구 | 그때 할 일 |
| --- | --- |
| command not found | PATH에 `~/.local/bin` 추가 |
| error opening TTY | 터미널 없는 자리다. `agy -p`로 |
| Authentication required | 주소 열고 코드 입력, 60초 |
| remote SSH session detected | SSH다. 코드를 붙여넣는다 |
| not signed in | `agy login`을 부른다 |
| API key not valid | 키 오류 또는 `modelProvider` 누락 |

![안티그래비티 CLI 로그인 방식 세 가지와 각각의 실패 문구](/assets/images/posts/2026-12-26-antigravity-cli-login-ssh-headless.png)

확인 기준일은 2026년 12월 26일이고, 리눅스 컨테이너(Linux 6.12.123-guest x86_64, glibc 2.41, bash 5.2)에서 `curl -fsSL https://antigravity.google/cli/install.sh | bash`로 설치한 `agy` 1.6.4를 썼다. 홈 폴더를 새로 만들어 로그인이 없는 상태에서 각 명령을 돌렸고, 아래 인용문은 전부 이 환경에서 받은 출력이다. 공식 문서에서만 확인한 내용은 그렇다고 적었다.

## 설치 스크립트가 받는 버전과 PATH 경고

설치 스크립트는 다운로드 페이지가 아니라 `manifests/linux_amd64.json`을 읽는다. 2026-12-26 아침에 이 파일이 알려 준 버전은 `1.6.4`였고, 같은 시각 다운로드 페이지에는 `v1.5.30`이 적혀 있었다. 스크립트가 항상 최신 빌드를 당겨 오기 때문에 페이지 표기보다 앞설 수 있다. 설치 출력은 이렇게 끝난다.

```text
⠋ Detecting system environment...
✓ Platform detected: linux_amd64
⠋ Querying release repository...
✓ Latest available version: 1.6.4
⠋ Downloading release package...
✓ Download complete and checksum verified.
⠋ Extracting binary from archive...
⠋ Configuring shell environment...

Warning: /home/<user>/.local/bin is not present in your active PATH.
To use the 'agy' CLI globally, please manually add it to your shell profile:

  echo 'export PATH="/home/<user>/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc


✅ Antigravity CLI binary placed successfully at /home/<user>/.local/bin/agy
Note: The binary is installed, but it is not in your active PATH. Please follow the instructions above to add it, then restart your terminal session.
```

`~/.local/bin/agy`는 377,484,264바이트(360MB)짜리 ELF 64비트 실행 파일이고 `agy --version`은 `1.6.4`를 찍는다. Node나 npm 없이 도는 네이티브 바이너리다. 경고가 떠도 기존 `~/.bashrc`와 `~/.profile`이 있는 홈에서는 `agy install`이 두 파일 끝에 아래 두 줄을 직접 붙여 준다.

```text
# Added by Antigravity CLI installer
export PATH="/home/<user>/.local/bin:$PATH"
```

문제는 `~/.bashrc`조차 없는 빈 홈이다. 이 컨테이너의 홈에는 닷파일이 하나도 없었다. 그런 곳에 설치하면 붙일 파일이 없어 아무것도 안 쓰고 경고만 남는다. 이어서 `agy --version`을 치면 `bash: agy: command not found`, 종료 코드 127이다. 설치 로그에 찍힌 `echo ... >> ~/.bashrc` 한 줄을 직접 실행하거나 `~/.local/bin`을 PATH에 넣으면 해결된다. 어제 다룬 [클로드 코드 설치 글](/2026/12/25/claude-code-install-command-not-found/)과 같은 자리라, 설치 프로그램이 PATH까지 손봐 주리라 기대하면 안 된다.

`--dir`로 설치 폴더를 옮겨도 마지막 성공 줄은 기본 경로를 찍는다. `/some/dir`을 지정해 설치했을 때 마지막 줄은 `✅ ... placed successfully at /home/<user>/.local/bin/agy`였지만, 실제 파일은 `/some/dir/agy`에 있었고 `~/.local/bin`은 생기지도 않았다. 경로는 안내 문구보다 `ls`로 확인하는 편이 정확하다.

설치 스크립트를 다시 돌리면 업데이트 대신 이 안내만 나오고 끝난다.

```text
Notice: 'agy' is already installed at /home/<user>/.local/bin/agy.
The Antigravity CLI automatically self-updates in the background during regular runs.

If you want to perform a fresh installation, delete the binary first:
  rm "/home/<user>/.local/bin/agy"
```

업데이트는 바이너리가 직접 한다. `agy update`는 `⟳ Checking for updates... (current version 1.6.4)` 다음 `✓ You are already on the latest version.`을 찍고 종료 코드 0으로 끝났다. 실패 문구도 갈린다. 프록시를 막고 돌리면 `Fatal: Could not connect to the release server to download the manifest. Please check your internet connection or firewall settings.`, 홈이 읽기 전용이면 `Error: Failed to create staging directory at .../.cache/antigravity/staging. Please check your home directory write permissions.`, `~/.local`만 읽기 전용이면 `Write Error: Permission denied when attempting to create .../.local/bin. Please re-run the installer using the '--dir' flag to specify a writable custom directory.`가 나온다. 스크립트에는 musl 리눅스(Alpine 등)를 걸러 내는 줄도 있다. `Fatal: Antigravity CLI requires a glibc-based Linux distribution; musl libc (e.g., Alpine Linux) is not supported.`인데, 이 환경은 Debian 계열이라 직접 돌려 보지는 못했다.

## 터미널이 없으면 TTY 오류가 나고 종료 코드는 0이다

`agy`를 인자 없이 부르면 대화형 화면을 띄우려 한다. 크론이나 파이프 안에는 띄울 터미널이 없다. stdin을 `/dev/null`로 두고 돌린 결과는 이렇다.

```text
CLI error: bubbletea: error opening TTY: bubbletea: could not open TTY: open /dev/tty: no such device or address
```

걸리는 건 종료 코드다. 오류를 찍고도 종료 코드는 0이었다. 스크립트에서 `if [ $? -ne 0 ]`로만 실패를 잡으면 이 줄을 성공으로 읽는다. 로그 본문까지 같이 봐야 한다. 터미널이 없는 자리에서는 `agy -p "질문"`(별칭 `--print`, `--prompt`)이나 `agy login --no-browser`로 처음부터 비대화형 명령을 불러야 한다.

처음 대화형 `agy`를 켜면 색상 테마(다크, Solarized 계열, 터미널 기본값), 렌더링 모드(Alt-Screen 전체 화면 또는 Inline 누적 출력), 작업 폴더 신뢰 확인을 묻는다. 셋 다 TTY가 있어야 뜬다. 이 컨테이너에서는 문서로만 봤다.

## 로그인 없이 print 모드로 부르면 60초를 기다린다

새 홈에서 `agy -p "say hi"`를 쳤다. 로그인이 안 돼 있으면 바로 죽지 않는다. 주소를 하나 띄워 두고 60초를 세다 끝난다. 아래 주소는 중간을 줄였다.

```text
Authentication required. Please visit the URL to log in:
  https://accounts.google.com/o/oauth2/auth?access_type=offline&client_id=1071006060591-...&redirect_uri=https%3A%2F%2Fantigravity.google%2Foauth-callback&...&state=...

Waiting for authentication (timeout 60s)...
Or, paste the authorization code here and press Enter:
Error: authentication timed out.
error: authentication failed or timed out
```

종료 코드는 1이고, 실제로 60초를 채운 뒤에 끝났다. 주소를 열어 로그인하면 같은 자리에서 코드를 붙여넣으라고 기다린다. 밖에서 프로세스를 끊으면 문구가 달라진다. 25초쯤에 종료 신호를 보낸 실행은 `Error: authentication interrupted.`를 찍고 끝났다.

공식 [headless 문서](https://antigravity.google/docs/cli/headless)는 터미널이 전혀 없는 CI라면 인증이 안 된 실행이 기다리지 않고 인증 필요 오류로 끝난다고 적는다. 이 컨테이너에서 stdin과 출력을 둘 다 터미널이 아닌 곳으로 돌린 실행은 그래도 60초를 기다렸다. 기다리기 싫다면 `--print-timeout`을 짧게 걸거나 아래 API 키 방식을 쓰자.

계정이 필요한 다른 명령도 문구가 정해져 있다. `agy models`는 `Error: Please sign in to view available models. Launch the CLI without arguments to sign in.`, `agy usage`는 `Error: Please sign in to view account usage. Launch the CLI without arguments to sign in.`을 찍고 종료 코드 1로 끝난다. `agy login --status`는 `Error: not signed in; run 'agy login' to sign in`에 1이다. 로그인 여부를 스크립트에서 판정할 때 쓰는 값이다. 반면 `agy mcp list`는 로그인 없이도 설정 파일만 읽어 `No MCP servers configured.`를 찍고 종료 코드 0으로 끝난다. 이 명령으로는 로그인 여부를 가릴 수 없다.

## SSH에서는 브라우저 대신 코드를 묻는다

SSH 세션인지 알려 주는 환경 변수(`SSH_CONNECTION`, `SSH_TTY`)를 넣고 `agy login`을 부르면 첫 줄이 바뀐다.

```text
Browser sign-in isn't available here (remote SSH session detected); switching to manual code entry.

Open this URL in a browser to sign in with Google:

  https://accounts.google.com/o/oauth2/auth?...&redirect_uri=https%3A%2F%2Fantigravity.google%2Foauth-callback&...&state=...

Paste the authorization code (or full callback URL) and press Enter:
Error: login cancelled: no authorization code was entered
```

코드를 안 넣고 Enter를 치거나 입력이 닫히면 `Error: login cancelled: no authorization code was entered`가 나온다. 종료 코드 1이다. `agy login --no-browser`는 SSH 줄 없이 같은 주소와 코드 입력 안내만 찍는다. 일반 셸에서 `agy login`을 부르면 브라우저가 열려 구글 로그인으로 넘어간다. 이 경로는 직접 불러 보지 못했고 [인증 문서](https://antigravity.google/docs/install)에 적힌 순서만 옮겼다. 원격 터미널 주소를 로컬 브라우저에 붙여넣고, 브라우저가 보여 주는 코드를 원격 터미널에 붙여넣는다.

토큰은 운영체제 키링에 저장된다. 리눅스에서는 보통 GNOME 키링이나 KWallet인데, 헤드리스나 SSH에서 키링이 잠겨 있거나 D-Bus 세션이 없으면 이런 문구가 난다.

```text
Error: failed to retrieve token: secret keyring is locked
```

[CLI 트러블슈팅 문서](https://antigravity.google/docs/cli/troubleshooting)가 안내하는 처방은 `export $(dbus-launch)`로 D-Bus 세션을 한 번 띄우는 것이다. macOS라면 키체인 접근에서 `Antigravity CLI` 항목을 찾아 `agy`의 접근을 허용하고, 헤드리스 SSH에서는 `security unlock-keychain`으로 잠금을 풀어야 한다. 이 문구는 환경을 꾸며 재현하지는 못해 문서 기준으로만 적는다.

자동 업데이트가 남기는 잠금 파일도 첫 실행 뒤에 생긴다. 새 홈에서 `agy`를 한 번 부르면 `~/.gemini/antigravity-cli/updater/update.lock`과 `update_status.json`이 만들어진다. 문서에는 이 잠금이 남아 있으면 `Warning: another background updater process is already active (update.lock)`이 뜨고, `rm -f ~/.gemini/antigravity-cli/updater/update.lock`으로 지우거나 `AGY_CLI_DISABLE_AUTO_UPDATE=true`로 자동 업데이트를 끄라고 적혀 있다.

## GEMINI_API_KEY는 두 조각을 같이 넣어야 먹는다

CI나 헤드리스에서 Google 계정 로그인을 건너뛰려면 Gemini API 키를 쓴다. 다만 환경 변수만 넣으면 아무 일도 일어나지 않는다. 새 홈에 `GEMINI_API_KEY=invalid-key-test`만 넣고 `agy -p "say hi"`를 불러 봤더니 앞서 본 인증 주소를 띄우고 로그인을 요구했다. 공식 문서도 변수 하나만 두는 것으로는 효과가 없다고 못 박고 있다.

키를 쓰려면 `~/.gemini/antigravity-cli/settings.json`에 `modelProvider`를 먼저 적어야 한다.

```json
{
  "modelProvider": "gemini"
}
```

틀린 키로 부르면 이제 로그인 대신 API 오류가 나온다. 종료 코드는 3이다. 아래 `AGY_ERROR` 줄은 길어서 가운데를 줄였다.

```text
error: agent executor error: generating and executing: Error 400, Message: API key not valid. Please pass a valid API key., Status: INVALID_ARGUMENT, Details: [map[@type:type.googleapis.com/google.rpc.ErrorInfo domain:googleapis.com metadata:map[service:generativelanguage.googleapis.com] reason:API_KEY_INVALID] map[@type:type.googleapis.com/google.rpc.LocalizedMessage locale:en-US message:API key not valid. Please pass a valid API key.]]
AGY_ERROR: {"short_error":"agent executor error: generating and executing: Error 400, ...","status":"INVALID_ARGUMENT","error_code":400,"code_kind":"http","retryable":false,"error_id":"cb92316c-..."}
```

같은 실패를 `--output-format json`으로 받으면 stdout에 한 줄짜리 JSON 봉투가 나오고 진단은 stderr로 빠진다.

```json
{"conversation_id":"e0771ed3-...","status":"ERROR","response":"","error":"agent executor error: ...","duration_seconds":0,"num_turns":1,"usage":{"input_tokens":0,"output_tokens":0,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":0},"finished_reason":"error"}
```

CI에서 결과를 파싱한다면 종료 코드 3과 `status: ERROR`를 같이 보면 된다. 그런데 API 키 모드의 로그인 확인은 느슨하다. `modelProvider`만 있고 키 환경 변수가 비어 있으면 `agy login --status`가 `Error: modelProvider is set to "gemini" in settings.json, but the GEMINI_API_KEY environment variable is not set. Set GEMINI_API_KEY to your Gemini API key, or remove "modelProvider" from settings.json to use the default backend.`를 내고 1로 끝난다.

틀린 키로도 `agy login --status`는 `Signed in via Gemini API key (GEMINI_API_KEY).`를 찍고 0을 돌려준다.

`agy models`는 고장 난 키를 넣어도 모델 25개를 그대로 보여 준다. 목록에는 `gemini-4-neon-high`, `gemini-3.6-flash-medium`, `gemini-3.1-pro-low` 같은 이름이 있고, 틀린 키는 요청을 보내는 순간 400이 된다.

이 모드에서 `agy logout`은 `Error: cannot log out while using Gemini API key mode (GEMINI_API_KEY); remove "modelProvider" from settings.json to switch back to signing in`으로 거절된다.

키는 Google AI Studio에서 만든다. 다른 인증 경로로는 Application Default Credentials가 있다. `gcloud auth application-default login`을 해 두고 `AGY_ADC_AUTH=true`를 export하거나 `~/.gemini/config/config.json`의 `userSettings.enableAdc`를 `true`로 두면 된다고 문서에 적혀 있다.

## 제미나이 CLI에서 넘어오면 바뀌는 경로

2026년 6월 18일부터 Gemini CLI와 Gemini Code Assist IDE 확장이 개인 계정(무료, Google AI Pro, Ultra) 요청을 닫았다. 이 날짜는 [구글 개발자 블로그 공지](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)에 적혀 있다. 개인 사용자는 안티그래비티 CLI로 옮겨야 한다. Gemini CLI를 `-p`로 돌릴 때 종료 코드 41과 55에 막혔던 이야기는 [제미나이 CLI headless 종료 코드 글](/2026/12/12/gemini-cli-headless-four-gates/)에 남겨 두었는데, 새 CLI는 숫자도 문구도 다르다.

설정 파일 위치부터 바뀐다. Gemini CLI는 MCP 서버를 `~/.gemini/settings.json` 안에 적었지만, 안티그래비티 CLI는 별도 파일을 쓴다. 전역은 `~/.gemini/config/mcp_config.json`, 작업 폴더는 `.agents/mcp_config.json`이다.

원격 MCP 서버 키 이름도 바뀐다. 예전 `httpUrl`과 `sseUrl`은 지원하지 않는다. Streamable HTTP를 가리키는 `serverUrl`(또는 `url`)을 써야 한다. `/sse` 주소만 있는 서버는 `npx -y mcp-remote <url>`로 stdio 서버처럼 감싸라고 [Gemini CLI 이전 문서](https://antigravity.google/docs/cli/gcli-migration)가 안내한다.

[제미나이 CLI의 mcp add](/2026/12/22/gemini-mcp-add-trusted-folder/)에서 폴더 신뢰와 `--` 구분자에 막혔던 자리는, 여기서는 설정 파일 경로 문제로 바뀐 셈이다.

확장은 `agy plugin import gemini`로 플러그인으로 바꾼다. 이 컨테이너처럼 예전 설정이 없는 홈에서 이 명령을 부르면 `No gemini extensions found.`를 찍고 0으로 끝난다. 작업 폴더 스킬 자리는 `.gemini/skills/`에서 `.agents/skills/`로, 훅은 `settings.json`의 `BeforeTool`·`AfterTool`에서 `hooks.json`의 `PreToolUse`·`PostToolUse`로 옮겨야 한다.

처음 실행 뒤 이 홈에 실제로 생긴 경로는 이렇다. `~/.gemini/antigravity-cli/` 아래에 `log/`, `cache/`, `conversations/`, `updater/`, `builtin/`이 생기고, `~/.gemini/config/`에는 `config.json`, 빈 `mcp_config.json`, `projects/default-cli-project.json`이 만들어진다. 이전 문서의 경로와 같은 뿌리(`~/.gemini`)를 쓰니, Gemini CLI를 지워도 이 폴더는 남는다는 점을 알아 두면 된다.

## SSH 서버에서 처음 켤 때 해 볼 순서

원격 서버에 agy를 처음 깐 날, 이 순서로 확인했다.

1. `agy --version`이 `1.6.4`처럼 버전을 찍는지 본다. `command not found`면 PATH부터.
2. `agy login --no-browser`를 부르고, 뜬 주소를 로컬 브라우저에 붙여넣는다.
3. 브라우저가 준 코드를 원격 터미널에 붙여넣고 Enter. `login cancelled`가 나오면 코드가 비었던 것이다.
4. `agy login --status; echo $?`가 0인지 확인한다.
5. `agy -p "hello"`로 한 줄 응답을 받아 본다. 시간 초과가 난다면 로그인이 안 된 것이니 2번으로 돌아간다.

못 해 본 것도 적어 둔다. 윈도우 PowerShell과 CMD 설치 스크립트(`install.ps1`, `install.cmd`), macOS 키체인, 실제 Google 계정으로 로그인해 콜백이 끝나는 장면, Google Workspace와 SSO, 인증 뒤 대화형 첫 화면이다. 그래서 `agy -p`가 실제 답을 내는 장면은 이 글에 없다. 로그인을 마친 뒤 응답 형식은 공식 headless 문서 예시를 보면 된다.
