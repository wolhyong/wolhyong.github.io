---
layout: post
title: "코덱스 CLI MCP가 첫 턴에 빠지는 이유, 1초 유예와 required"
description: "코덱스 CLI 0.180.0은 선택 MCP 서버를 기본 1000ms(mcp_optional_startup_grace_ms)만 기다리고 아직 못 뜬 서버는 그 턴의 도구에서 조용히 뺍니다. 반대로 required = true를 붙이면 그 서버가 없을 때 Failed to create session으로 세션이 아예 열리지 않습니다. 2026-12-24 리눅스 컨테이너에서 @openai/codex 0.180.0의 mcp add, config.toml, doctor, --strict-config, env 전달까지 직접 실행해 받은 출력을 적었습니다."
date: 2026-12-24 09:20:00 +0900
category: chatgpt
tags: [codex-cli, mcp, config-toml, troubleshooting, required]
level: intermediate
image: "/assets/images/posts/2026-12-24-codex-mcp-config-startup-grace-thumbnail.jpg"
---

`codex mcp add`로 서버를 붙이고 `codex mcp list`에서 enabled를 봤는데 대화를 열면 그 서버 도구가 첫 턴에 안 보인다면, 코덱스 CLI가 서버를 아직 준비 중으로 보고 그 턴에서 뺐을 가능성이 크다. 0.180.0은 선택 서버를 기본 1000ms만 기다린다. 로그에는 이 한 줄만 남는다.

```text
WARN codex_mcp_startup: MCP server unavailable server_name="dead" reason="startup still pending; omitted from this turn"
```

반대로 서버에 `required = true`를 적어 두면 서버가 뜨지 않는 순간 세션부터 막힌다. `Error: thread/start: thread/start failed: error creating thread: Fatal error: Failed to initialize session: required MCP servers failed to initialize`가 나오고 대화가 열리지 않는다. 목록에서 enabled로 보여도 결과는 같다.

2026년 12월 24일 리눅스 컨테이너(커널 6.12.123, Node 22.14.0, Python 3.12.16)에서 npm으로 받은 `@openai/codex` 0.180.0을 `CODEX_HOME`을 갈라 돌렸다. 0.180.0은 2026-12-23 UTC에 npm에 올라온 버전이다. API 키가 없어 실제 모델 호출은 401에서 멈췄기 때문에, 서버별 도구 목록은 `codex app-server`의 `mcpServerStatus/list`로 따로 받아 확인했다. 실험용으로 ping 도구 하나만 돌려주는 작은 파이썬 MCP 서버를 만들어 썼고, 아래 인용문은 전부 이 환경의 출력이다.

| 화면에 보이는 문구 | 먼저 볼 곳 |
| --- | --- |
| startup still pending; omitted from this turn | 선택 서버가 유예 1초 안에 준비되지 않음 |
| reason="HTTP request failed" | 유예를 0으로 두고 타임아웃까지 기다린 뒤 실패 |
| MCP server startup failed ... No such file or directory | command 경로를 못 찾음. 선택 서버면 경고만 남음 |
| timed out handshaking with MCP server after 2.99...s | 정한 시간 안에 initialize 응답이 없음 |
| Failed to create session: required MCP servers failed to initialize | required 서버가 실패해 세션이 안 열림 |
| unknown configuration field ... | strict config를 붙였을 때만 드러나는 오타 |

![코덱스 MCP 선택 서버 유예 1000ms와 required 세션 실패 비교](/assets/images/posts/2026-12-24-codex-mcp-config-startup-grace.png)

## mcp add는 홈 아래 config.toml에 한 표를 더한다

서버 하나를 붙이는 명령은 공식 문서 기준 아래 모양이다. `--` 뒤는 코덱스 인자가 아니라 서버를 띄울 명령이다.

```bash
codex mcp add playwright -- npx @playwright/mcp@latest
```

실행하면 `Added global MCP server 'playwright'.`가 찍히고 `$CODEX_HOME/config.toml`(기본 `~/.codex/config.toml`)에 이렇게 남는다.

```toml
[mcp_servers.playwright]
command = "npx"
args = ["@playwright/mcp@latest"]
```

이 파일은 0600 권한으로 새로 만들어진다. 이미 있던 주석과 다른 설정은 건드리지 않고 표만 덧붙였다. `--`를 빼고 `codex mcp add pw npx @playwright/mcp@latest --headless`처럼 써도 0.180.0은 뒤쪽 인자를 모두 서버 인자로 받아 args에 `--headless`까지 적어 넣었다. `--env KEY=VALUE`는 여러 번 붙일 수 있고, 표에는 `[mcp_servers.pw3.env]` 아래 값이 글자 그대로 저장된다. 같은 이름으로 다시 add하면 아무 경고 없이 덮어쓴다. `dup`을 `npx first`로 넣고 다시 `npx second`로 넣었더니 둘 다 `Added global MCP server 'dup'.`만 찍히고 args는 second로 바뀌어 있었다.

`codex mcp list`는 설정만 읽는다. 서버를 띄워 보지 않아서 존재하지 않는 command도 enabled Unsupported로 보인다. 표의 Env 열은 `OTHER=*****, PROBE_ECHO=*****`처럼 비밀 값이 아니어도 가려서 보여 준다. 가리는 건 표시뿐이고 config.toml에는 원문이 남는다. `codex mcp get pw3`는 필드를 한 줄씩 보여 주고 마지막 줄에 `remove: codex mcp remove pw3`를 붙여 준다. 없는 이름을 지우라고 하면 `No MCP server named 's6' found.`만 찍고 종료 코드는 0이다. Error가 붙지 않으니 스크립트에서는 출력 글자까지 봐야 한다.

## 프로젝트 config.toml은 신뢰한 폴더에서만 읽힌다

`codex mcp add --help`에는 scope를 고르는 옵션이 없다. 어느 폴더에서 불러도 `Added global MCP server`라고 답하고 홈 설정에 쓴다. 프로젝트별로 서버를 두려면 프로젝트 루트의 `.codex/config.toml`에 `[mcp_servers.이름]` 표를 직접 적어야 한다.

git 저장소 루트에 `.codex/config.toml`을 두고 `codex mcp list`를 실행하면 `No MCP servers configured yet.`가 나온다. 신뢰하지 않은 폴더라 `.codex/config.toml`을 통째로 건너뛴 상태다. `$CODEX_HOME/config.toml`에 아래 `[projects."..."]` 항목을 넣고 같은 명령을 다시 실행하면 그때 `projfast`가 표에 뜬다.

```toml
[projects."/workspace/work/whio-1224/proj"]
trust_level = "trusted"
```

그 폴더 안에서 `codex mcp add`를 실행해도 여전히 global로 들어갔다. 0.180.0 기준으로 프로젝트 설정은 손으로 적는 쪽이고, 신뢰하지 않은 저장소에서는 아무 경고 없이 무시된다. 남이 준 저장소의 `.codex/config.toml`이 내 컴퓨터에서 서버를 띄우지 못하게 막아 둔 장치이니, 서버가 목록에 안 보이면 trust_level부터 본다. `CODEX_HOME`을 바꾸면 홈 설정 경로가 통째로 옮겨진다. 이 글의 실험도 그렇게 폴더를 갈라서 했다.

클라이언트마다 서버를 신뢰하는 자리가 다른 이야기는 [클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다](/2026/12/13/claude-mcp-three-clients-trust/)에 적어 두었고, 제미나이 쪽 `mcp add`의 막히는 지점은 [제미나이 MCP 연결, mcp add가 막히는 네 자리](/2026/12/22/gemini-mcp-add-trusted-folder/)에서 다뤘다.

## HTTP 서버에 env를 붙이면 command is required가 나온다

stdio와 HTTP 서버는 받는 값이 다르다. `--url`에는 `--env`를 못 붙이고, stdio 명령에는 `--bearer-token-env-var`를 못 붙인다. 그런데 막히는 문구가 원인을 그대로 말해 주지 않는 자리가 있다.

```text
$ codex mcp add s1 --env X=1 --url https://example.com/mcp
Error: command is required
```

종료 코드는 1이다. `--url`을 줬는데도 command가 없다고 말한다. 순서를 바꿔 `--url`을 먼저 줘도 같았다. 반대 방향으로 주면 clap 오류가 더 친절하다. `--url` 없이 `--bearer-token-env-var TOK`를 주면 `error: the following required argument was not provided: url`과 종료 코드 2가 나온다. `--url`과 `--` 명령을 같이 주면 `error: the argument '--url <URL>' cannot be used with '[COMMAND]...'`이다. `--oauth-client-secret`만 주면 `--oauth-client-id <CLIENT_ID>`가 빠졌다고 막는다.

`--oauth-client-id cid --url https://example.com/mcp s4`는 그대로 통과하고 이런 줄을 찍는다.

```text
Added global MCP server 's4'.
OAuth callback URL: http://127.0.0.1/callback/w9gKTtkB7gWy
```

config.toml의 `[mcp_servers.s4.oauth]`에 client_id와 함께 callback_url이 저장된다. 이 콜백 주소는 OAuth 서버 쪽에 등록해야 하는 값이고, `codex mcp login <이름>`에 `--no-browser`를 붙이면 브라우저 없이 인증 URL을 받아 터미널에서 붙여 넣는 방식이 된다. `codex mcp login st1`처럼 stdio 서버에 로그인을 걸면 `Error: OAuth login is only supported for streamable HTTP servers.`로 종료 코드 1이다. `logout`도 HTTP 전용이다.

주소 검증은 느슨하다. `codex mcp add badurl --url not-a-url`도 `Added global MCP server 'badurl'.`로 통과하고 목록의 Auth 열이 Unknown으로 바뀐다. 오타 난 주소는 add 단계에서 걸러지지 않는다.

## 서버가 받는 환경 변수는 기본 다섯 개뿐이다

자식 프로세스 안에서 `os.environ` 키를 찍어 보면 `env_vars`도 `--env`도 없이 붙인 서버에는 `HOME, LANG, PATH, TMPDIR, TZ` 다섯 개뿐이다. 셸에 있던 다른 변수는 내려가지 않는다.

`--env PROBE_ECHO=hello --env OTHER=secret1`로 붙이면 그 값이 더해지고, `env_vars = ["HOME", "PROBE_ECHO"]`로 적으면 부모 셸에 있던 `PROBE_ECHO`의 값이 그대로 넘어간다. 셸에서 `PROBE_ECHO=fromshell`을 주고 띄웠을 때 기본 서버는 `<none>`, env_vars 서버는 `fromshell`을 받았다. API 키처럼 설정 파일에 남기면 안 되는 값은 `--env` 대신 `env_vars`로 이름만 적는 편이 낫다. `--env` 값은 config.toml에 평문으로 적히고, `mcp list`와 `get`에서만 다섯 개 별표로 가려 보인다.

## 선택 서버는 1초만 기다리고 첫 턴에서 빠진다

여기가 이 글의 핵심이다. 공식 설정 참고 문서에 `mcp_optional_startup_grace_ms`가 나오는데, 첫 도구 목록을 만들 때 선택 MCP 서버를 얼마나 기다려 줄지 정하는 값이고 기본값은 1000이다. 0을 넣으면 각 서버의 `startup_timeout_sec`만큼 기다린다는 설명도 붙어 있다. 그 말이 정말인지 보려고 연결이 안 되는 HTTP 서버를 하나 넣었다. 주소는 `http://127.0.0.1:9/mcp`, `startup_timeout_sec = 2`로 두고 `codex exec`를 돌렸다.

```text
WARN codex_mcp_startup: MCP server unavailable server_name="dead" reason="startup still pending; omitted from this turn"
```

시작하고 1초쯤 지나 이 경고가 찍혔고, 턴은 그대로 굴러갔다. dead 서버는 이번 턴 도구 목록에서 빠졌다. 같은 설정에 `mcp_optional_startup_grace_ms = 0`을 넣어 봤다. 이번에는 2초를 꽉 채워 기다리더니 문구가 달라졌다.

```text
WARN codex_mcp_startup: MCP server unavailable server_name="dead" reason="HTTP request failed"
```

이 키는 표 안이 아니라 최상위에 쓴다. `[mcp_optional_startup_grace_ms = 0]`처럼 대괄호로 감싸 버리면 코덱스가 켜지자마자 `Error loading config.toml:`과 그 줄을 찍고 멈춰 버린다.

stdio 서버는 같은 상황에서 다른 문구를 남긴다. initialize 응답을 8초 뒤에 보내는 서버에 `startup_timeout_sec = 3`을 주니 3초 뒤 이 경고가 나왔다.

```text
WARN codex_mcp::rmcp_client: MCP server startup failed server_name="slow" error=timed out handshaking with MCP server after 2.99999947s: deadline has elapsed
```

3.0초가 아니라 2.99999947초다. 설정한 초를 그대로 찍는 게 아니라 남은 시간을 재서 찍는다. command가 아예 없으면 같은 자리에 `error=No such file or directory (os error 2)`가 온다. 선택 서버에서는 이 경고가 찍혀도 세션은 살아 있고 턴이 이어진다. 실행이 끝나는 순간 `failed to initialize MCP client during shutdown: MCP startup failed: ...`가 한 번 더 찍히는데, 종료 중에 남는 같은 오류다.

`mcp_optional_startup_grace_ms`를 넘겨도 `startup_timeout_sec`까지 남았으면 아무 문구가 없다. `initialize` 응답이 느린 서버는 기본값에서 조용히 빠지고, `startup_timeout_sec = 3`처럼 짧게 줄였을 때만 `WARN codex_mcp::rmcp_client: MCP server startup failed ... deadline has elapsed`가 보인다.

## required를 붙이면 그 경고가 세션 실패로 바뀐다

`required = true`는 같은 실패를 조용한 경고에서 치명 오류로 바꾼다. command가 없는 서버에 이 값을 붙이고 돌리면 1.75초 만에 끝난다. 401 재시도도 하지 않고 세션을 만들기 전에 멈춘다.

```text
WARN codex_mcp::rmcp_client: MCP server startup failed server_name="missing" error=No such file or directory (os error 2)
ERROR codex_core::session: Failed to create session: required MCP servers failed to initialize: missing: No such file or directory (os error 2)
Error: thread/start: thread/start failed: error creating thread: Fatal error: Failed to initialize session: required MCP servers failed to initialize: missing: No such file or directory (os error 2) (code -32603)
```

종료 코드는 1이다. 느린 서버에 `startup_timeout_sec = 3`과 required를 같이 주면 `required MCP servers failed to initialize: slow: timed out handshaking with MCP server after 2.99999936s: deadline has elapsed`가 된다. HTTP 서버는 문구가 훨씬 길다. `dead: handshaking with MCP server failed: Send message error Transport [codex_rmcp_client::...]`로 시작해 타입 경로가 한 줄을 채우고, 맨 끝에 `when send initialize request`가 붙는다. 앞의 `dead:`만 읽어도 원인은 거기 다 있다.

`codex mcp list`는 required를 표에 보여 주지 않는다. `--json`에도 필드가 없다. 목록에는 enabled로 보이는데 실행하면 세션이 안 열리니, required를 쓴 뒤에는 `codex doctor`에 `✗ mcp`가 없는지 보는 게 맞다. doctor는 이 경우를 이렇게 잡는다.

```text
✗ mcp  MCP configuration has failing required inputs or reachability
       required reachability failed dead: http://127.0.0.1:9/mcp (HEAD connect failed; GET connect failed)
```

stdio command가 없을 때는 `missing stdio command "/nonexistent/bin/foo" is not resolvable (No such file or directory (os error 2))`처럼 경로까지 짚어 준다. doctor가 초록불이어도 샌드박스에서 막히는 경우는 [코덱스 샌드박스가 안 뜰 때, bwrap 네임스페이스 문구를 읽는 순서](/2026/12/19/codex-sandbox-bwrap-namespace/)에 정리해 두었다.

## doctor와 mcpServerStatus가 보는 것이 다르고 strict config는 오타를 잡는다

`codex doctor`는 설정을 읽고 서버 수를 센다. 선택 서버 문제는 `⚠ mcp  MCP configuration has optional issues`로, required 문제는 `✗ mcp  MCP configuration has failing required inputs or reachability`로 나뉜다. HTTP 서버에 `--bearer-token-env-var MY_TOKEN`을 걸고 환경 변수를 안 준 상태에서는 `http2  bearer token env var MY_TOKEN is not set`을 찍었다. `configured servers 6 / disabled servers 0 / stdio servers 4 / streamable_http servers 2`처럼 종류별 개수도 함께 나온다.

`codex mcp list`는 이 검사를 하지 않는다. 실행 중인 서버에 붙지도 않는다. 실제 연결과 도구 목록은 세션이 열리거나 `codex app-server`의 `mcpServerStatus/list`를 부를 때 만들어진다.

app-server로 같은 설정을 물어보면 서버마다 tools와 toolsError가 따로 온다. ping 하나짜리 작은 서버는 `serverInfo`가 `probe-fast` 1.0.0이고 `tools`에 ping이 들어 있었다. command가 없는 서버는 `toolsError`가 `MCP startup failed: No such file or directory (os error 2)`였고, 안 되는 HTTP 서버는 `MCP startup failed: handshaking with MCP server failed: ... error sending request for url (http://127.0.0.1:9/mcp), when send initialize request`였다. 이 경로가 CLI보다 원인 문구가 짧고 서버별로 갈린다.

`enabled = false`는 목록의 Status를 disabled로 바꾸고 시작 시도를 아예 하지 않는다. app-server가 보는 tools도 비어 있다. `disabled_tools = ["ping"]`이나 `enabled_tools = ["other"]`를 주면 서버는 뜨지만 도구 목록에서 ping이 사라졌다. 필터는 연결되기 전에 걸린다.

오타 난 설정 키는 기본 실행에서 조용히 사라진다. `[mcp_servers.fast]` 아래에 `timeout_sec = 5`를 적고 list와 doctor를 돌려도 아무 말이 없었다. `codex --strict-config`나 `codex exec --strict-config`를 붙이면 `Error loading config.toml:` 아래 `unknown configuration field mcp_servers.fast.timeout_sec`과 줄 번호, 해당 줄이 찍힌다. 실제 필드 이름은 `startup_timeout_sec`과 `tool_timeout_sec`이다.

## 이 환경에서 못 해 본 것

실제 모델 턴에서 모델이 MCP 도구를 골라 호출하는 단계는 못 봤다. API 키가 없어 모델 요청이 401에서 멈췄고, 도구 목록은 app-server로만 확인했다. ChatGPT 로그인 계정으로 쓰는 경로, macOS와 Windows의 경로 및 샌드박스 동작도 이 컨테이너에서는 확인할 수 없었다.

OAuth는 인증 URL이 출력되고 콜백 주소와 client_id가 config.toml에 저장되는 것까지만 봤다. 로그인을 끝까지 마치고 토큰을 받아 오는 흐름은 열지 못했다. `startup_readiness = "catalog"`로 캐시된 도구 목록이 required를 만족시키는지, `features.mcp_lazy_stdio_startup = false`로 바꿨을 때의 차이도 문서 설명만 읽었다. TUI의 `/mcp` 화면과 원격 executor(`environment_id`) 연결도 확인 범위 밖이다.

공식 문서는 2026-12-24에 [Codex MCP 페이지](https://developers.openai.com/codex/extend/mcp)와 [설정 참고 문서](https://developers.openai.com/codex/config-reference)를 읽고, 버전은 GitHub 릴리즈 [rust-v0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0)과 npm 배포 시각으로 맞췄다.

## required는 언제 붙이나

혼자 쓰는 노트북이라면 required를 붙일 이유가 크지 않다. 첫 턴에서 서버 하나가 빠지는 건 다음 턴에 다시 붙으면 그만이고, required는 한 서버의 지연이 대화 전체를 막는다. 매번 같은 서버가 필요해서 없으면 결과가 틀리는 자동화에서만 required를 쓰고, `startup_timeout_sec`을 그 서버의 실제 시작 시간보다 넉넉히 준다. 붙인 뒤에는 `codex doctor`에서 `✗ mcp`가 없는지 확인한다. 서버를 잠깐 끄고 싶으면 표를 지우지 말고 `enabled = false`로 두면 된다.

코덱스 관련 글은 [ChatGPT 카테고리](/categories/chatgpt/)에 모아 둔다.
