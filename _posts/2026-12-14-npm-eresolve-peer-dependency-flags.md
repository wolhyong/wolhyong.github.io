---
layout: post
title: "npm install ERESOLVE가 뜰 때, 설치만 통과시키는 플래그 두 개의 차이"
description: "npm install이 ERESOLVE로 멈출 때 --legacy-peer-deps와 --force가 각각 무엇을 남기는지 Node 22.14.0의 npm 10.9.2와 npm 11.21.3에서 직접 재현했습니다. 설치가 통과해도 peer가 빠지거나 react-dom 18이 대신 깔려 실행에서 죽는 것, npm ci에서만 다시 터지는 것, overrides가 경고를 지울 뿐 트리를 고치지 않는 것까지 확인한 기록입니다."
date: 2026-12-14 09:20:00 +0900
category: nodejs
tags: [npm, peer-dependency, eresolve, nodejs, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-14-npm-eresolve-thumbnail.jpg"
---

`npm error code ERESOLVE`는 코드가 틀렸다는 신호가 아니다. 내가 깐 패키지와 그 패키지가 필요로 하는 짝이 서로 다른 버전을 가리키고 있다는 뜻이다. 문제는 npm이 이때 같이 보여 주는 안내다. `--force`와 `--legacy-peer-deps`를 권하는데, 둘 다 어긋난 채로 설치만 끝내는 선택지이고 결과는 꽤 다르다. 한쪽은 상대의 요구를 아예 무시하고, 다른 쪽은 그 요구에 맞는 버전을 대신 깔아 버린다. 설치가 통과했다는 사실만 보고 넘기면 다음에 실행할 때 다른 자리에서 멈춘다.

2026년 12월 14일, Node 22.14.0에 딸려 오는 npm 10.9.2와 npm 11.21.3을 리눅스에 나란히 두고 확인했다. 대상은 리액트 19.3.1과 react-leaflet 4.2.1이다. react-leaflet 4의 peer 요구는 리액트 `^18.0.0`이라 이 조합은 반드시 ERESOLVE가 난다. 억지로 만든 상황이 아니라, 리액트를 올해 새로 올린 프로젝트에서 흔히 나오는 모양 그대로다. npm 기본 명령이 낯설다면 [npm 패키지 다루는 글](/2022/05/23/nodejs-basic-06-npm-packages/)을 먼저 보면 이어 읽기 편하다.

## 문장이 다섯 가지인데 원인은 한 자리다

ERESOLVE가 붙은 문장은 여러 모양으로 찍히지만, 뜻하는 바는 거의 같다. 앞의 `npm error`나 `npm warn`은 꼬리표라, 알맹이만 보면 된다.

- `unable to resolve`가 뜨면 의존성 트리를 새로 풀다가 부딪힌 것이다. 바로 아래 `Found:`와 `Could not resolve dependency:` 두 토막을 본다.
- `could not resolve`가 뜨면 잠금 파일을 따라 설치하는 중에 부딪힌 것이다. package.json과 package-lock.json을 같이 본다.
- `overriding peer dependency`가 경고로만 뜨면 하위 패키지의 peer를 덮고 지나간 것이다. 경고는 넘기되 `npm ls`로 트리를 확인한다.
- `Conflicting peer dependency`가 뜨면 `--force`가 충돌 버전을 대신 깔았다는 뜻이다. 설치가 끝나도 실행해서 결과를 본다.
- `No matching version found`가 뜨면 요구한 버전 자체가 저장소에 없다. `npm view`로 실제 버전부터 확인한다.

첫 줄은 ERESOLVE라는 이름만 알려 준다. 어느 패키지가 어느 범위를 원하는지는 그 아래 두 토막에 나온다. `Found:`는 내가 원해서 깔린 쪽, `Could not resolve dependency:`는 그 패키지가 필요로 하는 쪽이다. 이 두 줄의 범위가 겹치지 않으면 npm은 스스로 고르지 않고 멈춘다.

![같은 package.json에서 그냥 install, --legacy-peer-deps, --force를 쓸 때 남는 차이](/assets/images/posts/2026-12-14-npm-three-flags.png)

## 리액트 19에 react-leaflet 4를 붙여 본 결과

재현에 쓴 package.json은 이만큼이다.

```json
{
  "dependencies": {
    "react": "^19.2.0",
    "react-leaflet": "^4.2.1"
  }
}
```

여기서 `npm install`을 부르면 이렇게 끝난다. 출력에서 경로만 줄여 옮겼다.

```text
npm error code ERESOLVE
npm error ERESOLVE unable to resolve dependency tree

npm error While resolving: npmtest@1.0.0
npm error Found: react@19.3.1
npm error node_modules/react
npm error   react@"^19.2.0" from the root project

npm error Could not resolve dependency:
npm error peer react@"^18.0.0" from react-leaflet@4.2.1
npm error node_modules/react-leaflet
npm error   react-leaflet@"^4.2.1" from the root project

npm error Fix the upstream dependency conflict, or retry
npm error this command with --force or --legacy-peer-deps
npm error to accept an incorrect (and potentially broken) dependency resolution.
```

마지막 세 줄이 그 플래그를 권하는 문장이다. `an incorrect (and potentially broken) dependency resolution`이라는 표현까지 붙어 있다. 권하는 쪽도 이게 정상 설치가 아니라는 걸 알고 있다는 뜻이다.

출력 맨 끝에는 원인을 적어 둔 파일 경로가 하나 더 남는다. 이 환경에서는 `~/.npm/_logs/<시각>-eresolve-report.txt`였고, 파일을 열면 `# npm resolution error report` 아래에 같은 두 토막이 적혀 있다. 로그 폴더 위치는 운영체제마다 다르니, 화면에 찍힌 경로를 그대로 따라가는 게 빠르다.

## `--legacy-peer-deps`는 peer를 아예 설치하지 않는다

같은 폴더에서 `npm install --legacy-peer-deps`를 부르면 설치가 끝난다. `added 3 packages, and audited 4 packages`라는 줄과 함께 종료 코드 0이 나온다. 그런데 node_modules를 열어 보면 세 개뿐이다.

```text
@react-leaflet  react  react-leaflet
```

react-leaflet이 peer로 요구하는 react-dom과 leaflet이 없다. `npm ls --all`이 이걸 그대로 알려 준다.

```text
npm error missing: leaflet@^1.9.0, required by react-leaflet@4.2.1
npm error missing: react-dom@^18.0.0, required by react-leaflet@4.2.1
```

버전 표시도 정상이 아니다. `npm ls react`는 트리를 찍은 뒤 종료 코드 1로 끝난다. 아래에는 갈리는 줄만 옮겼다.

```text
npmtest@1.0.0 /work/app
├─┬ react-leaflet@4.2.1
│ └── react@19.3.1 deduped invalid: "^18.0.0" from node_modules/react-leaflet
└── react@19.3.1 invalid: "^18.0.0" from node_modules/react-leaflet

npm error code ELSPROBLEMS
npm error invalid: react@19.3.1 /work/app/node_modules/react
```

그 상태로 앱을 실행하면 첫 import에서 멈춘다.

```text
Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'react-dom' imported from
node_modules/@react-leaflet/core/lib/component.js
```

원인은 단순하다. `--legacy-peer-deps`는 peer 요구를 무시하라는 옵션이고, 무시한다는 건 채워 주지도 않는다는 뜻이다. npm 7에서 peer 의존성을 자동으로 설치하는 쪽으로 바뀌었고, 이 옵션은 그 이전 동작으로 되돌린다. npm 공식 문서의 legacy-peer-deps 설명에도 같은 취지로 적혀 있다. 그래서 예전 글의 명령을 그대로 따라 하는 프로젝트에서 자주 쓰이는데, 지금 와서 쓰면 짝이 빠진 트리가 만들어진다.

한 번 이렇게 깔아 두고 나중에 플래그 없이 `npm install`을 다시 부르면 같은 폴더가 다시 ERESOLVE로 막힌다(종료 코드 1). 잠금 파일이 있어도 마찬가지였다. 이 플래그는 "이번만 넘긴다"가 되고, 그 폴더를 받은 다음 사람은 같은 자리에서 다시 멈춘다.

## `--force`는 peer 요구를 그 버전으로 채워 넣는다

`npm install --force`는 반대로 짝을 다 채운다. 대신 채우는 방식이 거칠다.

```text
npm warn Could not resolve dependency:
npm warn peer react@"^18.0.0" from react-leaflet@4.2.1
npm warn
npm warn Conflicting peer dependency: react@18.3.1
npm warn node_modules/react
npm warn   peer react@"^18.0.0" from react-leaflet@4.2.1
npm warn
added 8 packages, and audited 9 packages in 2s
```

이번에는 node_modules 첫 단이 여덟 개다. @react-leaflet, js-tokens, leaflet, loose-envify, react, react-dom, react-leaflet, scheduler가 들어왔다. 리액트 19.3.1은 그대로 두고, react-leaflet이 원하는 react-dom 18.3.1을 대신 깔아 준 것이다. 파일만 보면 다 있는데, 리액트 18용 react-dom이 리액트 19와 같은 트리에 앉아 있다.

실행하면 이렇게 죽는다.

```text
TypeError: Cannot read properties of undefined (reading 'ReactCurrentDispatcher')
    at node_modules/react-dom/cjs/react-dom.development.js:994:51
```

`Conflicting peer dependency`라는 경고가 바로 이 상황을 미리 알린 줄이다. 설치 로그에서 이 줄을 봤다면 설치는 끝났어도 앱은 아직 정상이 아니다. 설치와 실행 사이에서 갈리는 문제라는 점은 [브라우저 실행 파일을 찾지 못한 글](/2026/12/10/playwright-executable-doesnt-exist-path/)에서 다룬 것과 같은 성질이다.

## overrides는 경고를 지우지만 트리를 고치지 않는다

플래그를 매번 붙이기 싫어서 package.json에 overrides를 넣는 방법이 자주 쓰인다. 루트에 깐 리액트를 그대로 쓰라고 적는 방식이다.

```json
{
  "dependencies": {
    "react": "^19.2.0",
    "react-leaflet": "^4.2.1"
  },
  "overrides": {
    "react-leaflet": { "react": "$react" }
  }
}
```

이렇게 두면 ERESOLVE가 사라지고 설치는 조용히 끝난다. `npm ls react`에도 react-leaflet 옆에 `overridden` 표시가 붙는다. 그런데 목록 아래쪽에는 여전히 `invalid`가 남고 종료 코드는 1이다. react-leaflet이 기대는 `@react-leaflet/core`가 따로 peer를 요구하는데, 그 요구는 덮이지 않았기 때문이다. 한 겹 더 적어 주면 core 쪽도 `overridden`으로 표시된다.

```json
"overrides": {
  "react-leaflet": {
    "react": "$react",
    "@react-leaflet/core": { "react": "$react" }
  }
}
```

`npm explain react`는 무엇을 덮었는지 이렇게 보여 준다.

```text
react@19.3.1 overridden
node_modules/react
  react@"^19.2.0" from the root project
  peer overridden react@"^19.2.0" (was "^18.0.0") from react-leaflet@4.2.1
```

그래도 `npm ls react`의 검사 결과는 core 쪽 peer를 invalid로 남긴 채였다. overrides는 리졸버에게 "이 요구는 신경 쓰지 마"라고 말하는 장치라서, 설치와 검사가 따로 움직인다는 걸 보여 준다. CI는 더 분명하다. 같은 폴더에서 `npm ci`를 부르면 overrides를 넣었는데도 다시 막힌다.

```text
npm error code ERESOLVE
npm error ERESOLVE could not resolve
npm error While resolving: react-dom@18.3.1
npm error Found: react@19.3.1
npm error Could not resolve dependency:
npm error peer react@"^18.3.1" from react-dom@18.3.1
```

이번에 걸리는 쪽은 리액트가 아니라, npm이 대신 깔아 둔 react-dom 18.3.1이다. 그 패키지도 자기 peer를 요구하는데, 그 요구는 overrides에 적지 않았기 때문이다. 덮는다는 건 그 패키지가 기대한 버전을 다른 것으로 바꾸는 일이라, 어느 요구까지 덮을지 하나씩 적어야 한다. 덮은 뒤에는 반드시 실행해서 그 패키지가 쓰는 API가 남아 있는지 봐야 한다.

## 버전을 맞추는 쪽이 남는다

이번 조합의 답은 더 간단했다. 최신 react-leaflet은 이미 리액트 19를 받는다.

```text
$ npm view react-leaflet version peerDependencies
version = '5.0.0'
peerDependencies = { react: '^19.0.0', leaflet: '^1.9.0', 'react-dom': '^19.0.0' }
```

`^5.0.0`으로 올려 설치하면 여섯 개가 깔리고, `npm ls react`가 `invalid` 없이 종료 코드 0으로 끝난다. 리액트 쪽 최신은 `npm view react dist-tags`로 확인했을 때 latest가 19.3.1이었다.

주의할 점이 하나 있다. 이 패키지를 Node에서 그냥 import하면 `window is not defined`가 난다. 브라우저용 라이브러리라 Node 실행은 검증이 되지 않는다. 그래서 이때의 확인은 `npm ls react`와 실제 빌드로 해야 한다. 없는 버전을 요구하면 `npm install react-leaflet@6`처럼 쳤을 때 `npm error notarget No matching version found for react-leaflet@^6.`이 나온다. 버전을 올리기 전에 `npm view`로 존재하는지부터 보는 이유다.

패키지 버전이 바뀌면서 이름 자체가 사라진 쪽은 [LangChain 1.x에서 임포트가 없어진 글](/2026/12/08/langchain-chains-module-not-found/)에서 다뤘다. 설치 오류가 버전 표기에서 오는 경우가 많다는 점이 같다.

여기까지 네 가지 상태를 같은 조건에서 재어 보면 이렇게 갈린다.

| 방법 | 깔린 패키지 | `npm ls react` |
| --- | --- | --- |
| 그냥 install | 0 | 실행 전에 멈춤 |
| legacy-peer-deps | 3 | invalid |
| force | 8 | invalid |
| 패키지 버전 올림 | 6 | 통과 |

## CI에서만 터지는 이유

로컬에서 플래그를 붙여 설치해 두면 잠금 파일이 생기고, 그 폴더는 당분간 조용하다. 문제는 CI가 `npm ci`를 부를 때다. 같은 폴더, 같은 잠금 파일에서 이 명령은 경고를 열아홉 줄 남긴 뒤 실패한다.

```text
npm warn ERESOLVE overriding peer dependency
npm warn peer react@"^18.0.0" from @react-leaflet/core@2.1.0
...
npm error code ERESOLVE
npm error ERESOLVE could not resolve
npm error peer react@"^18.0.0" from react-leaflet@4.2.1
```

둘째 줄이 `could not resolve`인 것만 다르고 원인은 같다. 잠금 파일을 따라가며 트리를 맞추다가 같은 자리에서 막힌 것이다. 그래서 "내 컴퓨터에서는 설치가 되는데 CI만 빨간불"이 된다. CI에 같은 플래그를 넣으면 `npm ci --legacy-peer-deps`는 종료 코드 0으로 지나가지만, 그때 깔리는 것은 peer가 빠진 세 개다. 폴더에 `.npmrc`를 두고 `legacy-peer-deps=true`를 적는 방법도 결과는 같다. 빌드는 통과하고 실행에서 멈춘다.

문구도 버전에 따라 조금 다르다. npm 10.9.2는 안내 문장을 `retry`와 `this command with --force or --legacy-peer-deps`와 `to accept an incorrect...`로 세 줄에 끊어 찍고, npm 11.21.3은 같은 문장을 한 줄로 붙여 찍었다. 로그를 문장으로 찾는 스크립트를 쓴다면 이 차이가 걸린다. npm 12.2.3은 Node `^22.22.2` 이상을 요구해서 22.14.0에서는 `npm error notsup`으로 설치조차 되지 않았다. npm을 올리기 전에 Node부터 보라는 뜻이다.

![ERESOLVE가 났을 때 위에서부터 따라가는 확인 순서 다섯 단계](/assets/images/posts/2026-12-14-npm-check-order.png)

## 이 방법으로도 안 되는 경우

두 패키지가 서로 반대 버전을 peer로 요구하고, 둘 다 최신이라 맞는 조합이 없을 때가 있다. 이때는 이 글의 방법으로는 안 된다. 덮으면 실행에서 깨지고, 덮지 않으면 설치가 안 된다. 그런 경우에는 한쪽을 포크해서 peer 범위를 넓히거나, 둘 다 만족하는 중간 버전을 찾거나, 아예 다른 라이브러리로 바꾸는 쪽이다. 강제로 덮은 트리는 빌드 로그가 초록이어도 배포 뒤에 터진다.

확인하지 못한 것도 적어 둔다. yarn과 pnpm은 같은 상황에서 다른 문장을 내고 해석도 달라서 이번 확인에 넣지 못했다. 윈도우와 맥의 로그 폴더 경로, npm 12의 문구, 워크스페이스를 쓰는 모노레포에서 peer를 푸는 순서도 이 글의 범위 밖이다. 이 글에서 확인한 것은 Node 22.14.0의 npm 10.9.2와 npm 11.21.3, 리액트 19.3.1과 react-leaflet 4.2.1·5.0.0 조합이다. 같은 계열의 글은 [Node.js 카테고리](/categories/nodejs/)에 모아 두었다.
