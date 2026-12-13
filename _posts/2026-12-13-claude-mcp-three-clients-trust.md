---
layout: post
title: "클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다"
description: "같은 폴더에 같은 MCP 서버를 붙였는데 클로드 코드는 Not checked, 제미나이는 Disabled, 코덱스는 목록에서 서버를 조용히 뺐습니다. 폴더 신뢰와 승인, 그리고 클라이언트가 서버를 띄우는 HOME과 PATH와 venv 차이를 2026년 12월 13일 클로드 코드 2.1.346, 코덱스 0.177.4, 제미나이 CLI 0.73.0에서 직접 확인했습니다."
date: 2026-12-13 09:20:00 +0900
category: claude-api
tags: [mcp, claude-code, codex-cli, gemini-cli, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-13-mcp-three-clients-thumbnail.jpg"
---

MCP 서버를 붙였는데 목록에 `Not checked`나 `Connection closed`만 보인다면, 서버 코드보다 클라이언트가 서버를 띄우는 조건을 먼저 봐야 한다. 같은 서버를 같은 폴더에서 클로드 코드, 코덱스, 제미나이 CLI에 하나씩 붙여 보면 세 프로그램이 같은 상황을 전혀 다르게 알린다는 걸 알 수 있다. 어떤 쪽은 이유를 두 줄로 적어 주고, 어떤 쪽은 아무 말 없이 서버를 목록에서 빼 버린다.

이 글은 2026년 12월 13일, 클로드 코드 2.1.346과 코덱스 0.177.4와 제미나이 CLI 0.73.0을 같은 리눅스 환경에 설치하고 파이썬으로 만든 작은 stdio 서버 하나를 세 클라이언트에 차례로 붙이면서 받아 적은 기록이다. 서버 코드가 죽는 쪽은 [MCP 연결 실패를 다룬 앞 글](/2026/12/05/claude-mcp-connection-closed/)에서 이미 다뤘으니, 여기서는 클라이언트 쪽에서 갈리는 지점만 본다.

## 목록에 뜨는 문구부터 갈라 본다

서버를 붙인 직후에 보이는 문구는 클라이언트마다 다르고, 같은 클라이언트에서도 폴더 상태에 따라 달라진다. 먼저 이 표에서 지금 화면과 같은 줄을 찾는 게 빠르다.

| 화면에 뜨는 것 | 뜻 | 다음에 볼 곳 |
| --- | --- | --- |
| `Not checked (folder not trusted)` | 클로드 코드가 이 폴더를 아직 믿지 않음 | 그 폴더에서 `claude`를 한 번 실행 |
| `Pending approval` | 프로젝트 설정의 서버를 아직 승인하지 않음 | 승인 또는 자동 승인 설정 |
| `CONNECTION_CLOSED: Connection closed` | 서버 프로세스가 시작 직후 죽음 | 클라이언트 로그의 `Server stderr` |
| `Disconnected` | 제미나이가 이유를 붙이지 않고 끊김으로 표시 | 같은 로그, 또는 서버 직접 실행 |
| `enabled` 한 줄 | 코덱스는 연결 여부를 확인하지 않음 | 목록으로는 알 수 없음 |

표의 마지막 줄이 이 글에서 제일 중요한 부분이다. 클로드 코드와 제미나이는 적어도 "지금 확인하지 못했다"고 말해 주는데, 코덱스는 그런 상태 표시 자체가 없다.

![같은 폴더와 같은 서버를 세 클라이언트에 붙였을 때 목록에 남는 말](/assets/images/posts/2026-12-13-mcp-three-clients-status.png)

## 클로드 코드는 신뢰와 승인을 두 번 묻는다

먼저 사용자 범위로 서버를 넣고 목록을 확인했다.

```bash
claude mcp add --scope user demo -- python3 /work/proj/server.py
claude mcp list
```

처음 돌린 폴더는 신뢰하지 않은 상태였고, 목록에는 이렇게 나왔다.

```text
demo: python3 /work/proj/server.py - - Not checked (folder not trusted; run `claude` here)
```

서버 설정은 멀쩡히 저장됐는데 연결 확인을 건너뛴 것이다. 안내대로 그 폴더에서 `claude`를 한 번 실행해 신뢰를 남기면 같은 명령이 이번에는 실제로 서버를 띄운다. 그리고 그때 서버가 죽으면 문구가 바뀐다.

```text
demo: python3 /work/proj/server.py - ✘ Failed to connect (CONNECTION_CLOSED: Connection closed)
```

여기서 알 수 있는 건 두 가지다. 신뢰하지 않은 폴더에서는 서버를 아예 띄우지 않고 확인도 하지 않는다는 것, 그리고 신뢰한 뒤에 뜨는 `Connection closed`는 서버가 띄워지긴 했는데 곧 죽었다는 뜻이라는 것이다. 뒤에서 다룰 실행 환경 문제는 대부분 이 두 번째 문구로 나타난다.

프로젝트 단위로 붙이는 `.mcp.json`은 한 단계가 더 있다. 저장소에 파일을 두고 `claude mcp list`를 부르면 서버를 연결하지 않은 채로 승인을 기다린다.

```text
demo2: /work/venv/bin/python /work/proj/server.py - ⏸ Pending approval (run `claude` to approve)
```

사람이 앉아 있으면 `claude`를 열어 승인하면 되지만, CI나 원격 셸에서는 그 화면을 띄울 수 없다. 이때는 프로젝트 폴더에 `.claude/settings.json`을 두고 아래 한 줄을 넣는다.

```json
{ "enableAllProjectMcpServers": true }
```

같은 폴더에서 다시 확인하니 `Pending approval`이 사라지고 `✔ Connected`로 바뀌었다. 저장소에 이 파일을 커밋해 두면 팀원이 각자 승인 버튼을 누르지 않아도 된다. 다만 이 설정은 저장소에 들어온 서버를 검문 없이 실행하겠다는 뜻이기도 하니, 남이 만든 저장소에서는 무엇이 들어 있는지 먼저 봐야 한다.

한 가지 더. `claude mcp add`에서 범위를 생략하면 기본값이 `local`이다. 출력에도 `to local config`라고 적히고, `claude mcp get`은 `Scope: Local config (private to you in this project)`라고 답한다. 사용자 범위(`user`)나 프로젝트 범위(`project`)로 넣지 않으면 그 폴더 밖에서는 서버가 보이지 않는다. 다른 노트북에서 같은 서버가 안 보인다는 질문의 절반은 이 기본값이다.

## 제미나이는 프로젝트 설정부터 거부한다

제미나이 CLI는 기본 범위가 `project`다. 그래서 신뢰하지 않은 폴더에서 그냥 추가하면 파일을 쓰지 못하고 이 문장을 남긴다.

```text
Error: Cannot modify settings in an untrusted workspace. To enable this, verify the source of the repository and set GEMINI_CLI_TRUST_WORKSPACE=true or move your configuration to the global settings file.
```

안내대로 사용자 범위로 바꿔 넣으면 추가는 된다.

```bash
gemini mcp add -s user demo /work/venv/bin/python /work/proj/server.py
```

그런데 목록은 여전히 서버를 쓰지 않는다고 말한다.

```text
Warning: MCP servers are configured but disabled because this folder is untrusted.
User-level servers are also suppressed in untrusted folders to prevent accidental side-effects.

○ demo: /work/venv/bin/python /work/proj/server.py (stdio) - Disabled
```

사용자 범위로 넣었는데도 폴더가 신뢰되지 않으면 꺼 둔다는 뜻이다. 여기까지는 친절한 편이다. 문제는 이 상태에서 `gemini mcp list`가 종료 코드 0으로 끝난다는 점이다. 클로드 코드의 `Not checked`도 마찬가지여서, 목록을 검사하는 스크립트는 둘 다 성공으로 읽고 넘어간다. 환경 변수 하나를 앞에 붙이면 같은 목록이 `✓ Connected`로 바뀐다.

```bash
GEMINI_CLI_TRUST_WORKSPACE=true gemini mcp list
```

이 신뢰 변수는 인증 관문과는 다른 이야기다. 제미나이 CLI가 인증이나 폴더 신뢰에서 멈추는 순서는 [headless 실행을 다룬 글](/2026/12/12/gemini-cli-headless-four-gates/)에 종료 코드까지 적어 두었으니, 서버가 아니라 CLI 자체가 멈춘다면 그쪽을 보는 게 빠르다.

## 코덱스는 신뢰하지 않은 폴더의 설정을 조용히 버린다

코덱스는 `codex mcp add`로 넣은 서버를 `~/.codex/config.toml`에 표로 적는다.

```toml
[mcp_servers.demo]
command = "python3"
args = ["/work/proj/server.py"]
```

목록은 이렇게만 보여 준다.

```text
Name  Command  Args                Env  Cwd  Status   Auth
demo  python3  /work/proj/server.py  -    -    enabled  Unsupported
```

`Status`가 `enabled`인 것은 설정이 켜져 있다는 뜻이지 서버가 붙었다는 뜻이 아니다. `Auth`의 `Unsupported`도 인증을 지원하지 않는다는 표시일 뿐이라, 이 표만 보고는 서버가 살아 있는지 알 수 없다.

프로젝트 폴더에 `.codex/config.toml`을 두고 `[mcp_servers.projdemo]`를 적으면 더 조용해진다. 신뢰하지 않은 프로젝트에서는 이 파일 자체를 읽지 않기 때문에, 목록에 서버가 나타나지도 않고 오류도 나지 않는다. 같은 파일을 두고 `codex mcp get projdemo`를 부르면 답은 이 한 줄이다.

```text
Error: No MCP server named 'projdemo' found.
```

파일이 없어서가 아니라, 신뢰하지 않은 프로젝트의 설정 층을 건너뛰었기 때문이다. 코덱스 공식 문서도 프로젝트 설정은 신뢰한 프로젝트에서만 읽는다고 적고 있다. 신뢰는 사용자 설정 파일에 경로를 적어 남긴다.

```toml
[projects."/work/proj"]
trust_level = "trusted"
```

같은 폴더에서 이 줄을 `trusted`로 두면 `codex mcp list`에 `projdemo`가 나타나고, `untrusted`로 되돌리면 다시 사라진다. 두 경우 모두 화면에는 아무 경고도 뜨지 않는다. 세 클라이언트 중 "설정했는데 안 된다"는 말이 가장 오래 이어지는 이유가 여기 있다.

## 셸에서는 되는데 클라이언트 안에서만 죽는 이유

여기까지 통과하고 `Connection closed`나 `Disconnected`가 계속 나온다면, 남은 원인은 대개 서버 코드가 아니라 서버를 띄우는 환경이다. 확인을 위해 사용자 홈에만 파이썬 패키지를 설치하고 서버를 그대로 붙여 봤다.

```bash
pip install --user mcp
claude mcp add --scope user demo -- python3 /work/proj/server.py
```

내 셸에서 `python3 /work/proj/server.py`를 직접 부르면 서버가 정상으로 뜬다. 그런데 클라이언트를 거치면 `CONNECTION_CLOSED: Connection closed`만 돌아온다. 이유는 클라이언트가 남긴 로그에만 있다.

```text
Server stderr: ModuleNotFoundError: No module named 'mcp'
```

클라이언트는 서버를 자기 프로세스 환경으로 띄운다. `pip install --user`는 홈 디렉터리 아래에 패키지를 넣기 때문에, 클라이언트가 물려받은 `HOME`이 내가 설치할 때의 홈과 다르면 같은 `python3`가 그 패키지를 찾지 못한다. 가상환경을 쓰는 경우도 같다. 터미널에서는 `activate` 덕분에 되지만, 앱이나 CI가 띄운 프로세스는 그 활성화를 모른다.

해결은 서버를 부르는 명령에 절대 경로를 쓰는 것이다.

```bash
claude mcp add --scope user demo -- /work/venv/bin/python /work/proj/server.py
```

같은 서버가 이번에는 `✔ Connected`가 된다. 제미나이도 같은 경로로 넣으면 `✓ Connected`가 된다. `python3`나 `npx`처럼 이름만 적는 설정은 그 이름이 클라이언트 환경의 `PATH`에서 먼저 잡히는 것에 기대는데, 데스크톱 앱처럼 셸 설정을 읽지 않는 프로세스에서는 그 기대가 자주 깨진다.

환경 변수도 같은 성질이다. 서버가 없으면 시작 직후 종료하도록 만들어 두고 붙여 봤다.

```text
✘ Failed to connect (CONNECTION_CLOSED: Connection closed)
```

서버가 남긴 진짜 이유는 로그의 `Server stderr: DEMO_KEY is not set` 한 줄이다. 클라이언트마다 값을 넣는 문법이 다르다.

| 클라이언트 | 값을 넣는 방법 | 남는 자리 |
| --- | --- | --- |
| 클로드 코드 | `-e DEMO_KEY=값` | `~/.claude.json`의 `env` |
| 제미나이 CLI | `-e DEMO_KEY=값` | 설정 파일의 `env` |
| 코덱스 | `--env DEMO_KEY=값` | `config.toml`의 `env` 표 |

이렇게 넣으면 셋 다 연결로 바뀐다. 여기에 함정이 하나 더 있다. 클라이언트는 자기가 물려받은 환경 변수도 그대로 서버에 넘긴다. 그래서 설정 파일에는 아무것도 없는데 셸에서 `DEMO_KEY`를 export한 상태로 목록을 부르면 연결로 나온다. 반대로 설정 파일에 값이 없는데 앱에서만 실행하면 같은 서버가 죽는다. "터미널에서는 되는데"의 나머지 절반이 이 차이다.

![클라이언트 안에서 서버가 죽을 때 원인을 좁히는 순서](/assets/images/posts/2026-12-13-mcp-three-clients-order.png)

## 로그가 남는 자리도 클라이언트마다 다르다

서버가 죽은 이유를 화면이 알려 주지 않을 때, 어디를 열어야 하는지도 다르다. 클로드 코드는 폴더별로 로그를 쌓는다.

```text
~/.cache/claude-cli-nodejs/<폴더 경로를 바꾼 이름>/mcp-logs-<서버 이름>/<시각>.jsonl
```

이 파일 안에 `Server stderr` 줄이 그대로 들어 있어서, 서버가 마지막으로 뱉은 문장을 볼 수 있다. 반면 제미나이 `mcp list`는 실패한 서버를 `Disconnected`로만 적고 그 자리에서 서버 출력을 보여 주지 않으며, `--debug`를 붙여도 목록에 붙는 정보는 같았다. 코덱스는 `mcp list`와 `mcp get`에 연결 확인 단계가 없어서, 원인을 보려면 서버를 터미널에서 직접 실행해 보는 편이 빠르다.

다시 적으면 이렇다. 클로드 코드는 신뢰와 승인을 각각 물어보고 로그까지 남긴다. 제미나이는 폴더가 신뢰되지 않으면 아예 꺼 두고 그 사실을 문장으로 알린다. 코덱스는 설정을 읽지 않았을 때도, 서버가 죽었을 때도 화면에 아무것도 남기지 않는다. 그래서 코덱스에서 서버가 안 보이면 설정 파일보다 먼저 프로젝트 신뢰를 확인해야 한다.

## 붙이기 전에 정해 두면 좋은 세 가지

첫째, 서버를 부르는 명령에는 인터프리터의 절대 경로를 쓴다. 가상환경 이름이나 `python3` 같은 이름은 클라이언트 환경에서 다른 것을 가리킬 수 있다.

둘째, 서버가 필요로 하는 값은 설정 파일의 `env`에 적는다. 셸에서 export한 값은 그 셸에서 띄운 클라이언트에만 따라간다.

셋째, 프로젝트 설정을 쓸 거면 신뢰를 함께 준비한다. 클로드 코드는 `.claude/settings.json`의 자동 승인, 제미나이는 `GEMINI_CLI_TRUST_WORKSPACE`, 코덱스는 `trust_level`이 그 자리다. 셋 다 저장소에 들어온 설정을 실행하는 권한을 넘기는 일이라, 남의 저장소에서는 무엇이 들어 있는지 먼저 읽는 게 순서다.

이번 확인에서 손대지 못한 것도 적어 둔다. 데스크톱 앱 판과 IDE 확장에서의 동작은 이 환경에 설치할 수 없어 확인하지 못했다. 윈도우에서의 경로 처리와 `npx.cmd` 문제도 다루지 않았다. 세 클라이언트 모두 유효한 모델 인증 없이 설정과 연결 단계까지만 확인했기 때문에, 실제 대화 중에 도구가 호출되는 흐름은 이 글의 범위 밖이다.
