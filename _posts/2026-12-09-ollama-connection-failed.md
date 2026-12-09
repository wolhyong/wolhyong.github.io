---
layout: post
title: "Ollama 연결 실패 — Failed to connect to Ollama가 뜰 때 갈리는 네 가지와 확인 명령"
description: "Ollama에 붙지 않을 때 클라이언트마다 다른 문장이 나옵니다. ollama 0.40.21과 파이썬 클라이언트 0.6.5, openai 3.66.0에서 실제로 확인한 문장과 함께 OLLAMA_HOST 바인딩, 컨테이너 안의 localhost, 모델 404를 순서대로 가르는 명령을 2026-12-09 기준으로 적었습니다."
date: 2026-12-09 09:20:00 +0900
category: ollama
tags: [ollama, local-llm, connection-error, ollama-api, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-09-ollama-four-branches.png"
---

`Failed to connect to Ollama`는 서버가 없다는 뜻이지, 무엇이 잘못됐다는 뜻이 아니다. 파이썬 클라이언트는 이 한 문장만 보여주고 접속을 시도한 주소조차 알려주지 않는다. CLI는 반대로 "`ollama serve`를 실행하라"고 친절하게 알려주는 경우가 있다. 같은 실패인데 화면에 찍히는 문장이 다르고, 그 문장에 원인이 담겨 있지도 않다.

그래서 순서를 정해 두는 편이 빠르다. 11434 포트에 무엇이 떠 있는지 보고, 클라이언트가 어느 주소를 보는지 확인하고, 그다음에야 모델 이름을 본다. 아래 문장들은 2026년 12월 9일 기준 Ollama 0.40.21(2026-12-04 배포)과 파이썬 클라이언트 0.6.5, openai 3.66.0, Python 3.12.16에서 직접 실행해 받은 것이거나, 같은 날짜의 Ollama 소스에서 확인한 것이다.

## 같은 실패, 부르는 곳마다 다른 문장

| 부르는 곳 | 화면에 찍히는 문장 |
| --- | --- |
| `ollama run` (리눅스, 서버 꺼짐) | `Error: could not connect to ollama server, run 'ollama serve' to start it` |
| `ollama version` (서버 꺼짐) | `Warning: could not connect to a running Ollama instance` |
| 파이썬 `ollama.list()` | `ConnectionError: Failed to connect to Ollama. Please check that Ollama is downloaded, running and accessible. …` |
| openai SDK | `openai.APIConnectionError: Connection error.` |
| curl | `curl: (7) Failed to connect to 127.0.0.1 port 11434 after 0 ms: Could not connect to server` |

![Ollama 연결 실패가 갈리는 네 가지 분기 — 서버 없음, 다른 주소에 묶인 서버, 클라이언트가 보는 주소 불일치, 모델 이름 없음](/assets/images/posts/2026-12-09-ollama-four-branches.png)

다섯 문장 어디에도 원인은 없다. 파이썬 클라이언트 문장은 끝에 내려받기 주소(`https://ollama.com/download`)까지 붙어 나오지만, 그 주소도 무엇이 잘못됐는지는 알려 주지 않는다. `ollama version`이 남기는 경고는 서버가 없다는 사실만 말하고, 이어서 클라이언트 버전을 따로 찍는다. 버전 확인은 서버 없이도 되니 이 경고만 보고 "설치가 깨졌다"고 판단하면 엉뚱한 곳을 고치게 된다.

리눅스에서 `ollama run`이 "`ollama serve`를 실행하라"고 말하는 이유도 소스에 있다. CLI는 연결이 거부되면 앱을 자동으로 띄우려고 시도하는데, macOS에서 Ollama.app으로 설치한 경우와 Windows용 구현은 앱 실행을 맡고, 리눅스용은 그 자리에서 저 문장을 돌려준다. 그래서 Ollama.app으로 설치한 맥에서는 같은 명령이 조용히 서버를 띄우고, 리눅스에서는 에러로 끝난다.

## 원인 1 · 11434에 아무것도 없다 (5분)

Ollama 서버의 기본 주소는 `127.0.0.1:11434`다. 소스의 기본값도 그렇게 적혀 있고, `OLLAMA_HOST`에 스킴 없이 호스트만 적어 포트를 빼면 11434로 채워진다. (`http://`를 붙이면 기본 포트가 80이 되는데, 이건 원인 3에서 따로 본다.) 먼저 이 포트가 열려 있는지 본다.

```bash
curl -s http://127.0.0.1:11434/api/version
```

정상이라면 `{"version":"0.40.21"}` 같은 JSON이 한 줄로 나온다. `/api/version`은 서버가 버전 문자열만 돌려주는 엔드포인트라 모델을 하나도 안 받은 상태에서도 응답한다. 여기서 `curl: (7)`이 나오면 서버가 없거나 다른 주소에 있는 것이고, 모델·패키지 문제는 아직 볼 필요가 없다.

서버를 띄우는 방법은 환경마다 다르다. 리눅스에서 설치 스크립트로 깔았다면 systemd 서비스로 돌아가므로 `systemctl status ollama`로 상태를 보고, 직접 띄울 때는 `ollama serve`를 쓴다. macOS·Windows는 앱이 켜져 있으면 서버도 같이 뜨는 구조라, 앱 창을 닫은 것과 트레이 메뉴에서 종료한 것이 다르다. 붙지 않을 때는 트레이 아이콘으로 앱이 살아 있는지부터 본다.

## 원인 2 · 서버는 있는데 다른 인터페이스에 묶여 있다 (설정 파일)

`curl: (7)`이 나오는데 서버는 분명히 돌고 있다면 바인딩 주소를 본다. 기본값 `127.0.0.1`은 그 컴퓨터 안에서만 받는다는 뜻이라, 같은 네트워크의 다른 기기나 다른 컨테이너에서는 11434가 열려 있어도 붙지 않는다.

```bash
ss -ltn | grep 11434
```

macOS처럼 `ss`가 없는 환경에서는 `lsof -nP -iTCP:11434 -sTCP:LISTEN`으로 같은 것을 본다.

`127.0.0.1:11434`로 보이면 로컬 전용, `0.0.0.0:11434`나 `*:11434`로 보이면 외부 인터페이스까지 받는 상태다. 밖에서 붙게 하려면 `OLLAMA_HOST=0.0.0.0:11434`로 서버를 다시 띄운다. 설정 방법은 OS별로 다르다. macOS 앱은 `launchctl setenv OLLAMA_HOST "0.0.0.0:11434"` 후 앱을 재시작하고, 리눅스 systemd는 `systemctl edit ollama.service`로 `[Service]` 아래에 `Environment="OLLAMA_HOST=0.0.0.0:11434"`를 넣고 `systemctl daemon-reload` 뒤 재시작한다. Windows는 사용자 환경 변수에 넣은 다음 Ollama를 완전히 종료했다가 다시 실행해야 반영된다.

여기서 자주 새는 부분이 포트다. `OLLAMA_HOST=0.0.0.0`처럼 호스트만 적으면 포트는 기본값 11434로 채워지지만, `OLLAMA_HOST=0.0.0.0:11435`처럼 딴 포트로 띄워 놓고 클라이언트는 11434를 보면 영원히 붙지 않는다. 서버 쪽 설정과 클라이언트 쪽 주소를 같은 글에서 한 번에 맞춰 놓는 게 안전하다.

## 원인 3 · 클라이언트가 보는 주소가 내 생각과 다르다 (10분)

파이썬 클라이언트는 `OLLAMA_HOST` 환경 변수를 읽어 접속 주소를 만든다. 문제는 실패 문장에 그 주소가 안 나온다는 점이다. 기본값이든 사용자가 바꾼 값이든 똑같이 `Failed to connect to Ollama...`만 찍히는 것을 두 경우로 직접 확인했다.

그래서 클라이언트를 의심할 때는 주소를 직접 찍어 본다.

```bash
python -c "import os; print(os.environ.get('OLLAMA_HOST'))"
```

`None`이 나오면 기본값 127.0.0.1:11434를 보는 중이다. 셸에서 `export OLLAMA_HOST=...`를 했는데도 `None`이라면, 코드를 돌리는 프로세스가 그 셸의 자식이 아닌 경우다. 주피터 커널, IDE 실행 구성, systemd 유닛, 도커 컨테이너는 각자 환경 변수를 따로 갖는다. 노트북에서 `export`한 값이 주피터 커널에 들어가지 않는 것은 흔한 함정이다.

주소 형식도 한 번 확인할 값이다. 파이썬 클라이언트가 `OLLAMA_HOST`를 어떻게 해석하는지 0.6.5에서 직접 넣어 봤다.

| 적은 값 | 실제로 붙는 주소 |
| --- | --- |
| `127.0.0.1` | `http://127.0.0.1:11434` |
| `http://127.0.0.1` | `http://127.0.0.1:80` |
| `0.0.0.0` | `http://0.0.0.0:11434` |

스킴 없이 호스트만 적으면 11434가 붙지만, `http://`를 붙이면서 포트를 빼면 80번으로 해석된다. 서버를 11434에 띄워 놓고 클라이언트에 `http://127.0.0.1`만 적었다면, 포트를 생략한 것이 아니라 80번을 부르고 있는 셈이다. `OLLAMA_HOST`에는 포트까지 함께 적는 편이 안전하다.

도커에서는 한 겹 더 갈린다. 컨테이너 안의 `localhost`는 컨테이너 자신이라, 호스트에서 띄운 Ollama를 `localhost:11434`로 부르면 언제나 실패한다. 공식 문서의 실행 예시처럼 `-p 11434:11434`로 포트를 내보냈다면, 다른 컨테이너에서는 호스트 IP나 Docker Desktop의 `host.docker.internal`을 써야 한다. 반대로 Ollama 자체를 컨테이너로 띄우는 경우는 다르다. 공식 이미지는 `ENV OLLAMA_HOST=0.0.0.0:11434`로 빌드돼 있어 `-p 11434:11434`만으로 호스트 밖에서 붙는다. 이미지 안에서 `ollama serve`를 직접 띄우거나 바인딩을 `127.0.0.1`로 바꾼 이미지라면 `-e OLLAMA_HOST=0.0.0.0`이 필요하다.

## 원인 4 · 붙긴 붙었는데 모델이 없다 (HTTP 404)

여기까지 왔는데도 실패한다면 연결은 이미 끝난 상태다. 서버는 살아 있고, 요청한 모델 이름이 없어서 404를 돌려준다. 지금 서버 소스가 이때 보내는 본문은 이렇다.

```json
{"error":"model 'gemma3' not found"}
```

상태 코드는 404다. 그런데 이 응답이 클라이언트 화면에서 어떻게 보이느냐가 또 갈린다. 파이썬 `ollama` 클라이언트는 이 본문을 읽어 예외 메시지로 보여주고, OpenAI 호환 경로로 부른 클라이언트는 404를 `NotFoundError`로 바꿔 보여준다. 겉으로는 "연결 실패"와 비슷하게 읽히지만 서버까지는 도달한 것이므로, 서버를 재시작하거나 방화벽을 열어도 해결되지 않는다.

모델 이름은 태그까지 맞춰야 한다. 서버는 태그가 없는 이름을 `gemma3:latest`로 채워 찾는데, 받아 둔 것이 `gemma3:4b`뿐이면 그 이름은 없으므로 404가 난다. `ollama list`에 찍히는 이름을 코드에 그대로 복사하는 게 가장 빠르다.

OpenAI 호환이라고 해서 주소가 같지는 않다. 공식 문서의 예시는 `base_url='http://localhost:11434/v1/'`이고, `api_key`는 값이 있어야 하지만 서버가 검사하지는 않는다. `/v1`을 빼고 `http://localhost:11434`만 적으면 채팅 경로가 아니라 다른 경로를 부르게 되니, 404가 나오면 모델 이름보다 base_url 끝의 `/v1`을 먼저 확인한다.

## 한 번에 도는 점검 순서

앞의 내용을 순서대로 붙여 놓았다. 위에서부터 하나씩, 결과가 나오면 멈춘다.

```bash
# 1. 포트가 열려 있나
curl -sS http://127.0.0.1:11434/api/version

# 2. 어느 인터페이스에 묶였나
ss -ltn | grep 11434

# 3. 클라이언트가 보는 주소
python -c "import os; print(os.environ.get('OLLAMA_HOST'))"

# 4. 모델이 실제로 있나
curl -s http://127.0.0.1:11434/api/tags

# 5. 프로세스가 어디에 올라갔나 (모델을 한 번 부른 뒤)
ollama ps
```

1번이 실패하면 서버를 띄우는 문제고, 1번은 되는데 3번이 다른 주소를 가리키면 설정 문제, 4번 목록에 내가 부른 이름이 없으면 모델 문제다. 4번은 `/api/tags`가 서버가 가진 모델 목록을 그대로 돌려주므로 `ollama list`와 같은 내용을 JSON으로 보는 셈이다.

## 자주 걸리는 지점

**앱은 켰는데 CLI가 안 붙는다.** macOS·Windows에서 앱이 트레이에 있으면 서버도 살아 있는 경우가 많다. 그래도 안 되면 앱을 완전히 종료한 뒤 다시 실행하고, 그다음 `curl`로 11434를 확인한다. 앱 재시작만으로는 환경 변수가 새로 먹지 않는 경우가 있어, 변수를 바꾼 뒤에는 재시작이 필수다.

**모델이 GPU가 아니라 CPU에서 돈다.** 연결 문제는 아니지만 같은 화면에서 자주 섞인다. `ollama ps`의 PROCESSOR 열이 `100% GPU`, `100% CPU`, `48%/52% CPU/GPU`처럼 나오는데, CPU로만 표시되면 그래픽 카드를 못 잡은 것이다. 연결 실패와 원인이 다르니 포트를 더 들여다볼 필요는 없다.

**원격 서버에 붙이는데 계속 거부된다.** 원격 쪽에서 `0.0.0.0`으로 띄웠는지, 그 포트가 방화벽에 열려 있는지, 클라이언트가 그 서버 주소를 보고 있는지 세 가지를 같이 본다. 주소에 스킴(`http://`)을 빼도 실패 문장은 똑같이 나오므로, 문장을 보고 주소 문제인지 판단하려 들면 안 된다. 설정값을 직접 찍어 확인하는 쪽이 빠르다.

## 기준일과 출처

- 확인 기준일: 2026-12-09. Ollama 0.40.21(2026-12-04 배포, GitHub 릴리스 기준), 파이썬 `ollama` 0.6.5, `openai` 3.66.0, Python 3.12.16.
- 직접 실행해 확인한 것: 파이썬·OpenAI 클라이언트의 연결 실패 문장, `OLLAMA_HOST`를 바꿔도 문장이 같다는 점, `OLLAMA_HOST` 값별로 해석되는 주소(스킴을 붙이고 포트를 빼면 80번), curl의 `(7)` 문장, `OLLAMA_HOST` 환경 변수 읽기, 404 본문을 그대로 돌려주는 로컬 응답에 대한 OpenAI 클라이언트의 반응(`NotFoundError`, `Error code: 404`).
- 소스에서 확인한 것: 기본 주소 `127.0.0.1:11434`와 기본 포트 채움, `/api/version` 응답 형식, 모델이 없을 때의 404 본문, `ollama version`의 경고 문장, 리눅스에서 `ollama serve`를 안내하는 문장.
- 문서에서 확인한 것: OS별 환경 변수 설정 방법, `ollama ps`의 PROCESSOR 표기, 도커 실행 예시, OpenAI 호환 base_url과 api_key 처리.
- 실제 모델을 내려받아 추론까지 돌린 결과는 아니다. 이번 확인은 서버가 없는 상태의 클라이언트 동작과 소스·문서 대조에 한정했다.

같은 로컬 포트 문제를 MCP 서버에서 겪은 적이 있다면 [claude mcp 연결 실패 — Connection closed와 McpError를 가르는 순서](/2026/12/05/claude-mcp-connection-closed/)의 진단 순서가 그대로 통한다. 클라이언트가 감춘 진짜 원인을 꺼내는 방식은 [제미나이 API 파이썬 코드가 안 돌 때](/2026/12/03/gemini-python-sdk-migration/)에서도 다뤘고, 이 글과 같은 주제의 글은 [Ollama 카테고리](/categories/ollama/)에 모아 둔다.
