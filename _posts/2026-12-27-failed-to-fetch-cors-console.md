---
layout: post
title: "Failed to fetch로 끝나는 fetch, 원인은 콘솔의 CORS 문구에 있다"
description: "브라우저 fetch가 실패하면 자바스크립트에는 TypeError: Failed to fetch만 남고 진짜 이유는 DevTools 콘솔의 blocked by CORS policy 줄에 있다. Chromium 159에서 Flask 서버 두 개(localhost:8010, 8011)로 27가지 상황을 돌려 받은 콘솔 문구를 그대로 적었다. Access-Control-Allow-Origin 누락과 값 불일치, 와일드카드와 credentials include, preflight 405, 500 응답에서 헤더가 빠지는 경우, CORS가 아닌 ERR_CONNECTION_REFUSED까지 문구별로 고치는 자리가 갈린다. 2026-12-27 확인."
date: 2026-12-27 09:20:00 +0900
category: protocols
tags: [cors, fetch, preflight, http-header, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-27-failed-to-fetch-cors-console-thumbnail.jpg"
---

`fetch(...).catch()`에 `TypeError: Failed to fetch`만 찍히고 끝났다면, 그 문장 안에는 원인이 없다. 네트워크가 끊긴 것인지 CORS로 막힌 것인지도 이 한 줄로는 갈리지 않는다.

진짜 이유는 DevTools 콘솔의 `blocked by CORS policy` 줄에 따로 남는다. 그 줄의 문구 조각을 읽으면 어느 응답 헤더를 고칠지가 좁혀진다. 아래부터 `Access-Control-Allow-Origin`은 ACAO, `Access-Control-Allow-Credentials`는 ACAC로 줄여 쓴다.

| 콘솔 문구의 핵심 조각 | 먼저 볼 곳 |
| --- | --- |
| No Access-Control-Allow-Origin | 응답에 ACAO 헤더가 없다. 500이나 302 응답도 여기 들어간다 |
| not equal to the supplied origin | 헤더 값이 요청 Origin과 다르다 |
| must not be the wildcard | credentials를 켰는데 ACAO가 `*`다 |
| Allow-Credentials ... must be 'true' | ACAO는 맞는데 ACAC 헤더가 빠졌다 |
| Response to preflight request | OPTIONS 응답에 ACAO가 없거나 200대가 아니다 |
| Request header field ... not allowed | 그 헤더가 허용 목록에 없다 |
| Method PUT ... not allowed | 그 메서드가 허용 목록에 없다 |
| ERR_CONNECTION (CORS 줄 없음) | 서버가 안 떠 있다. CORS가 아니다 |

![브라우저가 CORS를 판정하는 preflight 관문과 본요청 관문의 실패 문구](/assets/images/posts/2026-12-27-failed-to-fetch-cors-console.png)

2026년 12월 27일 리눅스 컨테이너(커널 6.12.123, Python 3.12.16, Flask 3.1.3, Werkzeug 3.1.9)에서 Flask 개발 서버 두 개를 띄웠다. 화면을 내주는 쪽은 `http://localhost:8010`, API는 `http://localhost:8011`이다. 포트만 다르니 둘은 서로 다른 origin이고, 그래서 이 화면에서 나가는 호출은 전부 cross-origin이 된다. 브라우저는 Playwright로 띄운 헤드리스 Chromium 159.0.8154.6이다. 아래 콘솔 문구와 응답 값은 이 환경에서 직접 받은 출력이고, 긴 주소는 가운데를 줄인 자리가 있다.

## catch에 남는 건 Failed to fetch 한 줄뿐이다

ACAO 헤더 없이 200을 돌려주는 `/plain`을 화면에서 부르면, 자바스크립트가 받는 값은 이렇다.

```json
{"error":"TypeError: Failed to fetch","name":"TypeError","message":"Failed to fetch"}
```

같은 순간 콘솔에는 두 줄이 찍힌다.

```text
Access to fetch at 'http://localhost:8011/plain' from origin 'http://localhost:8010' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.
Failed to load resource: net::ERR_FAILED
```

서버 로그에는 그대로 200이 남는다. 같은 시각 접근 로그의 `GET /plain HTTP/1.1" 200`이 그 줄이다. `curl`로 같은 주소를 불러도 ACAO 헤더만 없는 `200 OK`가 온다. 브라우저가 응답을 넘기지 않기로 한 것뿐, 서버 쪽에는 전혀 문제가 없다. 차단은 서버가 거절한 게 아니다.

axios가 내부에서 쓰는 `XMLHttpRequest`로 부르면 콘솔 앞부분이 `Access to XMLHttpRequest at`으로 바뀐다.

```text
Access to XMLHttpRequest at 'http://localhost:8011/plain' from origin 'http://localhost:8010' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.
```

이때 XHR의 `status`는 0이고 `onload` 대신 `onerror`가 불린다. fetch의 `TypeError: Failed to fetch`도, XHR의 `status 0`도 "서버가 4xx나 5xx로 답했다"는 뜻이 아니다. 응답을 넘겨받지 못했다는 뜻이니 콘솔을 열지 않고 서버 로그부터 뒤지면 시간만 버린다. 159에서 받은 CORS 문구에는 예전에 뒤에 붙던 `If an opaque response serves your needs...` 꼬리가 없다.

## origin은 포트와 이름 한 글자까지 따진다

브라우저가 보는 origin은 스킴, 호스트, 포트 세 조각이다. 포트만 다른 `localhost:8010`과 `localhost:8011`도 다른 origin이다. 같은 Flask 앱을 `http://127.0.0.1:8010`으로 열면 콘솔이 아래처럼 바뀐다.

```text
Access to fetch at 'http://localhost:8011/exact' from origin 'http://127.0.0.1:8010' has been blocked by CORS policy: The 'Access-Control-Allow-Origin' header has a value 'http://localhost:8010' that is not equal to the supplied origin. Have the server send the header with a valid value.
```

`localhost`와 `127.0.0.1`은 사람에게는 같은 컴퓨터지만 브라우저에는 다른 이름이다. 개발 서버를 한쪽 이름으로 띄워 두고 다른 쪽 주소로 접속하면, 서버 설정은 맞는데도 이 문구가 난다. 서버의 허용 목록에 그 origin을 넣거나, 접속 주소를 허용 목록과 같은 이름으로 맞춰야 한다.

## credentials를 켜면 와일드카드가 막힌다

`Access-Control-Allow-Origin: *`를 붙인 응답은 쿠키 없이 부르는 GET에서 잘 통한다. 그 응답을 받은 fetch는 `ok: true, status: 200, type: "cors"`였다. 여기에 `credentials: 'include'`를 붙이면 서버가 `*`와 `Access-Control-Allow-Credentials: true`를 둘 다 보내도 막힌다.

```text
The value of the 'Access-Control-Allow-Origin' header in the response must not be the wildcard '*' when the request's credentials mode is 'include'.
```

와일드카드는 "누구든 읽어도 된다"는 뜻이라, 쿠키를 실은 응답에는 그 표기를 쓸 수 없다는 규칙이다. 이때는 응답의 ACAO에 요청 Origin을 그대로 적어 주면 된다. `ACAO: http://localhost:8010`과 `Access-Control-Allow-Credentials: true`를 같이 보내니 `credentials: 'include'` 요청도 200으로 통과했다. ACAO만 맞추고 ACAC를 빼먹으면 문구가 이렇게 바뀐다.

```text
The value of the 'Access-Control-Allow-Credentials' header in the response is '' which must be 'true' when the request's credentials mode is 'include'.
```

`''` 사이에 아무것도 없으면 응답에 ACAC 헤더가 없다는 말이다. 이때는 ACAO와 ACAC를 둘 다 보내야 통과한다.

## CORS를 통과해도 응답 헤더가 null로 읽힌다

CORS를 통과해 200을 받았는데 쓸모 있는 헤더가 `null`로 읽히면 여기를 본다. `X-Total-Count: 42`를 보내는 라우트에 ACAO만 붙여 보니 fetch 결과는 `status: 200`, 헤더는 `null`이었다. 콘솔에는 아무 줄도 없다.

브라우저는 응답의 모든 헤더를 스크립트에 넘기지 않는다. 허용 목록에 적은 이름만 `response.headers.get()`으로 읽힌다. 목록은 `Access-Control-Expose-Headers` 헤더에 적는다.

여기에 `Access-Control-Expose-Headers: X-Total-Count`를 더하자 `42`가 그대로 읽혔다. 응답 헤더는 몇 개를 빼고는 기본으로 스크립트에 닫혀 있어서, 오류 문구 없이 조용히 null이 된다.

## preflight가 막히면 본요청은 나가지도 않는다

`Content-Type: application/json`으로 POST를 보내거나 `X-Token` 같은 사용자 헤더를 붙이면, 브라우저는 본요청 전에 `OPTIONS`로 허가를 먼저 묻는다. preflight가 통과하면 API 서버 접근 로그에 이런 순서가 남는다.

```text
OPTIONS /ok HTTP/1.1" 204
POST /ok HTTP/1.1" 200
```

preflight에서 막히면 `OPTIONS` 한 줄 뒤에 본요청 줄이 없다. 실험에서도 `OPTIONS /preflight-headers 204` 다음에 GET이 찍히지 않았고, `OPTIONS /preflight-method 204` 다음에 PUT이 없었다. 브라우저가 본요청을 아예 보내지 않았기 때문이다. 서버 로그에 본요청이 없는 것 자체가 preflight에서 막혔다는 신호가 된다.

preflight 실패 문구는 앞에 `Response to preflight request doesn't pass access control check:`가 붙고, 뒤에 오는 조각이 원인을 가른다. OPTIONS 응답에 ACAO가 없으면 `No 'Access-Control-Allow-Origin' header is present on the requested resource.`다. 상태가 405든 204든 같은 문구였다.

ACAO는 있는데 OPTIONS 상태 코드가 405면 `It does not have HTTP ok status.`가 붙는다. 요청한 헤더가 허용 목록에 없으면 `Request header field x-token is not allowed by Access-Control-Allow-Headers in preflight response.`, 메서드가 없으면 `Method PUT is not allowed by Access-Control-Allow-Methods in preflight response.`다.

Flask를 쓸 때 자주 밟는 함정이 하나 있다. Flask는 라우트에 `OPTIONS`를 적지 않아도 자동으로 OPTIONS에 200을 돌려준다. GET만 허용한 `/plain`에 JSON POST를 보내니 접근 로그에 `OPTIONS /plain HTTP/1.1" 200`이 찍혔다. 상태 코드만 보면 통과처럼 보이지만, 그 자동 응답에는 ACAO가 없어서 브라우저는 위의 첫 문구로 막았다. OPTIONS가 200이라고 preflight가 통과한 게 아니다.

허용 헤더에는 브라우저가 실제로 보내는 이름을 넣어야 한다. `Allow-Headers: X-Token`만 두고 JSON POST를 보내면 콘솔이 `Request header field content-type is not allowed by Access-Control-Allow-Headers in preflight response.`로 답했다. 콘솔 문구에 `x-token`처럼 소문자로 찍히지만 헤더 이름은 대소문자를 가리지 않으니, 목록에 적을 때는 `Content-Type`을 함께 넣는 게 안전하다.

## 500이 나면 CORS 문구가 뒤에 숨는다

서버 코드가 예외를 내서 500 응답이 나갔는데 그 응답에 ACAO가 빠지면, 브라우저는 500을 보여 주지 않고 앞의 CORS 문구를 띄운다. 예외를 일부러 던지는 `/boom` 라우트의 콘솔은 `No 'Access-Control-Allow-Origin' header is present on the requested resource.`였고, 서버 로그에는 `GET /boom HTTP/1.1" 500`이 남았다. 같은 예외를 내되 500 응답에도 ACAO를 붙인 `/boom-cors`에서는 콘솔에 CORS 줄이 사라지고 `Failed to load resource: the server responded with a status of 500 (INTERNAL SERVER ERROR)`만 찍혔다. fetch는 `status: 500, type: "cors"`로 답을 받았다.

"ACAO는 분명히 붙였는데 No 'Access-Control-Allow-Origin'이 계속 뜬다"면 서버 로그에서 500부터 찾아야 한다. `after_request`에서 한곳에 헤더를 붙이면 정상 응답과 오류 응답에 같은 헤더가 들어가지만, 라우트마다 헤더를 손으로 붙이거나 예외 처리기가 따로 응답을 만들면 500 쪽에만 헤더가 빠지기 쉽다. 리다이렉트도 같은 자리에서 막힌다. 다른 주소로 302를 보낼 때 중간 응답에 ACAO가 있어도 도착지 응답에 ACAO가 없으면 콘솔에는 `(redirected from '...')`가 붙은 같은 문구가 찍혔다.

## Failed to fetch가 CORS가 아닐 때

콘솔에 `blocked by CORS policy`가 없고 `Failed to load resource: net::ERR_CONNECTION_REFUSED`만 있으면 CORS 문제가 아니다. 아무도 듣지 않는 포트(8012)를 부르게 하니 fetch는 똑같이 `TypeError: Failed to fetch`로 끝났지만, 콘솔의 원인 줄은 이 한 줄뿐이었다.

```text
Failed to load resource: net::ERR_CONNECTION_REFUSED
```

서버가 안 떠 있거나 포트가 다른 것이다. `net::ERR_NAME_NOT_RESOLVED`도 같은 자리에 온다. 이 줄이 보이면 서버부터 띄우고, CORS 설정은 그다음에 만진다.

콘솔 문구 가운데는 `mode: 'no-cors'`를 권하는 것도 있는데, 그 옵션으로 부르면 요청은 가도 응답을 읽을 수 없다. 실측 값은 `ok: false, status: 0, type: "opaque"`에 본문은 빈 문자열이었다. 데이터를 받으려고 붙이는 옵션이 아니다.

## 서버에서 붙이는 헤더

실험에서 통과한 Flask 설정은 이 모양이다. 허용 origin을 하나로 고정하고, credentials를 쓸 때만 ACAC를 같이 보낸다.

```python
ORIGIN = "http://localhost:8010"

@app.after_request
def add_cors(resp):
    if request.headers.get("Origin") == ORIGIN:
        resp.headers["Access-Control-Allow-Origin"] = ORIGIN
        resp.headers["Access-Control-Allow-Credentials"] = "true"
    return resp

@app.route("/ok", methods=["GET", "POST", "OPTIONS"])
def ok():
    if request.method == "OPTIONS":
        r = Response(status=204)
        r.headers["Access-Control-Allow-Origin"] = ORIGIN
        r.headers["Access-Control-Allow-Methods"] = "GET, POST"
        r.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Token"
        return r
    return jsonify(ok=True)
```

`after_request`에 두면 500 응답에도 헤더가 붙는다. 여러 origin을 받아야 하면 요청의 Origin이 목록에 있을 때만 그 값을 그대로 돌려주는 식이 된다. `*`는 credentials를 안 쓰는 공개 API에서만 쓴다. 캐시가 응답을 섞지 않도록 `Vary: Origin`을 같이 보내라는 설명은 MDN에 있지만, 이 글의 로컬 실험에는 캐시가 없어 효과까지 재 보지는 않았다.

FastAPI의 [CORSMiddleware](https://fastapi.tiangolo.com/tutorial/cors/), Express의 [cors](https://expressjs.com/en/resources/middleware/cors.html) 패키지도 같은 헤더를 붙여 준다. 이 글에서는 직접 돌려 보지 않았고 문서만 확인했다. 헤더 이름과 규칙 자체는 [MDN의 CORS 문서](https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/CORS)와 [Fetch 표준](https://fetch.spec.whatwg.org/)이 원문이다.

## 이 환경에서 못 해 본 것

실험은 Chromium 159 헤드리스와 Flask 개발 서버에서만 했다. Firefox와 Safari는 콘솔 문구가 다를 수 있어 확인하지 못했다. HTTPS 페이지에서 HTTP를 부를 때 나는 mixed content, `SameSite=None; Secure` 쿠키 조건, nginx 뒤의 리버스 프록시 구성, `Access-Control-Max-Age`로 preflight를 오래 캐시했을 때의 동작도 재 보지 못했다. 콘솔 문구는 Chrome 영어판 기준이다.

fetch와 async 문법은 [자바스크립트 비동기 처리](/2026/11/28/javascript-async/)에, 서버 쪽 HTTP 기본은 [Node.js HTTP 서버](/2022/05/16/nodejs-basic-05-http-server/)에 적어 두었다. HTTP 헤더 관련 글은 [통신 프로토콜 카테고리](/protocols/)에 모은다.
