---
layout: post
title: "클로드 코드를 설치했는데 claude 명령어가 없을 때, PATH부터 doctor까지"
description: "클로드 코드 설치 뒤 bash: claude: command not found가 나오면 설치 프로그램이 PATH를 바꾸지 않았을 가능성이 크다. 2.1.358에서 네이티브 설치는 ~/.local/bin/claude에, npm 설치는 prefix 아래 bin에 링크를 둔다. postinstall을 건너뛰면 1,078바이트 자리표시자가 남겨 종료 코드 126으로 끝난다. Node 16의 EBADENGINE 경고와 두 설치가 섞였을 때 doctor가 찍는 Running·Config install method 불일치도 2026-12-25 리눅스에서 확인했다."
date: 2026-12-25 09:20:00 +0900
category: claude-api
tags: [claude-code, installation, path, npm, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-25-claude-code-install-command-not-found-thumbnail.jpg"
---

`claude --version`을 쳤는데 `bash: claude: command not found`가 나온다면 설치가 처음부터 실패했다고 보기 전에 설치 폴더가 PATH에 있는지부터 본다. 클로드 코드 설치 프로그램은 파일을 놓는 데까지 하고 PATH는 바꾸지 않기 때문에, 설치가 끝난 뒤에도 셸이 `claude`를 못 찾는 일이 흔하다. 네이티브 설치 안내는 마지막에 `Setup notes:`로 그 사실을 직접 알려 주고, npm 설치는 `npm prefix -g` 아래 `bin`에 링크를 만든다.

claude가 안 된다는 말은 같아도 터미널에 남는 줄은 다르다. 종료 코드 127과 126만 봐도 설치 폴더가 문제인지 설치 스크립트가 문제인지 갈린다.

| 화면에 보이는 것 | 먼저 볼 곳 |
| --- | --- |
| `command not found` (127) | PATH에 설치 폴더가 없음 |
| `binary not installed` (126) | postinstall이 건너뛰어 남은 자리표시자 |
| `npm WARN EBADENGINE` | Node 18 미만에서 npm 설치 |
| `Running`과 Config install method가 다름 | 설치가 두 곳에 섞임 |
| `EACCES`와 mkdir 오류 | 전역 폴더 권한 부족. sudo는 금지 |

![claude 명령어가 안 잡힐 때 증상별로 먼저 볼 곳과 처방](/assets/images/posts/2026-12-25-claude-code-install-command-not-found.png)

확인 기준일은 2026년 12월 25일이고, 리눅스 컨테이너(커널 6.12.123)에서 `@anthropic-ai/claude-code` 2.1.358을 썼다. 2.1.358은 npm 레지스트리에 2026-12-24 03:45 UTC에 올라온 latest 버전이다(2026-12-25 07:39 KST 조회). npm 10.9.3과 Node 22.20.0으로 기본 설치를 돌렸고, Node 16.20.2와 npm 8.19.4, npm 8에서 `--engine-strict`를 붙인 경우는 따로 홈과 설치 폴더를 갈라 실험했다. 아래 인용문은 전부 이 환경에서 실행해 받은 출력이고, 공식 문서에서만 확인한 내용은 그렇다고 적었다.

## 설치 프로그램은 PATH를 대신 고치지 않는다

공식 문서가 권하는 방법은 네이티브 설치다. 리눅스와 WSL에서는 `curl -fsSL https://claude.ai/install.sh | bash` 한 줄을 쓰고, 여기서는 이미 설치된 다른 방법의 `claude`로 `claude install stable`을 실행해 같은 과정을 재현했다. 홈을 새로 만든 상태라 `~/.local/bin`이 PATH에 없었고, 출력은 이렇게 끝났다.

```text
Checking installation…
Installing Claude Code native build stable…
Setting up launcher and shell integration…
✔ Claude Code successfully installed!

  Version: 2.1.352

  Location: ~/.local/bin/claude

  Next: Run claude to get started

⚠ Setup notes:
  ● Native installation exists but ~/.local/bin is not in your PATH. Run:

    echo 'export PATH="$HOME/.local/bin:$PATH"' >> your shell config file && source your shell config file
```

PATH에 `~/.local/bin`을 미리 넣은 홈에서 `claude install latest`를 돌리면 위의 `⚠ Setup notes:` 블록이 사라지고 `Version: 2.1.358`이 찍힌다. 채널 이름대로 stable은 2.1.352, latest는 2.1.358을 받았다. 같은 시각 npm 레지스트리의 latest도 2.1.358이었으니, stable이 약 일주일 뒤처진다는 문서 설명과 맞는다.

네이티브 설치가 남기는 것은 세 가지다. `~/.local/bin/claude`가 `~/.local/share/claude/versions/2.1.352`를 가리키는 심볼릭 링크로 생기고, 버전별 실행 파일이 `versions/` 아래 생기며, `~/.claude.json`에 `"installMethod": "native"`가 기록된다. `claude doctor`도 이때 `Running: native (2.1.352)`, `Config install method: native`, `Auto-update channel: stable`로 찍는다.

PATH를 고치는 일은 한 번만 해 두면 된다. Zsh는 `~/.zshrc`, 리눅스 Bash는 `~/.bashrc`, macOS Bash는 `~/.bash_profile`에 `export PATH="$HOME/.local/bin:$PATH"`를 추가하고 새 터미널을 연다. 추가하기 전에는 두 명령으로 위치부터 확인하면 헛돌지 않는다.

```bash
ls -la ~/.local/bin/claude
echo $PATH | tr ':' '\n' | grep -Fx "$HOME/.local/bin"
```

첫 명령이 `No such file or directory`를 찍으면 네이티브 설치는 아예 없다는 뜻이라 PATH를 손대기 전에 설치 방법을 정해야 한다. 이미 열려 있던 터미널이나 편집기 안의 터미널은 PATH 변경 전 값을 그대로 들고 있으니 새로 열어야 한다.

## npm 전역 설치는 prefix 아래 bin에 링크를 하나 만든다

npm 방식은 `npm install -g @anthropic-ai/claude-code@2.1.358`로 깔았다. npm 10.9.3과 Node 22.20.0에서 `added 2 packages in 10s`로 끝나고, `<prefix>/bin/claude`가 `../lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`를 가리키는 링크로 생겼다. 리눅스인데 이름이 `claude.exe`인 이유는 설치 스크립트 주석에 적혀 있다. 윈도우의 cmd-shim이 확장자로 실행 방식을 판단하도록 `.exe`로 두었고, 유닉스는 확장자를 무시한다. 이 파일은 실제로 ELF 64비트 x86-64 실행 파일이고 크기는 326,460,080바이트였다.

전역 설치에서 PATH에 넣어야 할 폴더는 `npm prefix -g`가 알려 준다. 이 컨테이너에서는 `/workspace/.tools/node`였고, nvm을 쓰면 `~/.nvm/versions/node/<버전>` 아래가 된다. 그 안의 `bin`이 PATH에 없으면 셸은 `bash: claude: command not found`를 찍고 종료 코드 127로 끝난다. 반대로 링크만 PATH에 걸어 두면 Node가 PATH에 없어도 `claude --version`은 `2.1.358 (Claude Code)`를 출력했다. postinstall이 자리표시자를 네이티브 바이너리로 바꿔 놓기 때문에 실행할 때 Node 프로세스가 필요 없다. 문서도 설치된 `claude` 바이너리는 Node를 부르지 않는다고 적고 있다.

`-g`를 빼고 프로젝트 안에 설치한 경우는 조금 다르다. `npm install @anthropic-ai/claude-code@2.1.358`을 하면 `node_modules/.bin/claude`가 생길 뿐, PATH에는 아무것도 붙지 않아 `claude`는 여전히 command not found다. 대신 `npx claude --version`과 `./node_modules/.bin/claude --version`은 둘 다 `2.1.358 (Claude Code)`를 찍었다. 프로젝트 안에만 둘 생각이었다면 npx로 부르면 되고, 터미널 어디서나 부르려면 전역 설치나 네이티브 설치로 바꿔야 한다.

## 바이너리가 없다고 하면 postinstall이 건너뛰어진 것

`claude`가 실행되는데 `Error: claude native binary not installed.`가 나오고 종료 코드 126으로 끝난다면, 링크는 있지만 그 끝에 있는 파일이 진짜 바이너리가 아니라는 뜻이다. `--ignore-scripts`로 설치해 이 상태를 그대로 만들었다. npm은 `added 2 packages in 8s`를 찍고 성공으로 끝났지만 `bin/claude.exe`는 1,078바이트짜리 셸 스크립트 자리표시자였다. 실행하면 stderr로 이런 문구가 나온다.

```text
Error: claude native binary not installed.

Claude Code's install script didn't run, or the binary wasn't downloaded.
npm 12 and later skip install scripts by default. If your organization
restricts install scripts, ask before you run these commands.

For a global npm install, close Claude Code and reinstall the latest version:
  npm i -g @anthropic-ai/claude-code --allow-scripts=@anthropic-ai/claude-code

With ignore-scripts on, run the script yourself:
  node "$(npm root -g)/@anthropic-ai/claude-code/install.cjs"

For a local install, run this in the folder you installed to:
  node node_modules/@anthropic-ai/claude-code/install.cjs
```

안내대로 `node "$(npm root -g)/@anthropic-ai/claude-code/install.cjs"`를 직접 돌려 보면 종료 코드 0으로 끝나고, 1,078바이트 자리표시자가 326MB짜리 바이너리로 바뀐다. 이어서 `claude --version`을 치면 `2.1.358 (Claude Code)`가 나온다. `--prefix`로 설치 폴더를 따로 두었다면 `npm root -g`에도 같은 `--prefix`를 줘야 경로가 맞는다.

문서 기준으로 npm 12는 설치 스크립트를 기본으로 건너뛴다. 이 컨테이너의 npm은 10.9.3이라 npm 12를 직접 돌려 보지는 못했고 `--ignore-scripts`로 같은 결과를 만들었다. npm 12에서 고치려면 먼저 `npm config get allow-scripts`로 기존 목록을 확인한 뒤(다음 명령이 목록 전체를 덮어쓴다) `npm config set "allow-scripts=@anthropic-ai/claude-code" --location=user`로 허용하고 다시 설치한다. npm 12.0.x라면 12.1 이상으로 올린 뒤에 하라고 문서는 안내한다.

한 가지 더 갈라 볼 자리가 있다. 플랫폼 패키지 자체가 없으면 `install.cjs`를 돌려도 놓을 바이너리가 없다. `ls "$(npm root -g)/@anthropic-ai/"`에 `claude-code-linux-x64` 같은 패키지가 보이면 복사만 빠진 `--ignore-scripts` 쪽이고, `claude-code`만 보이면 `--omit=optional`처럼 선택 의존성을 뺀 설치다. 후자는 선택 의존성을 빼지 않고 다시 설치해야 풀린다.

## Node 16에서 EBADENGINE은 경고이고 engine-strict에서만 멈춘다

패키지의 `package.json`은 `engines`로 `node >=18.0.0`을 적어 두었다. Node 16.20.2와 npm 8.19.4로 같은 패키지를 전역 설치하면 설치가 막히지 않고 이런 경고가 먼저 뜬다.

```text
npm WARN EBADENGINE Unsupported engine {
npm WARN EBADENGINE   package: '@anthropic-ai/claude-code@2.1.358',
npm WARN EBADENGINE   required: { node: '>=18.0.0' },
npm WARN EBADENGINE   current: { node: 'v16.20.2', npm: '8.19.4' }
npm WARN EBADENGINE }
```

경고 뒤에도 `added 3 packages in 16s`로 설치는 끝났고, postinstall도 돌아 바이너리를 놓았으며 `claude --version`은 Node를 PATH에서 뺀 상태에서도 `2.1.358 (Claude Code)`를 찍었다. 문서가 말하는 대로 오래된 Node에서는 `EBADENGINE` 경고만 남기고 설치를 마친다.

같은 상황에서 `--engine-strict`를 붙이면 중간에 멈춘다.

```text
npm ERR! code EBADENGINE
npm ERR! notsup Not compatible with your version of node/npm: @anthropic-ai/claude-code@2.1.358
npm ERR! notsup Required: {"node":">=18.0.0"}
npm ERR! notsup Actual:   {"npm":"8.19.4","node":"v16.20.2"}
```

종료 코드는 1이었고 설치 폴더는 비어 있었다. CI처럼 `engine-strict=true`를 걸어 두는 곳에서는 Node 18 이상으로 올리거나 네이티브 설치 명령을 쓰는 편이 낫다. 로컬에서 경고만 보고 넘겼다면 실행 자체는 Node 없이 되니 급한 불은 꺼도, 다음에 npm으로 업데이트할 때 같은 경고를 다시 만난다.

## doctor가 Running과 Config install method를 다르게 찍으면 두 곳에 설치돼 있다

`claude doctor`는 세션을 열지 않고 설치 상태만 읽는다. npm 전역 설치만 있는 새 홈에서는 이렇게 나온다.

```text
Running: npm-global (2.1.358)
Commit: f6d7097ae9a8
Platform: linux-x64
Path: .../lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe
Config install method: not set
Auto-updates: enabled
Auto-update channel: latest
Last update attempt: none recorded
```

네이티브 설치만 있는 홈에서는 `Running: native (2.1.352)`, `Path: .../.local/share/claude/versions/2.1.352`, `Config install method: native`, `Auto-update channel: stable`가 된다. 두 경우 모두 마지막 줄은 `No installation issues found.`였다.

두 설치가 같이 있을 때가 문제다. 네이티브 설치가 있는 홈에서 PATH 순서를 npm 쪽으로 두고 `claude doctor`를 돌리면, 같은 화면에 `Running: npm-global (2.1.358)`과 `Config install method: native`가 나란히 찍히고 아래에 경고가 하나 붙는다.

```text
1 warning found
- Can't auto-update: npm global folder isn't writable
  Fix: Run claude install to switch to the native installer (no sudo) Or reinstall with a sudo-free npm (e.g. via nvm) Or npm config set prefix ~/.npm-global, add ~/.npm-global/bin to PATH, then reinstall
```

이 실험에서 npm 전역 폴더는 소유자 1000에 쓰기 권한이 있는 상태였고, 네이티브 설정이 없는 새 홈에서 npm 쪽 `claude doctor`를 돌렸을 때는 이 경고가 나오지 않았다. 경고 문구의 "쓰기가 안 된다"를 그대로 믿기보다 `Running`과 `Config install method`가 갈리는지부터 보는 편이 정확하다. `which -a claude`를 치면 두 경로가 나란히 나와서 어느 쪽이 먼저 잡히는지 바로 보인다.

```bash
which -a claude
npm uninstall -g @anthropic-ai/claude-code
```

버전이 다른 것도 이 상태에서 생긴다. 네이티브 stable은 2.1.352, npm latest는 2.1.358이라 어느 쪽이 먼저 잡히느냐에 따라 `claude --version`이 바뀐다. 문서는 하나만 남기고 네이티브 설치를 권한다. 예전 버전이 만든 `~/.claude/local/`이 남아 있다면 그것도 같이 지우라고 적혀 있다. 설치 다음에 로그인이 막히면 [클로드 코드 로그인 오류, Not logged in과 Invalid API key를 가르는 순서](/2026/12/18/claude-code-login-auth-errors/)에서 자격 증명을 읽는 순서를 보면 되고, MCP 서버를 붙이다 막히면 [클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다](/2026/12/13/claude-mcp-three-clients-trust/)가 클라이언트별 신뢰 위치를 다룬다.

## EACCES가 나면 sudo npm install이 아니라 설치 방식을 바꾼다

설치 폴더를 읽기 전용으로 만들어 두고 같은 명령을 돌렸다. 이렇게 멈추고, 종료 코드는 243이다.

```text
npm error code EACCES
npm error syscall mkdir
npm error path .../prefix/lib
npm error errno -13
npm error Error: EACCES: permission denied, mkdir '.../prefix/lib'
```

이 상태에서 `sudo npm install -g`로 넘어가는 사람이 많다. 설치는 되겠지만 다음이 막힌다. 문서에 따르면 클로드 코드는 스스로 업데이트할 때 npm을 sudo 없이 부르기 때문에, sudo가 필요했던 설치는 자동 업데이트도 같은 이유로 실패한다. sudo 없이 쓸 수 있는 전역 폴더(nvm이나 `npm config set prefix ~/.npm-global`)로 바꾸거나 네이티브 설치로 옮기는 편이 낫다. doctor 경고의 Fix 줄도 같은 세 가지를 순서대로 제시한다.

## 이 환경에서 못 해 본 것

실험은 리눅스 컨테이너 하나에서만 했다. 윈도우의 PowerShell 실행 정책에 막히는 `claude.ps1` 오류, CMD에서만 나오는 문구, Claude Desktop이 `claude` 명령을 가로채는 경우, macOS의 `dyld` 오류와 키체인, WSL1의 `Exec format error`는 만들 수 없어 문서로만 봤다. npm 12의 기본 설치 스크립트 차단도 이 환경의 npm이 10.9.3이라 직접 재현하지 못하고 `--ignore-scripts`로 같은 자리표시자 상태를 만들었다. 실제 계정으로 로그인해 세션을 여는 단계와 VS Code 확장만 설치한 상태도 확인 범위 밖이다. VS Code 확장은 자체 패널용 CLI 사본을 확장 폴더에 묶어 둘 뿐 `~/.local/bin/claude`를 만들지 않는다고 문서에 적혀 있다.

공식 문서는 2026-12-25에 [Advanced setup](https://code.claude.com/docs/en/setup)과 [Troubleshoot installation and login](https://code.claude.com/docs/en/troubleshoot-install)을 읽었고, 패키지 쪽 숫자는 npm 레지스트리의 [@anthropic-ai/claude-code](https://registry.npmjs.org/@anthropic-ai/claude-code)와 설치된 패키지의 `package.json`, `install.cjs`에서 확인했다.

## 설치 뒤에도 남는 질문

**npm 설치를 꼭 지워야 하나.** 굳이 둘 다 둘 이유는 없다. 네이티브로 갈아탔다면 `npm uninstall -g @anthropic-ai/claude-code`로 npm 쪽을 지우고, 새 터미널에서 `which -a claude`가 한 줄인지 확인하자. npm을 계속 쓰겠다면 `~/.local/bin/claude`를 치우면 된다.

**Node를 지워도 claude가 돌아가나.** 전역 설치든 네이티브 설치든 실행 파일은 네이티브 바이너리라 실행할 때 Node를 부르지 않는다. 다만 다시 설치하거나 `npx claude`처럼 프로젝트 설치를 부를 때는 Node 18 이상이 필요하다.

**업데이트는 어떻게 하나.** npm 설치는 `npm install -g @anthropic-ai/claude-code@latest`로 올린다. 문서는 원래 범위 안에서만 움직이는 `npm update -g`를 피하라고 적는다. 네이티브 설치는 백그라운드 자동 업데이트를 타고, `claude update`로 직접 올릴 수도 있다. 어느 쪽이든 `claude doctor`의 `Last update attempt`와 `Auto-update channel`을 보면 최근에 무슨 일이 있었는지 남는다.

같은 주제의 다른 글은 [claude-api 카테고리](/categories/claude-api/)에 모아 둔다.
