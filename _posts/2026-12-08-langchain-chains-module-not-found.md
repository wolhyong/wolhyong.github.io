---
layout: post
title: "ModuleNotFoundError: No module named 'langchain.chains' — 1.x에서 임포트가 사라진 자리"
description: "LangChain 1.0이 langchain.chains를 패키지에서 들어냈습니다. langchain-classic으로 두 줄에 끝나는 경우와, 그 두 줄이 langchain-core를 1.x로 끌어올려 다른 오류로 바꾸는 경우를 Python 3.12.16·langchain 1.5.2·classic 1.1.0에서 2026-12-08에 직접 확인했습니다."
date: 2026-12-08 09:20:00 +0900
category: langchain
tags: [langchain, langchain-classic, modulenotfounderror, pip, python]
level: intermediate
image: "/assets/images/posts/2026-12-08-langchain-import-three-envs.png"
---

`ModuleNotFoundError: No module named 'langchain.chains'`는 코드가 틀려서 나는 오류가 아니다. LangChain 1.0이 그 모듈을 패키지에서 들어냈고, 0.3 시절 글을 그대로 따라간 코드가 이제 없는 모듈을 부르는 것이다. 새 프로젝트라면 `pip install langchain-classic`을 넣고 `from langchain_classic.chains import LLMChain`으로 줄을 바꾸면 끝난다. 문제는 0.3으로 돌아가는 프로젝트다. 같은 두 줄이 `langchain-core`를 1.x로 끌어올린 뒤 원래와 다른 오류를 남긴다.

2026년 12월 8일, Python 3.12.16과 pip 25.0.1에서 세 가지 환경을 만들어 확인했다. langchain 1.5.2, langchain-core 1.9.2, langchain-classic 1.1.0이 그날 PyPI의 최신이었다. 1.0.0은 2025년 10월 17일에 올라왔고, 0.3 계열의 마지막은 0.3.30이다.

## 같은 원인인데 오류 문장이 두 가지로 갈린다

`langchain`을 부르는 줄을 하나씩 실행해 보면 화면에 찍히는 문장이 두 종류다.

```text
$ python -c "from langchain.chains import LLMChain"
ModuleNotFoundError: No module named 'langchain.chains'

$ python -c "from langchain.chat_models import ChatOpenAI"
ImportError: cannot import name 'ChatOpenAI' from 'langchain.chat_models'
```

첫 줄은 모듈이 통째로 없다고 말하고, 둘째 줄은 모듈은 있는데 그 안에 그 이름이 없다고 말한다. 1.x의 `langchain`에는 `agents`, `chat_models`, `embeddings`, `messages`, `tools` 같은 모듈이 남아 있고, 그 안의 옛 이름들만 빠졌기 때문이다.

| 부르는 줄 | 나오는 문장 |
| --- | --- |
| `from langchain.chains import LLMChain` | `ModuleNotFoundError: No module named 'langchain.chains'` |
| `from langchain.schema import HumanMessage` | `ModuleNotFoundError: No module named 'langchain.schema'` |
| `from langchain.chat_models import ChatOpenAI` | `ImportError: cannot import name 'ChatOpenAI'` |
| `from langchain.agents import AgentExecutor` | `ImportError: cannot import name 'AgentExecutor'` |

검색에 두 문장이 따로 잡히는 이유가 여기 있다. 원인은 같고, 처방도 같다. 이름이 옮겨 간 패키지를 찾아 그쪽에서 부르면 된다.

## 이름이 옮겨 간 자리

옮겨 간 곳은 세 갈래다. 세대와 무관하게 계속 쓰는 것이 `langchain-core`, 옛 체인과 에이전트가 `langchain-classic`, 모델별 연동이 provider 패키지다.

**0.x에서 쓰던 줄**

```python
from langchain.chains import LLMChain, RetrievalQA, create_retrieval_chain
from langchain.agents import AgentExecutor
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chat_models import ChatOpenAI
from langchain.vectorstores import FAISS
```

**1.x에서 대신 쓰는 줄**

```python
from langchain_classic.chains import LLMChain, RetrievalQA, create_retrieval_chain
from langchain_classic.agents import AgentExecutor
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import FAISS
```

같은 순서로 놓았으니 줄끼리 바로 맞춰 볼 수 있다. 받는 패키지로 묶으면 이렇다.

- `langchain.chains`, `langchain.agents` → langchain-classic
- `langchain.prompts`, `langchain.schema` → langchain-core
- `langchain.text_splitter` → langchain-text-splitters
- `langchain.chat_models` → langchain-openai
- `langchain.vectorstores` → langchain-community

1.0에서 무엇이 어디로 갔는지는 LangChain의 [v1 마이그레이션 문서](https://docs.langchain.com/oss/python/migrate/langchain-v1)에 표로 정리되어 있고, classic이 요구하는 버전은 [PyPI의 langchain-classic](https://pypi.org/project/langchain-classic/)에서 확인할 수 있다.

core에 있는 것은 추가 설치 없이 바로 되고, provider 패키지는 모델별로 따로 넣는다. `langchain-community`는 지금 정리 중이라 import할 때마다 정리 중이라는 경고를 찍는다. 새로 쓰는 코드라면 community를 거치지 말고 provider 패키지에서 직접 가져오는 편이 낫다.

![같은 임포트가 세 환경에서 통과와 두 가지 오류로 갈리는 모습](/assets/images/posts/2026-12-08-langchain-import-three-envs.png)

## 두 줄로 끝나지 않는 경우

0.3으로 돌아가는 프로젝트에서 `pip install langchain-classic`을 치면 pip이 성공했다고 말하고 지나간다. 실제 출력에서 요점만 옮겼고, 생략한 줄은 `...`로 표시했다.

```text
$ pip install "langchain==0.3.27" "langchain-community==0.3.27"
$ pip install langchain-classic
...
Installing collected packages: langchain-protocol, httpcore, httpx,
langchain-core, langchain-text-splitters, langchain-classic
  Attempting uninstall: langchain-core
    Found existing installation: langchain-core 0.3.86
    Uninstalling langchain-core-0.3.86:
      Successfully uninstalled langchain-core-0.3.86
  Attempting uninstall: langchain-text-splitters
    Found existing installation: langchain-text-splitters 0.3.11
    Uninstalling langchain-text-splitters-0.3.11:
      Successfully uninstalled langchain-text-splitters-0.3.11
ERROR: pip's dependency resolver does not currently take into account all
the packages that are installed. This behaviour is the source of the
following dependency conflicts.
langchain-community 0.3.27 requires langchain-core<1.0.0,>=0.3.66, but you
have langchain-core 1.9.2 which is incompatible.
langchain 0.3.27 requires langchain-core<1.0.0,>=0.3.72, but you have
langchain-core 1.9.2 which is incompatible.
langchain 0.3.27 requires langchain-text-splitters<1.0.0,>=0.3.9, but you
have langchain-text-splitters 1.2.0 which is incompatible.
Successfully installed httpcore-1.0.9 httpx-0.29.0 langchain-classic-1.1.0
langchain-core-1.9.2 langchain-protocol-0.0.22 langchain-text-splitters-1.2.0
```

종료 코드는 0이다. `ERROR`라는 단어가 보이지만 설치는 끝났다고 나오고, CI도 이 줄을 넘긴다. 같이 갈아 끼워지는 것은 core만이 아니다. `langchain-text-splitters`도 0.3.11에서 1.2.0으로 올라간다. 그리고 다음 import에서 다른 오류를 만난다.

```text
$ python -c "from langchain.chains import LLMChain"
  File ".../langchain/chains/base.py", line 23, in <module>
    from langchain_core.memory import BaseMemory
ModuleNotFoundError: No module named 'langchain_core.memory'
```

원래 `langchain.chains`가 없어서 난 오류가, 고친 뒤에는 `langchain_core.memory`가 없다는 오류로 바뀐다. 0.3의 `langchain` 패키지는 0.3 core를 전제로 쓰인 코드라, 그 발밑의 core만 1.x가 되면 다른 줄에서 먼저 터진다. 이때 검색창에 넣을 문장은 처음 것과 달라졌으니, 사람은 원인을 하나 더 찾아 헤매게 된다.

## 왜 이 조합이 안 되는지

세 패키지가 PyPI에 적어 둔 `langchain-core` 범위가 서로 겹치지 않는다.

- **langchain 0.3.30** — core `>=0.3.85,<1.0.0`, text-splitters `>=0.3.9,<1.0.0`를 함께 요구
- **langchain 1.5.2** — core `>=1.8.0,<2.0.0`, langgraph `>=1.2.12,<1.3.0`를 함께 요구
- **langchain-classic 1.1.0** — core `>=1.4.7,<2.0.0`, text-splitters `>=1.1.2,<2.0.0`를 함께 요구

classic은 core 1.4.7 이상을 요구하고, 0.3은 core 1.0 미만을 요구한다. 한 환경에 둘이 같이 설 자리가 없다. pip은 명령에 적힌 것만 설치하고 다른 패키지를 대신 지우지는 않는다. 그래서 core를 올리고, 남은 0.3 패키지는 호환되지 않는 채로 둔다.

![classic과 0.3의 core 범위가 겹치지 않는 구간](/assets/images/posts/2026-12-08-langchain-core-ranges.png)

1.x를 새로 설치하면 `pip install langchain` 한 줄에 langgraph까지 함께 들어온다. 1.5.2가 langgraph `>=1.2.12,<1.3.0`을 직접 요구하기 때문이다. "랭체인만 깔았는데 랭그래프가 왜 있냐"는 질문이 나오는 자리다. 두 패키지를 어떻게 나눠 쓰는지는 [랭체인 랭그래프 차이](/2026/12/02/langchain-langgraph-difference/)에 따로 적어 두었다.

## 프로젝트 형편에 따라 갈리는 세 갈래

| 지금 상태 | 할 일 |
| --- | --- |
| 새로 시작하고 에이전트만 쓴다 | langchain 1.x 그대로. classic은 넣지 않는다 |
| 0.3 코드를 당장 못 고친다 | 0.3 계열로 고정하고 venv를 따로 판다 |
| classic으로 옮기기로 했다 | 빈 venv에서 새로 깔고 import를 바꾼 뒤 확인한다 |

0.3에 머무는 쪽은 상한을 직접 잡아야 한다. 상한이 없으면 다음 `pip install`이 다시 core를 올린다.

```text
$ pip install "langchain<1.0" "langchain-core<1.0" "langchain-text-splitters<1.0"
```

이 조합은 0.3.30까지 올라가고, 그 환경에서 `LLMChain`, `create_retrieval_chain`, `PromptTemplate` 세 임포트가 모두 그대로 동작하는 것을 확인했다. 대신 여기에 classic을 같이 넣으면 이번에는 반대쪽이 무너진다. 같은 환경에서 `pip install langchain-classic`을 따로 치면 classic 1.1.0은 종료 코드 0으로 설치되는데, 그 과정에서 core가 1.9.2로 다시 올라가고, 방금 0.3.30으로 맞춰 둔 langchain 패키지가 호환되지 않는 상태로 남는다. classic을 포기하거나 환경을 나누는 길밖에 없다. 두 세대를 한 환경에 밀어 넣으려는 시도가 바로 위에서 본 사고다. 환경을 나누는 기본기는 [pip이 거부하는 조건과 환경별로 다른 답](/2026/12/07/externally-managed-environment/)에 정리해 두었다.

## classic으로 옮긴 코드가 실제로 도는지

import가 되는 것과 코드가 도는 것은 다른 문제다. 옮긴 체인에 가짜 모델을 물려 한 번 돌려 봤다.

```python
from langchain_classic.chains import LLMChain
from langchain_core.prompts import PromptTemplate
from langchain_core.language_models.fake import FakeListLLM

chain = LLMChain(
    llm=FakeListLLM(responses=["가짜 응답"]),
    prompt=PromptTemplate.from_template("{topic} 설명"),
)
print(chain.invoke({"topic": "x"}))
```

```text
LangChainDeprecationWarning: The class `LLMChain` was deprecated in LangChain
0.1.17 and will be removed in 2.0.0. Use `RunnableSequence, e.g., `prompt | llm``
instead.
{'topic': 'x', 'text': '가짜 응답'}
```

돌아간다. 대신 클래스가 직접 자기 은퇴 시점을 알린다. classic은 0.3 코드를 살려 두는 임시 거처지 새 코드를 지을 자리가 아니다. 새로 만드는 파이프라인은 `prompt | llm` 같은 LCEL 조합이나 1.x의 `create_agent`로 쓰는 편이 낫다.

## 지금 환경이 어느 쪽인지 확인하는 순서

```text
$ python -c "import langchain, langchain_core; print(langchain.__version__, langchain_core.__version__)"
1.5.2 1.9.2
$ python -c "import langchain_core.memory"
ModuleNotFoundError: No module named 'langchain_core.memory'
```

첫 줄에서 두 값이 같은 세대인지 본다. 앞이 0.3이고 뒤가 1.x라면 섞인 상태이니, 지금 나오는 오류는 내 코드와 상관없는 것이다. venv를 나눈 뒤 다시 확인하는 편이 빠르다. `which python`과 `pip -V`가 가리키는 경로가 다르면 그것부터 정리해야 한다.

## 남는 것

- 오류 문장이 두 가지인 것은 1.x가 어떤 모듈은 통째로, 어떤 모듈은 이름만 들어냈기 때문이다. 처방은 둘 다 "옮겨 간 패키지에서 부른다"로 같다.
- classic 두 줄은 1.x 위에서 새로 시작한 프로젝트에서만 끝이다. 0.3 프로젝트에서는 core가 1.x로 올라가 `langchain_core.memory` 오류로 바뀐다.
- `Successfully installed`와 종료 코드 0은 코드가 도는지 말해 주지 않는다. 설치 뒤 import를 한 번, 실행을 한 번 확인해야 한다.
- classic은 2.0.0에서 사라진다고 스스로 예고한다. 옛 코드를 붙잡아 두는 동안 새 코드는 LCEL이나 `create_agent`로 쓴다.

LangChain 쪽 글은 [LangChain 카테고리](/categories/langchain/)에 모아 두었다.
