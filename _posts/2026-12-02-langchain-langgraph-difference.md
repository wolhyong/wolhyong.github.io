---
layout: post
title: "랭체인 랭그래프 차이 — 1.5에서 같은 환불 에이전트를 두 방식으로 만들면"
description: "LangChain 1.5.2와 LangGraph 1.2.25 기준입니다. create_agent와 StateGraph로 같은 환불 승인 에이전트를 만들고, 체크포인터·interrupt·미들웨어가 어디서 갈리는지 직접 실행해 확인했습니다. 0.x 글을 따라 하다 나는 ModuleNotFoundError와 RuntimeError도 함께 적었습니다."
date: 2026-12-02 09:15:00 +0900
category: langchain
tags: [langchain, langgraph, create-agent, human-in-the-loop, python]
level: intermediate
image: "/assets/images/posts/2026-12-02-langchain-langgraph-difference.png"
---

랭체인과 랭그래프의 차이는 이제 "체인 대 그래프"가 아니다. LangChain 1.x에서 `create_agent`는 LangGraph 위에서 도는 에이전트 하네스이고, LangGraph는 그 아래에서 상태와 중단·재개를 맡는 실행 런타임이다. 고르는 기준도 그래서 바뀐다. 에이전트 루프를 내가 짜야 하는지, 루프는 맡기고 승인 지점과 분기만 직접 잡을지다.

두 프레임워크 설명을 나란히 늘어놓는 대신, 같은 환불 승인 에이전트를 두 방식으로 만들어 봤다. 코드가 어디서 갈리는지, 어느 쪽이 어떤 에러를 내는지 실제로 돌려서 확인한 것만 적었다. 버전은 2026년 12월 2일 기준 `langchain` 1.5.2, `langchain-core` 1.8.5, `langgraph` 1.2.25다.

![랭체인은 랭그래프 위에 얹힌 계층이다 — create_agent가 쓰는 런타임과, 직접 만질 때 달라지는 것](/assets/images/posts/2026-12-02-langchain-langgraph-difference.png)

## 버전부터 맞추고 시작한다

한국어로 된 랭체인 글 대부분이 2025년 초·중반에 쓰였다. 그 글들의 `pip install langchain`을 그대로 따라 하면 지금은 첫 import에서 막힌다. `langchain.chains`가 패키지에서 빠졌기 때문이다.

```text
ModuleNotFoundError:
No module named 'langchain.chains'
```

`LLMChain`, `ConversationChain`, 검색기, 인덱싱 API, `hub`는 전부 `langchain-classic`으로 옮겨졌다. 예전 코드를 살리려면 패키지를 하나 더 설치하고 import 경로를 `langchain_classic.*`로 바꾼다. 에이전트만 새로 만든다면 이 패키지는 필요 없다.

- `langchain` 1.5.2 — `create_agent`, 미들웨어
- `langgraph` 1.2.25 — `StateGraph`, 체크포인터
- `langchain-classic` 1.1.0 — 0.x 체인 이관(선택)

파이썬 버전도 확인한다. 1.0 이관 문서에는 3.10 이상이라고 적혀 있지만, 지금 최신인 1.5.2의 PyPI 메타데이터는 `>=3.11`을 요구한다. 3.10 환경에서 1.5.2를 설치하면 해석 단계에서 거절된다. 도커 이미지를 예전 것으로 쓰고 있다면 여기서 먼저 걸린다.

## "체인 대 그래프"가 틀리는 지점

2025년에 많이 읽힌 비교는 이렇게 갈랐다. 랭체인은 A→B→C로 이어지는 선형 파이프라인이고, 랭그래프는 분기와 반복이 되는 그래프이며, 그래서 에이전트나 멀티에이전트에는 랭그래프를 쓴다.

지금 이 구분은 세 군데서 어긋난다.

가장 큰 건 랭체인의 에이전트가 한 방향으로만 흐르지 않는다는 점이다. `create_agent`는 모델이 도구를 부르고, 결과를 보고, 더 부를 도구가 없을 때 끝나는 루프를 돈다. 공식 문서 표현대로 "모델 호출 → 도구 실행 → 다시 모델 호출"이고, 그 루프가 곧 에이전트다. 선형 체인이라는 설명은 `LLMChain` 시절 이야기다.

그 루프가 도는 자리도 랭그래프다. `create_agent`가 돌려주는 것도 `CompiledStateGraph`라서 체크포인터, 스트리밍, 중단·재개, 시간 여행이 그대로 딸려 온다. 랭그래프를 배우지 않고도 쓰라고 문서가 못 박아 둔 이유가 이것이다.

남은 건 이름값이다. `Chain`이라는 단어 때문에 "랭체인은 체인"으로 기억하기 쉽다. 하지만 1.x의 랭체인은 체인 묶음이 아니라 모델·도구·미들웨어를 묶는 에이전트 프레임워크이고, 체인은 `langchain-classic`으로 밀려난 레거시가 됐다.

그래서 지금 비교는 층으로 해야 한다. 랭체인은 에이전트를 빠르게 조립하는 상위 계층이고, 랭그래프는 그 에이전트가 실제로 실행되는 하위 런타임이다. 랭그래프는 랭체인 없이도 쓸 수 있지만, 랭체인의 에이전트는 랭그래프 없이 돌지 않는다.

## 같은 환불 승인 에이전트를 두 번 만든다

비교를 말로만 하면 남는 게 없다. 조건을 하나 정하고 양쪽으로 구현했다.

- 고객이 주문 번호를 주면 결제 금액을 조회한다.
- 환불은 결제 금액까지만 접수한다.
- **환불 접수 전에 담당자 승인이 필요하다.** 승인은 몇 시간 뒤에 올 수 있고, 그 사이 프로세스가 재시작될 수 있다.

마지막 조건이 핵심이다. 승인을 기다리는 동안 상태를 어딘가에 저장해야 하니, 두 방식 모두 체크포인터가 필요해진다. 여기서부터 코드가 갈린다.

### create_agent: 도구 이름으로 승인 지점을 건다

```python
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

ORDERS = {"A-1024": {"amount": 39000, "status": "delivered"}}

@tool
def get_order(order_id: str) -> dict:
    """주문 번호로 결제 금액과 배송 상태를 조회한다."""
    return ORDERS.get(order_id, {"error": "없는 주문"})

@tool
def refund(order_id: str, amount: int) -> str:
    """결제를 취소하고 환불을 접수한다."""
    return f"{order_id} {amount}원 환불 접수"

approval = HumanInTheLoopMiddleware(interrupt_on={"refund": True})

agent = create_agent(
    model="claude-sonnet-4-6",
    tools=[get_order, refund],
    system_prompt="환불 담당자다. 주문을 먼저 조회하고, 결제 금액을 넘겨 환불하지 않는다.",
    middleware=[approval],
    checkpointer=InMemorySaver(),
)

config = {"configurable": {"thread_id": "cust-77"}}
question = {"messages": [{"role": "user", "content": "A-1024 환불해줘"}]}
run = agent.invoke(question, config, version="v2")
print(run.interrupts)  # refund 호출이 승인 대기로 멈춘다

run = agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}), config, version="v2")
print(run.value["messages"][-1].content)
```

승인 지점을 정하는 데 그래프를 몰라도 된다. `interrupt_on`에 도구 이름을 넣으면 그 도구가 호출될 때 멈춘다. `True`는 네 가지 결정(승인·수정·거절·대신 응답)을 모두 허용하고, `{"allowed_decisions": ["approve", "reject"]}`처럼 좁힐 수도 있다. 특정 조건에서만 멈추고 싶으면 `when`에 호출 인자를 받는 함수를 붙인다.

`model`에 쓴 문자열은 공급자 패키지가 설치돼 있어야 풀린다. 위 예제는 `langchain-anthropic`과 API 키가 필요하고, 다른 모델을 쓰면 `ChatOpenAI` 같은 모델 객체를 그대로 넘기면 된다.

멈춘 상태를 확인하면 이런 값이 나온다.

```text
Interrupt(value={
  'action_requests': [{'name': 'refund', 'args': {'order_id': 'A-1024', 'amount': 39000}}],
  'review_configs': [{'action_name': 'refund',
                      'allowed_decisions': ['approve', 'edit', 'reject', 'respond']}]})
```

재개는 `Command(resume={"decisions": [...]})`로 한다. 기본 동작은 모델 한 번의 응답에 걸린 도구 호출을 한 번에 묶어 묻는 배치 모드다. 그래서 결정도 호출 순서대로 리스트로 준다. 도구 호출 하나마다 따로 물으려면 `interrupt_mode="per_call"`을 쓰는데, 이 옵션은 `langchain` 1.4.6 이상에서만 있다.

### StateGraph: 승인 노드를 직접 끼운다

```python
# ORDERS와 환불 규칙은 앞 예제와 같다
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt

class RefundState(TypedDict, total=False):
    order_id: str
    amount: int
    approved: bool
    result: str

def lookup(state: RefundState):
    return {"amount": ORDERS[state["order_id"]]["amount"]}

def approve(state: RefundState):
    ask = {"question": "환불 승인", "order_id": state["order_id"], "amount": state["amount"]}
    answer = interrupt(ask)
    return {"approved": bool(answer.get("approved"))}

def execute(state: RefundState):
    if not state["approved"]:
        return {"result": "거절됨"}
    return {"result": f'{state["order_id"]} {state["amount"]}원 환불 접수'}

builder = StateGraph(RefundState)
builder.add_node("lookup", lookup)
builder.add_node("approve", approve)
builder.add_node("execute", execute)
builder.add_edge(START, "lookup")
builder.add_edge("lookup", "approve")
builder.add_edge("approve", "execute")
builder.add_edge("execute", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "refund-1024"}}
run = graph.invoke({"order_id": "A-1024"}, config, version="v2")
print(run.interrupts)  # approve 노드에서 멈춤

run = graph.invoke(Command(resume={"approved": True}), config, version="v2")
print(run.value["result"])
```

여기서는 모델이 다음에 뭘 할지 정하지 않는다. 순서는 `lookup → approve → execute`로 고정돼 있고, 사람이 개입하는 지점은 `interrupt()`를 부른 그 줄이다. 재개할 때 `Command(resume=...)`에 넣은 값이 `interrupt()`의 반환값이 된다.

주의할 점이 하나 있다. 재개하면 **`interrupt()`가 있던 노드는 처음부터 다시 실행된다.** `interrupt` 앞에 조회나 외부 호출이 있으면 그것도 두 번 돈다. 위 예제에서 `approve` 노드 앞부분이 비어 있는 건 그래서다. 결제나 메일 발송처럼 두 번 실행되면 곤란한 작업은 노드 분리나 멱등키로 따로 막아야 한다.

## 코드가 실제로 갈리는 지점

같은 기능을 양쪽에서 어떻게 잡는지 항목별로 늘어놓으면 이렇다.

- **승인 지점** — create_agent는 도구 이름으로 지정하고, StateGraph는 노드 안에서 `interrupt()`를 부른다.
- **상태 스키마** — create_agent는 `AgentState`를 그대로 쓰고, StateGraph는 직접 정의한다.
- **흐름 제어** — create_agent는 도구 호출 루프에 맡기고, StateGraph는 노드·엣지를 전부 잇는다.
- **재개 후 재실행** — create_agent는 도구 호출 단위, StateGraph는 `interrupt()`가 있던 노드 전체를 다시 돈다.
- **스트리밍 노드 이름** — create_agent는 `model`, `tools`이고, StateGraph는 내가 붙인 이름이다.

이걸 모으면 StateGraph가 손해 같지만 그렇지 않다. 재개 단위가 도구 호출이냐 노드 전체냐는 사고 방식이 다르다. 미들웨어 쪽은 도구 하나만 다시 실행되고, 그래프 쪽은 노드를 통째로 다시 돈다. 노드가 짧으면 그래프 쪽이 오히려 예측하기 쉽다.

두 방식 모두 `version="v2"`를 넘기면 `invoke`가 `GraphOutput`을 돌려주고, 멈춘 지점은 `run.interrupts`, 최종 상태는 `run.value`에서 읽는다. 이 인자를 빼면 예전처럼 `run["__interrupt__"]`에 들어 있다. 라이브러리를 올렸는데 중단값이 안 보이면 이 차이부터 확인한다.

## 어떤 상황에서 어느 쪽을 고르나

- **모델이 도구를 골라 부르는 루프 하나면 `create_agent`.** "다음에 뭘 할지는 모델이 정하고, 나는 도구와 규칙만 준다"에 해당한다. 검색·조회·요약을 섞는 사내 챗봇이 대표적이다.
- **승인만 필요하면 미들웨어로 끝난다.** `interrupt_on` 한 줄이면 되니 그래프를 그릴 이유가 없다.
- **순서를 내가 정하고 모델은 일부 노드에서만 판단하면 `StateGraph`.** "분류 → 정책 조회 → 승인 → 접수"처럼 업무 절차가 정해져 있는 경우다. 랭체인에서 이걸 체인으로 짜면 예외가 생길 때마다 구조를 다시 그려야 한다.
- **단계별로 비용·시간을 끊어야 하면 `StateGraph`.** 어느 노드에서 몇 토큰을 썼는지, 어느 단계가 느린지 노드 단위로 보인다. 프롬프트 캐싱으로 입력 비용을 줄이는 작업도 단계가 나뉘어 있어야 효과를 잴 수 있다. 관련해서는 [Claude API 프롬프트 캐싱이 안 먹는 이유](/2026/11/29/claude-api-prompt-caching-cache-miss/)에 실측을 적어 두었다.
- **병렬로 갈라졌다 합쳐져야 하면 `StateGraph`.** 팬아웃·팬인은 그래프가 원래 잘하는 일이다.

반대 경우도 짚어 둔다. 모델을 한 번 호출하고 결과를 돌려주는 번역 기능이라면 둘 다 필요 없다. 공급자 SDK로 함수 하나 쓰는 게 낫다. 프레임워크를 먼저 고르고 거기에 기능을 끼워 맞추는 게 실무에서 가장 흔한 손해다.

## 섞어 쓰는 쪽이 맞는 경우가 많다

`create_agent`의 반환값이 `CompiledStateGraph`라서, 만든 에이전트를 그래프의 노드로 그대로 넣을 수 있다. 분류는 고정된 코드로 하고, 분류 결과에 따라 에이전트를 부르는 구조다.

```python
from langchain.agents import AgentState, create_agent
from langgraph.graph import StateGraph, START, END

support_agent = create_agent(model="claude-sonnet-4-6", tools=[get_order, refund])

workflow = (
    StateGraph(AgentState)
    .add_node("classify", classify_ticket)
    .add_node("support", support_agent)
    .add_edge(START, "classify")
    .add_edge("classify", "support")
    .add_edge("support", END)
    .compile(checkpointer=InMemorySaver())
)
```

`classify_ticket`은 분류 결과를 상태에 쓰는 평범한 함수이고, `get_order`와 `refund`는 앞에서 만든 도구다. 이렇게 넣어도 미들웨어 훅은 그대로 돈다. 승인, 요약, 개인정보 마스킹이 에이전트 노드에 붙어서 함께 이동한다. 공식 문서가 "미들웨어는 별도 런타임이 아니라 `create_agent`가 돌려준 그래프 안에서 실행된다"고 적은 그대로다.

상태 스키마는 `AgentState`를 써야 한다. 직접 만든 `TypedDict`에 `messages` 필드를 넣지 않으면 대화가 이어지지 않는다. 체크포인터도 중복으로 달지 않는다. 상위와 하위에 각각 달면 상태가 두 곳에 저장돼서, 재개할 때 어느 쪽을 읽는지 헷갈린다.

## 1.x로 올리면서 실제로 막히는 지점

직접 돌려서 확인한 에러와, 문서로만 확인한 조건을 섞어 적는다.

1. **`ModuleNotFoundError: No module named 'langchain.chains'`** — `pip install langchain-classic` 후 `from langchain_classic.chains import LLMChain`으로 바꾼다.
2. **`create_react_agent`가 없다** — `from langchain.agents import create_agent`로 바꾸고, `prompt=`를 `system_prompt=`로 고친다. 스트리밍에서 노드 이름을 `"agent"`로 걸러 쓰던 코드는 `"model"`로 바꿔야 한다. 돌려 보면 업데이트 청크의 키가 `['model']`로 찍힌다.
3. **`RuntimeError: Cannot use Command(resume=...) without checkpointer`** — 중단은 체크포인터 없이도 걸리지만, 재개는 안 된다. `create_agent(..., checkpointer=InMemorySaver())`와 `thread_id`를 둘 다 넣어야 한다. 운영에서는 `AsyncPostgresSaver` 같은 영속 저장소를 쓴다.
4. **중단 뒤 같은 도구가 두 번 실행된다** — `interrupt` 앞 코드가 재실행되기 때문이다. 환불·발송에는 주문 번호 같은 멱등키를 붙인다.
5. **조건부 승인이 안 먹는다** — `when` 조건자는 `langchain` 1.3.3 이상, `per_call` 모드는 1.4.6 이상이다. 버전이 낮으면 인자를 받지 못해 `TypeError`가 난다.
6. **파이썬 3.10에서 설치가 막힌다** — 1.5.2는 3.11 이상을 요구한다.

버전을 올릴 때는 `pip freeze`로 `langchain`, `langchain-core`, `langgraph` 세 개를 같이 본다. 이 글 기준으로는 1.5.2 / 1.8.5 / 1.2.25 조합이고, 셋의 버전이 어긋나면 import는 되는데 실행 중에 타입 에러가 나는 식으로 깨진다.

## 남는 것

- 랭체인과 랭그래프는 경쟁 관계가 아니라 층이다. 지금 랭체인의 에이전트는 랭그래프 위에서 돈다.
- "체인 대 그래프"로 고르면 대개 틀린다. 기준은 실행 흐름을 얼마나 직접 잡아야 하는지다.
- 승인·재개·체크포인트는 양쪽 다 되지만, 재개 단위와 재실행 범위가 다르다. 결제가 걸린 기능이라면 이 차이가 바로 사고가 된다.
- 0.x 글을 따라 하다 막혔다면 코드가 아니라 버전이 원인일 가능성이 크다. `langchain.chains`가 없는 것부터 확인한다.
- 이 글의 예제는 2026-12-02 기준 `langchain` 1.5.2, `langgraph` 1.2.25에서 실행해 확인했다. 모델 호출 부분은 가짜 모델로 대체해 돌렸으니, 실제 모델 이름과 요금은 쓰는 공급자 문서를 확인해야 한다.

랭체인 카테고리의 다른 글은 [LangChain 게시물 목록](/categories/langchain/)에 모아 두고 있다. 파이썬 기본 문법이 헷갈릴 때는 [파이썬 기초 시리즈](/categories/python/)가 도움이 된다.
