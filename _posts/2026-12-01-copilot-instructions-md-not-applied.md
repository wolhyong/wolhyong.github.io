---
layout: post
title: "copilot-instructions.md 적용 안 됨, 파일을 못 찾을 때와 안 따를 때"
description: "VS Code 1.143부터 새 세션의 기본 하네스가 Copilot으로 바뀌면서 Local 시절 설정이 안 먹는 일이 생겼습니다. 발견·포함·준수 세 단계로 나눠 확인하는 순서와 실제 설정 이름, 진단 로그 보는 곳을 1.148 기준으로 적었습니다."
date: 2026-12-01 09:20:00 +0900
category: copilot
tags: [github-copilot, copilot-instructions, vscode, ai-coding, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-01-copilot-instructions-not-applied.png"
---

`.github/copilot-instructions.md`에 규칙 열 줄을 적고 커밋했다. 새 채팅을 열고 "결제 취소 API 추가해줘"라고 했더니, 지침에 적어둔 `httpClient` 대신 `axios`를 설치하겠다고 한다. 응답 위의 References를 펼쳐 보면 그 파일이 없다.

이때 규칙 문장부터 고치면 대부분 헛수고다. 파일이 요청에 들어가지도 않았으니 문장이 좋고 나쁠 문제가 아니다. VS Code는 지침을 세 단계로 나눠 다룬다. 파일을 찾는 **발견**, 요청에 넣는 **포함**, 모델이 실제로 따르는 **준수**다. 어느 단계에서 끊겼는지 먼저 가르면 고칠 곳이 한 군데로 줄어든다.

숫자와 설정 이름은 2026년 12월 1일 기준 VS Code 1.148 설명서와 릴리스 노트에서 확인한 것이다. 마침 이 시기가 하네스 전환기라, 예전 글을 따라 하다 안 되는 경우가 특히 많다.

![copilot-instructions.md가 요청에 실리기까지의 세 관문 — 발견, 포함, 준수와 각 단계에서 확인할 것](/assets/images/posts/2026-12-01-copilot-instructions-not-applied.png)

## 먼저 References를 편다

응답 위쪽의 `Used N references`를 펼쳐 `.github/copilot-instructions.md`가 있는지 본다. 이 한 번의 확인으로 절반이 갈린다.

- **목록에 없다** — 파일이 요청에 들어가지 않았다. 아래 발견, 포함 단계 문제다.
- **목록에 있다** — 파일은 들어갔다. 준수 단계 문제이거나, 애초에 다른 기능을 보고 있는 것이다.

여기서 자주 착각하는 게 있다. References에 파일이 있다는 건 "포함됐다"는 표시일 뿐, "따랐다"는 뜻이 아니다. VS Code 설명서도 발견, 포함, 준수를 각각 다른 사건으로 구분해서 보라고 적어 둔다. References는 그중 포함만 보여준다.

그리고 지침은 Chat과 에이전트에만 적용된다. 타이핑하는 동안 뜨는 인라인 자동완성에는 들어가지 않는다. 자동완성이 지침을 안 따르는 건 정상 동작이다.

## 발견 단계, 파일을 못 찾는 세 경우

### 워크스페이스 루트가 아닌 곳에 두었다

`.github/copilot-instructions.md`는 **연 워크스페이스 폴더의 루트**에 있는 `.github` 아래여야 한다. 저장소 안의 `apps/web`만 열어 놓고 상위 `.github`에 파일을 두면, 기본 상태에서는 그 파일이 탐색 대상이 아니다.

모노레포에서 하위 폴더를 열어 작업한다면 Local 세션에 한해 `chat.useCustomizationsInParentRepositories`를 켜면 상위 저장소까지 찾는다. 이 설정은 다른 하네스에는 해당하지 않는다. 파일 이름도 정확히 `copilot-instructions.md`여야 한다.

### 하네스가 다르다

이게 요즘 가장 많이 걸리는 지점이다. VS Code 1.143부터 새 세션의 기본 하네스가 Copilot으로 바뀌었고, 1.146(2026-11-11)에서 기존 Local 하네스가 폐기 예정으로 표시됐다. 제거 시점은 2027년 2월이다. 그때까지는 쓸 수 있지만 기능은 동결 상태다.

하네스와 모델은 별개다. 세션에서 Claude 모델을 골랐다고 Claude 하네스로 바뀌는 게 아니고, Copilot 하네스를 골랐다고 파일이 클라우드로 올라가는 것도 아니다. 새 세션을 열 때 나오는 Session Target(하네스 선택)에 무엇이 찍혀 있는지부터 본다.

두 하네스가 읽는 지침 파일 위치가 다르다. 프로젝트 지침은 둘 다 `.github/copilot-instructions.md`나 `AGENTS.md`를 읽지만, 개인 지침은 저장 위치가 갈린다.

| 하네스 | 개인 지침 위치 |
| --- | --- |
| Copilot (기본) | `~/.copilot/` 아래 |
| Local (제거 예정) | VS Code 프로필 |

Copilot 하네스는 `~/.copilot/copilot-instructions.md`와 `~/.copilot/instructions/**/*.instructions.md`를 본다. Local 하네스는 VS Code 프로필의 Prompts and Instructions 항목에 넣은 파일을 읽었다.

개인 지침을 VS Code 프로필에 넣어 쓰던 사람이 Copilot 하네스로 넘어오면 여기서 걸린다. 하네스의 사용자 폴더는 VS Code 프로필 저장소와 별개이고, Settings Sync로 따라오지 않는다. 개인 지침을 계속 쓰려면 `~/.copilot/` 아래로 옮겨야 한다.

이미 열려 있던 대화는 모델을 바꾸거나 Chat view와 Agents window 사이를 옮겨도 하네스가 그대로다. 지침을 고쳤는데 이전 대화에서만 계속 안 먹는다면, 그 대화가 예전 하네스로 시작된 건 아닌지 한번 확인해 볼 만하다.

### 지침 파일 위치가 설정 밖이다

`*.instructions.md` 파일은 `chat.instructionsFilesLocations`에 지정된 폴더 아래에 있어야 한다. 기본값은 `.github/instructions`이고, 그 아래 하위 폴더는 재귀적으로 찾는다. `docs/rules` 같은 곳에 두고 안 보인다고 하면 이 설정에 그 경로를 추가한다.

한 가지 더. GitHub Copilot CLI와 Copilot 앱은 에디터 설정을 물려받지 않는다. VS Code에서 잘 되던 지침이 CLI에서만 안 먹는다면 위치가 아니라 이 차이다.

## 포함 단계, 찾았는데 요청에 안 붙는다

### 저장소 전체 지침을 끄는 설정

Local 하네스 기준으로 `github.copilot.chat.codeGeneration.useInstructionFiles`가 꺼져 있으면, `.github/copilot-instructions.md`가 있어도 요청에 들어가지 않는다. 지침이 길어 컨텍스트를 잡아먹는다며 팀에서 한 번 꺼둔 적이 있는지 확인할 값이다.

### applyTo가 없으면 자동 적용이 없다

`.instructions.md` 파일에 `applyTo`가 없으면 자동으로 붙지 않는다. 전체에 적용하려면 `**`를 쓴다. 그리고 글롭 패턴은 지침 파일이 있는 폴더가 아니라 **워크스페이스 루트** 기준이다. 이 기준을 착각해서 `tests/**/*.py`를 `.github/instructions` 안에 있는 파일에 적어두고 왜 안 붙냐고 묻는 경우가 흔하다.

| 패턴 | 잡는 파일 |
| --- | --- |
| `*.py` | 루트의 `app.py`만. `src/app.py`는 놓침 |
| `src/*.py` | `src/app.py`만. 한 단계 더 들어가면 놓침 |
| `src/**/*.py` | 하위 폴더까지 전부 |

`src/api/routes.py`를 잡으려면 `src/**/*.py`여야 한다. `src/*.py`가 하위 폴더까지 잡아줄 것 같지만 아니다.

Local 세션에는 `description`만 적어두면 작업 내용과 맞을 때 모델이 골라 읽는 경로도 있다. 다만 description은 applyTo에 붙는 추가 조건이 아니다. 파일 범위를 좁히려면 패턴을 써야 한다.

지침 종류마다 포함을 켜는 설정이 따로 있다.

- `chat.includeApplyingInstructions` — applyTo 패턴으로 붙는 지침
- `chat.useAgentsMdFile` — 워크스페이스 루트의 `AGENTS.md`
- `chat.useNestedAgentsMdFiles` — 하위 폴더의 `AGENTS.md`
- `chat.includeReferencedInstructions` — 링크로 참조한 지침

`AGENTS.md`를 루트에 두고도 안 붙는다면 `chat.useAgentsMdFile`이 꺼져 있는 경우가 많다. 하위 폴더 것은 또 따로 켜야 한다.

## 준수 단계, References에 있는데 답이 그대로다

여기까지 왔다면 지침은 요청에 들어갔다. 그런데도 답이 다르다면 원인은 문장이나 충돌이다.

### 우선순위는 필터가 아니다

GitHub.com의 Copilot Chat은 개인, 저장소, 조직 순으로 우선순위를 매긴다. 하지만 세 세트를 모두 모델에 전달한다. 우선순위는 충돌이 났을 때 누가 이기는지를 설명하는 값이지, 아래 세트를 잘라내는 필터가 아니다. VS Code와 Copilot CLI는 아예 일반적인 우선순위를 정의하지 않고 적용 가능한 파일을 합쳐서 보낸다.

| 클라이언트 | 순서와 전달 방식 |
| --- | --- |
| GitHub.com | 개인 > 저장소 > 조직, 셋 다 전달 |
| VS Code | 정해진 순서 없음, 합쳐서 전달 |
| Copilot CLI | 정해진 순서 없음, 같은 파일만 중복 제거 |

그래서 "조직 지침이 저장소 지침을 덮으니 저장소 쪽은 지워도 된다"는 식으로 이해하면 안 된다. 지워야 할 건 지우고, 남길 규칙은 충돌하지 않게 쓴다. 6개월 전에 지운 줄 알았던 규칙이 다른 파일에 남아 있어서 계속 이기는 경우도 있다.

### 조직 지침은 로컬에서 안 읽힌다

조직 사용자 지정 지침은 GitHub.com에서 도는 세션(클라우드 샌드박스, GitHub Actions)과 코드 리뷰에서만 지원된다. 로컬 클라이언트 세션에서는 지원하지 않는다. 회사 지침을 넣어뒀는데 내 노트북의 VS Code에서만 반영이 안 된다면 이 조건을 먼저 확인한다. 참고로 조직 지침은 Copilot Business나 Enterprise 구독이 있는 조직에서만 설정할 수 있다.

### 코드 리뷰는 head 브랜치를 읽는다

Copilot 코드 리뷰는 PR의 head 브랜치에서 지침을 읽는다. base 브랜치에만 지침을 고쳐두고 리뷰 결과가 안 바뀐다고 하면, 아직 head에 반영되지 않은 것이다.

### 문장이 검증 가능한지 본다

"코드를 깔끔하게 작성한다"는 규칙은 지켰는지 판정할 수가 없으니 모델도 대충 넘어간다. 통과와 실패를 가를 수 있는 문장으로 바꾼다. 그리고 공식 문서에도 적혀 있듯이 AI는 같은 지침을 매번 똑같이 따르지 않는다. 한 번 잘 따랐다고 그 뒤로 계속 따른다는 보장은 없다.

## 진단 단계, 어디서 근거를 보나

문장을 고치기 전에 근거부터 본다. VS Code 안에 확인할 곳이 네 군데 있다.

- **Chat 우클릭 → Diagnostics** — 로드된 지침 파일 목록과 오류를 보여준다. 파일이 아예 안 뜨면 발견 단계다.
- **`Chat: Configure Instructions`** — 지침 목록을 보여주고, 항목에 마우스를 올리면 출처 위치가 뜬다. 내 프로필에서 온 건지 워크스페이스에서 온 건지 구분할 때 쓴다. 같은 목록을 편집기에서 열려면 `Chat: Open Customizations`를 쓴다.
- **Chat Debug view** — 요청에 실제로 들어간 시스템 프롬프트를 볼 수 있다. 여기에도 지침이 없으면 포함 단계에서 빠진 것이다.
- **Agent Debug Logs** — 미리보기 기능이다. `chat.agentHost.agentDebugLog.enabled`를 먼저 켜야 기록되고, 지나간 세션은 소급해서 잡히지 않는다. Local 세션이면 `github.copilot.chat.agentDebugLog.fileLogging.enabled`를 쓰고 창을 다시 연다.

에이전트가 지침을 매번 미리 받는 게 아니라 필요할 때 직접 읽어오는 경우도 있다. 이때는 응답의 도구 호출 내역에 파일 읽기가 찍힌다. References에 없다고 바로 실패로 단정하지 말고 도구 호출까지 같이 본다.

로그에는 프롬프트, 소스 코드, 파일 경로가 그대로 들어간다. 이슈에 올리거나 남에게 보여줄 때 키나 사내 경로가 섞이지 않았는지 확인한다.

## 지침 파일은 이렇게 쓴다

발견과 포함이 통과했다면, 마지막으로 문장을 다듬을 차례다. 저장소 전체 규칙은 이 정도 밀도면 충분하다.

```md
# 이 저장소에서 지킬 것

- HTTP 핸들러: src/api/routes 아래에만 둔다.
- DB 접근: src/repositories를 거친다.
- 핸들러에서 ORM 직접 호출 금지.
- 동작 변경 시 테스트도 같이 고친다.
- 새 패키지는 package.json의 대안을 먼저 본다.
```

파일 종류별 규칙은 따로 빼고 `applyTo`를 붙인다.

```md
---
applyTo: 'tests/**/*.py'
---
- `tests/conftest.py`의 픽스처를 재사용한다.
- 테스트 이름은 `test_<동작>_<조건>`으로 쓴다.
```

이 정도가 실제로 지켜지는 이유는 판정이 가능하기 때문이다. "적절히", "깔끔하게" 같은 말은 지침 길이만 늘린다. 규칙이 길어질수록 모델이 앞부분만 읽고 뒤를 흘리는 일도 늘어난다.

Copilot 지침 설정은 버전마다 이름이 바뀌어서, 이 블로그의 Copilot 글은 [카테고리 페이지](/categories/copilot/)에 모아 두고 있다.

Cursor에서 규칙 파일이 무시되는 원인은 [Cursor 규칙 파일, 매번 같은 설명 하지 않게 만드는 법](/2026/11/28/cursor-rules-practical-setup/)에 따로 적어 두었다. 파일 이름과 위치, 적용 범위를 다루는 방식이 도구마다 다르지만, "왜 안 붙는지"를 발견과 적용으로 나눠 보는 순서는 비슷하다.

## 남는 것

- 지침은 보장이 아니다. 테스트와 코드 리뷰를 대신하지 않는다. 공식 문서도 준수를 보장하지 않는다고 못 박는다.
- 인라인 자동완성에는 적용되지 않는다. Chat과 에이전트 기준이다.
- Local 하네스는 2027년 2월에 사라진다. `vscode.temporaryDefaultToLocalHarness`로 Local을 기본값으로 묶어둔 조직은 그 설정도 함께 없어진다.
- 조직 지침은 로컬 세션에서 지원되지 않는다.
- VS Code 1.148 기준이고, 하네스 전환기라 설정 이름이 다음 릴리스에서 바뀔 수 있다. 안 되면 릴리스 노트에서 이름을 다시 확인하는 편이 빠르다.

## 순서대로 다섯 줄

1. References에 `.github/copilot-instructions.md`가 있는지 본다.
2. 없으면 Customizations 목록에서 파일이 잡히는지 본다. 안 잡히면 루트 위치, 하네스, 파일명 순으로 확인한다.
3. 잡히는데 요청에 없으면 `applyTo` 패턴과 포함 설정을 본다. `AGENTS.md`는 설정이 따로다.
4. 다 들어갔는데 답이 다르면 충돌하는 지침과 모호한 문장을 찾는다.
5. 고친 뒤에는 새 채팅에서 같은 요청을 다시 하고 diff를 본다.
