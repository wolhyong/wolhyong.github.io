---
layout: post
title: "제미나이 API 파이썬 코드가 안 돌 때 — google-generativeai 종료 이후 세 갈래"
description: "google-generativeai는 2025-11-30에 지원이 끝났고, google-genai 3.7.0 안에서도 generate_content와 interactions가 서로 다른 객체를 돌려줍니다. 구 패키지의 FutureWarning, 반쯤 옮긴 파일의 AttributeError, 키가 없을 때 죽는 자리, 두 벌로 나뉜 예외 계층, 조용히 바뀐 모델 문자열을 직접 실행해 확인했습니다."
date: 2026-12-03 09:20:00 +0900
category: gemini
tags: [gemini-api, google-genai, python, sdk-migration, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-03-gemini-python-sdk-three-generations.png"
---

제미나이 파이썬 코드가 갑자기 안 도는 이유는 대개 코드가 아니라 패키지 이름이다. `google-generativeai`는 2025년 11월 30일자로 지원이 끝났고, 그 뒤를 잇는 `google-genai` 안에서도 호출이 두 갈래로 갈렸다. `client.models.generate_content`는 지금도 잘 돌지만 SDK 문서가 스스로 레거시라고 적고, 새 코드의 표준은 `client.interactions.create`다.

문제는 세대가 셋인데 import 이름이 둘 다 `genai`라는 점이다. 예전 블로그의 `GenerativeModel` 코드, 2025년 문서의 `generate_content` 코드, 지금 문서의 `interactions` 코드가 한 저장소에 섞이면 어디가 틀렸는지 눈에 띄지 않는다. 아래는 그 혼재가 실제로 어떤 오류로 터지는지 확인한 기록이다.

확인 기준일은 2026년 12월 3일이고, 쓴 버전은 `google-genai` 3.7.0(PyPI 업로드 2026-12-02), `google-generativeai` 0.8.6, 파이썬 3.12.16이다. API 키를 넣고 모델 응답까지 받아 본 것은 아니다. 키 없이도 드러나는 부분(import, 클라이언트 생성, 예외 클래스, 요청 본문 구성)은 직접 실행했고, 서버 응답이 있어야 확인되는 부분은 Google AI Studio 문서로만 적었다.

![세대가 셋인데 패키지는 두 개다 — 같은 import 이름을 쓰는 두 패키지와, 패키지 안에서 갈린 호출](/assets/images/posts/2026-12-03-gemini-python-sdk-three-generations.png)

## 세대가 셋인데 패키지는 두 개다

| 세대 | 호출 · 상태 |
| --- | --- |
| 1세대 | `GenerativeModel` · 지원 종료 |
| 2세대 | `client.models` · 레거시 |
| 3세대 | `client.interactions` · 신규 |

1세대는 2025년 11월 30일자로 지원이 끝났다. 2세대는 SDK 문서가 스스로 레거시라고 적지만 지금도 계속 지원된다. 패키지는 1세대만 `google-generativeai`이고, 2·3세대는 `google-genai`다. 설치 뒤 1세대는 `import google.generativeai as genai`, 2·3세대는 `from google import genai`로 부른다. 2세대와 3세대는 같은 패키지 안에 있다. 그래서 `pip show google-genai`로는 구분이 안 되고, 코드가 어느 객체를 부르는지 봐야 한다. 2세대는 `response.text`를 돌려주고, 3세대는 `interaction.output_text`를 돌려준다. 응답 구조도 다르다. 2세대는 `candidates[0].content.parts`를 감싼 객체이고, 3세대는 실행 단계가 시간순으로 쌓인 `steps` 타임라인이다.

## 구 패키지는 지워진 게 아니라 경고만 남기고 돌아간다

`google-generativeai`를 설치하고 import하면 이 문장이 뜬다.

```text
FutureWarning: All support for the
`google.generativeai` package has ended.
It will no longer be receiving updates
or bug fixes.
Please switch to the `google.genai`
package as soon as possible.
```

경고뿐이다. import도 되고, `GenerativeModel` 객체도 만들어진다. PyPI 기준 마지막 버전은 0.8.6이고, 그 파일이 올라온 시점은 2025년 12월 16일이다. 0.8.6의 파이썬 요구사항은 `>=3.9`라서 예전 도커 이미지에서도 그대로 설치된다.

이 조용함이 함정이다. 락파일이 구 패키지를 물고 있는 프로젝트는 1세대 코드가 아무 오류 없이 계속 돈다. 신규 기능도 보안 패치도 없는 채로 돈다. 그 옆에 지금 문서 예제를 하나 붙이는 순간이 진짜 문제의 시작이다.

## 반쯤 옮긴 파일에서 나는 AttributeError

새 문서의 두 줄을 구 패키지 위에 붙이면 이렇게 된다.

```python
# pip install google-generativeai 상태 (구 패키지)
import google.generativeai as genai

client = genai.Client()  # 새 문서 예제
```

```text
AttributeError: module 'google.generativeai'
has no attribute 'Client'
```

반대 방향도 똑같이 터진다. 새 패키지를 설치하고 예전 코드를 붙이면 `AttributeError: module 'google.genai' has no attribute 'GenerativeModel'`이 난다. `configure`도 마찬가지로 없다. 두 패키지 모두 `genai`라는 이름으로 부르지만 서로 다른 모듈이라, 이름만 보고는 어느 쪽인지 알 수 없다.

옮기기 전에 저장소에서 섞인 import를 먼저 세는 게 빠르다.

```bash
grep -rln "google.generativeai" --include="*.py" .
grep -rln "from google import genai" --include="*.py" .
```

두 결과에 같은 파일이 있으면 그 파일은 이미 반쯤 옮겨진 상태다. 반쯤 옮긴 파일은 실행해도 안 되고, 지워도 다른 데가 깨진다. 파일 단위로 끝내는 편이 낫다.

## 키가 없을 때 죽는 자리가 달라졌다

2세대·3세대 클라이언트는 생성 시점에 키를 요구한다. 환경변수를 안 넣고 `genai.Client()`만 실행하면 호출 전에 이미 죽는다.

```text
ValueError: No API key was provided.
Please pass a valid API key.
Learn how to create an API key at
https://aistudio.google.com/docs/api-key.
```

1세대는 죽는 지점이 달랐다. `genai.GenerativeModel("...")`은 키 없이도 만들어지고, `generate_content`를 부를 때 `google.auth.exceptions.DefaultCredentialsError`가 난다. 즉 "api 키 오류"로 검색해서 나오는 스택트레이스가 두 종류인 이유는 세대 차이다.

이 차이는 모듈 최상단에서 클라이언트를 만드는 습관과 부딪힌다.

```python
from google import genai

client = genai.Client()  # import하는 순간 실행된다


def ask(prompt: str) -> str:
    return client.models.generate_content(
        model="gemini-4-hydrogen", contents=prompt
    ).text
```

이 파일은 `pytest`가 테스트를 모으는 단계, `python app.py --help`, Celery 워커 부팅, 람다 콜드 스타트에서 환경변수가 아직 없으면 실패한다. 모델을 부르지도 않았는데 프로세스가 죽는다. 클라이언트 생성은 호출 직전이나 앱 초기화 함수 안으로 미루는 편이 낫다.

키를 두 개 넣어 두는 경우도 있다. `GOOGLE_API_KEY`와 `GEMINI_API_KEY`가 둘 다 있으면 앞의 것이 이긴다. 3.7.0에서 직접 확인한 동작이다. 다른 프로젝트 키를 환경변수에 남겨 두면 요금이 엉뚱한 곳으로 붙는다.

## 예외 클래스가 두 벌이다

여기가 이번에 가장 의외였던 부분이다. 같은 패키지, 같은 클라이언트인데 호출에 따라 예외 계층이 다르다.

| 호출 | 예외 클래스 |
| --- | --- |
| `models` | `ClientError` |
| `interactions` | `BadRequestError` |

`models` 쪽은 4xx가 `ClientError`, 5xx가 `ServerError`로 갈리고, `interactions` 쪽은 4xx가 `BadRequestError`, 429가 `RateLimitError`다. 읽는 속성도 다르다. `models` 예외는 `.code`에 400, `.status`에 `INVALID_ARGUMENT`가 들어 있고, `interactions` 예외는 `.status_code`에 400, `.body`에 응답 원문이 들어 있다. 뒤쪽 예외에는 `.code`도 `.status`도 없다.

모듈까지 붙이면 이렇게 갈린다.

```text
google.genai.errors.ClientError
  → google.genai.errors.APIError (공개)

google.genai._interactions_errors.BadRequestError
  → GeminiNextGenAPIClientError (비공개 모듈, 다른 루트)
```

`interactions` 쪽 예외는 `google.genai.errors.APIError`의 하위 클래스가 아니다. 실제로 확인한 상속 사슬은 `BadRequestError → APIStatusError → APIError → GeminiNextGenAPIClientError → Exception`이고, `issubclass(BadRequestError, google.genai.errors.APIError)`는 `False`가 나온다.

![두 예외 계층 — 왼쪽 catch로는 interactions 오류가 잡히지 않는다](/assets/images/posts/2026-12-03-gemini-python-sdk-two-error-trees.png)

그래서 이렇게 써 두면 절반만 잡힌다.

```python
from google.genai import errors

try:
    interaction = client.interactions.create(
        model="gemini-4-hydrogen", input="안녕"
    )
except errors.APIError as e:  # 여기로 안 온다
    print(e.code)
```

`interactions` 쪽 예외를 잡으려면 이름을 import하는 대신 속성으로 판별하는 편이 안전하다. SDK 소스에 이 모듈이 "공개 `google.genai.errors` 표면이 아니다"라고 적혀 있어서, 이름이 바뀌어도 코드가 덜 깨진다.

```python
def http_status(e: Exception) -> int | None:
    """두 예외 계층에서 HTTP 상태 코드만 뽑는다."""
    code = getattr(e, "code", None)
    return code or getattr(e, "status_code", None)


try:
    interaction = client.interactions.create(
        model="gemini-4-hydrogen", input="안녕"
    )
except Exception as e:
    status = http_status(e)
    if status == 429:
        ...  # 재시도 또는 대기
    elif status == 400:
        ...  # 요청 본문 오류
    else:
        raise
```

본문을 읽어야 할 때도 모양이 다르다. `errors.ClientError`는 `.message`에 사람이 읽을 문장이 들어 있고, interactions 쪽은 `.body`가 리스트로 온다. 확인한 400 응답에서는 `e.body[0]["error"]["message"]`에 실제 문구가 있었다. 딕셔너리로 가정하고 `e.body["error"]`를 쓰면 `TypeError`가 난다.

## 429를 만났을 때 갈라서 대응한다

`generate_content`는 429와 5xx를 SDK가 알아서 몇 번 다시 보낸다. 횟수는 문서마다 조금 다르게 적혀 있는데, 문제 해결 문서는 "약 1초에서 시작해 최대 60초 간격으로 4회", 재시도 설정 문서는 `attempts` 기본값 5라고 적는다. 어느 쪽이든 운영에서 기대는 직접 지정하는 게 낫다.

```python
from google import genai
from google.genai import types

client = genai.Client(
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            initial_delay=2.0,
            attempts=3,
            max_delay=30.0,
            http_status_codes=[429, 503],
        ),
        timeout=120_000,
    )
)
```

이 설정을 얹은 클라이언트가 실제로 만들어지는 것까지 확인했다. 재시도 대기 시간은 `initial_delay × exp_base^n`에 `jitter`가 더해지는 구조다.

429라도 같은 429가 아니다. AI Studio 오류 문서는 429를 세 가지로 나눈다. 분당·초당 요청이나 토큰 한도를 넘긴 `rate_limit_exceeded`, 일일 할당량을 다 쓴 `quota_exceeded`, 짧은 시간에 요청이 몰린 `too_many_requests`다. 분당 한도와 순간 몰림은 지수 백오프로 기다리면 풀리지만, 일일 할당량은 같은 모델로 재시도해도 소용없다. 태평양 시간 자정(한국 시간 겨울 기준 오후 5시)에 초기화되니 그 전까지는 다른 모델로 돌리거나 다음 날로 미루는 쪽이 요청을 아낀다. 그리고 한도는 API 키가 아니라 프로젝트 단위로 걸린다. 키를 새로 만들어도 늘지 않는다.

## 모델 문자열이 조용히 다른 모델로 간다

코드를 고쳐도 결과가 달라지는 이유가 여기 있다. AI Studio 모델 문서(2026-12-03 확인)는 폐기된 모델 요청을 대체 모델로 자동 라우팅한다고 적는다.

- `gemini-2.5-flash` → `gemini-3.5-flash-lite`로 라우팅. AI Studio에서 선택 자체가 안 된다.
- `gemini-2.5-pro` → `gemini-3.8-flash`로 라우팅.
- `gemini-4-argon` → 2026년 12월 15일부터 `gemini-4-carbon`으로 라우팅되고, 요율도 Carbon 기준으로 바뀐다.

신규 프로젝트에 문서가 권하는 모델은 `gemini-4-hydrogen`과 `gemini-3.5-flash-lite`다. 이 글의 예제도 `gemini-4-hydrogen`을 썼다. 모델마다 컨텍스트 한도와 분당 한도가 다르니, 라우팅이 일어나면 429가 나는 지점도 같이 옮겨 간다. 어제까지 안 나던 429가 오늘 나면 모델 문자열부터 확인하는 게 순서다.

## 옮기는 순서

지금 1세대 코드를 쓰고 있다면 이 순서로 끝내는 편이 낫다. 중간에 멈추면 반쯤 옮긴 상태가 남는다.

1. **파이썬 버전을 먼저 본다.** `google-genai` 3.7.0은 파이썬 3.11 이상을 요구한다. 1세대는 3.9까지 됐으니, 3.10 이미지에서는 설치 단계에서 막힌다.
2. **패키지를 바꾼다.** `pip uninstall google-generativeai` 후 `pip install -U google-genai`. `requirements.txt`나 `pyproject.toml`에서 구 패키지를 같은 커밋에서 지운다.
3. **import를 파일 단위로 바꾼다.** `import google.generativeai as genai` → `from google import genai`. 이 단계에서 남은 파일이 있으면 4단계 이후에 `AttributeError`로 다시 만난다.
4. **클라이언트를 한 곳에서 만든다.** `genai.configure(...)`와 `GenerativeModel(...)`을 지우고 `client = genai.Client()`로 모은다. 모듈 전역이 아니라 초기화 함수 안에 둔다.
5. **설정을 `config`로 옮긴다.** `system_instruction`, `generation_config`, `safety_settings`는 요청마다 넘기는 `config` 하나로 합쳐진다.

```python
# 1세대
model = genai.GenerativeModel(
    "gemini-4-hydrogen",
    system_instruction="한국어로 짧게 답한다.",
    generation_config=genai.GenerationConfig(
        temperature=0.3, max_output_tokens=800
    ),
)
response = model.generate_content("환불 규정 요약해줘")

# 2세대
response = client.models.generate_content(
    model="gemini-4-hydrogen",
    contents="환불 규정 요약해줘",
    config=types.GenerateContentConfig(
        system_instruction="한국어로 짧게 답한다.",
        temperature=0.3,
        max_output_tokens=800,
    ),
)
print(response.text)
```

새 코드를 3세대로 쓰면 같은 값이 요청 최상위로 올라간다. `system_instruction`은 문자열 그대로 넘기고, `temperature` 같은 생성 설정은 `generation_config`에 넣는다. 1세대에서 3세대로 바로 건너뛰면 이 차이를 놓치기 쉽다. `from google.genai import types`를 잊으면 `types`에서 먼저 막힌다.

6. **예외 처리를 다시 쓴다.** `google.api_core.exceptions.*`를 잡던 코드는 이제 안 잡힌다. 상태 코드를 속성으로 읽는 방식으로 바꾼다.
7. **모델 문자열을 확인한다.** 라우팅되는 이름을 남겨 두면 요금과 한도가 조용히 달라진다.

대화 기록을 직접 쌓던 코드라면 3세대에서 달라지는 게 하나 더 있다. `interactions`는 서버에 기록을 저장하고 `previous_interaction_id`로 이어 간다. 저장을 원치 않으면 `store=false`를 넘긴다. 기존처럼 `contents` 배열을 직접 만들어 보내야 하는 상황이면 2세대(`client.chats.create`)를 그대로 두는 것도 선택지다. 문서도 `generate_content`는 계속 지원한다고 못 박고 있다.

## 구조화 출력은 어디로 가나

JSON 응답을 강제하던 코드는 설정 이름이 바뀐다. 2세대는 `config` 안의 `response_mime_type`과 `response_schema`를 쓰고, 3세대는 요청 최상위의 `response_format` 하나로 받는다.

```python
from pydantic import BaseModel


class Receipt(BaseModel):
    vendor: str
    total: int
    items: list[str]


# 2세대
response = client.models.generate_content(
    model="gemini-4-hydrogen",
    contents=ocr_text,
    config={
        "response_mime_type": "application/json",
        "response_schema": Receipt,
    },
)

# 3세대
interaction = client.interactions.create(
    model="gemini-4-hydrogen",
    input=ocr_text,
    response_format={
        "type": "text",
        "mime_type": "application/json",
        "schema": Receipt.model_json_schema(),
    },
)
```

2세대에서는 pydantic 모델 클래스를 그대로 넘길 수 있다. `types.GenerateContentConfig(response_schema=Receipt)`가 만들어지는 것까지 확인했다. 3세대는 클래스가 아니라 `model_json_schema()` 결과를 `schema`에 넣는다. 여기서 `response_schema=`를 그대로 넘기면 본문에 모르는 필드가 실려 400 `parameter_unknown`이 된다. 문서의 오류 코드표에 있는 그 400이다.

## 남는 것

- 세대 구분은 패키지가 아니라 호출로 한다. import가 `from google import genai`면 2세대와 3세대가 섞여 있을 수 있다.
- 1세대 패키지는 설치되고 돌아간다. 경고만 보고 넘기면 보안 패치 없이 계속 쓰게 된다.
- `genai.Client()`는 생성 시점에 키를 요구한다. 전역 생성은 테스트 수집과 CLI 실행을 깨뜨린다.
- `interactions` 오류는 `google.genai.errors`로 잡히지 않는다. 상태 코드를 속성으로 읽는 쪽이 오래 간다.
- 폐기된 모델 이름은 오류 없이 다른 모델로 붙는다. 요금과 한도도 같이 옮겨 간다.
- 이 글에서 직접 실행해 확인한 것은 import, 클라이언트 생성, 예외 클래스와 속성, 요청 객체 구성, 패키지 메타데이터다. 실제 모델 응답, 429 발생 시 재시도 동작, `store=false`의 서버 저장 여부는 AI Studio 문서로만 확인했고 실행해 보지는 못했다. 키를 넣고 한 번 돌려 보면 그 부분이 채워진다.

제미나이 카테고리의 다른 글은 [Gemini 게시물 목록](/categories/gemini/)에 모아 두고 있다. 에이전트 쪽에서 같은 세대 교체를 겪는 사례는 [LangChain 게시물 목록](/categories/langchain/)에, 프롬프트 캐싱처럼 토큰 비용을 줄이는 쪽은 [Claude API 게시물 목록](/categories/claude-api/)에 있다. 파이썬 문법이 헷갈릴 때는 [파이썬 기초 시리즈](/categories/python/)를 보면 된다.
