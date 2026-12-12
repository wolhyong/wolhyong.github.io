---
layout: post
title: "제미나이 CLI가 스크립트에서 멈추는 네 관문, 종료 코드 41과 55와 400"
description: "제미나이 CLI를 -p 옵션이나 CI에서 돌리면 인증 방식, 폴더 신뢰, 키와 프로젝트, 하루 한도 순서로 막힙니다. 0.73.0에서 직접 돌려 확인한 문장과 종료 코드 41, 55, 1, 144, 그리고 로그인 방식에 따라 갈리는 무료 한도 250회와 1,000회를 2026년 12월 12일 기준으로 정리했습니다."
date: 2026-12-12 09:20:00 +0900
category: gemini
tags: [gemini-cli, headless, trusted-folders, api-key, troubleshooting]
level: beginner
image: "/assets/images/posts/2026-12-12-gemini-cli-gates-thumbnail.jpg"
---

제미나이 CLI를 사람이 터미널에서 처음 켤 때는 대화형 화면이 알아서 물어봐 주기 때문에 별일 없다. 문제는 `-p`로 한 줄만 물어보게 하거나, 크론·GitHub Actions 안에서 부를 때다. 이때 CLI는 묻지 않고 그냥 죽는다. 그것도 한 번에 죽지 않고, 하나를 고치면 다음 문장으로 또 죽는다.

순서는 정해져 있다. 인증 방식이 없으면 종료 코드 41, 인증은 있는데 폴더를 신뢰하지 않으면 55, 둘 다 넘기면 키나 프로젝트가 틀렸다는 400이 나온다. 여기까지 뚫으면 그 뒤에 하루 한도라는 네 번째 벽이 있다. 이 글은 2026년 12월 12일, `@google/gemini-cli` 0.73.0을 Node 22.14.0 리눅스에서 실제로 설치해 가며 각 단계의 문장과 종료 코드를 받아 적은 기록이다.

## 두 문장이면 어디서 멈췄는지 알 수 있다

먼저 이 명령 하나만 쳐 보자.

```bash
gemini -p "hi"
```

화면에 뜨는 문장과 종료 코드를 보면 지금 어느 관문에 서 있는지 바로 갈린다.

| 화면에 뜨는 것 | 뜻 | 종료 코드 |
| --- | --- | --- |
| `Please set an Auth method` | 인증 방식 자체가 없음 | 41 |
| `not a trusted directory` | 폴더 신뢰가 없음 | 55 |
| `API key not valid` (400) | 1, 2번은 통과, 키가 틀림 | 1 또는 144 |
| `RESOURCE_EXHAUSTED` (429) | 키는 맞고 하루 한도를 넘음 | 429 |

여기서 주의할 점이 둘 있다. 먼저 종료 코드 1과 144는 같은 실패다. `-o json`을 붙였는지 여부만 다르다. 스크립트에서 `if [ $? -ne 0 ]`으로 처리하면 상관없지만, 코드 값으로 분기하는 파이프라인이라면 400이 날 때 1이나 144가 나온다는 걸 알고 있어야 한다. 다음으로 41과 55는 공식 headless 문서의 종료 코드 표에 없다. 그 표에는 0, 1, 42, 53만 적혀 있다. 표에 없는 코드가 실제로 나오니, 남의 스크립트에 `case 42)` 같은 분기를 그대로 복사해 오면 41과 55는 어느 칸에도 안 걸리고 만다.

![네 관문이 걸리는 순서와 각 단계의 종료 코드](/assets/images/posts/2026-12-12-gemini-cli-gates-order.png)

## 41은 인증 방식이 없다는 뜻이다

아무 설정 없이 처음 부르면 콘솔에 이 한 줄이 남는다. 오류 스택도 없고, 로그 파일도 안 생긴다.

```
Please set an Auth method in your /home/me/.gemini/settings.json or specify one of the following environment variables before running: GEMINI_API_KEY, GOOGLE_GENAI_USE_VERTEXAI, GOOGLE_GENAI_USE_GCA
```

읽을 곳은 두 군데다. 앞의 경로는 이 실행이 찾는 설정 파일 위치, 뒤의 세 이름은 이 실행이 인정하는 인증 스위치다. 사람이 보통 걸리는 지점은 경로 쪽이다. 도커나 CI에서 `HOME`이 바뀌면 설정 파일 경로도 같이 바뀌어서, 어제 로컬에서 로그인해 둔 설정을 못 찾는다. 실제로 `GEMINI_CLI_HOME=/tmp/ghome`을 주고 돌리면 같은 문장의 경로가 `/tmp/ghome/.gemini/settings.json`으로 바뀐다. 설정을 옮겨 놓고도 안 된다고 느끼는 경우의 절반은 이 경로 차이다.

가장 빠른 길은 환경 변수다. Google AI Studio에서 받은 키를 넣고 다시 부르면 41은 사라진다.

```bash
export GEMINI_API_KEY="여기에_키"
gemini -p "hi"
```

대화형으로 쓸 거라면 `gemini`만 쳐서 Sign in with Google을 고르는 쪽이 낫다. 무료 한도가 API 키보다 네 배 크기 때문인데, 그 이야기는 뒤에서 따로 한다. 참고로 세 번째 변수 `GOOGLE_GENAI_USE_GCA`는 이름만 보고는 뜻을 알기 어렵다. 이 값만 주고 돌리면 인증 게이트는 통과하고 폴더 신뢰 단계로 넘어가는 것을 확인했다. 키 인증이 아니라 구글 계정 계열로 붙는 경로라는 뜻이다.

## 55는 폴더를 믿지 않겠다는 뜻이고, 기본값이 문서와 다르다

키를 넣었더니 이번엔 다른 문장이 나온다. 이건 API를 부르기 전에, 그 폴더의 설정 파일과 MCP 서버를 읽어도 되는지 묻는 단계다.

```
Gemini CLI is not running in a trusted directory. To proceed, either use `--skip-trust`, set the `GEMINI_CLI_TRUST_WORKSPACE=true` environment variable, or trust this directory in interactive mode.
```

공식 문서(trusted folders, 2026년 11월 9일 갱신)는 이 기능이 **기본으로 꺼져 있고** `settings.json`에 `security.folderTrust.enabled`를 넣어야 켜진다고 적고 있다. 그런데 0.73.0에서는 설정 파일이 하나도 없는 상태에서도 이 검사가 걸렸다. 패키지 안 코드도 기본값을 `true`로 잡고 있다. 문서를 읽고 "기본이 꺼져 있으니 나는 해당 없다"고 넘기면 정확히 이 자리에서 막힌다. 버전이 올라가면서 기본값이 바뀌었고 문서가 따라오지 못한 경우로 보인다.

빠져나가는 길은 세 가지다. 한 번만 넘길 거면 플래그, 자동화 전체에 적용할 거면 환경 변수, 사람이 쓰는 폴더라면 대화형에서 한 번 승인하는 쪽이다.

| 방법 | 쓰는 자리 | 남는 흔적 |
| --- | --- | --- |
| 실행할 때 붙이는 플래그 | 일회성 실행, 임시 스크립트 | 없음 |
| 환경 변수 | CI, 도커, 크론 | 없음 |
| 대화형 승인 | 매일 쓰는 프로젝트 | 사용자 홈의 신뢰 파일 |

플래그 이름은 `--skip-trust`이고, 환경 변수는 `GEMINI_CLI_TRUST_WORKSPACE`를 `true`로 두는 것이다. 세 번째 방법의 파일은 사용자 홈 아래 `.gemini/trustedFolders.json`에 생기고, 경로와 신뢰 수준을 짝지어 둔 JSON이다. 수준은 `TRUST_FOLDER`, `TRUST_PARENT`, `DO_NOT_TRUST` 세 가지뿐이다. 이 파일 대신 다른 위치를 쓰고 싶으면 `GEMINI_CLI_TRUSTED_FOLDERS_PATH`에 절대 경로를 준다. 반대로 환경 변수로 강제로 믿지 않게 만들 수도 있다. 신뢰 파일에 그 폴더를 넣어 두었는데도 `GEMINI_CLI_TRUST_WORKSPACE=false`를 주면 다시 55로 돌아간다. 실제로 그렇게 확인했다.

주의할 점은, 신뢰를 넘기면 그 폴더의 `.gemini/settings.json`과 `.env`가 실제로 읽힌다는 것이다. 남이 만든 저장소를 CI에서 그냥 신뢰하면 그 안의 설정이 내 실행 환경에 적용된다. 문서에도 신뢰하지 않은 폴더에서는 프로젝트 설정, 환경 변수, MCP 서버 연결, 자동 승인이 모두 꺼진다고 적혀 있다. 55를 없애는 일은 편의 문제가 아니라 경계를 정하는 일이다.

## 키를 .env에만 넣었다면 플래그로는 안 풀린다

여기가 실제로 사람을 제일 많이 잡는 자리다. 41이 먼저 나왔는데 검색해서 `--skip-trust`를 붙였더니 그대로 41이 다시 나오는 경우다. 오늘 같은 환경에서 키를 어디에 두었는지만 바꿔 가며 네 번 돌려 봤다.

| 키를 둔 곳 | 신뢰하지 않은 폴더에서 결과 |
| --- | --- |
| 실행할 때 환경 변수로 넘김 | 55, 신뢰 단계에서 막힘 |
| 사용자 홈의 `.gemini/.env`에만 | 41, 플래그를 붙여도 41 |
| 사용자 홈의 `.gemini/.env` + 환경 변수로 신뢰 | 400, 키까지 읽힘 |
| 프로젝트 폴더의 `.env` | 55, 인증은 통과 |

읽는 법은 이렇다. 신뢰하지 않은 폴더에서는 사용자 홈의 `.gemini/.env`가 인증 정보로 읽히지 않는다. 그래서 키를 거기에만 넣어 두면 CLI는 "인증 방식이 없다"고 판단하고 41로 끝낸다. 문제는 `--skip-trust`가 이 읽기 순서를 되돌려 주지 못한다는 점이다. 플래그는 실행 도중에 신뢰를 세팅하고, 인증 정보 탐색은 그보다 앞에서 이미 끝나 있다. 반면 `GEMINI_CLI_TRUST_WORKSPACE=true`는 프로세스가 시작될 때부터 적용되므로 `.env`가 읽히고, 그때서야 400이 나온다.

## 400은 키가 아니라 프로젝트일 수 있다

두 관문을 넘기면 드디어 API를 부른다. 이때 키가 틀렸으면 응답 본문이 그대로 콘솔에 쏟아진다. 길어서 처음 보면 겁이 나지만, 안에 든 말은 단순하다. `code 400`, `API key not valid`, `status INVALID_ARGUMENT`, 그리고 `reason API_KEY_INVALID`다. 마지막 줄은 이렇게 끝난다.

```
An unexpected critical error occurred: API key not valid. Please pass a valid API key. (Status: 400)
```

같은 실행에서 두 종류의 오류 보고 파일도 `/tmp`에 남는다. `gemini-client-error-generateJson-api-<시각>.json`과 `gemini-client-error-Turn.run-sendMessageStream-<시각>.json`이다. CI 로그가 잘려서 앞부분만 보일 때 이 파일을 아티팩트로 올려 두면 원문을 잃지 않는다.

키가 맞는데도 400이나 인증 오류가 나는 경우는 대개 Vertex AI 쪽이다. `GOOGLE_GENAI_USE_VERTEXAI=true`만 주고 프로젝트를 안 정하면 이 문장이 나온다.

```
When using Vertex AI, you must specify either:
• GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION environment variables.
• GOOGLE_API_KEY environment variable (if using express mode).
```

즉 Vertex로 가겠다고 선언했으면 프로젝트와 리전을 같이 줘야 하고, 간편 모드로 갈 거면 `GEMINI_API_KEY`가 아니라 `GOOGLE_API_KEY`를 써야 한다. 이름이 비슷해서 헷갈리기 쉬운데, 공식 인증 문서도 ADC를 쓸 때는 `GEMINI_API_KEY`와 `GOOGLE_API_KEY`를 먼저 unset 하라고 안내한다. 두 변수가 같이 떠 있으면 CLI가 어느 쪽을 골랐는지 로그만 보고는 알기 어렵다.

여기에 곁가지가 두 줄 더 붙는다. `Ripgrep is not available. Falling back to GrepTool.`과 `Warning: 256-color support not detected.`인데, 이건 오류가 아니라 안내다. CI 로그에서 이 두 줄을 보고 ripgrep을 설치하느라 시간을 쓰는 경우가 많은데, 진짜 원인은 그 아래 400이다.

## 한도는 로그인 방식이 정한다, 같은 무료인데 250회와 1,000회

키가 맞고 프로젝트도 맞으면 그때부터는 하루 몇 번까지 부를 수 있느냐의 문제다. 여기서 사람들이 자주 놀란다. 분명 무료로 쓰는데 429가 빨리 온다면, 그건 내가 쓴 양이 아니라 고른 인증 방식 때문일 수 있다.

| 인증 방식 | 무료 한도 | 모델 제한 |
| --- | --- | --- |
| 구글 계정 로그인 (Code Assist 개인) | 하루 1,000회 | 제미나이 제품군 |
| Gemini API 키 (무료 등급) | 하루 250회 | Flash만 |
| AI Pro / Ultra 구독 | 1,500회 / 2,000회 | 제품군 전체 |

숫자는 공식 한도 문서(geminicli.com, 2026년 6월 18일 갱신) 기준이다. API 키 무료 등급은 Flash 모델만 허용하므로, Pro 모델을 지정해 부르면 한도와 별개로 거절당할 수 있다. 쓴 양은 대화형 세션에서 `/stats model`로 확인하고, 세션을 끝낼 때도 요약이 한 번 나온다. 스크립트로만 돌린다면 그 요약을 못 보니, 응답 헤더나 별도 카운터로 직접 세는 편이 낫다.

![무료 한도는 로그인 방식에 따라 250회에서 2,000회까지 갈린다](/assets/images/posts/2026-12-12-gemini-cli-free-quota.png)

결국 남는 선택은 둘이다. 하루 몇십 번 쓰는 개인 작업이면 구글 계정 로그인이 낫고, 서버에서 사람 없이 돌려야 하면 API 키가 낫다. 후자는 한도가 네 배 작은 대신 키 하나로 끝나고 브라우저가 필요 없다. 둘을 섞어 쓰려면 같은 `HOME`을 공유하지 않게 분리하는 편이 안전하다. 설정 파일과 인증 캐시가 한곳에 쌓이기 때문이다.

## 이 글이 확인하지 못한 것

여기까지가 재현한 범위다. 재현하지 못한 것도 분명히 적어 둔다.

- 429는 유효한 키로 한도까지 돌려서 만든 것이 아니다. 위 숫자와 동작은 공식 문서 기준이고, 실제 429 응답 본문은 이 환경에서 만들 수 없었다.
- 성공 응답은 한 번도 받지 못했다. 이 환경에는 유효한 키가 없어서, 모든 실행이 위 네 문장 중 하나로 끝났다. 모델 품질이나 응답 속도에 대한 이야기는 이 글에 없다.
- 조직 정책으로 API 키 사용이 막힌 계정은 400보다 다른 문장을 볼 수 있다. 공식 문서도 그 경우 다른 Vertex 인증 방식을 권한다.

## 자동화에 넣기 전에 남는 세 가지 판단

첫째, 신뢰를 어디까지 넘길지 정한다. `--skip-trust`를 습관처럼 붙이면 55는 사라지지만, 같이 사라지는 것이 폴더 설정을 읽지 않는다는 보호 장치다. 내가 만든 폴더와 남이 만든 폴더를 같은 방식으로 다루지 않는 게 좋다.

둘째, 실패를 코드로 구분한다. 41과 55는 설정 문제라 재시도해도 결과가 같고, 429는 시간이 지나면 풀린다. 같은 실패로 묶어 재시도 로직을 걸면 41에서 무한히 도는 파이프라인이 된다.

셋째, 로그에 남는 것을 남긴다. 이 CLI는 실패할 때 `/tmp`에 JSON을 남기고, 성공해도 세션 요약을 출력한다. CI에서는 그 파일을 아티팩트로 올려 두는 것만으로 다음번 원인 파악이 몇 배 빨라진다.

같은 계열의 다른 글로는 제미나이 API 파이썬 코드가 안 돌 때 세 갈래를 다룬 [SDK 마이그레이션 글](/2026/12/03/gemini-python-sdk-migration/)과, CLI가 서버에 붙지 않을 때의 증상을 다룬 [MCP 연결 실패 글](/2026/12/05/claude-mcp-connection-closed/)이 있다. 인증과 연결이 번갈아 문제를 일으킨다면 두 글을 같이 보는 편이 빠르다. 이 글에서 다룬 주제는 [제미나이 카테고리](/categories/gemini/)에 모아 두었다.
