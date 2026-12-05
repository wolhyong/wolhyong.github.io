---
layout: post
title: "claude mcp 연결 실패 — Connection closed와 McpError를 가르는 순서"
description: "MCP 서버가 붙지 않으면 클라이언트는 Connection closed 하나만 보여줍니다. mcp 2.0이 지운 FastMCP와 McpError, uvx 설정에 mcp<2를 거는 법, 의존성에서 먼저 막히는 경우를 mcp 2.3.0과 1.30.0에서 직접 실행해 갈랐습니다."
date: 2026-12-05 09:35:00 +0900
category: claude-api
tags: [mcp, claude-code, python, sdk, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-05-mcp-two-lines.png"
---

`MCP error -32000: Connection closed`. Claude Code에 MCP 서버를 붙였는데 이 한 줄만 보이면 서버가 무엇 때문에 죽었는지는 알 수 없다. 클라이언트는 파이프가 닫혔다는 사실만 전하고, 파이썬 트레이스백은 서버의 stderr로 흘러가 어디에도 남지 않는다.

원인은 대개 셋 중 하나다. 서버가 import 단계에서 죽었거나, mcp 파이썬 SDK 2.0이 지운 이름을 아직 쓰거나, 실행 명령이 틀렸다. 확인 기준일은 2026년 12월 5일이고, 파이썬 3.12.16에서 `mcp` 2.3.0과 1.30.0을 각각 새 가상환경에 설치해 같은 서버 파일을 두 번 돌려 차이를 확인했다.

## 클라이언트에 보이는 문구는 원인이 아니다

일부러 v1 문법으로 쓴 서버를 `mcp` 2.3.0 환경에 두고 공식 파이썬 클라이언트로 붙여 봤다. 클라이언트가 보여준 것은 이랬다.

```text
builtins.ExceptionGroup: unhandled errors in a TaskGroup
  (1 sub-exception)
  builtins.ExceptionGroup: unhandled errors in a TaskGroup
    (1 sub-exception)
    mcp.shared.exceptions.MCPError: Connection closed
```

서버 쪽 stderr에는 전혀 다른 문장이 찍혀 있었다.

```text
ModuleNotFoundError: No module named 'mcp.server.fastmcp'.
This is mcp 2.x, where FastMCP was renamed to MCPServer ...
```

같은 사건인데 클라이언트는 "파이프가 닫혔다"만 알고, 서버는 "임포트할 모듈이 없다"를 안다. 두 문장은 서로 다른 곳에 있으니, 클라이언트 화면만 보고 서버 코드를 뜯으면 시간을 버린다.

![클라이언트 문구, 실제 원인, 확인할 곳을 잇는 세 갈래](/assets/images/posts/2026-12-05-mcp-symptom-map.png)

| 클라이언트에 보이는 문구 | 서버에서 실제로 일어난 일 | 먼저 볼 곳 |
| --- | --- | --- |
| `MCP error -32000: Connection closed` | import·설정 단계에서 프로세스 종료 | 서버 stderr, `claude mcp get <이름>` |
| `Server disconnected` (Desktop) | 위와 같음, 전달 문구만 다름 | `~/Library/Logs/Claude/mcp*.log` |
| `✘ Failed to connect` | 실행 명령·경로·인증 문제 | `claude mcp list`, `/mcp` 패널 |
| 도구 0개로 연결됨 | 서버는 살았는데 tools 등록 전에 응답 | `tools/list` 응답 직접 확인 |

## mcp 2.0이 지운 이름

`mcp` 2.0.0은 2026년 7월 28일에 나왔다. 마이그레이션 문서는 v1 임포트 경로를 폐기 예고가 아니라 삭제했다고 적는다. 별칭은 남기지 않았다. 그래서 1.x로 만든 서버는 새 환경에서 첫 줄부터 죽는다.

| v1에서 쓰던 것 | 지금 |
| --- | --- |
| `from mcp.server.fastmcp import FastMCP` | `from mcp.server import MCPServer` |
| `FastMCP("demo")` | `MCPServer("demo")` |
| `McpError` | `MCPError` |
| `Tool.inputSchema` | `Tool.input_schema` |
| `FastMCP("x", port=9000)` | `TypeError` (전송 옵션은 `run()`) |
| `streamablehttp_client` | `streamable_http_client` |

이름만 바뀐 게 아니라 응답 모델의 필드도 camelCase에서 snake_case로 바뀌었다. 내가 쓴 클라이언트 코드에서 `init.serverInfo`를 읽다가 실제로 이 오류가 났다.

```text
AttributeError: 'InitializeResult' object
has no attribute 'serverInfo'
```

2.3.0에서 `t.input_schema`는 있고 `t.inputSchema`는 없다. 와이어 포맷은 여전히 `inputSchema`라서, JSON을 직접 만지는 코드와 SDK 객체를 쓰는 코드가 서로 다른 이름을 쓴다. 이 지점에서 헷갈리면 "분명 응답에는 있는데 코드에서는 없다"는 상황이 된다.

## 남의 서버를 쓰는 경우: 설정에 한 줄

직접 만든 서버가 아니라 남이 만든 서버를 `uvx`로 띄우는 쪽이라면 손댈 곳은 설정 파일이다. 오래된 버전을 핀으로 고정한 서버를 그대로 실행해 봤다.

```text
ImportError: cannot import name 'McpError'
from 'mcp.shared.exceptions'. Did you mean: 'MCPError'?
```

같은 명령에 `--with "mcp<2"`만 붙이면 서버가 뜬다. initialize 요청을 직접 넣어 확인한 응답이다(일부 필드는 줄였다).

```json
{"jsonrpc":"2.0","id":1,"result":{
  "protocolVersion":"2024-11-05",
  "capabilities":{"tools":{"listChanged":false}},
  "serverInfo":{"name":"mcp-fetch","version":"1.30.0"}}}
```

`serverInfo`의 버전이 1.30.0인 것은 서버 패키지 버전이 아니라, `--with "mcp<2"`가 고른 SDK 버전이다. Claude Desktop의 `claude_desktop_config.json`이나 프로젝트의 `.mcp.json`에서는 `args` 맨 앞에 두 값을 넣는다.

```json
{
  "mcpServers": {
    "fetch-old": {
      "command": "uvx",
      "args": ["--with", "mcp<2", "mcp-server-fetch==2026.7.10"]
    }
  }
}
```

다만 이 핀은 서버가 스스로 고쳐지기 전까지만 필요하다. 공식 서버 세 개의 배포 메타데이터를 확인해 보니, 2026년 11월 27일 배포분부터 `mcp<3,>=2.3`을 요구한다. 최신판을 쓰면 SDK가 알아서 2.x로 맞춰지므로, `@2026.7.10` 같은 버전 고정만 풀어도 같은 문제가 사라진다.

| 지금 설정 | 할 일 |
| --- | --- |
| `uvx mcp-server-fetch` (핀 없음) | 최신판이 2.x를 요구하므로 그대로 둔다 |
| `uvx mcp-server-fetch@2026.7.10` | 핀을 풀거나 `--with "mcp<2"` 추가 |
| v1 코드로 만든 사내 서버 | `--with "mcp<2"`로 임시 고정 후 코드 이전 |

## 내 서버를 만드는 경우: 바뀐 20줄

2.3.0에서 실제로 돌아간 최소 서버다. 타입 힌트가 입력 스키마가 되고, 독스트링이 도구 설명이 된다.

```python
from mcp.server import MCPServer

mcp = MCPServer("demo")

@mcp.tool()
def add(a: int, b: int) -> int:
    """두 정수를 더한다."""
    return a + b

if __name__ == "__main__":
    mcp.run()
```

이 서버에 붙여 `tools/list`를 받으면 이렇게 돌아온다(스키마는 줄여 썼다).

```text
protocol: 2025-11-25
caps: ['prompts', 'resources', 'tools']
tool: add | 두 정수를 더한다. |
{"properties":{"a":{"type":"integer"},"b":{"type":"integer"}},
 "required":["a","b"],"type":"object"}
```

`run()`의 기본 전송은 stdio다. 로컬 클라이언트에 붙일 때 인자를 줄 필요가 없다는 뜻이고, 반대로 원격으로 열려면 `run(transport="streamable-http")`처럼 전송을 직접 고른다.

## 의존성에서 먼저 막히는 경우

코드를 고치기 전에 설치 단계에서 멈추는 경우가 있다. v1 시절 프로젝트에 흔한 `sse-starlette>=2,<3` 핀이 남아 있으면 `mcp` 2.x와 같이 설치되지 않는다. `uv`가 실제로 낸 메시지다.

```text
Because your project depends on mcp>=2 and sse-starlette>=2,<3,
we can conclude that your project's requirements are unsatisfiable.
```

마이그레이션 문서를 보면 2.x는 `sse-starlette`를 3.0 이상으로 올렸고, `pydantic` 하한을 2.12로 올렸고, `httpx`·`httpx-sse`를 `httpx2`로 바꿨고, `opentelemetry-api`를 새 필수 의존성으로 넣었다. 오래된 핀이 하나라도 걸리면 설치가 안 되니, 서버 코드를 보기 전에 `uv lock`이 통과하는지부터 확인하는 편이 빠르다.

## Claude 없이 서버만 확인하는 세 줄

설정 파일을 고치기 전에 서버 자체가 살아 있는지 보는 게 순서다. initialize 요청 한 줄을 파이프로 넣으면 클라이언트 없이도 응답을 볼 수 있다.

```bash
printf '%s' '{"jsonrpc":"2.0","id":1,"method":"initialize",
"params":{"protocolVersion":"2024-11-05","capabilities":{},
"clientInfo":{"name":"probe","version":"0"}}}' \
  | uvx --from "mcp-server-fetch==2026.7.10" mcp-server-fetch
```

응답이 나오면 서버는 정상이고 문제는 클라이언트 설정 쪽이다. 아무것도 안 나오고 트레이스백이 찍히면 서버가 죽은 것이니 그 문장을 먼저 읽는다.

Claude Code에서는 `claude mcp list`가 서버마다 상태를 붙여 보여준다. `✔ Connected`, `! Needs authentication`, `✘ Failed to connect` 같은 값이 붙고, 실패한 서버는 `claude mcp get <이름>`의 `Issue:` 줄에 사유가 나온다. `/mcp` 패널은 연결된 서버의 도구 개수를 표시하고, tools 기능을 광고했는데 도구가 하나도 없는 서버는 따로 표시한다.

Claude Desktop은 로그 파일이 더 직접적이다. macOS는 `~/Library/Logs/Claude`, Windows는 `%APPDATA%\Claude\logs`, Linux는 `~/.config/Claude/logs`에 쌓인다. 서버 stderr가 그대로 들어 있으니, 클라이언트 화면의 `Server disconnected`보다 이 파일이 먼저다.

```bash
tail -n 20 -F ~/Library/Logs/Claude/mcp*.log
```

## stdout에 print 한 줄

서버 코드에 디버그용 `print()`를 남기면 stdio 파이프에 JSON이 아닌 줄이 섞인다. 2.3.0에서 실제로 확인한 결과, 서버 쪽에는 이런 검증 오류가 찍혔고 연결은 유지됐다.

```text
pydantic_core._pydantic_core.ValidationError:
1 validation error for
union[JSONRPCRequest,JSONRPCNotification,
JSONRPCResponse,JSONRPCError]
  Invalid JSON: expected value at line 1 column 1
  [input_value='서버 시작합니다', input_type=str]
```

2.3.0은 이 줄을 로그로 남기고 넘어갔지만, 같은 줄이 클라이언트 버전과 타이밍에 따라 연결을 끊는 원인이 된다. 공식 문서도 stdio 서버는 stdout에 쓰지 말고 stderr로 로그를 남기라고 적는다. `print()` 대신 `logging`을 쓰고, 로거가 stderr로 나가는지 확인한다.

## 그래도 안 되면: 프로토콜 세대

2026년 7월 28일 스펙부터 클라이언트가 `server/discover`로 서버가 지원하는 버전을 먼저 묻는 흐름이 생겼다. 서버가 그 요청을 모르면 `UnsupportedProtocolVersionError`(`-32022`)가 돌아오고, `data` 필드에 지원 버전 목록이 붙는다. 오래된 Inspector 명령이나 오래된 클라이언트로 테스트할 때 이 지점에서 갈리는 경우가 있다. 이 항목은 공식 문서 대조로만 확인했고, 직접 재현하지는 않았다.

지금 순서를 한 줄로 줄이면 이렇다. 서버 stderr를 먼저 보고, 그다음 `--with "mcp<2"`로 세대를 맞추고, 마지막으로 `claude mcp list`의 상태값과 `/mcp`의 도구 개수를 확인한다. 클라이언트가 보여주는 한 줄은 그다음에 읽어도 늦지 않는다.

## 참고한 곳

- MCP Python SDK v1→v2 마이그레이션 문서: https://py.sdk.modelcontextprotocol.io/v2/migration/
- Claude Code MCP 문서(`claude mcp list` 상태값, `/mcp` 패널): https://code.claude.com/docs/en/mcp
- MCP 디버깅 문서(Claude Desktop 로그 경로, stdout 금지): https://modelcontextprotocol.io/docs/tools/debugging
- 세대가 바뀐 다른 사례: [huggingface-cli command not found](/2026/12/04/huggingface-cli-command-not-found/), [제미나이 API 파이썬 코드가 안 돌 때](/2026/12/03/gemini-python-sdk-migration/)
- 파이썬 모듈·패키지 기초: [Python 모듈과 패키지](/2023/02/20/python-intermediate-08-modules-packages/)
