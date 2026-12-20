---
layout: post
title: "랭그래프 GraphRecursionError, Recursion limit of 25는 어디서 오는가"
description: "GraphRecursionError: Recursion limit of 25 reached 문구는 그래프가 정한 슈퍼스텝 상한을 넘었다는 신호이고, 상한은 invoke config 최상위의 recursion_limit 하나로 바꿉니다. 2026-12-20 기준 langgraph 1.3.5의 기본값은 25가 아니라 10007이고 create_agent는 9999, LangGraph.js는 25입니다. 세 숫자가 어디서 오는지, configurable 안에 넣으면 왜 무시되는지, RemainingSteps로 상한 전에 빠져나오는 값을 직접 재서 적었습니다."
date: 2026-12-20 09:20:00 +0900
category: langchain
tags: [langgraph, langchain, graphrecursionerror, recursion-limit, python]
level: intermediate
image: "/assets/images/posts/2026-12-20-langgraph-recursion-thumbnail.jpg"
---

혹시 랭그래프로 에이전트를 돌리시나요? 그렇다면 화면에서 이런 줄을 보셨을 겁니다.

```text
langgraph.errors.GraphRecursionError: Recursion limit of 25 reached without hitting a stop condition. You can increase the limit by setting the `recursion_limit` config key.
For troubleshooting, visit: https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT
```

이 오류는 코드가 파이썬 재귀 호출로 넘어졌다는 뜻이 아니다. 그래프가 정해 둔 슈퍼스텝 상한을 넘었다는 신호이고, 상한은 `invoke`나 `stream`에 넘기는 config의 최상위 `recursion_limit` 하나로 바꾼다. 다만 2026년 12월 20일 기준으로 pip에서 받는 langgraph 1.3.5의 기본 상한은 25가 아니라 10007이다. 화면에 25가 찍혔다면 코드 어딘가가 25를 직접 넣었거나, 1.0.5 이하 옛 버전이거나, 자바스크립트 쪽 `@langchain/langgraph`다.

확인 기준일은 2026년 12월 20일이다. Python 3.12.16에서 langgraph 1.3.5, langchain 1.7.0, langchain-core 1.9.5를 설치해 돌렸고, 비교용으로 langgraph 1.0.5를 따로 설치했다. 자바스크립트는 Node에서 `@langchain/langgraph` 1.8.1 패키지를 받아 소스를 열어 봤다. 아래 인용문과 숫자는 전부 이 환경의 실행 출력과 패키지 소스에서 그대로 가져왔고, 실행해 보지 못한 것은 그렇다고 적었다.

## 문장은 세 토막이고, 세는 단위는 슈퍼스텝이다

첫 토막 `Recursion limit of 25 reached without hitting a stop condition`의 숫자는 지금 걸려 있는 상한이다. 그래프가 종료 조건을 만나지 못한 채 그 수만큼 라운드를 돌았다는 뜻이다. 둘째 토막은 고치는 자리를 알려 준다. 셋째 줄은 공식 문서의 [GRAPH_RECURSION_LIMIT](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT) 문제 해결 페이지로 가는 주소다.

숫자가 세는 대상은 노드 실행 횟수가 아니라 슈퍼스텝(Super-step)이다. 공식 문서는 이 상한을 "the number of super-steps allowed before LangGraph raises an error"라고 적는다. 슈퍼스텝은 그래프가 도는 한 라운드이고, 같은 라운드에 예약된 노드는 몇 개든 한 칸으로 센다. 노드 b와 c가 병렬로 갈라져 같은 라운드에 돌면 둘을 합쳐 한 칸이다.

그런데 실제로 재 보면 칸이 딱 떨어지지 않는다. 노드 a에서 b와 c로 갈라져 join으로 모이고 END로 나가는 그래프가 있다. 실행되는 노드 라운드는 a, b와 c, join 세 번인데 limit 3을 주면 세 노드가 모두 돌고도 에러가 난다.

```text
$ graph.stream({"log": []}, {"recursion_limit": 3}, stream_mode="debug")
task  step 1  a
task  step 2  b
task  step 2  c
task  step 3  join
langgraph.errors.GraphRecursionError: Recursion limit of 3 reached without hitting a stop condition. ...
```

limit 4가 되어야 결과를 돌려준다. 노드가 마지막 칸을 돈 다음에 끝을 확인하는 칸이 하나 더 필요하기 때문이다. 같은 이유로 노드 3개를 직렬로 이은 그래프도 limit 3에서는 a, b, c를 다 실행한 뒤 에러가 나고 limit 4에서야 끝난다. 반대로 끝나지 않는 고리는 limit N이면 노드가 N번 돌고 GraphRecursionError로 멈춘다. limit 5에서 노드는 5번 돌았고, 6번째 차례는 실행되지 않았다.

| 그래프 | 노드가 돈 횟수 | 끝까지 가는 최소 limit |
| --- | --- | --- |
| 노드 3개를 직렬로 이음 | 3회 | 4 |
| a에서 b·c로 갈라져 join으로 모임 | 3회 | 4 |
| 3번 돌고 END로 나가는 고리 | 3회 | 4 |
| 끝나지 않는 고리 | limit와 같은 횟수 | 없음 |

![recursion_limit이 세는 칸과 기본값 세 가지](/assets/images/posts/2026-12-20-langgraph-recursion-steps.png)

예외 클래스는 `langgraph.errors.GraphRecursionError`이고, 부모 클래스에 파이썬 `RecursionError`가 있어서 `except RecursionError`에도 잡힌다. 파이썬 호출 스택과는 무관한데도 종류만 보면 재귀 오류라서, 로그만 보고 스택을 늘리려는 사람이 나오는 자리다. 같은 모듈에 있는 `GraphBubbleUp`과는 상속 관계가 아니다.

## 25가 찍히는 세 자리와 10007이 기본이 된 시점

25라는 숫자는 지금도 살아 있다. 기본값이 바뀐 시점은 패키지 안의 `_internal/_config.py`를 버전별로 열어 확인했다.

| 실행 환경 | 기본 상한 |
| --- | --- |
| langgraph 1.0.5 이하 | 25 |
| langgraph 1.0.6 ~ 1.1.3 | 10000 |
| langgraph 1.1.4 ~ 1.3.5 | 10007 |
| create_agent (langchain 1.7.0) | 9999 |
| @langchain/langgraph 1.8.1 | 25 |
| 환경 변수로 지정 | 지정한 값 |

각 줄은 이렇게 확인했다. 1.0.5는 설치해서 그대로 돌렸고, 1.0.6부터 1.3.0까지는 wheel 안의 `_internal/_config.py`를 열어 봤다. 1.3.5는 기본값으로 실행했고, create_agent는 만든 에이전트의 `agent.config["recursion_limit"]`를 읽었다. 자바스크립트는 `dist/pregel/utils/config.js`의 상수를 봤고, 환경 변수는 30을 주고 프로세스를 띄워 에러 문구로 확인했다.

1.3.5의 소스는 이렇게 생겼다.

```python
# langgraph/_internal/_config.py
DEFAULT_RECURSION_LIMIT = _DefaultRecursionLimit(
    getenv("LANGGRAPH_DEFAULT_RECURSION_LIMIT", "10007")
)
```

1.0.6부터 1.1.3까지는 문자열이 `"10000"`이었고, 1.1.4에서 `"10007"`이 됐다. 환경 변수는 모듈을 import할 때 한 번 읽고 그 값으로 고정된다. `LANGGRAPH_DEFAULT_RECURSION_LIMIT=30`으로 프로세스를 띄우면 에러 문구에 30이 찍혔고, 같은 프로세스에서 import 뒤에 `os.environ`을 77로 바꿔도 상수는 30 그대로였다.

25가 화면에 보이는 경로는 셋이다. 첫째, langgraph 1.0.5 이하에서 이 글의 예제를 그대로 돌리는 경우다. 둘째, 코드 어딘가가 25를 직접 넣은 경우다. 옛 예제를 복사해 `with_config(recursion_limit=25)`를 남겨 두면 최신 버전에서도 에러 문구에는 25가 찍힌다. 셋째, 자바스크립트 SDK다. `@langchain/langgraph` 1.8.1의 소스에는 아직 `const DEFAULT_RECURSION_LIMIT = 25;`가 그대로 있다.

`langchain_core`에도 `DEFAULT_RECURSION_LIMIT = 25`가 남아 있다. 오래된 글이나 문서가 25를 기본값이라고 적는 이유인데, langgraph는 이 상수를 쓰지 않고 자기 상수를 따로 읽는다. 그래서 최신 Python 환경에서 아무것도 지정하지 않은 그래프가 25에서 멈추는 일은 없고, 대신 10007번째까지 조용히 돈다.

## recursion_limit을 넣어도 무시되는 자리

설정을 넣었는데 숫자가 그대로면 십중팔구 `configurable` 안에 넣은 것이다. 공식 문서의 `graph.invoke({...}, {"recursion_limit": 1000})`처럼 최상위 키로 넘겨야 한다. 실제 차이는 이렇다.

| 넣은 자리 | 실측 결과 |
| --- | --- |
| 호출 config 최상위 | 5에서 멈춤 |
| `with_config(5)` | 5에서 멈춤 |
| `configurable` 안 같은 키 | 무시, 10007까지 돎 |
| with_config 5 + 호출 8 | 호출의 8이 이김 |
| 자식 30 + 부모 5 | 부모의 5가 이김 |

`{"configurable": {"recursion_limit": 5}}`를 넘기고 돌렸더니 에러 문구가 `Recursion limit of 10007 reached`로 나왔다. 노드 함수가 받는 두 번째 인자 `config`에도 이 키는 최상위로 넘겼을 때만 들어 있다. `configurable` 안에 넣으면 노드가 받은 config에는 `recursion_limit` 키 자체가 없다. 비슷한 이름의 `max_concurrency`도 공식 문서가 "top-level config key (not under configurable)"라고 강조하는 자리라 같은 함정을 공유한다.

거는 방법은 두 가지다. 호출마다 다르게 주려면 invoke의 두 번째 인자로, 한 번 정해 그래프에 남기려면 `compile().with_config(...)`로 준다.

```python
# 호출할 때마다
graph.invoke(inputs, {"recursion_limit": 50})

# 그래프에 미리 걸어 두기
graph = builder.compile().with_config(recursion_limit=50)
```

값을 잘못 넣으면 그래프가 시작되기도 전에 걸리는 경우가 있다. 0이나 -1은 `ValueError: recursion_limit must be at least 1`로 즉시 멈춘다. 문자열 `"5"`는 `TypeError: '<' not supported between instances of 'str' and 'int'`가 난다. 그런데 1.5는 검사를 통과한다. 노드가 한 번 돈 뒤 `Recursion limit of 1.5 reached`라는 문구를 찍고 끝났다. 정수를 넣으라는 안내는 없다.

## create_agent가 박아 둔 9999와 조용히 도는 횟수

`langchain.agents.create_agent`는 그래프를 만들 때 자기 상한을 직접 건다. `factory.py`에 이 한 줄이 있다.

```python
# langchain/agents/factory.py
config: RunnableConfig = {"recursion_limit": 9_999}
```

만든 에이전트의 `agent.config`를 찍어 보면 그대로 보인다.

```text
{'recursion_limit': 9999, 'metadata': {'ls_integration': 'langchain_create_agent'}, 'configurable': {}}
```

이 숫자가 실제로 얼마나 오래 도는지 보려고 툴 호출을 끝없이 내는 가짜 채팅 모델과 `ping` 툴을 붙여 돌렸다. 모델 호출과 툴 호출이 한 라운드에 두 칸씩 늘어난다.

| 호출에 준 값 | 모델 호출 | 툴 호출 |
| --- | --- | --- |
| 4 | 2 | 2 |
| 10 | 5 | 5 |
| 25 | 13 | 12 |
| 지정 없음 (9999) | 5000 | 4999 |

네 경우 모두 마지막에 GraphRecursionError가 났다. 기본값으로 돌린 네 번째 줄은 이 환경에서 25.01초가 걸렸다. 가짜 모델인데도 기본값으로는 5000번을 부르고 나서야 멈췄다. 실제 API를 붙인 에이전트가 툴 응답을 못 받아 같은 툴을 계속 부르는 상황이라면 그 횟수만큼 토큰과 시간이 나간다. 호출할 때 `{"recursion_limit": 20}`처럼 값을 주면 9999를 덮어쓴다. 표의 25는 지정 없이 돌렸을 때가 아니라 호출에 25를 준 경우라서, 기본값이 얼마인지와는 다른 줄이다.

## 상한에 닿기 전에 빠져나오려면 RemainingSteps

에러를 잡는 것은 그래프가 이미 끊긴 뒤다. 그 전에 마무리 노드로 보내고 싶다면 상태에 `RemainingSteps`를 넣는다. 공식 문서가 "Python-only managed value"라고 부르는 값이고, import 경로는 `langgraph.managed.is_last_step`이다.

```python
from langgraph.managed.is_last_step import RemainingSteps

class State(TypedDict):
    n: int
    remaining_steps: RemainingSteps

def route(state: State):
    if state["remaining_steps"] <= 2:
        return "wrap_up"
    return "think"
```

이 값을 직접 찍어 보면 첫 노드에서 limit보다 하나 작게 시작해 한 칸마다 1씩 줄어든다. limit 8이면 7, 6, 5, 4, 3, 2 순서다. 끝나지 않는 고리에 limit 5를 주면 4, 3, 2, 1, 0까지 내려가는데, 0이 된 노드도 실행은 되고 거기서 END로 나가지 않으면 그때 에러가 난다. 그래서 `remaining_steps <= 2`에서 `wrap_up`으로 보내면 그 노드는 1을 들고 시작해서 에러 없이 끝났다.

이 값은 LangGraph가 채우는 자리라서 입력으로 넣어도 무시된다. `{"n": 0, "remaining_steps": 99}`를 넘기고 limit 5로 돌려도 첫 노드가 본 값은 4였다. 지금 몇 번째 칸인지 보고 싶으면 노드의 config에서 `config["metadata"]["langgraph_step"]`을 읽으면 된다. limit 4에서 1, 2, 3, 4가 찍혔다.

## 체크포인터가 있으면 에러 뒤에 남는 것

체크포인터 없이 에러가 나면 화면에는 예외 한 줄만 남고 어디까지 갔는지는 알 수 없다. `InMemorySaver`를 붙이고 같은 그래프를 limit 5로 돌리다 에러를 만난 뒤 상태를 읽어 보면 이렇다.

```text
graph.get_state(cfg).values  -> {'n': 5}
graph.get_state(cfg).next    -> ('tick',)
```

에러가 난 시점의 상태가 저장되어 있다. 같은 `thread_id`로 `invoke(None, ...)`을 다시 부르면 그 `next`부터 이어서 돈다. limit 5로 다시 이었을 때 노드는 7번 더 돌았고, limit 8로 이으면 10번, limit 10이면 12번 더 돌았다. 새 실행마다 같은 limit보다 두 칸씩 더 허용되는 결과인데, 문서에 적힌 규칙이 아니라 이 버전에서 관찰한 동작이라 이 숫자에 기대어 설계하지 않는 편이 낫다. 새 입력 `{"n": 0}`을 다시 주면 처음부터 세어 limit 4에서 4번 돌고 멈췄다.

에러 자체는 밖에서 잡으면 된다.

```python
from langgraph.errors import GraphRecursionError

try:
    result = graph.invoke(inputs, {"recursion_limit": 20})
except GraphRecursionError:
    result = None
```

## 스트림에서는 어디까지 받고 에러가 나나

`graph.stream`은 에러가 나기 전까지 만든 청크를 먼저 내보내고, 반복이 끝나는 자리에서 GraphRecursionError를 던진다. limit 5짜리 고리에서 받은 청크는 `{'tick': {'n': 1}}`부터 `{'tick': {'n': 5}}`까지 다섯 개였고, 그다음 for 문이 예외로 끝났다. `astream`도 limit 3에서 청크 세 개를 받은 뒤 같은 예외가 났다. 그래서 try·except는 호출 한 줄이 아니라 반복문 전체를 감싸야 한다. 반대로 말하면, 중간 결과를 이미 저장했다면 에러가 나도 그때까지의 청크는 남아 있다.

## 하위 그래프는 부모의 상한을 그대로 쓴다

노드로 붙인 컴파일된 그래프는 자기 상한을 따로 세지 않는다. 8번 돌고 END로 나가는 하위 그래프를 부모에 붙여 보면 부모의 limit 8에서는 하위 노드가 8번 돌고 에러가 났고, limit 9에서야 결과가 나왔다. 부모 그래프 자체는 노드가 하나뿐이라 두 칸밖에 쓰지 않았는데도 그렇다. 하위 그래프에 `with_config(recursion_limit=30)`을 걸어 두어도 부모 호출에 limit 5를 주면 5에서 멈췄고, 반대로 하위에 5를 걸고 부모에 30을 주면 30이 이겨서 끝까지 갔다. 어느 방향이든 바깥 호출의 값이 이긴다. 상한은 맨 바깥 호출 한 곳에만 걸면 된다.

## 이 상한으로 막히지 않는 것

노드 함수 안에서 `for` 문으로 모델이나 API를 다시 부르는 재시도는 그래프의 슈퍼스텝을 늘리지 않는다. 이 상한이 세는 것은 그래프의 라운드라서, 노드 하나가 몇 분을 돌든 recursion_limit은 그대로다. 이런 반복과 일시적인 API 실패는 리트라이 정책이나 노드 안 try·except로 다뤄야 할 문제이고, 공식 문서도 노드 단위 재시도는 `RetryPolicy`로 처리하라고 적는다.

그리고 이 글의 숫자는 Python 패키지에서 잰 것이다. 자바스크립트 SDK는 기본값 25와 설정 키 이름 `recursionLimit`(소스에서 snake_case 키로 옮겨 적는 자리)까지만 확인했고, 실행 결과는 재지 않았다.

## 화면에 25가 떠 있다면 이 순서로 확인한다

1. `pip show langgraph`로 버전을 본다. 1.0.5 이하면 25가 기본값이다.
2. 코드에서 `recursion_limit`을 검색한다. 25를 직접 적은 자리나 `.with_config`로 물려받은 값이 있는지 본다.
3. `create_agent`로 만든 에이전트라면 `print(agent.config["recursion_limit"])`을 찍어 본다. 9999면 에이전트 기본값이고, 에러 숫자가 9999라면 이미 9999칸을 돈 뒤다.
4. 상한을 올리기 전에 그래프에 끝내는 조건이 있는지 본다. 조건부 엣지가 보는 상태 키를 어느 노드도 쓰지 않으면, 올린 숫자만큼 조용히 더 돈다.
5. 늘릴 때는 호출 config 최상위나 `with_config`에 넣는다. `configurable` 안에 넣으면 무시된다.
6. 사용자에게 실패를 보여주기 싫다면 `RemainingSteps`로 마무리 노드에 보낸다.

같은 카테고리 글에 두 편이 더 있다. 랭그래프와 랭체인을 같은 에이전트로 나란히 만들어 본 [랭체인 랭그래프 차이, 1.5에서 같은 환불 에이전트를 두 방식으로 만들면](/2026/12/02/langchain-langgraph-difference/)과, LangChain 1.x에서 사라진 임포트를 다룬 [ModuleNotFoundError: No module named 'langchain.chains', 1.x에서 임포트가 사라진 자리](/2026/12/08/langchain-chains-module-not-found/)다. 두 글은 이 시리즈의 앞 편이고, 이번 글까지 세 편을 [LangChain 카테고리](/categories/langchain/)에서 모아 볼 수 있다.
