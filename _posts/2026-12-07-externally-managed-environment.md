---
layout: post
title: "error: externally-managed-environment — pip이 거부하는 조건과 환경별로 다른 답"
description: "우분투 24.04, Homebrew, uv로 설치한 파이썬에서 pip install이 막히는 건 표준 라이브러리 폴더의 EXTERNALLY-MANAGED 파일 때문입니다. 그 파일의 Error 값이 안내문을 바꾸는 것과, --user는 막히고 --target·--prefix는 통과하는 조건을 pip 24.3.1에서 직접 확인했습니다."
date: 2026-12-07 09:20:00 +0900
category: python
tags: [pip, pep668, venv, ubuntu, python]
level: intermediate
image: "/assets/images/posts/2026-12-07-externally-managed-env-marker.png"
---

`error: externally-managed-environment`는 pip이 고장 난 것이 아니다. 이 파이썬의 패키지는 운영체제나 다른 도구가 관리한다는 표시가 표준 라이브러리 폴더에 붙어 있고, pip이 설치 전에 그 표시를 읽고 멈춘 것이다. 그래서 pip을 올리거나 지웠다 다시 깔아도 같은 문장이 그대로 나온다. 답은 pip을 설득하는 쪽이 아니라, 그 파이썬에 넣지 않는 환경을 만드는 쪽에 있다.

아래 출력은 2026년 12월 7일 `uv python install 3.12`로 설치한 CPython 3.12.11과 거기 딸린 pip 24.3.1에서 직접 돌린 것이다. 마커 파일 내용을 바꿔 가며 같은 명령의 출력이 어떻게 달라지는지도 확인했고, 마커를 원래대로 되돌린 뒤 다시 측정했다.

## 안내문에서 마커가 정하는 줄은 ╰─> 뒤 문장 하나

uv로 파이썬을 설치하면 표준 라이브러리 폴더에 파일 하나가 같이 들어온다.

```text
$ python3 -c "import sysconfig; print(sysconfig.get_path('stdlib'))"
/home/user/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu/lib/python3.12

$ cat .../lib/python3.12/EXTERNALLY-MANAGED
[externally-managed]
Error=This Python installation is managed by uv and should not be modified.
```

이 파일의 이름과 형식, pip이 따라야 하는 검사 규칙은 packaging.python.org의 [Externally Managed Environments 명세](https://packaging.python.org/en/latest/specifications/externally-managed-environments/)에 있다. 원 제안은 [PEP 668](https://peps.python.org/pep-0668/)이다.

이 파이썬으로 `requests`를 설치하면 이렇게 끝난다.

```text
$ python3 -m pip install requests
error: externally-managed-environment

× This environment is externally managed
╰─> This Python installation is managed by uv and should not be modified.

note: If you believe this is a mistake, please contact your Python installation or OS distribution provider. You can override this, at the risk of breaking your Python installation or OS, by passing --break-system-packages.
hint: See PEP 668 for the detailed specification.
```

`╰─>` 뒤 문장은 pip이 만든 것이 아니라 방금 본 파일의 `Error` 값이다. 그 줄을 지우고 같은 명령을 다시 돌리면 문장이 pip 기본값으로 바뀐다.

```text
× This environment is externally managed
╰─> The Python environment under /home/user/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu is managed externally, and may not be
    manipulated by the user. Please use specific tooling from the distributor of
    the Python installation to interact with this environment instead.
```

우분투에서 보는 긴 안내문도 같은 자리다. 데비안이 마커에 넣는 문장을 그 파일에 넣고 돌리면 화면이 이렇게 바뀐다.

```text
× This environment is externally managed
╰─> To install Python packages system-wide, try apt install
    python3-xyz, where xyz is the package you are trying to
    install.

    If you wish to install a non-Debian-packaged Python package,
    create a virtual environment using python3 -m venv path/to/venv.
    ...
    See /usr/share/doc/python3.12/README.venv for more information.
```

우분투와 Homebrew에서 안내문이 다른 이유가 여기 있다. Homebrew는 formula가 `EXTERNALLY-MANAGED`를 직접 쓰면서 "try brew install xyz"로 시작하는 문장을 넣는다. 검색해서 나온 캡처가 서로 다른 건 대개 pip 버전이 달라서가 아니라, 각 배포판이 마커에 적어 둔 문장이 달라서다. `error:` 첫 줄과 `× This environment is externally managed` 줄, `note:`·`hint:`는 어느 마커를 만나든 pip이 그대로 붙이는 문장이다. 마커가 정하는 것은 `╰─>` 뒤 문장 하나다.

![마커가 정하는 것은 ╰─> 뒤 문장 하나 — × 줄과 note:·hint:는 pip이 고정으로 붙인다](/assets/images/posts/2026-12-07-externally-managed-env-marker.png)

## 막히는 명령, 통과하는 명령

pip은 설치를 시작하기 전에 두 가지를 본다. 지금 가상환경 안에서 도는지(`sys.prefix`와 `sys.base_prefix`가 같은지), 그리고 표준 라이브러리 폴더에 마커가 있는지다. 가상환경 안이면 마커가 있어도 검사를 건너뛰고, 가상환경 밖이면서 마커가 있으면 멈춘다. pip 24.3.1의 install 명령에는 예외가 하나 더 적혀 있다.

```text
# Specifying --root, --target, or --prefix disables the check, since there's no
# reliable way to locate the EXTERNALLY-MANAGED file for those cases. An
# exception is also made specifically for "--dry-run --report" for convenience.
```

같은 파이썬에서 명령만 바꿔 가며 확인한 결과다.

| 명령 | 결과 |
| --- | --- |
| `pip install six` | 막힘 |
| `pip install --user six` | 막힘 |
| `pip uninstall six` | 막힘 |
| `pip download six` | 통과 |
| `pip index versions six` | 통과 |
| `pip install --target DIR six` | 통과 |
| `pip install --prefix DIR six` | 통과 |
| `pip install --dry-run --report r.json six` | 통과 |
| `pip install --break-system-packages six` | 통과 |

![같은 파이썬에서 명령만 바꿨을 때 갈리는 결과](/assets/images/posts/2026-12-07-externally-managed-blocked-passed.png)

`pip download`와 `pip index versions`는 애초에 설치가 아니라서 검사 대상이 아니다. 막히는 줄 알고 지우지 않아도 된다. `--dry-run`도 설치를 흉내 내는 것뿐이지만 `--report`를 같이 주지 않으면 검사에서 멈춘다. CI에서 설치 계획만 뽑아 두는 단계가 있다면 이 조합이 쓸모가 있다.

## --user가 통하지 않는 이유, --target이 통하는 이유

예전 글에 흔히 나오는 "sudo 대신 `--user`를 쓰라"가 지금은 통하지 않는다. `--user`는 파일이 들어갈 위치만 사용자 홈으로 바꿀 뿐, 지금 이 인터프리터에 설치한다는 사실은 그대로다. pip은 그 경로까지 계산하기 전에 마커를 먼저 읽고 멈춘다.

반대로 `--target`과 `--prefix`는 인터프리터의 기본 설치 경로를 쓰지 않는다. pip이 "어느 파이썬의 관리 영역인지 확인할 수 없는 설치"로 보고 검사를 건너뛴다. 그래서 마커가 붙은 시스템 파이썬에서도 특정 폴더에만 패키지를 풀 수 있다.

```text
$ python3 -m pip install --target ~/pylibs openpyxl
$ PYTHONPATH=~/pylibs python3 report.py
```

시스템을 건드리지 않고 스크립트 하나에만 라이브러리를 붙이는 방법이다. 대신 의존성은 같이 계산되지 않고, 콘솔 스크립트는 PATH에 안 잡히고, 같은 패키지를 여러 폴더에 두면 어느 쪽이 먼저 잡히는지 헷갈린다. 프로젝트가 두 개를 넘어가면 venv가 낫다.

## 마커가 붙은 파이썬과 그렇지 않은 파이썬

배포판이 자기 패키지와 충돌하지 않도록 붙이는 표시라, 같은 버전의 파이썬이라도 어디서 왔느냐에 따라 갈린다.

| 어디서 온 파이썬 | 마커 | 위치·근거 |
| --- | --- | --- |
| 우분투 24.04 (3.12) | 있음 | `/usr/lib/python3.12/EXTERNALLY-MANAGED` |
| 데비안 12 (3.11)·13 (3.13) | 있음 | stdlib 폴더, `libpython3.x-stdlib` 패키지 소유 |
| 우분투 22.04 (3.10) | 없음 | 예전 배포판은 붙이지 않음 |
| Homebrew (macOS) | 있음 | python formula가 직접 작성 |
| uv로 설치한 파이썬 | 있음 | `Error=This Python installation is managed by uv …` |
| python:3.12 공식 Docker 이미지 | 없음 | 소스 빌드로 `/usr/local`에 설치 |
| 소스에서 직접 빌드·pyenv 빌드 | 없음 | 명세상 선택 사항 |

이 표가 실제로 갈리는 지점은 컨테이너다. `ubuntu:24.04` 위에서 `apt install python3-pip` 후 `pip install`을 하면 막히고, `python:3.12-slim` 위에서는 같은 명령이 그대로 된다. 두 이미지의 차이는 파이썬을 어디서 가져왔느냐뿐이다. 공식 이미지는 소스에서 `--with-ensurepip`로 빌드해 `/usr/local`에 넣기 때문에 마커가 없다. Dockerfile을 고치지 않고 이미지만 바꿔서 해결되는 경우가 여기 해당한다.

## uv로 설치한 파이썬에서 막힐 때

2026년에 이 에러를 새로 만나는 자리는 uv 쪽이 많다. `uv python install`로 파이썬을 받아 두고 그 파이썬에 pip으로 뭔가를 넣으려는 순간 막힌다. uv 자신도 같은 마커를 읽고 거부한다.

```text
$ uv pip install --python ~/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu/bin/python3 six
Using Python 3.12.11 environment at: /home/user/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu
error: The interpreter at /home/user/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu is externally managed, and indicates the following:

  This Python installation is managed by uv and should not be modified.

Consider creating a virtual environment with `uv venv`.
```

가상환경 없이 `uv pip install`만 치면 다른 문장이 나온다.

```text
error: No virtual environment found; run `uv venv` to create an environment, or pass `--system` to install into a non-virtual environment
```

uv가 관리하는 파이썬은 uv가 설치와 교체를 맡는 폴더다. 그 안에 pip으로 넣은 패키지는 uv의 관리 밖에 있으니, 버전을 올리거나 다시 설치할 때 함께 챙겨지지 않는다. uv를 쓰고 있다면 `uv venv .venv` 뒤에 `uv pip install`이나 `uv add`로 넣는 쪽이 맞다.

## 무엇을 설치하느냐로 갈리는 세 갈래

| 설치하려는 것 | 쓸 것 | 이유 |
| --- | --- | --- |
| 코드에서 import할 라이브러리 | 프로젝트 폴더의 venv | 프로젝트별 버전 고정, 지우면 원상복구 |
| 터미널에서 실행할 도구 | pipx | 도구마다 전용 환경, 실행 파일만 PATH에 |
| OS 기능과 함께 써야 하는 모듈 | `apt install python3-이름` | apt가 보안 업데이트까지 관리 |

라이브러리는 venv가 기본이다.

```text
$ python3 -m venv .venv
$ source .venv/bin/activate
$ python -m pip install torch
```

우분투에서 venv를 처음 만들 때 두 번째 오류를 만나기 쉽다. `ensurepip`가 빠진 최소 설치 이미지라 venv 안에 pip을 못 넣는다. 안내문에 나오는 대로 `python3.12-venv`나 `python3-full`을 설치한다. 이때 `.venv` 폴더가 반쯤 만들어진 채 남는데, `activate`는 되지만 pip이 없어서 다시 시스템 pip이 불려 같은 에러가 난다. 설치한 뒤에는 폴더를 지우고 새로 만드는 편이 확실하다.

터미널 도구는 pipx로 넣는다. `black`, `yt-dlp`, `huggingface-cli`처럼 프로젝트 코드에서 import하지 않고 명령으로만 쓰는 것들이다. 관련해서 CLI 이름이 바뀌며 생긴 오류는 [huggingface-cli command not found](/2026/12/04/huggingface-cli-command-not-found/)에 따로 적어 두었다.

`apt install python3-numpy` 같은 배포판 패키지는 버전이 출시 시점에 고정된다. ROS 2나 `python3-gi`처럼 apt로 깔린 프레임워크와 같이 돌아야 하는 경우에 맞고, 최신 버전이 필요한 AI 라이브러리에는 맞지 않는다. 둘 다 필요하면 `python3 -m venv --system-site-packages .venv`로 시스템 패키지를 보는 venv를 만든다.

## --break-system-packages를 쓸 때 확인할 것

플래그를 붙이거나 환경 변수를 주거나 pip 설정 파일에 넣으면 검사를 끌 수 있다.

```text
$ pip install --break-system-packages openpyxl
$ PIP_BREAK_SYSTEM_PACKAGES=1 pip install openpyxl

# ~/.config/pip/pip.conf
[global]
break-system-packages = true
```

배포판마다 태도가 다르다. Homebrew의 마커는 플래그를 쓰겠다면 `--user`도 함께 주라고 직접 적어 둔다. "Failure to do this can result in a broken Homebrew installation." 데비안 쪽 마커에는 그런 권고가 없고 venv와 pipx로 안내한다. 어느 쪽이든 검사를 끄는 것이지 문제를 푸는 것이 아니다. apt가 관리하는 패키지와 같은 이름의 모듈을 pip 쪽 경로에 넣으면, 그 모듈을 쓰는 OS 도구가 조용히 다른 버전을 잡게 된다. 배포판이 이 장치를 만든 이유가 그것이다.

마커 파일을 지우는 방법도 검색에 자주 나온다. 데비안 계열에서 그 파일은 `libpython3.x-stdlib` 패키지에 속해 있어, 그 패키지가 업데이트되면 다시 생긴다. 지운 자리에 무엇이 있었는지 잊은 채로 다음 업데이트를 맞는 게 더 나쁘다.

## 지금 쓰는 파이썬이 마커를 갖고 있는지 확인

```text
$ python3 -c "import os,sysconfig; p=os.path.join(sysconfig.get_path('stdlib'),'EXTERNALLY-MANAGED'); print(p, os.path.isfile(p))"
$ python3 -c "import sys; print(sys.prefix != sys.base_prefix)"
$ pip -V
```

첫 줄이 `True`면 마커가 있고, 둘째 줄이 `True`면 지금 가상환경 안이다. 셋째 줄이 중요하다. `pip -V`가 가리키는 경로가 `which python3`와 다르면, 마커 없는 파이썬에 넣는다고 생각하면서 실제로는 다른 파이썬의 pip이 도는 중일 수 있다. 여러 파이썬을 깔아 둔 맥이나 WSL에서 흔하다. 설치가 엉뚱한 곳에 되고 나서야 알게 되는 경우가 많다.

## 남는 것

- 이 에러는 pip을 뚫는 문제가 아니라 어느 파이썬에 넣을지의 문제다. pip 버전과는 상관이 없다.
- 안내문에서 마커가 정하는 것은 `╰─>` 뒤 문장이고, `×` 줄과 `note:`·`hint:`는 pip이 고정으로 붙인다. 그래서 배포판마다 그 문장이 다르다.
- `--user`는 막히고 `--target`, `--prefix`, `pip download`는 통과한다. 검사가 언제 걸리는지 알면 명령을 바꿔 우회할 수 있고, 그게 늘 좋은 선택은 아니다.
- 시스템 파이썬에는 아무것도 넣지 않는 편이 오래 간다. 프로젝트는 venv, 도구는 pipx, 시스템과 붙어야 하는 모듈만 apt나 brew로.

같은 "설치는 됐는데 안 돌아간다" 계열로, 설치된 패키지와 런타임 버전이 어긋나 생기는 오류는 [NumPy 2에서 모듈이 안 열릴 때](/2026/12/06/numpy2-module-compiled-with-1x/)에 있다. 파이썬 쪽 글은 [Python 카테고리](/categories/python/)에 모아 두었다.
