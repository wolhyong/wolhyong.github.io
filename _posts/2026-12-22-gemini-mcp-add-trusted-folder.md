---
layout: post
title: "제미나이 MCP 연결, mcp add가 막히는 네 자리"
description: "제미나이 CLI 0.74.1에 MCP 서버를 붙일 때 gemini mcp add가 멈추는 자리는 명령 모양, 폴더 신뢰, 설정 파일 위치, 환경 변수 차단 네 곳입니다. 2026-12-22 리눅스 컨테이너에서 직접 확인한 Not enough non-option arguments와 untrusted workspace 문구, trustedFolders.json 예시, settings.json 필드, 토큰이 걸러지는 규칙, Disconnected만 뜨는 목록의 5초 검사와 timeout 차이, 0.74.1에서 enable과 disable이 서버를 찾지 못하는 동작까지 실제 출력으로 적었습니다."
date: 2026-12-22 09:20:00 +0900
category: gemini
tags: [gemini-cli, mcp, gemini-mcp, troubleshooting, trusted-folders]
level: intermediate
image: "/assets/images/posts/2026-12-22-gemini-mcp-add-trusted-folder-thumbnail.jpg"
---

`gemini mcp add`로 서버를 붙였는데 `Error: Cannot modify settings in an untrusted workspace`가 뜨거나, 목록에 `✗ Disconnected`만 남는다면 서버 코드를 고치기 전에 폴더 신뢰와 설정 파일 위치부터 봐야 한다. 제미나이 CLI 0.74.1에서는 같은 실패도 원인마다 다른 문구를 남기고, 그 문구가 어느 자리에서 막혔는지 거의 그대로 알려 준다. 이 글에서 실제로 막힌 자리는 명령 모양, 폴더 신뢰, 설정 파일 위치, 환경 변수 차단 네 곳이다.

2026년 12월 22일 리눅스 컨테이너(Python 3.12.16, Node 22.14.0)에서 `@google/gemini-cli` 0.74.1을 npm으로 설치하고, MCP 파이썬 SDK 2.3.0으로 만든 작은 stdio 서버를 붙였다 떼며 받아 적었다. 아래 코드 블록의 `/work/proj`는 실제 경로를 줄여 쓴 것이다. API 키는 더미 값만 넣었고, 실제 모델을 불러 도구를 실행하는 단계는 확인하지 못했다.

| 화면에 뜨는 것 | 먼저 볼 곳 |
| --- | --- |
| "Not enough non-option arguments" | 명령 모양, 이름 뒤에 쓴 `--` |
| "untrusted workspace" | 폴더 신뢰 |
| `○ ... Disabled` | 폴더 신뢰, 설정은 읽혔는데 꺼짐 |
| `✗ ... Disconnected` | 서버 직접 실행, timeout |
| `⛔ ... Blocked` | settings.json의 mcp |
| "No MCP servers configured." | 파일 경로, `mcpServers` 철자 |

## 이름 뒤에 붙인 구분자가 인자를 삼킨다

클로드 코드에서는 `claude mcp add 이름 -- 명령 ...`처럼 `--`를 넣는다. 이 습관대로 제미나이 CLI에 넣으면 이름은 받는데 그 뒤가 비어 버린다.

```text
$ gemini mcp add demo -- python3 /work/proj/server.py
Not enough non-option arguments: got 1, need at least 2
Usage: gemini mcp add [options] <name> <commandOrUrl> [args...]
  -s, --scope              Configuration scope (user or project)  [default: "project"]
  -t, --transport, --type  Transport type (stdio, sse, http)  [default: "stdio"]
...
```

종료 코드는 1이다. 0.74.1에서는 `--`를 이름 바로 뒤에 두지 말고 이름, 명령, 인자 순서로 이어 쓴다.

```bash
gemini mcp add demo python3 /work/proj/server.py
```

그러면 이 줄이 나온다.

```text
MCP server "demo" added to project settings. (stdio)
```

기본 전송 방식은 stdio이고 기본 scope는 project다. HTTP나 SSE 서버는 `-t http` 또는 `-t sse`를 붙이고 주소를 넣는다. 다만 공식 문서([MCP servers with Gemini CLI](https://geminicli.com/docs/tools/mcp-server/))의 예시처럼 서버에 넘길 인자를 명령 뒤에 따로 붙일 때는 `--`를 뒤쪽에 쓰므로, `--` 자체를 없애라는 말은 아니다. 이름 바로 뒤에 쓰지 말라는 것이다.

![gemini mcp list가 띄우는 네 가지 상태와 먼저 볼 곳](/assets/images/posts/2026-12-22-gemini-mcp-add-trusted-folder.png)

## 기본 scope는 project이고 미신뢰 폴더에서는 거절한다

`gemini mcp add`는 저장 위치를 묻기 전에 scope부터 본다. 기본값이 project라서 지금 폴더의 `.gemini/settings.json`에 쓰려고 하고, 이 폴더가 신뢰 목록에 없으면 이렇게 거절한다.

```text
$ gemini mcp add demo python3 /work/proj/server.py
Error: Cannot modify settings in an untrusted workspace. To enable this, verify the source of the repository and set GEMINI_CLI_TRUST_WORKSPACE=true or move your configuration to the global settings file.
```

`-s user`를 붙이면 미신뢰 폴더에서도 `~/.gemini/settings.json`에 저장된다. 그런데 저장만 될 뿐, 같은 폴더에서 `gemini mcp list`를 부르면 사용자 설정의 서버까지 함께 꺼진 채로 보인다.

```text
$ gemini mcp list
Warning: MCP servers are configured but disabled because this folder is untrusted.
User-level servers are also suppressed in untrusted folders to prevent accidental side-effects.

Configured MCP servers:

○ u1: python3 /work/proj/server.py (stdio) - Disabled
```

폴더를 신뢰하게 만드는 길은 세 가지다. 첫째, 대화형으로 CLI를 처음 열 때 뜨는 질문에서 Trust folder를 고르는 방법이다. 둘째, 지금 실행에만 적용되는 환경 변수 `GEMINI_CLI_TRUST_WORKSPACE=true`다. 셋째, 신뢰 기록을 직접 쓰는 방법이다. `~/.gemini/trustedFolders.json`에 폴더 경로를 키로 `TRUST_FOLDER`를 넣으면 환경 변수 없이도 목록이 `✓ Connected`로 바뀌는 것을 확인했다.

```json
{
  "/work/proj": "TRUST_FOLDER"
}
```

여기서 문서와 버전이 어긋나는 부분이 있다. 공식 문서([Trusted Folders](https://geminicli.com/docs/cli/trusted-folders/))는 폴더 신뢰 기능이 기본으로 꺼져 있어 먼저 켜야 한다고 적는데, 0.74.1의 설정 스키마 기본값은 `true`였다. 실제로 아무 설정 없이 위 `untrusted workspace` 오류와 미신뢰 경고가 먼저 떴다. 문서가 안내하는 `gemini trust` 명령도 0.74.1의 `gemini --help`에는 없다. 헤드리스에서 신뢰 질문을 받을 수 없을 때는 오류 메시지가 알려 준 대로 `--skip-trust`나 환경 변수를 쓴다. 홈 디렉터리에서 `-s` 없이 `mcp add`를 부르면 `Error: Please use --scope user to edit settings in the home directory.`로 막힌다. 사용자 설정 위치는 `GEMINI_CLI_HOME`을 주면 그 아래 `.gemini`로 옮겨 간다.

## settings.json에 남는 필드와 scope가 이기는 자리

제미나이 CLI가 읽는 MCP 설정은 `.gemini/settings.json`의 `mcpServers` 객체다. `gemini mcp add`에 붙인 옵션은 필드 이름을 바꿔 그대로 들어간다.

```bash
gemini mcp add -s user usertool python3 /work/proj/server.py \
  -e DEMO_MODE=1 --description "user scope demo" \
  --include-tools add --exclude-tools echo --trust
```

```text
MCP server "usertool" added to user settings. (stdio)
```

```json
{
  "mcpServers": {
    "usertool": {
      "command": "python3",
      "args": ["/work/proj/server.py"],
      "env": { "DEMO_MODE": "1" },
      "trust": true,
      "description": "user scope demo",
      "includeTools": ["add"],
      "excludeTools": ["echo"]
    }
  }
}
```

`trust`는 도구 호출 확인 창을 건너뛰게 하는 값이고, `includeTools`와 `excludeTools`는 노출할 도구를 고르는 목록이다. 둘에 같은 이름이 있으면 제외 쪽이 이긴다고 공식 문서에 적혀 있다. HTTP 서버는 옵션이 조금 다르다.

```bash
gemini mcp add -t http -H "X-Api-Key: abc123" -H "Authorization: Bearer tok" \
  -s user remote-http http://127.0.0.1:9999/mcp --timeout 2000
```

```json
{
  "url": "http://127.0.0.1:9999/mcp",
  "type": "http",
  "headers": { "X-Api-Key": "abc123", "Authorization": "Bearer tok" },
  "timeout": 2000
}
```

같은 모양에 `-t sse`로 넣으면 `type`만 `"sse"`가 된다. 같은 이름을 다시 넣으면 오류가 아니라 덮어쓴다.

```text
MCP server "demo" is already configured within project settings.
MCP server "demo" updated in project settings.
```

scope가 겹치면 project가 이긴다. 사용자 설정에 `shared`를 두고 프로젝트 설정에 같은 이름을 하나 더 넣었더니 `gemini mcp list`는 프로젝트 쪽 명령만 보여 줬다.

```text
Configured MCP servers:

✗ shared: python3 /work/proj/server_crash.py (stdio) - Disconnected
```

`mcp remove`의 기본 scope도 project라서 사용자 설정의 서버를 지우려면 `-s user`를 붙여야 한다. 옵션에도 함정이 하나 있다. `--include-tools add,echo`처럼 쉼표로 한 인자에 넣으면 `["add,echo"]` 하나로 저장되고, `--include-tools add --include-tools echo`처럼 옵션을 두 번 써야 `["add", "echo"]`로 나뉜다.

파일을 손으로 고칠 때는 주석을 허용하는 JSONC를 읽는다. 주석 한 줄을 넣어도 목록은 정상으로 나왔다. 대신 문법이 깨지면 파일 경로와 위치를 짚어 준다.

```text
Error in /work/proj/.gemini/settings.json: Expected double-quoted property name in JSON at position 58 (line 3 column 39)
Please fix the configuration file(s) and try again.
```

키 이름을 `mcp_servers`처럼 틀리게 쓰면 아무 경고 없이 `No MCP servers configured.`만 나온다. 키는 대소문자를 가리는 `mcpServers`다. 클로드 코드가 쓰는 `.mcp.json`을 같은 폴더에 두어도 0.74.1은 읽지 않는다. 옮겨 오려면 `settings.json`의 `mcpServers`로 옮겨야 한다.

## 서버에 넘긴 토큰은 이름부터 걸러진다

서버가 `GITHUB_TOKEN`이나 `OPENAI_API_KEY`를 상속받을 거라고 생각했다면, 목록에 `✓ Connected`가 떠도 서버 안에서는 비어 있다. 제미나이 CLI는 stdio 서버를 띄울 때 호스트 환경 변수 중 이름이 `TOKEN`, `SECRET`, `PASSWORD`, `KEY`, `AUTH`, `CREDENTIAL` 규칙에 걸리는 값과 `GEMINI_API_KEY`를 지운다. 서버가 시작할 때 환경 변수를 파일로 찍게 해서 확인한 결과는 아래와 같다.

| 이름 | 서버가 본 값 |
| --- | --- |
| `GEMINI_API_KEY` | 없음 |
| `MY_TOKEN` | 없음 |
| `MY_SECRET` | 없음 |
| `MY_PASSWORD` | 없음 |
| `MY_API_KEY` | 없음 |
| `MY_AUTH` | 없음 |
| `MY_CREDENTIAL` | 없음 |
| `PLAIN_VALUE` | `shell-plain` |
| `DEMO_MODE` (`-e`로 준 값) | `from-config` |

값을 넘기려면 `env` 블록에 이름을 적어야 한다. 여기에는 셸 변수를 펼쳐 주는 문법이 있다.

```bash
gemini mcp add envdump python3 /work/proj/server_envdump.py \
  -e 'MY_TOKEN=$SHELL_TOKEN' -e 'MY_SECRET=${SHELL_SECRET}' -e 'MY_API_KEY=$UNDEFINED_VAR'
```

이 상태에서 `SHELL_TOKEN=tok123`, `SHELL_SECRET=sec456`을 주고 `gemini mcp list`를 부르자 서버는 `MY_TOKEN`으로 `tok123`, `MY_SECRET`으로 `sec456`을 받았다. 정의하지 않은 `UNDEFINED_VAR`는 오류 없이 빈 문자열이 됐다. 설정 파일에는 이름과 `$` 표기만 남고 값은 실행 시점 환경에서 읽힌다. 값을 따옴표 없이 넘기면 셸이 먼저 펼쳐서 설정 파일에 평문으로 박히니, `-e 'KEY=$VAR'`처럼 홑따옴표로 남기는 편이 낫다.

## Disconnected만 보고는 이유를 알 수 없다

`gemini mcp list`는 서버마다 `✓ Connected`, `✗ Disconnected`, `○ Disabled`, `⛔ Blocked` 네 표시만 남긴다. 연결 실패 이유는 어느 줄에도 붙지 않는다. 서버가 죽든 명령이 없든 포트가 닫혀 있든 전부 같은 표시로 보였다.

```text
Configured MCP servers:

✓ demo: python3 /work/proj/server.py (stdio) - Connected
✗ crash: python3 /work/proj/server_crash.py (stdio) - Disconnected
✗ nocmd: definitely-not-a-command  (stdio) - Disconnected
✗ slow: python3 /work/proj/server_slow.py (stdio) - Disconnected
✗ web: http://127.0.0.1:65500/mcp (http) - Disconnected
```

이 명령의 종료 코드는 Disconnected가 섞여 있어도 0이다. 스크립트에서 성공 여부를 `$?`로 판단하면 안 된다. `gemini mcp list --debug`를 붙여도 늘어나는 줄은 없었다. 이유를 보려면 대화형 화면에서 `/mcp list`를 부르거나(공식 문서 기준 서버별 오류를 보여 준다), 서버 명령을 그대로 터미널에서 실행해 보는 편이 빠르다.

목록 검사에 기다리는 시간은 기본 5초다(0.74.1 번들의 `MCP_LIST_DEFAULT_TIMEOUT_MSEC = 5e3`). 핸드셰이크까지 30초 자는 서버 하나를 넣고 쟀더니 `gemini mcp list`가 6.2초 만에 `Disconnected`를 냈고, 서버 설정에 `"timeout": 3000`을 넣자 4.3초로 줄었다. 둘 다 Node 기동 시간을 포함한 값이다. 대화형 실행의 기본 타임아웃은 이보다 길다. 공식 문서는 핸드셰이크 60초, 도구·리소스 탐색 10초, 도구 실행 600초라고 적는다. 목록에서 `Disconnected`가 떴다고 해서 서버가 늦게라도 붙을 수 있으니, `timeout`을 밀리초 단위로 늘려 한 번 더 확인해 보는 편이 좋다.

헤드리스(`-p`)로 부를 때는 서버 하나라도 문제가 있으면 시작 직후 이 한 줄이 먼저 찍힌다.

```text
MCP issues detected. Run /mcp list for status.
```

어느 서버인지는 말해 주지 않는다. 더미 API 키로 돌렸을 때도 이 줄 다음에 API 키 오류가 이어졌다.

## 0.74.1에서 enable과 disable은 서버를 찾지 못한다

공식 문서는 `gemini mcp enable 이름`, `gemini mcp disable 이름`으로 서버를 끄고 켤 수 있고 상태가 `~/.gemini/mcp-server-enablement.json`에 저장된다고 적는다. 하지만 0.74.1에서 `mcp list`가 `✓ Connected`로 보여 준 서버 이름을 넣어도 이렇게만 나왔다.

```text
$ gemini mcp disable demo
Error: Server 'demo' not found. Use 'gemini mcp' to see available servers.
```

사용자 설정에만 있는 서버, 프로젝트 설정에만 있는 서버 모두 같았고 `--session`을 붙여도 같았다. 이 버전에서는 설정 파일을 손으로 고치는 쪽이 확실하다. `settings.json`에 `mcp.excluded`를 두면 그 서버가 `⛔ ... Blocked`로 바뀐다.

```json
{ "mcp": { "excluded": ["crash"] } }
```

```text
⛔ crash: python3 /work/proj/server_crash.py (stdio) - Blocked
```

`mcp.allowed`에 이름 목록을 두면 목록에 있는 서버는 `✓ Connected`로 남고, 없는 서버는 전부 `⛔ Blocked`가 된다. 둘 다 실제로 확인한 동작이다. 잠깐 끄고 싶으면 `mcp remove`로 지우고 다시 넣거나, 이름을 `mcp.excluded`에 넣었다 빼면 된다.

## 제미나이에 붙일 작은 서버 하나

빈손으로 시험할 때 쓴 서버다. MCP 파이썬 SDK 2.3.0 기준이고 `add`와 `echo` 두 도구를 노출한다.

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("demo")

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b

@mcp.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text

if __name__ == "__main__":
    mcp.run()
```

MCP 파이썬 SDK는 2.x에서 `FastMCP`를 `MCPServer`로 이름을 바꿨다. `from mcp.server.fastmcp import FastMCP`로 쓰면 이름이 바뀌었다는 안내와 함께 ImportError가 난다. 서버를 직접 실행해 도구 이름이 `add`, `echo`로 나오는지, `add(2, 3)`이 5를 돌려주는지까지 확인했다. 이 서버를 제미나이 CLI에 붙이는 명령은 위의 `gemini mcp add demo python3 ...` 한 줄이다. 인증 없이 `gemini mcp list`로 연결만 확인하는 건 되지만, 실제 대화에서 이 도구를 쓰려면 [제미나이 CLI가 스크립트에서 멈추는 네 관문](/2026/12/12/gemini-cli-headless-four-gates/)에서 다룬 인증과 폴더 신뢰를 먼저 통과해야 한다. 클로드 코드·코덱스와 같은 서버를 붙였을 때 목록 문구가 어떻게 다른지는 [클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다](/2026/12/13/claude-mcp-three-clients-trust/)에 적어 두었다.

## 확인하지 못한 것

- API 키가 없어서 실제 모델을 불러 MCP 도구를 실행하는 단계는 돌리지 못했다. 더미 키로 헤드리스 실행을 걸었을 때는 `MCP issues detected` 줄 뒤에 `API key not valid`(400)에서 멈췄다.
- 대화형 화면의 `/mcp list` 출력은 직접 캡처하지 못했다. 문서에 적힌 설명을 따랐다.
- macOS와 Windows에서는 실행하지 않았다. 홈 경로와 폴더 신뢰 기록 위치는 리눅스 기준이다.
- HTTP와 SSE 서버는 닫힌 로컬 포트에 연결해 `Disconnected`가 되는 것까지만 확인했다. 실제로 붙는 원격 서버는 시험하지 않았다.

## 붙이기 전에 순서대로 확인할 세 줄

```bash
gemini mcp add demo python3 /work/proj/server.py      # -- 없이, 이름-명령-인자 순서로
gemini mcp list                                        # ✓ Connected 인지 ○ Disabled 인지
GEMINI_CLI_TRUST_WORKSPACE=true gemini mcp list        # 미신뢰 폴더라면 이렇게 다시
```

첫 줄이 `untrusted workspace`로 거절하면 폴더 신뢰부터 기록하고, 두 번째 줄이 `✗ Disconnected`면 서버 명령을 터미널에서 그대로 실행해 보고 `timeout`을 늘려 본다. 서버가 환경 변수를 기다리면 `-e '이름=$환경변수'`로 `env` 블록에 넣는다. `settings.json`에 분명히 적었는데도 `No MCP servers configured.`가 나오면 `.gemini/settings.json` 경로와 `mcpServers` 철자부터 다시 본다. 같은 주제 글은 [제미나이 카테고리](/categories/gemini/)에 모아 두었다.
