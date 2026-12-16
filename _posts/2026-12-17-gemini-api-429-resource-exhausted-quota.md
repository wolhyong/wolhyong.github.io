---
layout: post
title: "제미나이 API 429 RESOURCE_EXHAUSTED, quotaId와 다시 부를 시각"
description: "제미나이 API가 429 RESOURCE_EXHAUSTED를 돌려줄 때는 본문의 quotaId부터 봐야 분당 한도인지 하루 한도인지 갈립니다. 하루 한도는 태평양 자정(겨울 기준 한국시간 오후 5시)에 풀리고, google-genai 3.11.0의 generate_content는 retry_options 없이는 재시도하지 않으며 interactions는 다른 예외를 던지면서 기본 재시도가 켜져 있습니다. 로컬 모의 서버와 공식 문서, 공개 429 원문으로 2026-12-17 기준 확인했습니다."
date: 2026-12-17 09:20:00 +0900
category: gemini
tags: [gemini-api, rate-limit, resource-exhausted, google-genai, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-17-gemini-429-thumbnail.jpg"
---

제미나이 API에서 `429 RESOURCE_EXHAUSTED`가 떴을 때 곧바로 다시 불러도 되는 경우는 분당 한도에 걸렸을 때다. 하루 한도에 걸린 응답에도 "Please retry in 36s"가 적혀 오지만 그 시간에 풀리지 않는다. 같은 429라도 본문의 `quotaId`를 봐야 풀리는 시각이 갈리고, 파이썬 SDK `google-genai` 3.11.0에서는 부르는 API에 따라 예외 클래스도 기본 재시도 여부도 다르다.

확인 기준일은 2026년 12월 17일이다. 이 환경에는 유효한 키가 없어 진짜 429를 받아 보지는 못했다. 대신 공식 문서에 적힌 형식의 429를 돌려주는 로컬 모의 서버를 띄워 `google-genai` 3.11.0과 파이썬 3.12.16에서 SDK가 몇 번을 부르고 얼마나 기다리는지 쟀다. 틀린 키로 실제 엔드포인트에도 두 API 경로를 각각 불러 400 응답의 실제 모양을 받았다. 429 원문은 공개 이슈에 그대로 남은 캡처를 근거로 썼다.

![429 본문의 quotaId에 따라 풀리는 시각이 갈리고, 같은 SDK 안에서도 generate_content와 interactions의 재시도 기본값이 다르다](/assets/images/posts/2026-12-17-gemini-429-quota-branches.png)

## 429 본문에서 읽을 곳은 세 군데다

OmniRoute 이슈 #9504에 캡처된 하루 한도 429 원문은 이렇게 생겼다.

```json
{
  "error": {
    "code": 429,
    "status": "RESOURCE_EXHAUSTED",
    "message": "You exceeded your current quota...\n* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: gemini-3.6-flash\nPlease retry in 36.429760048s.",
    "details": [
      { "@type": "type.googleapis.com/google.rpc.QuotaFailure",
        "violations": [ {
          "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
          "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
          "quotaDimensions": { "location": "global", "model": "gemini-3.6-flash" },
          "quotaValue": "20" } ] },
      { "@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "36s" }
    ]
  }
}
```

맨 위의 `429`와 `RESOURCE_EXHAUSTED`만으로는 원인을 구분할 수 없다. 분당 요청 한도도, 하루 요청 한도도, 분당 입력 토큰 한도도 전부 같은 코드와 같은 상태 문자열로 온다. 문장도 "You exceeded your current quota"로 시작하는 같은 상투구를 쓴다. 갈리는 곳은 `details` 배열 안이다.

먼저 `QuotaFailure`의 `violations[0]`에 있는 `quotaId`를 본다. 어떤 한도 이름인지가 문자열에 그대로 들어 있다. `quotaValue`는 그 한도의 숫자이고, `quotaMetric`은 요청 수를 세는 한도인지 토큰 수를 세는 한도인지 알려 준다. 그 옆의 `RetryInfo`에는 서버가 제안하는 대기 시간이 `retryDelay`로 초 단위로 적힌다. `message` 안의 `limit: 20, model: gemini-3.6-flash`에는 어느 모델의 어떤 값이 한도인지 숫자와 모델 이름이 함께 나온다.

SDK에서는 이 본문이 예외의 `details`에 그대로 들어온다. `generate_content`를 부르다 429를 받으면 `e.details["error"]`가 위의 `error` 객체다.

```python
from google.genai import errors

try:
    resp = client.models.generate_content(model="gemini-3.8-flash", contents="hi")
except errors.ClientError as e:
    if e.code == 429:
        err = e.details["error"]
        for item in err.get("details", []):
            t = item.get("@type", "")
            if t.endswith("QuotaFailure"):
                v = item["violations"][0]
                print(v["quotaId"], v["quotaValue"])
            elif t.endswith("RetryInfo"):
                print(item["retryDelay"])
```

## quotaId에 PerDay가 있으면 그 36초는 틀린 안내다

공개 이슈 하나에 2026년 8월 1일부터 5일까지 실제로 쌓인 무료 등급 429 원문 45건이 남아 있다. 그 안에서 본 `quotaId`는 세 가지였다.

| quotaId 조각 | 세는 한도 | retryDelay |
| --- | --- | --- |
| `PerMinute` 요청 | 1분당 요청 수 | 14~58초 |
| `PerDay` 요청 | 하루 요청 수 | 29~49초 |
| `InputTokens…PerMinute` | 1분당 입력 토큰 | 0~59초 |

눈에 걸리는 줄은 두 번째다. 이름이 하루 한도(`PerDay`)인 응답에도 `retryDelay`가 36초처럼 적혀 오고, 본문에도 같은 값으로 "Please retry in 36s"가 붙는다. 45건 전체에서 본 `retryDelay`가 모두 60초 아래였다. 공식 속도 제한 문서는 하루 요청 수(RPD) 한도가 태평양 시간 자정에 초기화된다고 적고 있다. 한국시간으로는 겨울 기준 오후 5시다. 서머타임 기간에는 오후 4시에 해당한다. 그러니 `PerDay` 429에 적힌 36초는 "36초 뒤에 다시 부르면 통과한다"는 뜻이 아니라, 그 순간 서버가 계산한 임시값에 가깝다.

실제 로그에서도 같은 일이 벌어진다. `langchain-google-genai` 이슈 #945에 2025년 12월 10일 사용자가 올린 기록을 보면, `quotaId`가 `GenerateRequestsPerDayPerProjectPerModel-FreeTier`이고 `retryDelay`가 53초, 51초, 49초, 44초, 36초로 줄어드는 429를 받으면서 SDK는 1.19초, 2.42초, 4.51초, 8.51초, 16.92초 간격으로 다섯 번을 불렀다. 하루 한도인데 33초 남짓 만에 재시도를 다 써 버린 셈이다.

## 한도는 키가 아니라 프로젝트에 걸린다

공식 속도 제한 문서(2026-12-17 조회)에 따르면 한도는 분당 요청 수(RPM), 분당 입력 토큰(TPM), 하루 요청 수(RPD) 세 축을 따로 재고, 이 중 하나만 넘어도 429가 온다. 예를 들어 RPM이 20인데 1분에 21번을 부르면 토큰 쪽이 남아 있어도 거절된다. 중요한 것은 한도가 API 키가 아니라 프로젝트에 붙는다는 점이다. 같은 프로젝트에서 키를 새로 발급해도 한도는 그대로다. 한도 숫자는 모델마다 다르고, 실험·미리보기 모델은 더 빡빡하다. 지금 내 프로젝트의 숫자는 문서 본문이 아니라 AI Studio의 속도 제한 화면에서 확인하라고 안내한다.

유료 등급에는 이 세 축과 별개로 지출 기반 제한이 하나 더 있다. 최근 10분 동안 쓴 금액으로 재고, 여기에 걸려도 429 RESOURCE_EXHAUSTED가 온다.

| 등급 | 올라가는 조건 | 10분 지출 한도 |
| --- | --- | --- |
| Free | 결제 없음 | 없음 |
| Tier 1 | 결제 연결, 또는 선불 5달러 충전 | 10달러 |
| Tier 2 | 선불 누적 100달러, 또는 후불 100달러와 3일 | 200달러 |
| Tier 3 | 선불 누적 1,000달러, 또는 후불 1,000달러와 30일 | 200달러 |

그래서 "키는 유효한데 429가 온다"는 상황에서 키를 바꿔 끼우는 것은 아무것도 바꾸지 못한다. 먼저 `quotaId`로 어느 한도인지 보고, 무료 등급의 하루 한도면 리셋 시각까지 기다리거나 등급을 올려야 한다. 공식 한도 문서의 모델별 표에서 Free가 Not supported로 적힌 모델들(Nano Banana 3, Lyria 4 등)은 무료 등급에 한도 자체가 없으니 기다려도 풀리지 않는다. 이 경우는 결제를 연결하거나 무료 등급이 있는 모델로 바꿔야 한다.

## 같은 429를 SDK는 두 가지 예외로 던진다

`google-genai` 3.11.0에는 호출 경로가 둘이다. 예전부터 쓰던 `client.models.generate_content`와 새 표준인 `client.interactions.create`다. 두 경로에 같은 429를 돌려주니 SDK가 던지는 예외가 달랐다. 틀린 키로 실제 엔드포인트를 불러 400에서도 먼저 확인했다.

| 항목 | `generate_content` | `interactions.create` |
| --- | --- | --- |
| 429일 때 예외 | `errors.ClientError` | `RateLimitError` |
| 상태를 읽는 값 | `e.code` 429 | `e.status_code` 429 |
| 본문을 읽는 값 | `e.status`와 `e.details` | `e.body`, `e.code` 없음 |

`errors.ClientError`는 `code`가 정수 429이고 상태가 문자열 `RESOURCE_EXHAUSTED`로 잡힌다. 반면 interactions 쪽 예외는 `google.genai.errors`가 아니라 밑줄이 붙은 내부 모듈에 있고 `status_code`가 429다. `code`나 `status` 속성은 없다. 그래서 `except errors.ClientError` 하나로 둘을 같이 잡으려 하면 interactions의 429는 빠져나간다. interactions 예외는 `google.genai.errors` 바깥의 내부 모듈에 있으니 이름을 직접 import하기보다 `getattr(e, "status_code", None) == 429`로 거르는 편이 버전이 올라가도 덜 깨진다.

두 번째 차이는 응답 본문 모양이다. 실제 엔드포인트에 틀린 키를 보내 400을 받아 보니 `generate_content`는 `{"error": {...}}` 객체 하나였는데, `/v1beta/interactions`는 `[{"error": {...}}]`처럼 배열 한 칸 안에 같은 객체가 들어 있었다. 공식 오류 문서는 interactions 오류가 `error` 객체 하나로 온다고 적고 있지만, 12월 17일 실제 응답은 배열이었다. 그래서 `e.body`를 쓸 때는 리스트면 한 번 벗겨야 한다.

```python
body = e.body[0] if isinstance(e.body, list) else e.body
code = body.get("error", {}).get("code")
```

interactions 쪽 429는 문서에서 코드 이름이 셋으로 나뉜다. `rate_limit_exceeded`는 분이나 초 단위 요청·토큰 한도, `quota_exceeded`는 하루 한도, `too_many_requests`는 짧은 시간에 몰린 요청이다. 셋 다 HTTP 429이고 예외 클래스도 같은 `RateLimitError`다. 어느 쪽인지 가려면 `body["error"]["code"]`를 읽어야 한다. 문서 안내도 `rate_limit_exceeded`와 `too_many_requests`는 지수 백오프로 재시도, `quota_exceeded`는 리셋까지 대기로 갈려 있다. 참고로 402 `payment_required`는 선불 잔액이 떨어졌다는 뜻이니 재시도하면 안 된다고 적혀 있다.

## 기본 재시도라는 말과 3.11.0 코드가 다르다

공식 문제 해결 문서는 파이썬 SDK가 일시적 오류를 기본으로 네 번까지 재시도하며, 처음 기다림이 약 1초이고 최대 60초라고 적는다. 그런데 3.11.0에서 `genai.Client(api_key=...)`를 그냥 만들면 `retry_options`가 None이다. 이 상태로 `generate_content`에 429를 돌려주는 모의 서버를 붙이니 요청은 한 번만 나가고 0.02초 만에 `ClientError`가 올라왔다. `HttpOptions(timeout=...)`만 줘도 `retry_options`는 비어 있었다. 문서의 "기본"은 아래처럼 재시도 옵션을 직접 넘겼을 때 실현된다.

```python
from google import genai
from google.genai import types

client = genai.Client(
    api_key="...",
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(attempts=5, initial_delay=1.0, max_delay=60.0),
    ),
)
```

`HttpRetryOptions`의 기본값은 `attempts` 5(첫 호출 포함, 즉 재시도 4번), `initial_delay` 1초, `max_delay` 60초, `exp_base` 2, `jitter` 1이고, 재시도하는 상태 코드는 408, 429, 500, 502, 503, 504, 529다. 옵션을 빈 껍데기로 넘기고 429를 반환하는 모의 서버에 붙여 실측한 결과는 이렇다.

| 설정 | 요청 횟수 | 간격과 끝까지 걸린 시간 |
| --- | --- | --- |
| 옵션 없음 | 1 | 0.02초 만에 예외 |
| `HttpRetryOptions()` 기본값 | 5 | 1.49, 2.85, 4.49, 8.14초 간격, 총 16.99초 |
| `attempts=3`, 시작 0.2초, 지터 0 | 3 | 0.2, 0.4초 간격, 총 0.62초 |
| `attempts=0` | 1 | 0.02초 만에 예외 |
| 상태 코드를 503만 지정 | 1 | 0.02초 만에 예외 |

interactions 쪽은 기본값이 또 다르다. `retry_options`를 주지 않아도 429에서 다섯 번을 불렀고 간격은 0.5초, 0.95초, 1.58초, 3.1초로 시작이 0.5초, 상한이 8초인 별도의 지수 백오프였다. 소스의 기본값도 `initial 500ms`, `max 8000ms`, `exp_base 2`, `max elapsed 30000ms`다. 같은 패키지 안에서 한쪽은 재시도가 꺼져 있고 한쪽은 켜져 있다.

## RetryInfo는 SDK가 읽지 않는다

2026년 11월 10일 공개 이슈에 올라온 gemini-3.8-flash 실제 429 캡처에도 `Retry-After` 헤더는 없고 본문의 `RetryInfo`에 `retryDelay: 14s`만 있었다. 이번 모의 서버는 둘 다 붙여서 SDK가 무엇을 읽는지 봤다. 429에는 본문에 `RetryInfo.retryDelay: 23s`를 넣고 응답 헤더에도 `Retry-After: 23`을 붙였다. 그런데 SDK는 시작 간격을 0.2초로 둔 설정에서 0.2초와 0.4초 뒤에 바로 다시 불렀다. 기본 재시도 설정에서도 1.49초, 2.85초, 4.49초, 8.14초 사이에 모든 재시도가 끝났다. 23초는 어디에도 반영되지 않았다. 3.11.0 패키지 안을 뒤져 봐도 `Retry-After`나 `retryDelay`를 읽는 코드는 없고, 기다리는 시간은 지수 백오프와 지터로만 정해진다.

이건 이 환경만의 문제가 아니다. `googleapis/python-genai` 이슈 #1875가 2025년 12월 16일에 열렸고 2026년 6월 22일 갱신 시점까지 열려 있다. 이슈 설명 그대로 "서버가 53초를 기다리라고 했는데 SDK는 약 1초, 2초, 4초, 8초, 17초 간격으로 다섯 번을 33초 만에 다 써 버린다"고 적혀 있다. 고치는 PR도 올라와 있지만 반영되지 않았고, 3.11.0에서 실측한 결과도 같다.

그래서 재시도를 켜 두는 것이 도움이 되는 경우는 분 단위 한도처럼 창이 짧을 때뿐이다. 하루 한도에 걸렸는데 SDK가 다섯 번을 다시 부르면 로그와 요청만 늘고 같은 429가 다섯 번 돌아온다. 반대로 분당 한도에서 서버가 40초를 기다리라고 했는데 SDK가 17초 안에 재시도를 끝내면, 기다리라고 했는데도 전부 실패한다. 어느 쪽이든 SDK에게 맡기기보다는 예외를 잡아 직접 판단하는 편이 낫다.

## 429를 받았을 때 코드에서 가르는 순서

SDK 재시도를 끄고(`attempts=1`) 직접 기다리려면 예외에서 위의 세 값을 꺼내면 된다.

```python
import datetime, time
from zoneinfo import ZoneInfo
from google.genai import errors

def wait_seconds(e):
    err = e.details["error"]
    quota_id, delay = "", None
    for item in err.get("details", []):
        t = item.get("@type", "")
        if t.endswith("QuotaFailure") and item.get("violations"):
            quota_id = item["violations"][0].get("quotaId", "")
        elif t.endswith("RetryInfo"):
            delay = float(item.get("retryDelay", "0s").rstrip("s"))
    if "PerDay" in quota_id:
        tz = ZoneInfo("America/Los_Angeles")
        now = datetime.datetime.now(tz)
        reset = datetime.datetime.combine(
            now.date() + datetime.timedelta(days=1), datetime.time.min, tz
        )
        return (reset - now).total_seconds()
    return delay

try:
    resp = client.models.generate_content(model="gemini-3.8-flash", contents="hi")
except errors.ClientError as e:
    if e.code != 429:
        raise
    time.sleep(wait_seconds(e))
```

핵심은 `quotaId`에 `PerDay`가 있는지 먼저 보는 것이다. 있으면 `retryDelay`를 버리고 태평양 시간대의 다음 자정까지 남은 시간을 계산한다. 시간대를 직접 계산할 때는 서머타임이 있으니 한국시간 오후 5시를 상수로 박아 두지 말고 `ZoneInfo("America/Los_Angeles")`로 구하는 편이 안전하다. `PerMinute`이거나 토큰 한도면 `RetryInfo.retryDelay`를 그대로 쓴다. `quotaId`가 비어 있으면 `retryDelay`라도 쓰되, 하루 한도의 상투 문구일 수 있다는 점은 염두에 둔다.

interactions를 쓴다면 예외 모양이 다르니 같은 판단을 `e.status_code == 429`와 `e.body`의 `error.code`로 옮기면 된다.

```python
body = e.body[0] if isinstance(e.body, list) else e.body
code = body.get("error", {}).get("code")  # quota_exceeded / rate_limit_exceeded / too_many_requests
```

## 해 보지 말아야 할 것 넷

- 429가 떴다고 새 API 키를 발급하는 일. 한도는 프로젝트에 붙으니 같은 프로젝트 안에서는 아무 효과가 없다.
- 본문의 "Please retry in 36s"를 그대로 `sleep`하는 일. `PerDay` 한도에도 같은 문장이 온다.
- `errors.ClientError`만 잡아 두고 interactions의 429도 잡히겠거니 하는 일. 예외 클래스도 속성 이름도 다르다.
- `retry_options` 없이 "SDK가 기본으로 알아서 재시도한다"고 믿는 일. `generate_content`는 옵션을 주지 않으면 한 번에 끝난다.

## 확인한 범위와 확인하지 못한 것

유효한 키가 없어 실제 429를 직접 받아 보지는 못했다. 쓴 근거는 ① 문서에 적힌 형식의 429를 돌려주는 로컬 모의 서버에서 잰 3.11.0의 동작, ② 틀린 키로 실제 엔드포인트를 불러 확인한 400의 예외 클래스와 본문 모양, ③ 공개 이슈에 남은 실제 429 캡처(45건)와 사용자 로그, ④ 2026-12-17에 조회한 공식 문서다.

모델별 한도 숫자와 등급별 지출 한도는 정책이 바뀌면 함께 바뀐다. 이 글의 숫자는 조회 기준일 값이니, 내 프로젝트 기준은 AI Studio의 속도 제한 화면에서 다시 확인하는 편이 좋다. 지출 기반 429의 실제 응답 본문과 interactions의 429 실물 본문은 이번에 받아 보지 못했다.

SDK 안에서 `generate_content`와 `interactions`가 갈라진 배경은 [제미나이 API 파이썬 코드가 안 돌 때 세 갈래](/2026/12/03/gemini-python-sdk-migration/)에서, CLI 쪽에서 같은 한도가 로그인 방식에 따라 250회와 1,000회로 갈리는 이야기는 [제미나이 CLI의 네 관문](/2026/12/12/gemini-cli-headless-four-gates/)에서 다뤘다. 이 글과 같은 주제는 [제미나이 카테고리](/categories/gemini/)에 모아 둔다.
