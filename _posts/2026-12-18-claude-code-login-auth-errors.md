---
layout: post
title: "클로드 코드 로그인 오류, Not logged in과 Invalid API key를 가르는 순서"
description: "Not logged in · Please run /login과 Invalid API key · Fix external API key는 로그인이 안 됐다는 같은 말이 아니라 서로 다른 자격 증명을 집었다는 신호입니다. 클로드 코드 2.1.352에서 다섯 가지 상태를 하나씩 만들어 실제 문구를 받아 적고, claude auth status의 authMethod와 apiKeySource로 어느 자리부터 손대야 하는지 2026-12-18 기준으로 확인했습니다."
date: 2026-12-18 09:20:00 +0900
category: claude-api
tags: [claude-code, authentication, api-key, oauth, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-18-claude-auth-thumbnail.jpg"
---

`Not logged in · Please run /login`이 뜨면 대개 로그인을 다시 한다. 그런데 다시 로그인해도 같은 자리로 돌아오거나, 브라우저에서 로그인을 마쳤는데 `Invalid API key · Fix external API key`가 뜨는 경우가 있다. 이때 아이디나 비밀번호를 의심하면 한참을 헤맨다. 클로드 코드는 자격 증명을 한 곳에서만 읽지 않기 때문이다.

프로그램은 환경 변수 두 개(`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`)와 설정 폴더의 로그인 파일(`~/.claude/.credentials.json`)을 차례로 본다. 환경 변수가 하나라도 있으면 로그인 파일은 쓰이지 않고, 그 환경 변수의 값이 틀렸을 때 나오는 문구는 로그인이 아예 없을 때와 다르다. 문구가 무엇을 뜻하는지 알면 어느 자리부터 손대야 하는지가 갈린다.

확인 기준일은 2026년 12월 18일이고, npm에서 받은 `@anthropic-ai/claude-code` 2.1.352를 리눅스에서 돌렸다. 상태를 하나씩 만들려고 홈 디렉터리를 여러 개 만들어 `HOME`만 바꿔 가며 실행했고, 서버 응답에 따라 문구가 달라지는지 보려고 로컬 모의 서버를 붙였다. 아래 인용문은 실행 화면에서 그대로 옮겼고, 직접 만들 수 없어 공식 문서에서만 확인한 문구는 그렇다고 적었다.

## 먼저 claude auth status를 친다

로그인 상태를 찍어 보는 명령이 따로 있다. `claude auth status`는 2.1.352에서 옵션 없이 JSON을 출력하는데, 이 중에서 볼 값은 세 개다.

```bash
claude auth status
```

```json
{
  "loggedIn": true,
  "authMethod": "api_key",
  "apiKeySource": "ANTHROPIC_API_KEY"
}
```

실제 출력에는 `apiProvider`, `configDirectory`, `loginExpiresAt` 같은 키가 더 붙는다. 로그인 파일이 있을 때는 `email`, `orgName` 키도 함께 나온다. 위에는 갈리는 값만 옮겼다. `authMethod`에 들어오는 값은 네 가지였다.

| `authMethod` | 지금 집은 자격 증명 |
| --- | --- |
| `none` | 저장된 로그인도 환경 변수도 없음 |
| `api_key` | `ANTHROPIC_API_KEY` |
| `oauth_token` | `ANTHROPIC_AUTH_TOKEN` |
| `claude.ai` | 설정 폴더에 저장된 로그인 파일 |

`apiKeySource`는 환경 변수에서 키를 가져왔을 때만 붙는다. 여기에 `ANTHROPIC_API_KEY`가 적혀 있으면, 브라우저로 로그인해 둔 것보다 환경 변수가 앞선다는 뜻이다.

## 환경 변수가 저장된 로그인을 이긴다

값이 비어 있으면 없는 것으로 친다. `ANTHROPIC_API_KEY=`처럼 두고 실행하면 `authMethod`는 `none`이 되고 문구는 `Not logged in · Please run /login`이다. 도커 설정이나 셸 초기화 파일에 빈 값이 남아 있을 때 이 모양이 된다. 변수를 지웠다고 생각했는데 빈 문자열이 남아 있는 경우가 흔하다.

만료된 로그인 파일을 두고 환경 변수만 바꿔 봐도 결과는 같다. 로그인 파일이 남아 있어도 `ANTHROPIC_AUTH_TOKEN`을 두면 `authMethod`가 `oauth_token`으로, `ANTHROPIC_API_KEY`를 두면 `api_key`로 바뀐다. 파일 쪽은 쓰이지 않는다.

두 값을 같이 두면 `authMethod`는 `oauth_token`으로 찍힌다. 그런데 요청에는 둘 다 실린다. 모의 서버로 받아 본 헤더에는 `authorization: Bearer sk-ant-oat01-…`와 `x-api-key: sk-ant-api03-…`가 함께 붙어 있었다. 실제 API에 둘 다 틀린 값으로 보내면 돌아오는 문구는 `Invalid API key · Fix external API key`, 즉 키 쪽 오류였다. 그래서 `authMethod`만 보고 "토큰으로 나가니 키는 상관없다"고 넘기면 안 된다. 이 조합이 제일 헷갈리는 자리다.

`claude auth logout`도 환경 변수는 지우지 않는다. 로그아웃을 실행해 `Successfully logged out from your Anthropic account.`가 나온 뒤에도 `ANTHROPIC_API_KEY`가 살아 있으면 다음 `auth status`는 계속 `api_key`다. 로그아웃이 성공했다는 말은 저장된 로그인을 지웠다는 뜻이지, 다음 실행이 로그인 화면으로 간다는 뜻이 아니다.

![자격 증명을 찾는 순서와, 각 자리에 있을 때 실제로 뜨는 문구](/assets/images/posts/2026-12-18-claude-auth-ladder.png)

## 상태별로 실제로 뜬 문구

같은 "로그인이 안 된다"인데 문구가 다섯 갈래로 갈렸다. 왼쪽 상태를 만들고 `claude -p`로 한 번씩 불렀을 때 나온 문구다.

| 만든 상태 | 문구가 시작하는 말 |
| --- | --- |
| 자격 증명 없음 | `Not logged in` |
| 틀린 API 키 | `Invalid API key` |
| 틀린 인증 토큰 | `Failed to authenticate` |
| 로그인 파일의 토큰 만료 | `Failed to authenticate` |
| 로그인 파일이 깨진 JSON | `Not logged in` |

표만 보면 "Failed to authenticate"가 두 번, "Not logged in"이 두 번 나와서 같은 줄처럼 보인다. 실제로는 뒤에 붙는 말이 다르다. 다섯 줄 그대로는 이렇다.

```
자격 증명 없음
Not logged in · Please run /login

틀린 ANTHROPIC_API_KEY
Invalid API key · Fix external API key

틀린 ANTHROPIC_AUTH_TOKEN
Failed to authenticate. API Error: 401 OAuth access token is invalid.

저장된 로그인의 토큰 만료
Failed to authenticate: OAuth session expired and could not be refreshed

로그인 파일이 깨진 JSON
Not logged in · Please run /login
```

다섯 줄 모두 종료 코드 1이었고, 표준 오류가 아니라 일반 출력으로 찍혔다. 스크립트에서 실패를 판정하려면 출력 문구를 읽는 것보다 종료 코드를 보는 편이 낫다.

네 번째 줄은 로그인 파일의 `expiresAt`을 과거로 바꿔 만들었다. 토큰을 갱신하려고 서버에 다녀오지만 갱신이 안 되면 이 문구로 끝난다. 다섯 번째 줄이 특히 헷갈린다. `~/.claude/.credentials.json`을 일부러 깨뜨려 두면 파일이 깨졌다는 말은 어디에도 없고 그냥 로그인이 없는 것으로 나온다. 다시 로그인하면 파일이 새로 쓰이니 대개는 그것으로 끝나지만, 왜 풀렸는지는 화면에 남지 않는다. 반대로 설정 파일 `~/.claude.json`이 깨지면 이때는 표준 오류로 파일 경로와 백업 경로를 같이 알려 준다. 같은 설정 폴더인데 두 파일의 안내가 다르다.

공식 문서의 오류 목록에는 여기서 만든 문구 말고도 `Login expired · Please run /login`, `OAuth token refresh failed — run /login to re-authenticate`, `Invalid auth token · Fix external auth token`, `Your organization has disabled API key authentication`, `Claude Code can't use your Claude subscription` 같은 줄이 더 있다. 이 줄들은 실제 계정 상태를 만들어야 나오는 것이라 이번에는 재현하지 못했다.

## 로그인은 됐는데 Credit balance is too low가 뜰 때

인증이 통과해도 실행이 막히는 자리가 있다. 모의 서버가 크레딧 부족 응답을 돌려주게 하자 클로드 코드는 `Credit balance is too low` 한 줄을 남기고 끝냈다. 요청은 한 번만 보냈고 종료 코드는 1이었다. 이 문구는 로그인 문제가 아니라 그 계정에 붙은 결제 쪽 문제다.

여기서 자주 갈리는 것이 구독 로그인과 콘솔 로그인이다. `claude auth login`의 기본값은 클로드 구독(`--claudeai`)이고, `--console`을 붙이면 API 사용료를 내는 콘솔 계정으로 로그인한다. 회사에서 콘솔 계정을 쓰는데 구독으로 로그인했거나 그 반대면, 로그인 자체는 성공하는데 요금 쪽에서 막힌다. 같은 명령에 `--sso`와 `--email` 옵션도 있다.

계정을 바꿔 가며 쓰려고 작업 폴더를 나누는 방법도 문서에 있다. `CLAUDE_CONFIG_DIR`를 계정마다 다르게 주면 설정과 세션, 로그인이 폴더별로 갈린다. 다만 API 키 없이 콘솔로 로그인한 것은 설정 폴더 밖에 저장된다고 문서가 밝히고 있어서, 폴더를 나눠도 그 로그인 하나는 같이 쓰게 된다.

## 브라우저가 안 열리는 서버에서 로그인 끝내기

원격 서버나 브라우저가 없는 환경에서는 `claude auth login`이 브라우저 창을 못 띄운다. 이때 터미널에 남는 것은 세 줄이다.

```
Opening browser to sign in…
If the browser didn't open, visit:
https://platform.claude.com/oauth/authorize?…
Paste code here if prompted >
```

주소를 다른 컴퓨터의 브라우저에 붙여 넣고 로그인하면 코드가 나오고, 그 코드를 이 프롬프트에 붙이면 된다. 서버에서 브라우저의 응답을 받을 로컬 포트를 열지 못할 때 나오는 문구는 문서에 `Failed to start OAuth callback server`와 `Couldn't start the local listener that receives the browser sign-in. Try again.`로 적혀 있다. 이 두 줄이 보이면 로그인 절차가 아니라 포트를 열 수 없는 상태이니, 코드를 붙여 넣는 방식으로 넘어가야 한다.

## 여기까지 해도 안 풀리면

`claude doctor`는 설치와 연결을 따로 찍어 준다. 이 환경에서 나온 출력 중 연결 부분은 이랬다.

```
API connectivity
- API (api.anthropic.com): answered HTTP 200 in 85 ms
- Sign-in (platform.claude.com): answered HTTP 200 in 131 ms
- ANTHROPIC_BASE_URL: not set · NODE_EXTRA_CA_CERTS: not set · CLAUDE_CODE_CLIENT_CERT: not set
```

로그인 문구가 계속 나는데 위 두 줄이 실패로 찍히면 계정이 아니라 나가는 길이 막힌 것이다. 사내 프록시나 게이트웨이를 쓴다면 `ANTHROPIC_BASE_URL`이 어디를 가리키는지부터 본다.

게이트웨이 뒤에서 401이 오는 상황은 따로 재 봤다. 게이트웨이 주소를 로컬 모의 서버로 돌리고 401을 돌려주게 하자, 클로드 코드는 두 분 동안 아홉 번을 다시 부르고 아무 문구도 남기지 않았다. 오류 없이 멈춘다면 서버가 보내는 오류 형식이 클로드 코드가 아는 모양과 다를 수 있다. 다만 모의 서버로 만든 상황이라 실제 사내 게이트웨이도 같다고 단정할 수는 없다.

확인한 범위는 리눅스의 2.1.352 하나다. 윈도우의 설치 경로나 파워셸, 맥의 키체인에 저장된 로그인은 이 환경에서 만들 수 없어 문서로만 봤다. 실제 계정으로 로그인이 성공하는 흐름과 구독·콘솔 계정의 요금 차이도 재현하지 못했다. 그 부분은 계정 화면에서 확인해야 한다.

클로드 코드에서 MCP 서버가 붙지 않을 때의 문구는 따로 다뤘다. 같은 폴더, 같은 서버를 세 클라이언트에 붙였을 때 무엇이 어떻게 달라지는지는 「클로드 MCP 연결이 안 될 때, 코덱스와 제미나이는 다른 자리에서 막는다」(/2026/12/13/claude-mcp-three-clients-trust/)에, 연결이 닫히는 오류 자체는 「claude mcp 연결 실패, Connection closed와 McpError를 가르는 순서」(/2026/12/05/claude-mcp-connection-closed/)에 있다. 같은 주제의 다른 글은 [claude-api 카테고리](/categories/claude-api/)에서 모아 볼 수 있다.
