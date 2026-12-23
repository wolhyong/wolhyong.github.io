---
layout: post
title: "Playwright MCP 브라우저가 안 뜰 때, 오류 문구가 가리키는 여섯 곳"
description: "@playwright/mcp 0.0.88은 기본으로 시스템 chrome 채널을 찾습니다. 브라우저가 안 뜰 때 Chromium distribution 'chrome' is not found, Missing system dependencies, Chromium sandboxing failed, Missing X server, Browser is already in use까지 문구마다 원인이 다릅니다. 2026-12-23 리눅스 컨테이너에서 직접 재현한 출력과 install-browser 명령, --isolated가 의존성 안내를 가리는 차이, 샌드박스 기본값과 프로필 잠금 경로를 적었습니다."
date: 2026-12-23 09:20:00 +0900
category: playwright
tags: [playwright, mcp, playwright-mcp, browser-automation, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-23-playwright-mcp-browser-launch-errors-thumbnail.jpg"
---

`claude mcp add playwright npx @playwright/mcp@latest`로 등록하고 도구 목록까지 받았는데 첫 `browser_navigate`가 오류로 끝난다면, 브라우저가 없는지부터 의심하기 전에 오류 문구를 먼저 읽는 편이 빠르다. @playwright/mcp 0.0.88은 기본으로 시스템의 chrome 채널을 찾고, 그 브라우저가 없을 때는 설치 명령을 문구 안에 넣어 알려 준다. 설치 뒤에도 리눅스 샌드박스, DISPLAY, 프로필 잠금에서 문구가 각각 다르게 갈린다.

2026년 12월 23일 리눅스 컨테이너(Python 3.12.16, Node 22.14.0, npm 10.9.2)에서 `@playwright/mcp@0.0.88`을 npm으로 설치하고, 파이썬 mcp 2.3.0의 stdio 클라이언트로 `initialize`와 `tools/list`, `browser_navigate`를 직접 불렀다. 0.0.88이 함께 설치하는 playwright 패키지는 `1.67.0-alpha-2026-12-17`이다. 아래 오류는 모두 이 환경에서 실제로 받은 문구이고, 경로의 `/workspace`는 이 작업 환경의 홈 디렉터리다.

| 화면에 뜨는 문구 | 먼저 볼 곳 |
| --- | --- |
| Chromium distribution 'chrome' is not found | 기본 채널이 chrome이다. Chrome 설치 또는 --browser chromium |
| Browser "chrome-for-testing" is not installed | npx @playwright/mcp install-browser chromium |
| Missing system dependencies required to run browser | sudo npx playwright install-deps chrome-for-testing |
| Target page, context or browser has been closed | --isolated에서 의존성 오류가 Browser logs 안에만 보임 |
| Chromium sandboxing failed! | 리눅스 chrome 채널이다. --no-sandbox 또는 환경 변수로 끄기 |
| Missing X server or $DISPLAY | DISPLAY는 있는데 X 서버가 없음. --headless |
| Browser is already in use for | 같은 작업 폴더의 프로필을 다른 서버가 씀. --isolated 또는 --user-data-dir 분리 |

![Playwright MCP에서 브라우저가 안 뜰 때 오류 문구로 가르는 여섯 관문](/assets/images/posts/2026-12-23-playwright-mcp-browser-launch-errors.png)

## 기본 브라우저는 chrome 채널이고 설치 명령이 따로 있다

`--help`를 열어 보면 `--browser` 값은 chrome, firefox, webkit, msedge뿐이다. chromium이라는 이름은 없다. 그런데 `--browser chromium`은 실제로 받아 주고, 오류 문구에는 `chrome-for-testing`으로 바뀌어 나온다. 아무것도 안 적었을 때 기본으로 잡히는 건 chromium 빌드가 아니라 크롬 채널이다. 크롬을 안 깐 컨테이너에서 `tools/list`는 멀쩡히 나오는데 첫 `browser_navigate`가 아래처럼 끝나는 이유다.

```text
### Error
Error: async initializeServer: Chromium distribution 'chrome' is not found at /opt/google/chrome/chrome
Run "npx playwright install chrome"
```

안내대로 `npx playwright install chrome`을 실행하면 시스템 크롬을 설치하는 경로로 간다. `npx @playwright/mcp install-browser --dry-run chrome`을 찍어 보면 `Install location: <system>`으로만 나온다. 시스템을 건드리지 않고 캐시 폴더에 받으려면 `--browser chromium`으로 방향을 바꾼다. 이 값은 내부에서 채널 `chrome-for-testing`으로 바뀌고, 받을 파일이 없으면 아래처럼 정확한 경로와 설치 명령을 알려 준다.

```text
Error: Browser "chrome-for-testing" is not installed; expected executable at /workspace/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome. Run `npx @playwright/mcp install-browser chrome-for-testing` to install
```

`--browser firefox`도 같은 모양이고 경로만 `/workspace/.cache/ms-playwright/firefox-1588/firefox/firefox`로 바뀐다. 문제는 `npx playwright install chromium`이 아니라 `npx @playwright/mcp install-browser chromium`을 안내한다는 데 있다. 두 명령은 같은 playwright 설치 스크립트를 부르지만, 패키지 안의 플래그와 경로가 0.0.88 기준으로 이 명령 쪽에 맞춰져 있다.

```text
$ npx @playwright/mcp install-browser chromium
BEWARE: your OS is not officially supported by Playwright; downloading fallback build for ubuntu24.04-x64.
Downloading Chrome for Testing 160.0.8195.19 (playwright chromium v1259) from https://cdn.playwright.dev/builds/cft/160.0.8195.19/linux64/chrome-linux64.zip
Chrome for Testing 160.0.8195.19 (playwright chromium v1259) downloaded to /workspace/.cache/ms-playwright/chromium-1259
Downloading Chrome Headless Shell 160.0.8195.19 (playwright chromium-headless-shell v1259) from https://cdn.playwright.dev/builds/cft/160.0.8195.19/linux64/chrome-headless-shell-linux64.zip
Chrome Headless Shell 160.0.8195.19 (playwright chromium-headless-shell v1259) downloaded to /workspace/.cache/ms-playwright/chromium_headless_shell-1259
```

이 컨테이너에서는 `BEWARE` 줄이 먼저 나왔지만, 받는 파일은 Chrome for Testing 160.0.8195.19와 같은 버전의 헤드리스 셸 두 가지다. `install-browser --help`는 `--with-deps`, `--dry-run`, `--force`, `--only-shell`, `--no-shell` 옵션을 보여 준다. 헤드리스 서버에서만 쓸 거면 `--only-shell`로 셸만 받을 수 있다. 이 환경에서는 `chromium-1259`와 `chromium_headless_shell-1259`가 함께 내려왔다.

버전은 2026-12-23 기준으로 `npx -y @playwright/mcp@latest --version`을 찍어 `Version 0.0.88`을 확인했다. GitHub 릴리즈 [v0.0.88](https://github.com/microsoft/playwright-mcp/releases/tag/v0.0.88)은 2026-12-17(UTC)에 올라온 패치이고, 새 도구나 옵션은 없다고 적혀 있다. `Snapshot r1` 같은 리비전 이름과 바뀐 점 요약은 그 전 0.0.87에서 생겼다. 공식 문서 [Playwright MCP](https://playwright.dev/docs/getting-started-mcp)는 설치를 `@playwright/mcp@latest` 한 줄로 끝내고 브라우저 선택지도 chrome, firefox, webkit, msedge만 적어 둔다. `--browser chromium`이 `chrome-for-testing`으로 바뀐다는 건 `--help`와 실제 오류에서 먼저 보였다. 파이썬 playwright에서 같은 `Executable doesn't exist` 문장을 다룬 [Playwright 설치했는데 Executable doesn't exist가 뜰 때 경로부터 읽기](/2026/12/10/playwright-executable-doesnt-exist-path/)도 함께 보면 캐시 경로 규칙이 금방 잡힌다.

## 브라우저를 받았는데도 시스템 라이브러리에서 먼저 막힌다

브라우저 파일을 받고 `--browser chromium`으로 바꿔도, 호스트에 크로미움이 필요로 하는 라이브러리가 없으면 다음 문구가 나온다.

```text
### Error
Error: Missing system dependencies required to run browser chrome-for-testing. Install them with: sudo npx playwright install-deps chrome-for-testing
```

이 문장은 프로필을 디스크에 남기는 기본 모드에서 나온다. `--isolated`로 똑같이 돌리면 문구가 달라진다. 클라이언트에는 `Target page, context or browser has been closed`만 보이고, 진짜 이유는 그 아래 `Browser logs`에만 숨어 있다.

```text
### Error
Error: Target page, context or browser has been closed
Browser logs:

<launching> /workspace/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome --disable-field-trial-config ...
<launched> pid=16
[pid=16][err] /workspace/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome: error while loading shared libraries: libcups.so.2: cannot open shared object file: No such file or directory
```

같은 호스트, 같은 바이너리인데 `--isolated` 쪽은 설치 명령을 안내하지 않는다. 0.0.88 코드에서 라이브러리 누락 문장을 `Missing system dependencies`로 바꿔 주는 처리는 기본 프로필을 여는 쪽에만 붙어 있고, 격리 브라우저를 띄우는 쪽에는 없기 때문이다. `--isolated`를 쓰고 있다면 첫 줄에서 멈추지 말고 `Browser logs`의 `error while loading shared libraries` 줄을 찾아야 한다.

apt 색인이 없는 컨테이너라 `sudo npx playwright install-deps chrome-for-testing`은 건너뛰었다. 대신 데비안 북웜 패키지에서 libcups2, libcairo2, libpango-1.0-0, libharfbuzz0b, libavahi-client3, libpixman-1-0 같은 라이브러리만 꺼내 `LD_LIBRARY_PATH`로 넘겼더니 문구가 사라지고 브라우저가 떴다. 도중에 pango 1.56과 harfbuzz 6.0을 섞었더니 `undefined symbol: hb_ot_color_has_paint`로 한 번 더 막혔는데, libpango와 libharfbuzz를 같은 배포판 세트에서 맞추니 해결됐다. 보통은 `npx @playwright/mcp install-browser chromium --with-deps`처럼 의존성까지 같이 받는 쪽이 편하다.

## 리눅스에서 chrome 채널은 샌드박스를 켠 채로 뜬다

라이브러리까지 채운 뒤 기본 채널과 같은 조건을 다시 시도하니 이번에는 샌드박스에서 막혔다. `--browser chrome`에 `--executable-path`를 주어 받아 둔 Chrome for Testing 바이너리를 물렸을 때 받은 문구다.

```text
### Error
Error: Target page, context or browser has been closed
Browser logs:
Chromium sandboxing failed!
================================
To avoid the sandboxing issue, do either of the following:
  - (preferred): Configure your environment to support sandboxing
  - (alternative): Launch Chromium without sandbox using 'chromiumSandbox: false' option
================================
```

브라우저 로그 안에는 `FATAL:content/browser/zygote_host/zygote_host_impl_linux.cc:145] No usable sandbox!` 줄이 함께 남는다. 이 문장은 Ubuntu 23.10 이후처럼 AppArmor가 비특권 사용자 네임스페이스를 막는 리눅스에서 흔하다. 0.0.88의 설정 검증 코드는 리눅스에서만 `chromiumSandbox`의 기본값을 채널에 따라 정하는데, 채널이 있고 그 채널이 `chromium`이나 `chrome-for-testing`이 아니면 샌드박스를 켠다. 기본값은 채널 chrome이므로 샌드박스가 켜지고, `--browser chromium`은 채널이 `chrome-for-testing`이라 샌드박스를 끈 채로 뜬다. 실제로 `--browser chromium --headless`는 `--no-sandbox` 없이도 example.com을 열었다.

chrome 채널을 그대로 쓰면서 샌드박스만 끄려면 `--no-sandbox` 플래그나 환경 변수 `PLAYWRIGHT_MCP_SANDBOX=false`를 준다. 둘 다 동작하는 것을 확인했고, 샌드박스를 끄는 만큼 자동화가 여는 페이지의 신뢰 범위를 따로 제한해야 한다. 0.0.88 공식 저장소의 설정 스키마에서도 `chromiumSandbox` 옵션은 이 값과 같은 역할을 한다.

## 화면이 없는 리눅스에서는 자동으로 headless가 되고, DISPLAY만 있으면 headed로 실패한다

문서에는 Playwright MCP가 기본으로 headed 모드로 뜬다고 적혀 있다. 그런데 우리가 만진 0.0.88은 리눅스에서 `DISPLAY`가 비어 있으면 `headless`를 스스로 켰다. `--headless`를 빼고 돌렸는데도 컨테이너에서 브라우저가 뜬 이유가 이것이다. 반대로 `DISPLAY=:99`처럼 값만 넣고 X 서버는 안 띄우면 headed로 가려다 넘어진다.

```text
### Error
Error: Target page, context or browser has been closed
Browser logs:

╔════════════════════════════════════════════════════════════════════════════════════════════════╗
║ Looks like you launched a headed browser without having a XServer running.                     ║
║ Set either 'headless: true' or use 'xvfb-run <your-playwright-app>' before running Playwright. ║
║                                                                                                ║
║ <3 Playwright Team                                                                             ║
╚════════════════════════════════════════════════════════════════════════════════════════════════╝
Call log:
  - <launching> /workspace/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome --disable-field-trial-config ...
```

로그에는 `Missing X server or $DISPLAY`가 찍혔고, 바로 다음 줄에 `The platform failed to initialize.  Exiting.`가 이어졌다. CI가 DISPLAY를 넘겨주는 경우나 원격 포트 포워딩만 남은 셸에서 자주 보인다. 에이전트 설정을 뒤지기 전에 서버 인자에 `--headless`를 넣거나 `xvfb-run`으로 감싸면 된다. 헤드리스 서버라면 그냥 `--headless`를 박아 두고 잊어도 좋다.

## 같은 작업 폴더에서 두 번째 서버를 열면 프로필이 잠긴다

기본 모드의 프로필은 `~/.cache/ms-playwright-mcp/mcp-{channel}-{workspace-hash}`에 남는다. 리눅스에서는 우리 경우 `/workspace/.cache/ms-playwright-mcp/mcp-chrome-for-testing-d2fe03f`였고, 해시는 클라이언트의 작업 폴더 경로에서 나왔다. 한 서버가 브라우저를 들고 있는 동안 같은 작업 폴더로 두 번째 서버의 `browser_navigate`를 부르면 이렇게 돌아온다.

```text
### Error
Error: Browser is already in use for /workspace/.cache/ms-playwright-mcp/mcp-chrome-for-testing-d2fe03f, use --isolated to run multiple instances of the same browser
```

0.0.88은 `SingletonLock`을 찾고, 있으면 1초씩 다섯 번 확인하다가 이 문장을 던진다. 같은 작업 폴더로 두 번째 클라이언트를 띄우면 첫 도구 호출부터 막힌다는 뜻이다. 둘을 같이 돌리려면 두 번째에 `--isolated`를 붙이거나 `--user-data-dir`로 경로를 갈라 준다. 로그인 상태를 들고 갈 클라이언트 하나만 기본 프로필을 쓰면 된다. 다만 구버전 `chromium_headless_shell-1255`를 `--executable-path`로 직접 물렸을 때는 잠금 파일이 안 생겨서 두 번째 서버도 그냥 떴다. 문구가 안 보인다고 동시 실행이 안전한 건 아니다.

## 등록 명령과 도구 수, 그리고 남는 파일

공식 문서에서 확인한 등록 명령은 아래 두 줄이다. 클로드 코드 쪽은 [Claude Code용 설치 안내](https://playwright.dev/mcp/clients/claude-code), 코덱스 쪽은 [Playwright MCP](https://playwright.dev/docs/getting-started-mcp) 문서에 실려 있다(2026-12-23 확인).

```bash
claude mcp add playwright npx @playwright/mcp@latest
codex mcp add playwright npx "@playwright/mcp@latest"
```

표준 설정 파일을 쓰는 클라이언트라면 아래 모양에 서버 인자를 붙인다.

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest", "--headless", "--browser", "chromium"]
    }
  }
}
```

제미나이 CLI에 붙이는 방법과 `mcp add`에서 `--`를 어디에 두는지는 [제미나이 MCP 연결, mcp add가 막히는 네 자리](/2026/12/22/gemini-mcp-add-trusted-folder/)에서 다뤘고, 클로드 코드와 코덱스, 제미나이가 서버를 신뢰하는 자리가 어떻게 다른지는 [클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다](/2026/12/13/claude-mcp-three-clients-trust/)에 적어 두었다.

도구는 0.0.88 `tools/list` 기준으로 기본 25개가 올라온다. `browser_navigate`, `browser_snapshot`, `browser_click`, `browser_type`, `browser_take_screenshot` 같은 이름이고, 네트워크나 탭, 폼 입력 도구도 들어 있다. `--caps vision,pdf,devtools`를 더하면 45개가 된다. `browser_pdf_save`나 `browser_mouse_click_xy`, `browser_start_tracing`, `browser_start_video`처럼 기본에선 안 보이던 도구가 붙는다. `initialize` 응답이 말하는 서버 이름은 `Playwright`, 버전은 패키지 0.0.88이 아니라 함께 설치된 playwright 코어의 `1.67.0-alpha-2026-12-17`이다. 클라이언트 로그에 이 버전이 찍혀 있으면 정상이다.

첫 `browser_navigate`의 응답은 대략 이런 모양이다.

```text
### Ran Playwright code
await page.goto('https://example.com');

### Page
- Page URL: https://example.com/
- Page Title: Example Domain

### Snapshot r1
- [Snapshot](.playwright-mcp/page-2026-12-22T22-49-09-970Z.yml)
```

스냅샷 파일은 작업 폴더 아래 `.playwright-mcp/`에 쌓이고, 그 폴더 안에 `*`만 적힌 `.gitignore`를 서버가 직접 만든다. 그래서 저장소에 실수로 커밋될 일은 없다. 스크린샷을 파일 이름과 함께 요청하면 응답에 `[Screenshot of viewport](./pw-shot.png)` 링크가 붙고 작업 폴더에 PNG가 저장된다. 이 파일 경로는 클라이언트의 작업 루트 기준 상대 경로다.

MCP 대신 `playwright-cli`를 붙이는 선택지도 공식 문서에 있다. 토큰을 아끼는 코딩 에이전트에는 CLI와 스킬 조합이 맞고, 페이지 상태를 오래 들고 가며 탐색하는 작업에는 MCP가 맞다고 문서는 적는다. 검색 자동완성에 `playwright cli mcp 비교`가 뜨는 것도 이 갈림길 때문이다.

## 원치 않는 이동은 막히지만 보안 경계는 아니다

`--allowed-origins https://example.com`을 주고 다른 사이트로 이동하면 Playwright는 도구 오류로 돌려준다.

```text
### Error
Error: browserBackend.callTool: net::ERR_BLOCKED_BY_CLIENT at https://iana.org/
Call log:
  - navigating to "https://iana.org/", waiting until "domcontentloaded"
```

`--blocked-origins https://example.com`으로 막은 경우에도 같은 `net::ERR_BLOCKED_BY_CLIENT at https://example.com/`가 나온다. 목록에 걸린 요청이 브라우저 차원에서 끊긴 것이라 원인은 문구 하나로 충분히 드러나지 않는다. 산출물이 에이전트의 실수로 외부로 새는 걸 줄이는 장치이지 공격을 막는 경계는 아니라고 공식 문서가 못 박아 둔다.

`file://`로 시작하는 주소는 따로 풀어 주지 않는 한 기본에서 막혀 있다. 로컬 파일을 열어 보려고 하면 이런 문장이 돌아온다.

```text
### Error
Error: Access to "file:" protocol is blocked. Attempted URL: "file:///workspace/work/pw-mcp-1223/test.html"
```

같은 명령에 `--allow-unrestricted-file-access`를 붙였더니 파일이 열렸다. Page Title도 `local`로 찍혔다. 작업 폴더 밖의 파일이나 `file://` 이동이 꼭 필요할 때만 이 플래그를 쓴다. 공식 문서는 `browser_run_code_unsafe`가 서버 프로세스에서 임의 자바스크립트를 돌리는 도구라 RCE와 다를 바 없다고 적는다. 믿는 클라이언트에만 붙인다.

## 설정 파일은 JSON이고 깨지면 연결부터 닫힌다

여러 옵션을 매번 인자로 적기 싫으면 `--config`에 JSON 파일을 준다. 아래 파일로 `--config /workspace/work/pw-mcp-1223/cfg.json`을 넘기자 도구 25개가 그대로 올라왔고, example.com은 열리고 iana.org는 `net::ERR_BLOCKED_BY_CLIENT`로 막혔다.

```json
{
  "browser": {
    "browserName": "chromium",
    "isolated": true,
    "launchOptions": { "headless": true },
    "contextOptions": { "viewport": { "width": 1280, "height": 720 } }
  },
  "network": { "allowedOrigins": ["https://example.com"] }
}
```

설정 파일 안의 상대 경로는 그 파일이 있는 폴더를 기준으로 풀린다고 README가 적는다. 문제는 오타다. 아래처럼 마지막 쉼표 하나가 남은 JSON으로 띄우면 서버는 MCP 연결을 열기 전에 종료하고, 클라이언트에는 `MCPError ... Connection closed`만 보인다.

```text
{ "browser": { "browserName": "chromium", } }
```

서버 표준 오류에는 `SyntaxError: Expected double-quoted property name in JSON at position 42 (line 1 column 43)`와 `parseConfigFile` 스택이 찍힌다. 클라이언트가 갑자기 `Connection closed`를 뱉으면 서버 명령을 터미널에서 그대로 실행해 이 스택부터 본다.

## 확인하지 못한 것

- 클로드 코드·코덱스·커서 같은 실제 클라이언트에 붙여 모델이 도구를 고르게 하는 단계는 못 돌렸다. 파이썬 mcp 2.3.0 stdio 클라이언트로 `tools/list`와 도구 호출만 확인했다.
- 구글 크롬(`/opt/google/chrome/chrome`)은 깔지 못했다. 샌드박스 쪽은 `--browser chrome`에 `--executable-path`로 받아 둔 Chromium을 물려 재현했다.
- macOS와 Windows는 안 돌렸다. 프로필 경로와 샌드박스 기본값은 리눅스 기준이고, 다른 운영체제 경로는 README 설명만 봤다.
- `--browser webkit`, `--extension`, `--cdp-endpoint`, 원격 엔드포인트는 시험하지 않았다.
- `--port`로 여는 HTTP·SSE 서버는 이 컨테이너 `/etc/hosts`에 `localhost`가 없어 `getaddrinfo ENOTFOUND localhost`에서 멈췄다.
- `sudo npx playwright install-deps chrome-for-testing`과 `npx playwright install chrome`은 apt 색인과 root 권한이 없어 못 돌렸다. 의존성은 데비안 패키지를 직접 풀었고, `install-browser chromium`만 끝까지 실행했다.
- `playwright-cli` 비교는 공식 문서 설명만 인용했다.

## 붙이기 전에 터미널에서 먼저 해볼 세 줄

```bash
node -v                                                  # 20 이상인지
npx -y @playwright/mcp@0.0.88 --version                  # 0.0.88이 뜨는지
npx @playwright/mcp install-browser chromium --dry-run   # 어느 경로에 받을지 먼저 확인
```

`--dry-run`에서 나온 `Install location`이 앞 오류가 부른 경로와 같은지 본다. 파일이 없다면 `--dry-run`만 떼고 받으면 되고, 리눅스 서버라면 `--with-deps`를 붙이거나 `install-deps`를 따로 돌린다. 등록할 때 서버 인자에 `--headless --browser chromium`을 넣고, 첫 호출이 또 실패하면 `### Error` 다음 줄을 위 표에서 찾는다. `Target page, context or browser has been closed`만 떠 있으면 `--isolated`로 돌렸는지 보고 `Browser logs`를 끝까지 읽는다. 같은 도구의 다른 글은 [Playwright 카테고리](/categories/playwright/)에 모아 둔다.
