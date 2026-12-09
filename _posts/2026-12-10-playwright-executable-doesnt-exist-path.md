---
layout: post
title: "Playwright 설치했는데 Executable doesn't exist가 뜰 때 경로부터 읽기"
description: "Playwright의 Executable doesn't exist 문장 뒤에 붙는 절대 경로는 어느 브라우저를 어디서 찾았는지 알려줍니다. 2026-12-10에 Python 3.12.16과 playwright 1.65.3에서 문장을 직접 재현하고, 1.55.0의 browsers.json과 드라이버 소스로 리비전 번호와 캐시 위치, 도커 이미지 불일치 안내 문장까지 대조했습니다."
date: 2026-12-10 09:20:00 +0900
category: playwright
tags: [playwright, browser-install, executable-doesnt-exist, playwright-install, python]
level: intermediate
image: "/assets/images/posts/2026-12-10-playwright-path-three-parts.png"
---

`Executable doesn't exist at ...`는 브라우저 파일이 그 자리에 없다는 뜻이고, 문장 뒤에 붙은 절대 경로가 어느 브라우저를 어디서 찾았는지 그대로 알려준다. 원인은 대개 세 가지 중 하나다. 설치 명령을 한 번도 돌리지 않았거나, 돌렸는데 다른 사용자·다른 캐시 폴더에 들어갔거나, 패키지를 올려서 기대하는 리비전 번호가 바뀌었다. 그래서 이 오류는 검색보다 경로를 읽는 쪽이 빠르다. 경로를 세 토막으로 나눠 보고 `--dry-run`을 한 번 돌리면 십여 분 안에 어느 쪽인지 갈린다.

아래 문장과 숫자는 2026년 12월 10일 Python 3.12.16과 playwright 1.65.3(리눅스 컨테이너)에서 직접 실행해 받은 것, 같은 날짜에 확인한 패키지 안 node 드라이버 소스, 그리고 1.55.0 배포 파일의 `browsers.json`에서 가져왔다.

## 문장에 답이 들어 있다

브라우저를 하나도 설치하지 않은 상태에서 `chromium.launch()`를 부르면 이런 문장이 나온다. 캐시 위치를 빈 폴더로 바꿔서 재현했다.

```
Error
BrowserType.launch: Executable doesn't exist at
  /tmp/pw-empty/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell
```

경로는 원래 위 첫 줄에 이어서 한 줄로 나오는데, 읽기 쉽게 경로 앞에서 줄을 바꿔 적었다. 예외 이름이 `Error`로 찍히는 것도 기억해 두면 좋다. 같은 오류처럼 보이면서 `TargetClosedError`로 찍히는 경우가 뒤에 나오는데, 그 둘은 원인이 다르다. 이어서 이런 상자가 붙는다.

| 상자 안의 문장 | 뜻 |
| --- | --- |
| `Looks like Playwright was just installed or updated.` | 설치한 적이 없거나, 업데이트 직후라고 본다 |
| `Please run the following command to download new browsers:` | 아래 명령을 돌리라고 안내한다 |
| `playwright install` | 실제로 실행할 명령 |

상자 안의 세 줄은 순서대로 "새로 설치했거나 업데이트했다"고 단정한다. 처음 설치한 사람에게는 맞는 말이고, 이미 `playwright install`을 돌린 사람에게는 틀린 안내다. 안내를 그대로 따라도 해결되지 않는 경우가 그래서 생긴다.

## 경로를 세 토막으로 나눠 보기

| 경로 조각 | 이 조각이 말해 주는 것 |
| --- | --- |
| 앞부분(캐시 폴더) | 어느 사용자, 어느 설정으로 브라우저를 찾았는지 |
| 가운데(`chromium_headless_shell-1255`) | 어떤 브라우저의 몇 번째 리비전을 기대하는지 |
| 끝(실행 파일 이름) | 헤드리스 셸인지, 일반 크로미움인지 |

![오류 문장 속 경로를 캐시 폴더, 브라우저와 리비전, 실행 파일 세 토막으로 나눠 본 도표](/assets/images/posts/2026-12-10-playwright-path-three-parts.png)

앞부분이 내 홈인데 그 안에 폴더가 없으면 설치를 안 한 경우이고, 다른 사용자 홈이나 `/root`, `/ms-playwright`로 찍혔으면 사용자나 설정이 어긋난 경우다. 가운데 숫자가 지금 쓰는 패키지가 기대하는 리비전이고, 이 숫자가 캐시 폴더 안의 폴더 이름과 다르면 패키지를 올린 뒤 설치를 다시 돌리지 않은 것이다. 세 경우를 아래에서 하나씩 본다.

## 설치를 한 번도 안 했을 때

pip이나 npm으로 받는 것은 클라이언트 라이브러리이고, 브라우저 바이너리는 따로 내려받는다. 공식 문서도 "Playwright 버전마다 특정 브라우저 바이너리 버전이 필요하고, 업데이트할 때마다 install을 다시 돌려야 할 수 있다"고 적어 두었다. 가장 빠른 처방은 실행에 쓰는 그 파이썬으로 설치하는 것이다.

```bash
python -m playwright install chromium
```

`playwright` 명령이 여러 파이썬에 깔려 있으면 셸의 PATH가 다른 인터프리터를 부를 수 있으므로, 오류를 낸 프로세스와 같은 인터프리터로 `python -m playwright`를 쓰는 편이 안전하다. 이 패키지가 어디에 브라우저를 넣으려 하는지는 설치 전에 볼 수 있다.

```bash
python -m playwright install chromium --dry-run
```

1.65.3에서 이 명령을 돌리면 브라우저별 버전과 설치 위치, 내려받을 주소가 나온다. 실제 출력은 이랬다.

| 브라우저 | 버전과 설치 폴더 |
| --- | --- |
| Chrome for Testing | 159.0.8154.6, `chromium-1255` |
| Chrome Headless Shell | 159.0.8154.6, `chromium_headless_shell-1255` |
| Firefox | 159.0, `firefox-1572` |
| WebKit | 27.2, `webkit-2388` |

`--dry-run`은 아무것도 내려받지 않으면서 내 패키지가 기대하는 폴더 이름을 그대로 보여 준다. 그러니 오류 문장의 경로와 이 출력을 나란히 놓으면 두 번째 토막이 맞는지 바로 판정된다.

## 헤드리스로 띄우면 다른 파일을 찾는다

위 표를 보면 크로미움이 두 줄이다. 공식 문서의 표현대로 Playwright는 화면을 띄우는 실행용 크로미움과, 헤드리스 전용 셸을 따로 배포한다. 그래서 같은 `chromium.launch()`라도 옵션에 따라 찾는 파일이 달라진다. 빈 캐시를 가리킨 채 두 번 실행해 확인했다.

```
headless=True  → chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell
headless=False → chromium-1255/chrome-linux64/chrome
```

처음 설치할 때 `--only-shell`을 주면 실행용 크로미움을 빼고 셸만 받고, `--no-shell`을 주면 반대로 셸을 뺀다(1.65.3 `install --help`에 두 옵션과 `--with-deps`, `--force`, `--list`, `--no-remove`가 함께 나온다). CI에서 헤드리스만 돌린다고 `--only-shell`로 받아 두고, 노트북에서 눈으로 확인하려고 `headless=False`로 띄우면 이 오류가 다시 난다. 경로 끝이 `chrome-headless-shell`이 아니라 `chrome`으로 찍혔다면 이 경우다.

## 패키지를 올리면 리비전 번호가 바뀐다

두 번째 토막의 숫자는 패키지에 들어 있는 `browsers.json`이 정한다. 배포 파일 두 개를 열어 비교해 봤다.

| playwright 버전 | 크로미움 리비전 | 파이어폭스 | 웹키트 |
| --- | --- | --- | --- |
| 1.55.0 | 1187 (Chrome 140.0.7339.16) | 1490 | 2203 |
| 1.65.3 | 1255 (Chrome for Testing 159.0.8154.6) | 1572 | 2388 |

같은 코드인데 패키지 버전이 다르면 폴더 이름이 `chromium-1187`과 `chromium-1255`로 갈린다. `pip install -U playwright`나 `npm i -D @playwright/test@latest`로 올린 뒤 `install`을 다시 돌리지 않으면, 캐시에는 1187만 남아 있고 코드는 1255를 찾는다. 문장은 처음 설치했을 때와 똑같이 나오지만, 이미 받아 둔 브라우저가 있다는 점만 다르다.

`playwright install`을 다시 돌리면 새 리비전을 받고, 쓰지 않는 옛 폴더는 정리한다(`--no-remove`를 주면 남긴다). 정리 기준은 캐시 폴더 안 `.links`에 등록된 설치들이다. 패키지가 install을 돌릴 때 자기 경로를 그 안에 남기고, 어느 등록도 참조하지 않는 폴더만 지운다. 그래서 노드와 파이썬 패키지 버전이 다르면 두 리비전이 같은 캐시 폴더에 나란히 남는다. 이 환경의 캐시 폴더에는 `.links` 아래 파일 하나가 시스템에 깔린 1.65.2 패키지 경로를 가리키고 있었고, 브라우저 리비전도 그 설치가 필요로 하는 1255 하나뿐이었다.

설치 상태를 훑는 명령도 있다.

```bash
python -m playwright install --list
```

이 명령은 브라우저 폴더와 함께, 그 폴더를 등록한 패키지 경로를 `References`로 보여 준다. 위에서 본 `.links` 목록을 그대로 읽어 오는 것이다. 이 환경에서는 가상환경의 1.65.3이 아니라 시스템에 깔린 1.65.2만 등록돼 있었고, install을 한 번도 돌리지 않은 가상환경 쪽 패키지는 목록에 나오지 않았다. 내가 실행하는 패키지가 무엇을 기대하는지 확인할 때는 `--dry-run` 쪽이 확실하다.

## 경로의 첫 토막이 내 홈이 아닐 때

같은 원인인데 사용자나 설정이 어긋난 경우다. 기본 캐시 폴더는 OS마다 이렇게 정해진다.

| OS | 기본 폴더 |
| --- | --- |
| 리눅스 | `~/.cache/ms-playwright` |
| macOS | `~/Library/Caches/ms-playwright` |
| 윈도 | `%USERPROFILE%\AppData\Local\ms-playwright` |

드라이버 소스를 보면 리눅스는 `XDG_CACHE_HOME`, 윈도는 `LOCALAPPDATA`가 있으면 그 값을 먼저 쓴다. 그래서 같은 계정에서도 `XDG_CACHE_HOME`을 바꿔 둔 셸과 아닌 셸이 서로 다른 폴더를 본다. `sudo pip install`로 설치한 뒤 일반 사용자로 실행하면 브라우저는 root의 홈 캐시(리눅스에서는 보통 `/root/.cache`)에 있고 코드는 `/home/내이름/.cache`를 찾는다. 문장 속 경로가 `/root/...`로 찍혔다면 이 경우이므로, 설치와 실행을 같은 사용자로 맞추는 것이 답이다.

도커 이미지에서도 첫 토막이 다르다. 공식 이미지는 브라우저를 이미지 안에 넣어 두고 `ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright`로 위치를 잡아 두기 때문에 경로가 `/ms-playwright/...`로 나온다(공식 Dockerfile 기준). 여기에 `PLAYWRIGHT_BROWSERS_PATH`를 따로 지정하면 설치와 실행 양쪽에 같은 값을 줘야 한다. 한쪽에만 주면 실행 단계는 기본 캐시를 보고, 설치 단계는 지정한 폴더에 넣는다.

```bash
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python -m playwright install chromium
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python app.py
```

값에 `0`을 주면 패키지 폴더 안에 넣는다. 1.65.3에서 확인한 실제 경로는 `site-packages/playwright/driver/package/.local-browsers`였다. 이 값을 상대 경로로 주면 현재 작업 폴더 기준으로 풀린다. 그래서 프로젝트 폴더가 아니면 서로 다른 위치를 보게 되니, `0`이 아니면 절대 경로를 쓰는 편이 낫다.

## 파일은 있는데 실행이 안 될 때

여기까지 왔는데도 안 되면 원인이 다르다. 이 글을 쓴 컨테이너에는 다른 도구가 받아 둔 브라우저가 이미 있었고, 실행하자 오류가 이렇게 바뀌었다.

```
TargetClosedError
<launched> pid=16
[pid=16][err] .../chrome-headless-shell: error while loading shared libraries:
libnspr4.so: cannot open shared object file: No such file or directory
```

파일은 있는데 공유 라이브러리가 없어서 프로세스가 뜨지 못한 것이다. 이때는 브라우저를 다시 받아도 소용이 없고, OS 패키지를 채워야 한다.

```bash
python -m playwright install-deps chromium
```

드라이버 소스에는 이 상황을 도커 이미지 버전 문제로 안내하는 문장이 들어 있다. 컨테이너 안에서 playwright 버전과 이미지 태그의 주 버전·부 버전이 다르면 "This is most likely due to Docker image version not matching Playwright version"으로 시작해, 지금 쓰는 버전에 맞는 이미지 이름과 `install-deps`, `apt-get install` 세 가지 선택지를 보여 준다. 즉 브라우저 실행 실패를 만났을 때 태그부터 맞추라는 신호다.

이 컨테이너에서는 `install-deps`가 실패했다. OS가 공식 지원 목록에 없다는 경고와 함께 대체 목록으로 시도했지만, apt 패키지 목록을 따로 받지 않은 이미지라 `apt-get install -s`가 코드 100으로 끝났다. 이럴 때는 공식 도커 이미지를 쓰거나, 같은 베이스 이미지에서 `install-deps`를 이미지 빌드 단계에 넣는 편이 낫다.

## 순서대로 확인하는 다섯 줄

```bash
# 1. 이 인터프리터의 playwright 버전
python -m playwright --version

# 2. 이 패키지가 기대하는 설치 경로
python -m playwright install chromium --dry-run

# 3. 오류 문장의 경로가 실제로 있는지
ls -l ~/.cache/ms-playwright

# 4. 캐시 위치를 바꿨는지, 어느 사용자로 도는지
echo "$PLAYWRIGHT_BROWSERS_PATH"
whoami
echo "$HOME"

# 5. 이 패키지가 가리키는 실행 파일
python -c "from playwright.sync_api import sync_playwright as s; p=s().start(); print(p.chromium.executable_path); p.stop()"
```

1번과 2번의 폴더 이름이 오류 문장과 같으면 원인은 설치 누락이고, 다르면 리비전이 어긋난 것이다. 3번에 그 폴더가 있는데도 실행이 안 되면 라이브러리 문제이므로 5번의 경로를 실제로 열어 보고, 그래도 안 되면 실행할 때 나오는 첫 실패 줄을 본다. 5번은 실행용 크로미움이 경로만 찍어 준다. 헤드리스 셸 경로는 나오지 않으니, 그쪽은 2번 출력을 기준으로 본다. 다섯 줄이 전부 통과하면 남는 것은 방화벽이나 권한 문제다.

이 순서로도 안 되는 경우는 원인이 설치가 아니다. 내려받기 자체가 막혔거나(프록시·CDN 차단), 브라우저는 멀쩡한데 컨테이너 설정이 실행을 막는 경우다. 공식 문서는 크로미움이 이상하게 죽을 때 `--ipc=host`를, 로컬에서 원인을 좁힐 때 `--cap-add=SYS_ADMIN`을 권한다. 여기까지 오면 playwright 설정이 아니라 실행 환경 쪽을 봐야 한다.

## 자주 걸리는 지점

**프록시를 쓰는 회사망.** 내려받기가 끝나지 않거나 인증서 오류가 나면 `HTTPS_PROXY`와 `NODE_EXTRA_CA_CERTS`를 쓴다. 사내 프록시가 인증서를 바꿔치기하면 `self signed certificate in certificate chain`으로 실패하는데, 이때는 루트 인증서 경로를 `NODE_EXTRA_CA_CERTS`에 넣는다. 다운로드가 조용히 멈추는 경우에는 `PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT`(기본 30초, 데이터가 끊긴 시간 기준)을 늘린다.

**CI 캐시 키.** 문서의 크기 예시는 크로미움 281M, 파이어폭스 187M, 웹키트 180M이다. 브라우저 캐시를 살려 두려면 키에 playwright 버전이나 락파일 해시를 넣어야 한다. 버전을 안 넣으면 1187이 담긴 캐시를 1255가 쓰려다 이 오류가 난다. 실행 단계가 설치 단계와 같은 파일 시스템을 보는지도 함께 확인해야 한다. 서버리스처럼 호출마다 파일 시스템이 초기화되는 환경은 설치 결과가 다음 호출에 남지 않는다.

**에러를 감싸는 예외 이름.** 같은 원인인데 화면에 찍히는 이름이 다르다. 브라우저 파일이 없을 때는 `Error`와 `BrowserType.launch`가, 파일은 있는데 프로세스가 죽을 때는 `TargetClosedError`와 실행 로그가 나온다. 예외 이름만 보고 같은 문제로 묶으면 엉뚱한 곳을 고치게 된다.

## 기준일과 출처

- 확인 기준일: 2026-12-10. Python 3.12.16, playwright 1.65.3(리눅스), 비교용 1.55.0 배포 파일.
- 직접 실행해 확인한 것: 브라우저가 없을 때의 `Executable doesn't exist` 문장과 안내 상자, `headless` 값에 따라 찾는 실행 파일 경로가 달라지는 것, `install --dry-run`의 브라우저별 버전과 설치 위치, `PLAYWRIGHT_BROWSERS_PATH=0`일 때의 실제 경로, `install --help`의 옵션 목록, `install --list`가 보여 준 설치 목록, 공유 라이브러리 누락으로 `TargetClosedError`가 나는 경우와 `install-deps`가 실패한 출력.
- 패키지에서 확인한 것: 1.65.3과 1.55.0의 `browsers.json` 리비전 값, 기본 캐시 폴더 계산 코드(리눅스 `XDG_CACHE_HOME`, 윈도 `LOCALAPPDATA`), 상대 경로 처리, `.links` 등록과 오래된 브라우저 정리 기준, 도커 이미지 불일치 안내 문장과 라이브러리 누락 안내 문장.
- 문서에서 확인한 것: 버전마다 다른 브라우저 바이너리, 헤드리스 셸과 `--only-shell`·`--no-shell`, 캐시 폴더 세 곳과 크기 예시, 프록시·인증서·다운로드 시간 초과 환경 변수, `PLAYWRIGHT_BROWSERS_PATH`를 설치와 실행 양쪽에 맞추라는 안내.
- 실제 웹 사이트를 상대로 브라우저를 띄워 수집까지 돌린 결과는 아니다. 이번 확인은 설치·실행 단계의 문장과 경로에 한정했다.

헤드리스 브라우저가 뜨지 않는 문제를 서버 쪽에서 겪었다면 [Ollama 연결 실패, Failed to connect to Ollama가 뜰 때 갈리는 네 가지와 확인 명령](/2026/12/09/ollama-connection-failed/)의 진단 순서가 같은 방식으로 통한다. 라이브러리 업그레이드가 코드를 깨뜨리는 쪽은 [제미나이 API 파이썬 코드가 안 돌 때](/2026/12/03/gemini-python-sdk-migration/)에서 다뤘고, 이 글과 같은 도구의 글은 [Playwright 카테고리](/categories/playwright/)에 모아 둔다.
