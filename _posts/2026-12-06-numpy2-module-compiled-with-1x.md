---
layout: post
title: "NumPy 2에서 모듈이 안 열릴 때 — numpy<2로 내려도 안 되는 이유"
description: "numpy 2를 설치한 뒤 cv2나 pandas가 열리지 않으면 1.x로 빌드된 C 확장이 원인입니다. numpy<2로 내리라는 2024년 처방이 파이썬 3.13과 pandas 3.1에서 막히는 지점을 실제 설치 출력으로 확인하고, 어떤 모듈을 올려야 하는지 찾는 순서를 적었습니다."
date: 2026-12-06 09:50:00 +0900
category: python
tags: [numpy, pandas, opencv, python, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-06-numpy2-abi-warning.png"
---

numpy를 2로 올린 다음 cv2나 pandas를 import하면 아래 문장이 stderr에 먼저 찍히고, 그 아래에 다른 에러가 이어진다.

```text
A module that was compiled using NumPy 1.x cannot be run in
NumPy 2.5.5 as it may crash.
```

문장대로 읽으면 numpy가 문제인 것 같지만, 실제로는 그 모듈이 numpy 1.x의 C API로 빌드된 것이 문제다. numpy 쪽에는 잘못이 없고, 모듈이 numpy 2로 다시 빌드된 wheel을 내놓았는지가 갈림길이다.

2024년 상반기에 이 에러를 다룬 글은 대부분 `pip install "numpy<2"`로 끝난다. 지금 그 명령은 두 군데서 막힌다. 파이썬 3.13 이상에는 numpy 1.26.4 wheel이 없고, pandas 3.1부터는 numpy 2.0.2 이상을 요구한다. 아래 수치는 2026년 12월 6일 파이썬 3.12.16·3.11.13·3.13.5에 각각 새 가상환경을 만들어 직접 돌린 출력이다.

## 문장이 찍히는 자리

numpy 2.5.5가 깔린 환경에 opencv-python 4.9.0.80을 두고 import했다.

```text
$ python -c "import cv2"
A module that was compiled using NumPy 1.x cannot be run in
NumPy 2.5.5 as it may crash. To support both 1.x and 2.x
versions of NumPy, modules must be compiled with NumPy 2.0.
Some module may need to rebuild instead e.g. with 'pybind11>=2.12'.

If you are a user of the module, the easiest solution will be to
downgrade to 'numpy<2' or try to upgrade the affected module.
We expect that some modules will need time to support NumPy 2.
```

![경고 문장 뒤에서 갈리는 세 가지 결과](/assets/images/posts/2026-12-06-numpy2-abi-warning.png)

문장 다음에 실제로 죽는 지점은 패키지마다 다르다. 원인은 같은데 화면에 남는 마지막 줄이 셋으로 갈린다.

| 마지막에 보이는 문구 | 확인한 환경 |
| --- | --- |
| `AttributeError: _ARRAY_API not found` | cv2 4.9.0.80 + numpy 2.5.5 |
| `ImportError: numpy.core.multiarray failed to import` | 위와 같은 실행의 끝 |
| `ValueError: numpy.dtype size changed ... Expected 96 ... got 88` | pandas 2.0.3 + numpy 2.4.6 |

pandas 2.0.3은 위의 긴 문장 없이 곧바로 `ValueError`로 끝났다. 트레이스백 마지막 프레임은 `pandas/_libs/interval.pyx`다. pandas 본체 코드가 아니라 pandas에 들어 있는 C 확장이 numpy 2와 맞지 않는다는 뜻이다.

여기서 한 가지 더. 이 상태에서 `pip check`는 아무것도 알려주지 않는다.

```text
$ pip check
No broken requirements found.
```

opencv 4.9.0.80과 pandas 2.0.3의 메타데이터에 numpy 상한이 없어서, 설치된 목록만 보면 요구사항이 맞는다. pip는 wheel이 어느 numpy로 빌드됐는지 검사하지 않는다.

## 어느 모듈이 1.x로 빌드됐는지

긴 문장은 모듈 이름을 말해주지 않는다. 트레이스백의 마지막 프레임이 유일한 단서다. 후보가 여럿이면 하나씩 import해 보는 편이 빠르다.

```python
import importlib, importlib.util

for m in ["pandas", "cv2", "scipy", "sklearn",
          "matplotlib", "bottleneck", "pyarrow", "torch"]:
    if importlib.util.find_spec(m) is None:
        continue
    try:
        importlib.import_module(m)
        print("ok  ", m)
    except Exception as e:
        print("fail", m, type(e).__name__, e)
```

cv2만 깔린 환경에서 돌린 결과는 이렇다.

```text
fail cv2 ImportError numpy.core.multiarray failed to import
```

## 올리는 쪽이 먼저다

원인이 모듈 쪽에 있으니, 그 모듈의 numpy 2용 wheel이 나왔는지부터 본다. 기준은 PyPI 메타데이터에서 `numpy<2` 상한이 사라진 릴리스다. numpy 2.0.0rc1이 ABI를 고정한 2024년 4월 전후로 상한이 하나씩 빠졌다.

| 패키지 | numpy 2를 받는 첫 버전 | 출시 |
| --- | --- | --- |
| pandas | 2.2.2 | 2024-04-10 |
| scipy | 1.13.0 | 2024-04-02 |
| matplotlib | 3.8.4 | 2024-04-04 |
| bottleneck | 1.4.0 | 2024-06-17 |
| opencv-python | 4.10.0.84 | 2024-06-18 |

출시일은 PyPI 업로드 시각이다. opencv 4.10.0.84는 numpy 2.5.5에서 import까지 확인했다. 같은 cv2라도 4.9.0.80은 위처럼 실패하고, 4.10.0.84는 `cv2.__version__`을 정상으로 돌려준다.

상한도 같이 봐야 한다. scipy 1.13.0은 `numpy<2.3`이라 최신 numpy 2.5와 한 환경에 못 들어간다. 지금 최신 scipy 1.18.1은 `numpy>=2.0.0,<2.8`이다. 패키지를 올렸는데 pip이 numpy를 낮추려 한다면, 그 패키지가 아직 최신 numpy를 따라오지 못한 것이다.

한 가지 확인. 2024년 4월 이후 wheel은 numpy 1.x에서도 대개 그대로 돈다. pandas 2.2.2를 numpy 2.5.5에, opencv 4.10.0.84를 numpy 1.26.4에 각각 넣어 import되는 것을 확인했다. "올리면 다른 환경이 깨진다"는 걱정은 이 경우 대개 기우다.

## 내리기: 파이썬 3.12까지는 된다

올릴 wheel이 정말 없으면 numpy를 내린다. 파이썬 3.12 이하에서는 여전히 된다. pandas 2.0.3과 numpy 2.4.6이 깨져 있던 환경에서 `pip install "numpy<2"`를 실행했다.

```text
Successfully installed numpy-1.26.4
```

이후 pandas 2.0.3은 정상으로 import되고 합계도 계산한다.

```text
>>> import numpy, pandas
>>> numpy.__version__, pandas.__version__
('1.26.4', '2.0.3')
```

기준이 되는 1.26.4는 2024년 2월 5일에 나온 마지막 1.x다. wheel 태그를 보면 cp39, cp310, cp311, cp312뿐이다. pp39까지 해도 거기서 끝난다.

## 파이썬 3.13부터는 내리지도 못한다

3.13.5에 새 가상환경을 만들고 같은 명령을 넣었다.

```text
$ pip install "numpy<2"
Collecting numpy<2
  Downloading numpy-1.26.4.tar.gz (15.8 MB)
  ...
  Preparing metadata (pyproject.toml): finished with status 'error'
  error: subprocess-exited-with-error
  × Preparing metadata (pyproject.toml) did not run successfully.
error: metadata-generation-failed
```

설치 가능한 wheel이 없으니 소스 배포가 내려가고, meson 빌드가 메타데이터 단계에서 멈춘다. 반면 같은 환경에서 `pip install numpy`는 2.5.5를 바로 설치한다. numpy 2.5.5는 파이썬 3.12 이상을 요구한다.

그래서 3.13 이상에서는 선택지가 둘로 줄어든다. 문제의 모듈을 올리거나, 파이썬 3.12 이하 가상환경을 따로 만든다.

## pandas 3 환경에서 내리면 더 나빠진다

pandas 3.0.0은 2026년 1월 21일에 나왔고 numpy 1.26도 받았다. 3.1.0이 2026년 10월 22일에 `numpy>=2.0.2`로 올라섰다. 지금 `pip install pandas`가 설치하는 3.1.2도 같다.

pandas 3.1.2 + numpy 2.5.5 환경에서 `pip install "numpy<2"`를 넣으면 이렇게 된다.

```text
Uninstalling numpy-2.5.5:
  Successfully uninstalled numpy-2.5.5
ERROR: pip's dependency resolver does not currently take into account
all the packages that are installed. ...
pandas 3.1.2 requires numpy>=2.0.2; python_version < "3.14",
but you have numpy 1.26.4 which is incompatible.
Successfully installed numpy-1.26.4
```

ERROR와 Successfully installed가 같은 화면에 나온다. 설치는 끝났고, import에서 죽는다.

```text
ImportError: Please upgrade numpy to >= 2.0.2 to use this pandas version.
Your numpy version is 1.26.4.
...
ImportError: C extension: None not built. If you want to import pandas
from the source directory, you may need to run 'python -m pip install -ve .'
```

두 번째 문장은 소스 트리에서 실행할 때 나오는 안내다. 원인과 상관없는 곳을 보게 만든다. 이 경우는 `pip check`가 잡아준다.

```text
pandas 3.1.2 has requirement numpy>=2.0.2; python_version < "3.14",
but you have numpy 1.26.4.
```

## 내리면 같이 사라지는 것

numpy 2는 1.x에서 예고했던 이름을 실제로 지웠다. 경고를 없애려고 1.x로 내리면 코드의 다른 줄에서 터진다. numpy 2.5.5에서 확인한 문구다.

- `np.float_` → `AttributeError: np.float_ was removed in the NumPy 2.0 release. Use np.float64 instead.`
- `np.NaN` → 같은 형식으로 `np.nan`을 쓰라는 문장
- `np.string_` → `np.bytes_`를 쓰라는 문장
- `np.array(x, copy=False)` → `ValueError: Unable to avoid copy while creating an array as requested.`
- `np.in1d` → `AttributeError: module 'numpy' has no attribute 'in1d'`

`copy=False`가 특히 걸린다. 1.x에서는 복사가 필요하면 조용히 복사했는데, 2.x는 거부하고 `np.asarray()`로 바꾸라고 알려준다.

## 실제로 확인하는 순서

1. 트레이스백에서 numpy가 아닌 마지막 프레임의 패키지를 찾는다.
2. 그 패키지의 최신 릴리스 날짜와 `Requires-Dist`를 PyPI에서 확인한다. 2024년 4월 이후라면 numpy 2용 wheel일 가능성이 높다.
3. `pip install -U <패키지>` 후 다시 import한다.
4. 그래도 남으면 `pip check`로 어느 패키지가 numpy 버전을 붙잡고 있는지 본다.
5. 내려야 한다면 파이썬 3.12 이하인지 먼저 확인한다. 3.13 이상이면 3.12 가상환경을 따로 만드는 편이 빠르다.

![numpy 2 대응 릴리스와 파이썬 3.13의 벽](/assets/images/posts/2026-12-06-numpy2-version-timeline.png)

같은 뿌리의 문제를 다룬 글: SDK 세대가 바뀌며 클래스 이름이 사라진 쪽은 [제미나이 API 파이썬 코드가 안 돌 때](/2026/12/03/gemini-python-sdk-migration/), CLI 명령 이름이 바뀐 쪽은 [huggingface-cli command not found](/2026/12/04/huggingface-cli-command-not-found/). 파이썬 글은 [Python 카테고리](/categories/python/)에 모아 두었다.
