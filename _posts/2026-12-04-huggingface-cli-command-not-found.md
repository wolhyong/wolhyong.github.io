---
layout: post
title: "huggingface-cli command not found — 2.5에서 hf로 옮긴 로그인과 다운로드"
description: "huggingface-cli는 1.0.0에서 사라졌고 지금은 hf만 남았습니다. 브라우저 승인으로 바뀐 로그인, HF_TOKEN이 저장 토큰을 이기는 순서, 로그인 안 함과 미승인이 같은 문구로 뭉개지는 이유, 1.0.x에서 hf가 죽는 조합을 직접 실행해 확인했습니다."
date: 2026-12-04 09:30:00 +0900
category: huggingface
tags: [huggingface-hub, cli, token, migration, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-04-hf-cli-three-generations.png"
---

`huggingface-cli command not found`. 예전 블로그의 명령을 그대로 붙였을 때 나오는 첫 줄이다. 명령이 지워진 게 아니라 이름이 `hf`로 바뀌었고, `huggingface-cli`라는 이름은 2025년 10월 27일에 나온 `huggingface_hub` 1.0.0에서 완전히 빠졌다. 지금 최신인 2.5.0(2026-11-26)에는 `hf`만 있다.

문제는 이게 갑자기 터진다는 점이다. 0.36까지는 `huggingface-cli`가 경고만 띄우고 그대로 돌아갔다. 그 환경에서 만든 스크립트와 CI 설정이, transformers를 새로 깔거나 도커 이미지를 다시 빌드한 날부터 한꺼번에 죽는다.

확인 기준일은 2026년 12월 4일이다. `huggingface_hub` 0.36.0·1.0.0·2.5.0을 각각 새 가상환경에 설치해 명령과 오류를 직접 실행했고, 파이썬은 3.12.16을 썼다. 로그인은 계정이 없어서 브라우저 승인까지 끝내지 못했고, 그 부분만 공식 문서를 근거로 적었다.

![0.34에서 hf가 추가되고 1.0에서 huggingface-cli가 빠지기까지, 세 버전의 명령 구성](/assets/images/posts/2026-12-04-hf-cli-three-generations.png)

## 지금 쓰는 명령은 hf 하나다

옛 `huggingface-cli <하위 명령>`을 지금 명령으로 옮기면 이렇다.

| 옛 하위 명령 | 지금 명령 |
| --- | --- |
| `login` | `hf auth login` |
| `whoami` | `hf auth whoami` |
| `download` | `hf download` |
| `upload` | `hf upload` |
| `repo create` | `hf repos create` |
| `scan-cache` | `hf cache list` |
| `delete-cache` | `hf cache rm` |
| `env` | `hf env` |

이름만 바뀐 게 아니라 절차가 바뀐 것도 있다. `login`은 토큰을 붙여넣는 방식에서 브라우저 승인으로 넘어갔고, `repo`는 `repos`가 됐다. `scan-cache`와 `delete-cache`는 `cache list`·`cache rm`으로 이름이 바뀌었다.

`upload-large-folder`는 옮겨가지 않고 없어졌다. `hf upload-large-folder`를 치면 이렇게 나온다.

```text
Error: No such command 'upload-large-folder'.
```

큰 폴더는 이제 `hf upload`가 처리한다. 캐시 쪽은 이름이 더 많이 바뀌었다. 중간에 멈춘 다운로드를 치우는 `hf cache prune`과 체크섬을 확인하는 `hf cache verify`가 새로 붙었다.

플래그도 일부 사라졌다. 2023~2024년 글에 자주 보이는 `--local-dir-use-symlinks`는 이제 없는 옵션이다.

```text
Error: No such option '--local-dir-use-symlinks'.
Did you mean: --local-dir?
```

## 언제 사라졌나

바뀐 시점은 휠 파일 안의 `entry_points.txt`로 확인했다. 실행 파일이 어떤 모듈을 부르는지 적힌 파일이다.

| 버전 | 날짜 | 콘솔 명령 |
| --- | --- | --- |
| 0.33.0 | 2025-06-11 | `huggingface-cli`만 |
| 0.34.0 | 2025-07-25 | `hf` 추가, 둘 다 |
| 1.0.0 | 2025-10-27 | `hf`만 |
| 2.5.0 | 2026-11-26 | `hf`만 |

0.34.0의 파일에는 `hf`와 `huggingface-cli`가 같이 있다.

```text
hf = huggingface_hub.cli.hf:main
huggingface-cli =
  huggingface_hub.commands.huggingface_cli:main
```

1.0.0의 파일에서 `huggingface-cli` 줄이 빠지고 `hf`와 `tiny-agents`만 남는다. 같은 파일을 비교하면 제거 시점이 버전 표와 정확히 맞는다.

0.36.0에서는 아직 돌아간다. 대신 실행할 때마다 노란 경고가 붙는다.

```text
⚠️ Warning: 'huggingface-cli login' is deprecated.
Use 'hf auth login' instead.
```

이 경고를 보고 넘긴 환경이 아직 많다. 경고는 종료 코드를 바꾸지 않으니 CI도 초록불로 지나간다. 그러다 `pip install -U transformers` 한 번에 막힌다.

## 새 가상환경에서 갑자기 터지는 이유

`transformers` 5.25.1(2026-12-02)의 의존성은 `huggingface-hub>=2.4.0,<3.0`이다. 빈 가상환경에 `pip install transformers`를 하면 해석 결과가 이렇게 나온다.

```text
Collecting huggingface-hub<3.0,>=2.4.0
  (from transformers)
  Downloading huggingface_hub-2.5.0-py3-none-any.whl
```

2.4.0 이상이면 `huggingface-cli`가 없는 세대다. `transformers` 말고도 `datasets` 5.2.0이 `>=1.31.0`, `sentence-transformers` 6.3.0이 `>=1.3.0`을 요구한다. 어느 쪽으로 깔아도 1.0.0 위로 올라간다.

옛 글에 있는 `pip install "huggingface_hub[cli]"`도 이제 의미가 없다. 2.5.0이 정의한 추가 패키지 목록은 `all`, `dev`, `fastai`, `gradio`, `hf-xet`, `mcp`, `oauth`, `quality`, `testing`, `torch`, `typing`이고 `cli`는 없다. 붙여도 결과는 `pip install huggingface_hub`와 같다.

폴백으로 알려진 `python -m huggingface_hub.hf_cli`도 안 된다.

```text
No module named huggingface_hub.hf_cli
```

이 경로는 0.36.0에서도 없었다. 원래 모듈은 `huggingface_hub.commands.huggingface_cli`였고, 1.0.0에서 그 패키지째 사라졌다. 지금 되는 경로는 `python -m huggingface_hub.cli.hf`다. PATH에 `hf`가 안 잡힐 때 쓸 수 있는 유일한 우회로다.

```bash
python -m huggingface_hub.cli.hf version
```

## 로그인이 토큰 붙여넣기에서 브라우저 승인으로

`hf auth login`을 치면 이제 토큰을 붙여넣으라고 하지 않는다. 방식부터 고르게 한다.

```text
? How would you like to log in?
> Log in with your browser
  Paste an access token
```

브라우저를 고르면 주소와 짧은 코드가 나온다. 주소를 열고 코드를 넣어 승인하면 CLI가 토큰을 받아 저장한다. 공식 문서 기준으로 이 토큰에는 만료 시간이 있고, 쓰는 동안 자동으로 갱신된다. 활성 토큰 파일은 예전 그대로인데, 옆에 목록 파일이 하나 늘었다.

```text
~/.cache/huggingface/token          (활성 토큰)
~/.cache/huggingface/stored_tokens  (이름 붙은 토큰 목록)
```

`stored_tokens`가 새로 생긴 파일이다. 계정을 여러 개 오가거나 조직 토큰과 개인 토큰을 같이 두는 걸 전제로 만들었다. 그래서 `hf auth` 아래에 명령이 늘었다.

| 명령 | 하는 일 |
| --- | --- |
| `hf auth list` | 저장된 토큰 목록 |
| `hf auth switch` | 활성 토큰 바꾸기 |
| `hf auth token` | 활성 토큰을 그대로 출력 |
| `hf auth revoke` | 토큰 폐기(로그인 불필요) |

`hf auth token`은 이름 그대로 토큰 원문을 표준출력으로 뱉는다. 디버깅용으로 쓰고, CI 로그나 이슈에 붙이지 않는 게 맞다. 반대로 `hf auth revoke`는 로그인 없이도 돌아간다. 토큰이 새어 나갔을 때 먼저 로그인부터 고민할 필요가 없다는 뜻이다.

토큰을 직접 넣는 방식은 남아 있다. 스크립트에서는 이쪽만 쓴다.

```bash
hf auth login --token "$HF_TOKEN"
```

`--add-to-git-credential`은 기본값이 꺼짐이다. git 명령을 직접 치지 않으면 켤 이유가 없다.

주의할 점이 하나 있다. `hf auth login`을 입력 없이 그냥 실행하면 브라우저 승인을 기다리며 멈춰 있다. CI에 이 줄을 넣으면 실패하지 않고 타임아웃까지 매달린다. 실제로 표준입력을 닫고 돌려 봤는데 끝나지 않아 중간에 끊었다. 사람이 앉아 있는 터미널이 아니면 `--token`을 붙인다.

## HF_TOKEN이 저장한 토큰을 이긴다

토큰을 찾는 순서는 환경변수, 파일, 코랩 시크릿 순이다. 환경변수가 1순위라는 걸 CLI가 직접 알려준다.

```text
$ HF_TOKEN=hf_invalidtoken hf auth whoami
Error: Invalid user token.
The token from HF_TOKEN environment variable is invalid.
Note that HF_TOKEN takes precedence over `hf auth login`.
```

로그인을 멀쩡히 해 둔 계정이 있는데 다른 계정으로 올라가는 사고는 대개 이 순서 때문이다. 특히 `hf auth logout`은 환경변수를 건드리지 않는다. 공식 문서도 그렇게 적어 두었다. 로그아웃했는데 `whoami`가 계속 계정을 돌려주면 `HF_TOKEN`이 남아 있는지부터 본다.

```bash
env | grep -i "^HF_TOKEN\|^HUGGING_FACE_HUB_TOKEN"
```

예전 이름인 `HUGGING_FACE_HUB_TOKEN`도 아직 읽는다. 둘 다 있으면 `HF_TOKEN`이 이긴다.

지금 상태는 `hf env`로 한 번에 볼 수 있다.

```text
- huggingface_hub version: 2.5.0
- Token path ?: /home/me/.cache/huggingface/token
- Has saved token ?: False
- Run by AI agent ?: No
- HF_STORED_TOKENS_PATH: .../stored_tokens
- HF_HUB_OFFLINE: False
```

`Has saved token` 값만으로는 토큰이 파일에 있는지 환경변수에서 오는지 알 수 없다. `HF_TOKEN=hf_invalidtoken hf env`로 돌려 보면 파일에 아무것도 없는데도 이 값이 `True`로 바뀐다. 어디서 온 토큰인지 확인하려면 환경변수를 직접 보는 수밖에 없다.

## 같은 문구, 다른 원인

가장 시간을 잡아먹는 부분이다. 게이트 모델을 토큰 없이 받아 보면 이 한 줄이 나온다.

```text
$ hf download meta-llama/Llama-3.2-1B
Error: Access denied.
Model 'meta-llama/Llama-3.2-1B' requires approval.
```

문구대로 읽으면 "승인 신청을 해야 한다"가 된다. 그런데 토큰을 아예 안 넣은 경우도, 만료된 토큰을 넣은 경우도 같은 문구가 나온다. `HF_TOKEN=hf_invalidtoken`으로 실행해도 결과는 위와 똑같았다. 로그인을 안 한 사람이 게이트 승인 페이지부터 찾아가게 만드는 구조다.

![원인 셋이 한 문구로 합쳐진다 — 토큰 없음, 무효 토큰, 미승인이 같은 문장을 낸다](/assets/images/posts/2026-12-04-hf-cli-one-message.png)

진짜 원인은 숨은 예외에 남아 있다. `HF_DEBUG=1`을 붙이면 전체 트레이스백이 나온다.

```text
huggingface_hub.errors.GatedRepoError: 401 Client Error.
Access to model meta-llama/Llama-3.2-1B is restricted.
You must have access to it and be authenticated
to access it. Please log in.
```

0.36.0에서는 이 트레이스백이 기본 출력이었다. 2.x CLI가 사람이 읽기 좋은 한 줄로 줄이면서, 서로 다른 원인 세 개가 같은 문장으로 합쳐졌다. 편해진 만큼 구분은 사라졌다.

원인을 가르는 순서는 이렇게 잡는다.

1. `hf auth whoami`로 지금 계정을 확인한다. `Not logged in`이면 승인 문제가 아니다.
2. `HF_TOKEN`이 설정돼 있으면 잠시 해제하고 다시 시도한다.
3. 그래도 같은 문구면 브라우저에서 해당 모델 페이지의 승인 상태를 본다.

이름이 틀린 경우는 문구가 다르다. 이건 구분이 된다.

```text
Error: Model 'wolhyong-nonexistent/...' not found.
If the repo is private, make sure you are authenticated
and your token has the required permissions.
```

네트워크가 막힌 환경은 또 다른 문구다.

```text
Error: Local entry not found. Cannot reach
https://huggingface.co/api/models/...:
offline mode is enabled.
```

`HF_HUB_OFFLINE=1`이 켜져 있을 때 나오는 문구다. 망이 막힌 경우에는 같은 `Local entry not found` 뒤에 `[Errno 111] Connection refused`처럼 연결 오류가 붙는다. 어느 쪽이든 캐시에 없는 파일만 실패하고 이미 받아 둔 파일은 그대로 열린다.

## 1.0.x에 고정한 프로젝트에서 hf가 죽는 조합

버전을 1.0.0으로 고정한 프로젝트도 있다. 새 가상환경에 그 버전만 설치하고 `hf`를 실행하면 명령이 죽는다.

```text
File ".../huggingface_hub/cli/_cli_utils.py", line 23
  import click
ModuleNotFoundError: No module named 'click'
```

1.0.0은 `typer-slim`을 의존성으로 받는데, 그 시점의 CLI 코드는 `click`을 직접 import한다. 지금 `typer-slim` 0.24.0이 끌어오는 `typer` 0.29.3은 `click`을 요구하지 않는다. 그래서 1.0.0만 고정하면 `click`이 빠진 채로 설치되고, `hf`가 import 단계에서 죽는다.

해결은 둘 중 하나다.

```bash
pip install click
pip install -U "huggingface_hub>=2.5"
```

`click`을 넣으면 1.0.0에서도 `hf version`이 정상으로 돌아오는 걸 확인했다. 2.5.0은 `click>=8.4.2`를 직접 요구해서 이 조합 자체가 안 생긴다. 같은 1.0.0이라도 `click`이 이미 깔린 환경에서는 아무 증상이 없다. 그래서 "내 컴퓨터에서는 되는데"가 자주 나온다.

## 스크립트가 조용히 깨지는 지점

2.x CLI는 출력 형식을 자동으로 고른다. 사람이 치면 표와 색이 붙은 `human`, 에이전트가 부르면 탭으로 구분한 `agent`다. `hf env`의 `Run by AI agent ?`가 이 판단 결과다.

사람이 보던 표를 정규식으로 긁는 스크립트는 이때 어긋난다. 출력이 바뀌어도 오류가 안 나고 값만 다르게 들어오기 때문이다. 파싱할 거면 형식을 고정한다.

```bash
hf auth whoami --format json
hf models ls --search bert --limit 2 --json
```

업데이트 확인도 로그를 더럽힌다. 새 버전이 있으면 표준오류로 한 줄을 찍는다. 오프라인 CI에서는 꺼 두는 게 낫다.

```bash
export HF_HUB_DISABLE_UPDATE_CHECK=1
```

## 파이썬 코드는 그대로다

CLI만 바뀌었다. 파이썬 API는 이름도 시그니처도 그대로다. 2.5.0에서 확인한 값은 이렇다.

```python
from huggingface_hub import login, snapshot_download

login(token="hf_...")
path = snapshot_download(
    "meta-llama/Llama-3.2-1B",
    allow_patterns=["*.json"],
    dry_run=True,
)
```

`login(token=...)`, `snapshot_download(...)`, `GatedRepoError`·`RepositoryNotFoundError` 같은 예외 클래스 이름도 0.36.0과 같다. 그래서 CLI 스크립트만 고치면 되고, 라이브러리를 쓰는 코드는 손대지 않아도 된다.

`dry_run=True`는 2.x에서 받을 파일 목록만 돌려준다. 큰 모델을 받기 전에 용량과 파일명을 먼저 보는 용도로 쓸 만하다.

남는 건 셋이다. `huggingface-cli`는 1년 넘게 없는 명령이고, 새 환경일수록 먼저 터진다. 명령은 `hf`로 바꾸고, CI는 `--token`으로 로그인하고, 게이트 오류가 나면 승인 신청 전에 `whoami`와 `HF_TOKEN`부터 확인한다. 같은 문제를 패키지 이름 쪽에서 겪은 사례는 [제미나이 SDK 세 갈래](/2026/12/03/gemini-python-sdk-migration/)에, 모델을 받아 쓰는 쪽은 [랭체인과 랭그래프 비교](/2026/12/02/langchain-langgraph-difference/)에 적어 두었다. `python -m` 경로가 왜 패키지마다 다른지는 [모듈과 패키지 글](/2023/02/20/python-intermediate-08-modules-packages/)에서 다뤘다.
