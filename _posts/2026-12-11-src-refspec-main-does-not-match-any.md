---
layout: post
title: "src refspec main does not match any, 원인은 브랜치 이름과 커밋 둘 중 하나"
description: "git push 뒤에 뜨는 src refspec main does not match any는 원격 문제가 아니라 내 저장소에 그 이름의 브랜치가 없다는 뜻입니다. 커밋이 하나도 없을 때와 브랜치 이름이 master일 때가 대부분이고, git branch -M main을 해도 커밋이 없으면 같은 문장이 다시 나옵니다. 2026-12-11 git 2.47.3에서 두 경우와 비슷한 문장들을 직접 재현해 확인했습니다."
date: 2026-12-11 09:20:00 +0900
category: git
tags: [git, github, push, src-refspec, troubleshooting]
level: beginner
image: "/assets/images/posts/2026-12-11-src-refspec-thumbnail.jpg"
---

`git push origin main`을 쳤는데 `error: src refspec main does not match any`가 나왔다면, 원격 저장소가 문제인 게 아니다. 이 문장은 푸시를 시작하기 전에 내 저장소 안에서 `main`이라는 이름을 찾지 못했다는 뜻이다. 바로 아래 따라오는 `error: failed to push some refs to ...`는 "아무것도 올라가지 않았다"는 결과를 한 번 더 말해 주는 줄이라, 원인으로 읽을 필요가 없다.

갈래는 대개 두 개다. 커밋이 아직 하나도 없어서 브랜치가 실체로 존재하지 않거나, 브랜치 이름이 `master`인데 `main`으로 밀었거나. 이 글은 그 둘을 가르는 명령 세 개와, 각 경우에 남는 선택지를 다룬다.

아래 출력은 2026년 12월 11일 git 2.47.3(리눅스)에서 로컬 bare 저장소를 원격으로 두고 직접 재현한 것이다. 그래서 원격 주소가 `../remote.git` 같은 로컬 경로로 찍혀 있다. 원격 주소만 다르고 문장은 같다.

## 원인이 들어 있는 줄은 첫 줄뿐이다

같은 실패인데 줄이 두 개라서, 둘 다 읽으려다 시간을 쓰는 경우가 많다. 두 줄은 하는 말이 다르다.

| 출력 줄 | 실제로 말하는 것 | 읽는 위치 |
| --- | --- | --- |
| `error: src refspec main does not match any` | 내 저장소에 `main`이라는 ref가 없다 | 원인 |
| `error: failed to push some refs to '...'` | 이번 푸시로 올라간 것이 없다 | 결과 |

`refspec`은 `원본:대상` 형태로 적는 참조 규칙이다. `git push origin main`이라고만 쓰면 대상이 생략돼서 `main:main`, 즉 "내 `main`을 원격 `main`으로"가 된다. 이때 원본 쪽 `main`은 원격이 아니라 내 저장소에서 찾는다. git 소스(`builtin/push.c`)의 `set_refspecs()`도 입력한 이름을 `get_local_heads()`로 받은 로컬 브랜치 목록과 맞춰 보고, 맞는 게 없으면 그대로 넘긴다. 그래서 원격에 `main`이 있어도, 내 쪽에 없으면 이 문장이 나온다.

![두 줄이 각각 말하는 것과, 첫 줄에서 갈라지는 두 원인](/assets/images/posts/2026-12-11-src-refspec-two-lines.png)

## 삼십 초면 갈린다

추측보다 명령 세 개가 빠르다. 저장소 폴더에서 그대로 쳐 보면 된다.

```text
$ git branch -vv
* master 1774214 first
```

커밋이 있는 저장소라면 지금 서 있는 브랜치에 `*`가 붙어서 나온다. 여기 이름이 `master`라면 원인은 이름 쪽이다.

```text
$ git log --oneline -1
fatal: your current branch 'main' does not have any commits yet
```

커밋이 하나도 없으면 `git branch -vv`는 아무것도 출력하지 않고 종료 코드만 0으로 남는다. 이때 `git log`가 위 문장으로 끝나면, 브랜치 이름을 고쳐도 해결되지 않는다.

```text
$ git rev-parse --verify main
fatal: Needed a single revision
```

`main`이라는 이름이 로컬에 없다는 확인이다. 브랜치 목록과 이 명령의 결과가 어긋나면 십중팔구 이름 문제다.

| 화면에 이렇게 나오면 | 원인 | 볼 곳 |
| --- | --- | --- |
| `git branch -vv`가 비어 있고 `git log`가 `does not have any commits yet` | 커밋이 없다 | 아래 "이름을 바꿨는데" 절 |
| `git branch -vv`에 `master`만 있다 | 이름이 다르다 | 아래 "master일 때" 절 |
| 이름은 `main`인데 `Main`으로 밀었다 | 대소문자 | 아래 "이름은 맞는데" 절 |
| `! [rejected] main -> main (fetch first)` | 원격에 내가 모르는 커밋이 있다 | 아래 "둘째 줄이 같을 때" 절 |

## 브랜치가 master일 때 남는 선택지 세 개

`git init`은 아직 `master`를 기본 이름으로 쓴다. 2.47.3에서 `git init`을 치면 이런 안내가 같이 나온다.

```text
hint: Using 'master' as the name for the initial branch. This default branch name
hint: is subject to change. To configure the initial branch name to use in all
hint: of your new repositories, which will suppress this warning, call:
hint:
hint: 	git config --global init.defaultBranch <name>
```

GitHub 쪽 기본 브랜치가 `main`이라 이름이 어긋난 것이니, 어느 쪽에 맞출지를 먼저 정하면 된다. 셋 다 실제로 돌려서 결과를 확인했다.

| 선택 | 명령 | 결과 |
| --- | --- | --- |
| 로컬 이름을 바꾼다 | `git branch -M main` 뒤 `git push -u origin main` | 로컬 브랜치 이름이 `main`으로 바뀌고 원격에 `main`이 생긴다 |
| 있는 이름으로 올린다 | `git push -u origin master` | 원격에 `master`가 생긴다. 저장소 기본 브랜치가 `main`이면 GitHub 설정에서 따로 바꿔야 한다 |
| 원격 이름만 main으로 | `git push -u origin master:main` | 로컬은 `master`로 두고 원격에 `main`을 만든다. 추적도 `origin/main`으로 잡힌다 |

세 번째는 로컬 이름을 건드리기 싫을 때 쓸 수 있다. 실제 출력은 `* [new branch] master -> main`에 이어 `branch 'master' set up to track 'origin/main'.`까지 나오고, `git branch -vv`에 `[origin/main]`이 붙는다. 다만 팀에서 이미 `master`로 쓰고 있는 저장소라면 이름을 갑자기 바꾸는 쪽이 더 성가시니, 혼자 쓰는 저장소일 때만 첫 번째를 권한다.

## 이름을 바꿨는데 같은 문장이 또 나올 때

여기가 검색으로는 잘 안 나오는 자리다. 블로그 안내대로 이름을 바꿨는데 똑같은 오류가 다시 뜨는 경우가 실제로 있다.

```text
$ git branch -M main
$ git push -u origin main
error: src refspec main does not match any
error: failed to push some refs to '../remote.git'
```

`git branch -M main`은 성공하고 종료 코드도 0이다. 그런데 푸시는 같은 문장으로 막힌다. 브랜치는 커밋이 가리키는 곳에 붙는 이름표라서, 커밋이 하나도 없으면 이름표만 바뀌고 가리킬 대상이 없다. `git status`가 `No commits yet`이라고 말하는 상태다.

이 상태에서 `git branch main`으로 브랜치를 만들라는 안내도 돌아다니는데, 커밋이 없을 때는 이렇게 실패한다.

```text
$ git branch main
fatal: not a valid object name: 'master'
```

이미 `master`라는 이름이 있는데 또 만들려 해서 나는 문장이 아니다. 가리킬 커밋 자체가 없어서 나는 문장이다. 커밋 없이 브랜치 이름을 옮기려면 `git checkout -b main`을 쓰면 된다. `Switched to a new branch 'main'`이 나오고, 그래도 푸시는 커밋을 만든 뒤에야 된다.

```text
$ git checkout -b main
$ git add .
$ git commit -m "first commit"
$ git push -u origin main
```

한 가지 더. 커밋을 했다고 생각했는데 `git log`가 비어 있다면 커밋이 실패한 것이다. 이름과 이메일이 설정되지 않은 환경에서 흔하다.

```text
$ git commit -m "first commit"
Author identity unknown

*** Please tell me who you are.
...
fatal: unable to auto-detect email address (got 'unknown@workspace.(none)')
```

이 문장이 지나갔으면 `git add`만 된 상태로 남는다. `git config --global user.name "이름"`과 `git config --global user.email "메일"`을 먼저 채우고 다시 커밋하면 된다. CI나 도커 안에서 `git commit`이 조용히 실패하는 경우도 같은 이유다.

![커밋 유무와 브랜치 이름으로 갈라지는 세 갈래](/assets/images/posts/2026-12-11-src-refspec-branch-commits.png)

## 이름은 맞는데 안 될 때

브랜치도 `main`이고 커밋도 있는데 같은 문장이 나오면, 남은 건 입력한 이름 쪽이다. ref 이름은 대소문자를 구분한다. `main` 브랜치가 있는 저장소에서 `Main`으로 밀면 이렇게 된다.

```text
$ git push origin Main
error: src refspec Main does not match any
error: failed to push some refs to '../remote.git'
```

태그와 브랜치를 헷갈린 경우도 같은 문장으로 끝난다. `v1.0` 태그가 있으면 `git push origin v1.0`은 되고, `v`를 뺀 `git push origin 1.0`은 `error: src refspec 1.0 does not match any`가 된다. 로컬에 있는 ref면 브랜치든 태그든 원본으로 쓸 수 있다는 뜻이라, 반대로 말하면 로컬에 없는 이름은 무엇이든 이 문장이 된다.

그리고 `git push`를 인자 없이 쳤을 때는 문장이 아예 다르다. 이쪽은 원인이 아니라 설정이 비어 있다는 안내다.

```text
$ git push
fatal: The current branch main has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin main
...
```

`src refspec` 문장은 이름을 직접 적었을 때만 나온다는 걸 기억해 두면, 검색으로 들어온 문장과 지금 화면의 문장이 같은 상황인지 빨리 판단할 수 있다.

## 둘째 줄이 같다고 같은 오류가 아니다

`error: failed to push some refs to ...`는 아래처럼 다른 실패에서도 똑같이 나온다. GitHub에서 저장소를 만들 때 README를 추가했다면 거의 이쪽이다.

```text
$ git push -u origin main
To ../remote.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '../remote.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. ...
```

이때는 첫 줄이 `src refspec`이 아니라 `! [rejected]`다. 내 `main`은 멀쩡히 있고, 원격에 내가 모르는 커밋이 있어서 거부된 것이다. 여기서 `--force`를 쓰면 원격의 README가 사라지니, 순서는 가져와서 합치는 쪽이다.

다만 그 다음에 또 다른 문장을 만나기 쉽다. git 2.47.3에서 README만 있는 원격과 내 첫 커밋을 합치려고 `git pull`을 치면 이렇게 막힌다.

```text
fatal: Need to specify how to reconcile divergent branches.
```

`git pull --no-rebase`로 방향을 정해 주면 `fatal: refusing to merge unrelated histories`가 나오고, 여기까지 와야 서로 다른 이력이라는 걸 알려 준다. 합치려면 `git pull --no-rebase --allow-unrelated-histories`를 쓴다. 실제로 돌려 보면 `Merge made by the 'ort' strategy.`로 끝나고 두 이력이 하나로 합쳐진다. README와 내 파일이 서로 다른 파일이라 충돌 없이 지나갔다.

## 다음에 같은 자리에서 멈추지 않으려면

새 저장소를 만들 때 기본 이름부터 맞춰 두면 이 문장을 다시 볼 일이 줄어든다.

```text
$ git config --global init.defaultBranch main
$ git config --global push.autoSetupRemote true
```

두 번째 설정은 `git push`를 인자 없이 쳐도 처음 푸시에서 추적을 잡아 준다. 2.47.3에서 확인한 출력은 `* [new branch] main -> main`에 이어 `branch 'main' set up to track 'origin/main'.`이고, `git branch -vv`에 `[origin/main]`이 붙는다. 매번 `-u origin main`을 붙이는 습관을 줄이는 쪽이 실수를 덜 만든다.

## 이 순서로도 안 되면

문장이 `src refspec`으로 시작하지 않는다면 이 글의 범위 밖이다. 같은 `failed to push some refs`라도 원인은 따로 있다.

- 서버 쪽 저장소가 bare가 아니고 지금 체크아웃된 브랜치로 밀면 `remote: error: refusing to update checked out branch: refs/heads/main`이 원격에서 돌아온다. 배포 서버에 직접 밀던 습관이 남아 있을 때 나온다.
- 인증이나 권한 문제는 첫 줄부터 다르다. `remote: Permission to ... denied`나 `fatal: Authentication failed`가 나오면 토큰·SSH 키 쪽을 봐야 한다.
- 서브모듈이나 워크트리에서 밀 때는 `src refspec`이 아니라 경로가 등장하는 다른 문장이 나온다.

지난번에 이름이 바뀐 명령 때문에 시간을 쓴 적이 있다면 [huggingface-cli가 hf로 바뀐 과정](/2026/12/04/huggingface-cli-command-not-found/)도 같은 종류의 이야기다. 반대로 이번처럼 문장 안에 답이 들어 있는 경우는 [Playwright가 브라우저를 찾은 경로를 그대로 보여 준 글](/2026/12/10/playwright-executable-doesnt-exist-path/)에서 다뤘다. git 관련 글은 [Git 카테고리](/categories/git/)에 모아 두었다.

문장이 두 줄이면 첫 줄만 읽으면 된다. 오늘 첫 줄이 `src refspec`으로 시작했다면, 원격이 아니라 내 폴더 안에 그 이름이 있는지부터 보면 된다.
