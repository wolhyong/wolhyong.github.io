---
layout: post
title: "codex exec를 CI에 붙일 때 OPENAI_API_KEY를 job 환경변수에 두면 안 되는 이유"
description: "OpenAI가 자기 자동 수정 예제에 '복사하지 마라'를 붙인 이유부터, 키를 프록시 뒤로 옮기고 패치 생성과 PR 생성을 다른 job으로 나누는 구성, 0.172.0에서 사라진 플래그와 1회 실행 비용까지."
date: 2026-11-30 14:00:00 +0900
category: chatgpt
tags: [codex-cli, github-actions, openai-api, ci-automation, security]
level: intermediate
image: "/assets/images/posts/2026-11-30-codex-ci-key-boundary.png"
---

테스트가 깨질 때마다 Codex가 고친 패치를 만들어 PR까지 열어주는 워크플로는 이제 어렵지 않다. 문제는 그 구성을 찾아보면 나오는 예제 대부분이 `OPENAI_API_KEY`를 job 환경변수에 두고, 같은 job에 저장소 쓰기 권한까지 준다는 점이다. OpenAI가 직접 올렸던 자동 수정 예제에는 지금 "복사하지 마라"는 문장이 붙어 있다.

이유는 단순하다. 그 job은 CI가 실패한 브랜치의 코드를 체크아웃하고 `npm ci`를 실행한다. 의존성 설치 스크립트는 그 브랜치가 정한 코드다. 같은 환경에 API 키가 있고 같은 토큰에 쓰기 권한이 있으면, 검토되지 않은 코드가 키를 읽어 저장소 밖으로 보낼 수 있다.

해결은 키를 숨기는 마법이 아니라 자리를 나누는 것이다. 패치를 만드는 job은 키를 갖되 쓰기 권한이 없고, PR을 여는 job은 쓰기 권한을 갖되 키가 없다. 아래 구성은 Codex CLI `0.172.0`(2026-11-24 릴리스)과 `openai/codex-action@v1` 기준이다.

## 지금 OpenAI 문서가 경고를 붙인 예제

문제의 예제는 대략 이렇게 생겼다. 지금은 `archived` 처리된 cookbook의 자동 수정 레시피다.

{% raw %}
```yaml
on:
  workflow_run:
    workflows: ["CI"]
    types: [completed]

permissions:
  contents: write          # 저장소에 쓸 수 있다
  pull-requests: write

jobs:
  auto-fix:
    runs-on: ubuntu-latest
    env:
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}   # job 전체에 키
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.workflow_run.head_sha }}   # 실패한 브랜치
      - run: npm ci                                        # 그 브랜치의 설치
      - uses: openai/codex-action@v1
```
{% endraw %}

문서에 달린 경고문을 옮기면 이렇다. "이 워크플로는 API 키를 job 전체에 노출하고, 저장소가 제어하는 코드 실행과 저장소 쓰기 권한을 한 job에 묶는다. 그 자격 증명과 권한 배치를 그대로 복사하지 마라."

세 줄이 겹쳐서 위험해진다.

`workflow_run`으로 시작한 job은 기본 브랜치의 워크플로 정의로 돌면서 저장소 시크릿을 쓸 수 있다. 그런데 체크아웃하는 코드는 실패한 실행의 커밋, 즉 포크에서 올라왔을 수 있는 코드다. 거기에 `npm ci`가 붙으면 `preinstall`·`install`·`postinstall` 훅이 그 코드대로 실행되고, 훅은 부모 프로세스 환경을 그대로 물려받는다. 마지막으로 같은 job이 `contents: write`를 들고 있으니, 키를 읽는 것에서 끝나지 않고 기본 브랜치에 직접 푸시할 수도 있다.

포크 PR의 CI가 실패했을 때 시크릿이 자동으로 넘어가지 않는다는 규칙은 `pull_request` 트리거 이야기다. `workflow_run`은 이미 끝난 실행을 이어받는 구조라 사정이 다르다. 이 차이를 모르고 "포크에서는 시크릿이 안 가니까 괜찮다"고 넘기는 경우가 많다.

## codex exec는 무엇을 어디로 내보내나

CI에 붙이기 전에 CLI가 출력을 어떻게 나누는지부터 알아야 한다. `codex exec`는 진행 상황을 `stderr`로 흘리고, 최종 에이전트 메시지만 `stdout`으로 내보낸다. 그래서 아래처럼 받으면 로그가 섞이지 않는다.

```bash
codex exec "지난 10개 커밋으로 릴리스 노트를 만들어" \
  > release-notes.md
```

기계가 읽을 출력이 필요하면 `--json`을 붙인다. `stdout`이 JSON Lines 스트림으로 바뀌고, 이벤트마다 한 줄씩 나온다.

```bash
codex exec --json "저장소 구조를 요약해" \
  | jq -c 'select(.type=="turn.completed")'
```

이벤트 타입은 `thread.started`, `turn.started`, `turn.completed`, `turn.failed`, `item.*`, `error`다. `item`에는 에이전트 메시지, 추론, 명령 실행, 파일 변경, MCP 도구 호출, 웹 검색, 계획 갱신이 들어간다. 마지막 줄의 `turn.completed`에는 토큰 사용량이 함께 온다. 한 줄로 오는 값인데, 풀어 쓰면 이렇다.

```json
{
  "type": "turn.completed",
  "usage": {
    "input_tokens": 24763,
    "cached_input_tokens": 24448,
    "output_tokens": 122,
    "reasoning_output_tokens": 0
  }
}
```

최종 메시지만 파일로 받고 싶으면 `-o`(`--output-last-message`)를 쓴다. 파일에 쓰면서 `stdout`에도 같이 출력되므로, 다음 스텝이 파일을 읽게 하면 파싱이 안정된다.

```bash
codex exec "테스트 실패 원인만 요약해" -o /tmp/summary.md
```

정해진 필드가 필요한 자동화라면 `--output-schema`로 JSON 스키마를 넘긴다. 예를 들어 `{"project_name": string, "programming_languages": string[]}` 같은 스키마를 주면 최종 응답이 그 모양으로 나온다.

## 키를 프록시 뒤로 옮긴다

`openai/codex-action@v1`은 Codex CLI를 설치하고, Responses API로 가는 로컬 프록시를 띄운 뒤 CLI를 그 프록시에 붙인다. 키는 액션 입력으로만 들어가고 CLI 환경변수에는 남지 않는다. PR 리뷰를 붙이는 최소 구성은 이 정도다.

{% raw %}
```yaml
name: PR review
on:
  pull_request:
    types: [opened]

jobs:
  codex:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    outputs:
      final_message: ${{ steps.run_codex.outputs.final-message }}
    steps:
      - uses: actions/checkout@v5
        with:
          ref: refs/pull/${{ github.event.pull_request.number }}/merge
          persist-credentials: false
      - name: Run Codex
        id: run_codex
        uses: openai/codex-action@v1
        with:
          openai-api-key: ${{ secrets.OPENAI_API_KEY }}
          permission-profile: ":workspace"
          prompt: |
            이 PR이 바꾼 부분만 검토해. 버그, 경계 조건, 빠진 테스트 위주로 짧게.
```
{% endraw %}

`permission-profile`은 파일시스템과 네트워크 권한을 따로 적는 방식으로, 쓰기가 필요한 워크플로에는 `:workspace`, 읽기만 필요하면 `:read-only`를 준다. 아직 beta라 Codex CLI `0.138.0` 이상이 필요하고, `sandbox` 입력과는 같이 쓸 수 없다. 둘 다 넘기면 Codex가 시작하기 전에 실패한다.

여기서 정직하게 짚어야 할 부분이 있다. 프록시는 키를 CLI 환경변수에서 치울 뿐, 키를 쓰는 프로세스를 없애지는 않는다. 액션 문서도 읽기 전용 전략에서 "키는 여전히 프록시를 지나므로, Codex가 프로세스 메모리에 닿을 수 있다면 읽을 수 있다"고 적어 둔다. 그래서 경계는 "키를 절대 못 보게"가 아니라 "키를 볼 수 있는 프로세스와 저장소에 쓸 수 있는 프로세스를 같은 job에 두지 않는다"가 된다.

액션은 기본적으로 저장소에 쓰기 권한이 있는 사용자만 실행할 수 있게 막는다. `allow-users`로 예외를 늘릴 수 있지만, 그 목록은 신뢰하는 사람만 적어야 한다.

## 패치 생성과 PR 생성을 다른 job으로 나눈다

자동 수정은 권한이 두 방향으로 필요하다. 패치를 만들려면 코드를 고칠 수 있어야 하고, PR을 열려면 저장소에 쓸 수 있어야 한다. 이 둘을 한 job에 몰아넣는 순간 위에서 본 예제가 된다. 지금 권장되는 구성은 패치를 파일로 떨어뜨리고, 다른 job이 그 파일을 받아 PR을 여는 방식이다.

![CI 자동 수정에서 키와 쓰기 권한을 다른 job으로 분리한 구조](/assets/images/posts/2026-11-30-codex-ci-key-boundary.png)

{% raw %}
```yaml
jobs:
  generate_fix:
    if: ${{ github.event.workflow_run.conclusion == 'failure' }}
    runs-on: ubuntu-latest
    permissions:
      contents: read
    outputs:
      has_patch: ${{ steps.diff.outputs.has_patch }}
    steps:
      - uses: actions/checkout@v5
        with:
          ref: ${{ github.event.workflow_run.head_sha }}
          fetch-depth: 0
          persist-credentials: false
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: if [ -f package-lock.json ]; then npm ci; fi
      - name: Run Codex
        uses: openai/codex-action@v1
        with:
          openai-api-key: ${{ secrets.OPENAI_API_KEY }}
          prompt: |
            npm test --silent 로 실패를 재현해. 테스트를 통과시키는 최소 변경만 하고,
            관계없는 파일은 건드리지 마.
      - name: Create patch
        id: diff
        run: |
          git add -N .
          git diff --binary HEAD > codex.patch
          [ -s codex.patch ] && echo "has_patch=true" >> "$GITHUB_OUTPUT"
      - uses: actions/upload-artifact@v4
        if: steps.diff.outputs.has_patch == 'true'
        with:
          name: codex-fix-patch
          path: codex.patch

  open_pr:
    needs: generate_fix
    if: needs.generate_fix.outputs.has_patch == 'true'
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: codex-fix-patch
      - run: git apply codex.patch
```
{% endraw %}

job 사이에는 파일시스템이 남지 않으므로 패치는 artifact로 넘긴다. `open_pr` 쪽에는 `openai-api-key`가 없다. 여기서 실제 PR 생성은 `peter-evans/create-pull-request` 같은 액션으로 이어 붙이면 된다.

| job | 권한 | 키 |
| --- | --- | --- |
| generate_fix | 읽기 | 있음 |
| open_pr | 쓰기 | 없음 |

`generate_fix`는 실패 재현과 패치 생성까지만 하고, `open_pr`이 그 패치로 브랜치를 밀고 PR을 연다. 표만 보면 당연해 보이는데, 실제로 어기기 쉬운 지점은 `generate_fix` 쪽에 편의를 위해 권한을 얹는 순간이다. "패치 만들다 실패하면 바로 푸시하게 하자" 같은 한 줄이 경계를 다시 허문다.

## 0.172.0 기준으로 달라진 플래그

예전 블로그 글을 그대로 따라 하면 명령이 거부되는 경우가 있다. 최근에 바뀐 것만 추리면 이렇다.

- `--full-auto`는 지원 종료. `--sandbox workspace-write`로 바꾸거나 `--approve-for-me`를 쓴다.
- `approval_policy = "untrusted"`는 폐기됐다. 설정 파일이나 프로필에 남아 있으면 클라이언트가 시작되지 않을 수 있으니 지운다.
- `permission-profile`과 `sandbox`를 같이 넘기면 시작 전에 실패한다. 하나만 쓴다.
- Windows 러너는 샌드박스가 없어 `safety-strategy: unsafe`가 유일한 선택지다.

`--full-auto`는 편해서 많은 스크립트에 남아 있다. 지금은 `codex exec`가 기본으로 읽기 전용 샌드박스를 쓰고, 쓰기가 필요하면 `--sandbox workspace-write`를 명시해야 한다. `danger-full-access`는 격리된 컨테이너 안에서만 쓴다.

설정 파일을 사내 템플릿으로 뿌려 둔 조직이라면 `~/.codex/config.toml`과 프로필 파일에 남은 `untrusted` 값을 먼저 지워야 한다. Codex가 아무 메시지도 없이 뜨지 않는 경우의 흔한 원인이다.

## 한 번 도는 데 얼마인가

위에서 본 `turn.completed`의 사용량을 그대로 계산해 보자. 입력 24,763토큰 중 24,448토큰이 캐시에서 읽혔다. 아래 단가는 100만 토큰당 달러다.

| 모델 | 입력 | 출력 | 캐시 |
| --- | --- | --- | --- |
| gpt-6.2-sol | $2.00 | $10.00 | $0.10 |
| gpt-6.2-astra | $8.00 | $40.00 | $0.40 |
| gpt-6-luna | $0.10 | $0.50 | $0.01 |

`gpt-6.2-sol`이면 캐시에 안 걸린 315토큰이 $0.00063, 캐시 읽기 24,448토큰이 $0.00244, 출력 122토큰이 $0.00122로 합계 약 $0.0043이다. 같은 조건에서 `gpt-6.2-astra`는 약 $0.0172, `gpt-6-luna`는 약 $0.00034다. 하루 100번 돌려도 sol 기준 43센트 수준이다.

숫자가 작아 보이는 건 이 예시가 저장소 구조를 요약하는 짧은 작업이기 때문이다. 자동 수정은 테스트 로그, 실패한 파일, 관련 소스를 통째로 읽으므로 입력이 몇 배로 커진다. 비용은 입력 토큰에 거의 비례해서 늘어난다고 보면 된다.

캐시도 계산에 넣어야 한다. GPT-5.6 이후 모델의 캐시 수명은 기본 30분이고, 쓰기는 일반 입력의 1.25배다. 연달아 도는 실행은 앞선 접두사를 그대로 재사용하지만, 새벽에 한 번 도는 야간 작업은 매번 캐시를 새로 쓴다. 같은 워크플로를 30분 안에 여러 번 돌리는 구조라면 두 번째부터 단가가 크게 떨어진다.

## 실제로 막히는 지점

- **Git 저장소가 아니면 실행을 거부한다.** 파괴적 변경을 막으려는 장치다. 임시 디렉터리에서 돌린다면 `--skip-git-repo-check`가 필요하다.
- **리눅스 컨테이너에서 샌드박스가 안 걸린다.** Codex는 리눅스에서 `bubblewrap`으로 샌드박스를 만든다. 도커 안에서 `bwrap`이 막혀 있으면 샌드박스 모드가 기대대로 동작하지 않는다.
- **MCP 서버가 `required = true`인데 뜨지 않으면 종료된다.** 선택 사항이면 그냥 넘어가지만, 필수로 표시해 두면 `codex exec`가 에러로 끝난다.
- **`auth.json`은 비밀번호 취급이다.** ChatGPT 계정으로 CI를 돌리는 구성은 접근 토큰이 든 이 파일을 저장소에 두게 되기 쉽다. 공개 저장소에는 쓰지 말고, API 키 경로를 기본으로 두는 편이 낫다.
- **세션 파일을 남기고 싶지 않으면 `--ephemeral`.** 러너 홈이 네트워크 마운트인 환경에서는 이 옵션이 문제를 줄여 준다.

## 붙이기 전에 확인할 세 줄

키가 있는 job에 쓰기 권한이 있는가. 패치를 만드는 코드가 저장소 코드를 실행하는가. 그 실행 환경에 시크릿이 있는가. 셋 중 하나라도 "예"면 위 구조로 쪼개야 한다.

Codex에 규칙을 미리 먹여 두면 패치가 엉뚱한 파일을 건드리는 일이 줄어든다. 규칙 파일을 어떻게 두는지는 [Cursor 규칙 파일 설정](/2026/11/28/cursor-rules-practical-setup/)에서 다뤘고, 같은 프롬프트를 반복해서 보내는 비용은 [프롬프트 캐싱 글](/2026/11/29/claude-api-prompt-caching-cache-miss/)에서 계산해 두었다. Codex 관련 글은 [ChatGPT / OpenAI 카테고리](/categories/chatgpt/)에 모아 둔다.
