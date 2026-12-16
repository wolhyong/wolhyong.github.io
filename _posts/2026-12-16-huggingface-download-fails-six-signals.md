---
layout: post
title: "허깅페이스 모델 다운로드가 안 될 때, 문구가 갈리는 여섯 지점"
description: "hf download가 끝나지 않거나 OSError가 올라올 때 남는 말은 경우마다 다릅니다. huggingface_hub 2.7.0과 hf_xet 1.8.2, transformers 5.27.1과 4.44.2에서 직접 실행해 확인한 401 두 종류, 오프라인 모드가 원인을 한 문구로 뭉개는 이유, 0바이트로 남는 임시 파일과 디스크 오류까지 문구별로 갈랐습니다."
date: 2026-12-16 09:20:00 +0900
category: huggingface
tags: [huggingface-hub, transformers, download, cache, troubleshooting]
level: intermediate
image: "/assets/images/posts/2026-12-16-hf-download-thumbnail.jpg"
---

`hf download`가 끝까지 가지 않거나 파이썬에서 `OSError`가 올라오는데 이유가 안 보일 때가 있다. 화면에 남는 말은 경우마다 다른데, 대개는 "다운로드가 안 된다"로 뭉뚱그려 검색하고 제일 먼저 보이는 캐시 경로 변경부터 따라 한다. 문구를 먼저 읽으면 절반은 30초 안에 갈린다.

확인 기준일은 2026년 12월 16일이다. 리눅스에 `huggingface_hub` 2.7.0과 `hf_xet` 1.8.2, `transformers` 5.27.1을 설치해 돌렸고, 버전에 따라 말이 달라지는지 보려고 4.44.2를 따로 설치한 가상환경도 같이 썼다. 파이썬은 3.12.16이다. 128MB짜리 임시 파티션에 548MB 모델을 받다가 마지막 순간에 터진 일도 재료가 됐다.

![다운로드가 멈췄을 때 오류 문구별로 원인이 갈리는 지점](/assets/images/posts/2026-12-16-hf-download-signals.png)

## 오프라인 모드가 켜지면 원인이 한 문구로 뭉개진다

제일 먼저 볼 것은 `HF_HUB_OFFLINE`이다. 이 값이 1이면 라이브러리가 허브에 요청을 아예 보내지 않는다. 문제는 이 상태에서 실패 사유가 전부 같은 문구로 바뀐다는 점이다. 캐시가 빈 곳에서 세 가지를 차례로 요청해 봤다. 정상 리포지터리의 있는 파일, 없는 파일, 그리고 게이트가 걸린 저장소다.

| 실행 조건 | 돌려준 오류 |
| --- | --- |
| `HF_HUB_OFFLINE=1` | 셋 다 같은 오류 하나 |
| 기본값 | 정상, 404, 게이트로 각각 |

즉 오프라인 모드에서는 파일 이름이 틀렸는지, 승인이 없는지, 연결이 막혔는지를 문구로 가릴 수 없다. 같은 상태에서 `HF_HUB_OFFLINE=0`을 주면 다시 세 가지 오류가 제각각 나온다. 이 한 줄만 확인해도 헛짚는 경우가 크게 줄어든다.

비슷하지만 다른 문구도 있다. 함수에 `local_files_only=True`를 넘기면 `Cannot find the requested files in the disk cache and outgoing traffic has been disabled.`가 뜬다. 이건 "보내지 않기로 네가 정했다"는 뜻이라 오프라인 모드와 구분된다. 두 번째 문구가 나왔다면 코드에서 그 인자를 지우는 게 먼저다.

환경변수는 `huggingface_hub`를 import하는 시점에 읽힌다. 스크립트 중간에 `os.environ["HF_HUB_OFFLINE"] = "1"`을 넣어 봤지만 이미 읽은 값은 바뀌지 않아서 그대로 내려받았다. 노트북에서 셀 중간에 바꿔도 마찬가지다.

```
echo $HF_HUB_OFFLINE
python3 -c "from huggingface_hub import constants; print(constants.is_offline_mode())"
```

값이 True로 나오면 셸에서 변수를 지우거나 `HF_HUB_OFFLINE=0`을 주고 다시 실행한다. 도커라면 `-e`로 넘긴 값부터 확인해야 한다.

## 캐시는 있는데 못 찾겠다는 말이 나올 때

`We couldn't connect to`로 시작하는 `OSError`는 연결 문제로만 읽히지만, 실제로는 캐시를 다른 곳에서 찾고 있을 때도 그대로 나온다. 오프라인 상태에서 모델을 하나 불러 보니 두 버전의 문구가 이렇게 달랐다.

```
# transformers 5.27.1
OSError: We couldn't connect to 'https://huggingface.co' to load the files, and couldn't find them in the cached files.

# transformers 4.44.2
OSError: We couldn't connect to 'http://127.0.0.1:9' to load this file, couldn't find it in the cached files
and it looks like openai-community/gpt2 is not the path to a directory containing a file named config.json.
```

4.x는 리포지터리 이름을 로컬 경로처럼 한 번 더 시도한 흔적을 남기고, 5.x는 그 부분을 뺐다. 어느 쪽이든 원인은 같다. 그 프로세스가 보는 캐시 위치에 파일이 없다는 뜻이다. 같은 모델을 root로 받아 두고 서비스는 다른 계정으로 돌리거나, 도커에 볼륨을 안 붙였거나, 주피터 커널의 HOME이 다를 때 이 문구가 나온다.

경로는 아래 순서로 정해진다. 실제로 각 변수를 하나씩 넣어 출력을 확인한 결과다.

| 지정한 환경변수 | 실제로 쓰는 캐시 경로 |
| --- | --- |
| 없음 | `~/.cache/huggingface/hub` |
| `HF_HOME=/mnt/hf` | `/mnt/hf/hub` |
| `HF_HUB_CACHE=/mnt/c` | `/mnt/c` |
| 둘 다 | `HF_HUB_CACHE` |
| `XDG_CACHE_HOME`만 | `$XDG_CACHE_HOME` 아래 |

지금 실행 중인 프로세스가 어디를 보는지 확인하는 명령은 이 셋이면 충분하다.

```
hf env
python3 -c "from huggingface_hub.constants import HF_HUB_CACHE; print(HF_HUB_CACHE)"
hf cache list
```

`hf env`는 토큰 파일 경로와 저장된 토큰 유무, 끝점 주소, `hf_xet` 버전까지 한 번에 보여 준다. 캐시가 진짜 멀쩡한지는 체크섬으로 확인할 수 있다.

```
hf cache verify openai-community/gpt2
# Verified 5 file(s) for model 'openai-community/gpt2'. All checksums match.
```

캐시 안을 열어 보면 `models--openai-community--gpt2/snapshots/<커밋해시>/config.json`이 `blobs/` 아래 파일을 가리키는 심볼릭 링크다. 그래서 `snapshots` 폴더만 복사하면 빈 링크만 옮겨진다. 심볼릭 링크를 만들 수 없는 윈도우나 일부 드라이브에서 이 자리에 무엇이 남는지는 이번에 확인하지 못했다.

## 401이 뜨면 토큰보다 승인을 먼저 본다

401에도 두 가지가 있다. 게이트가 걸린 모델을 로그인 없이 요청하면 이렇게 온다.

```
401 Client Error ... Cannot access gated repo for url https://huggingface.co/meta-llama/Llama-2-7b-hf/resolve/main/config.json.
Access to model meta-llama/Llama-2-7b-hf is restricted. You must have access to it and be authenticated to access it. Please log in.
```

없는 이름으로 요청하면 404가 아니라 401이 온다.

```
401 Client Error ... Repository Not Found for url https://huggingface.co/없는이름/foo/resolve/main/config.json.
Please make sure you specified the correct repo_id and repo_type.
Invalid username or password.
```

비공개 리포지터리를 권한 없이 열 때도 같은 응답이라, 서버는 "없다"와 "네가 못 본다"를 구분해 주지 않는다. 오타를 의심해야 하는데 401이 와서 토큰 문제로 넘어가는 경우가 여기서 생긴다. 게다가 형식이 틀린 토큰을 넣고 같은 요청을 해도 게이트 문구는 글자 하나 바뀌지 않는다. 문구만으로는 토큰이 없는 것인지 승인이 없는 것인지 알 수 없다는 뜻이다.

그래서 계정 상태를 따로 확인한다. 로그인을 안 한 상태에서는 이렇게 나온다.

```
hf auth whoami
# Error: Not logged in. Run `hf auth login` first.
```

모델 페이지에서 Access 요청을 넣고 승인을 받은 뒤에 `hf auth login`으로 들어가야 한다. 승인 전에는 토큰을 넣어도 같은 401이 반복된다. CI나 서버에서는 `HF_TOKEN`을 환경변수로 넣는 편이 낫다. 저장된 토큰보다 이 값이 우선하는 순서는 [huggingface-cli가 hf로 바뀐 과정](/2026/12/04/huggingface-cli-command-not-found/)에서 다뤄 둔 그대로다.

## 404는 이름을 고치면 끝난다

```
404 Client Error. ... Entry Not Found for url: https://huggingface.co/openai-community/gpt2/resolve/main/nope.json.
404 Client Error. ... Revision Not Found for url: ... Invalid rev id: nope-branch
```

`resolve/main/` 뒤에서 404면 파일 경로 문제다. 하위 폴더에 있는 파일은 `onnx/decoder_model.onnx`처럼 posix 표기로 넘겨야 한다. `resolve/<브랜치>/`에서 404면 리비전 이름이 틀린 것이다. 받기 전에 목록과 총 용량을 먼저 볼 수 있다.

```
hf download openai-community/gpt2 --dry-run
# pytorch_model.bin                548.1M
# rust_model.ot                    702.5M
# tf_model.h5                      497.9M
```

이 출력은 디스크 여유를 볼 때도 그대로 쓴다. 받을 파일 수와 이미 캐시에 있는 파일이 같이 나오기 때문에, 같은 명령을 두 번 돌렸을 때 무엇이 남았는지도 보인다.

## 멈춘 것처럼 보이는 전송과 0바이트 임시 파일

`hf_xet` 1.8.2가 설치되어 있으면 다운로드는 Xet 경로로 간다. 이 방식은 파일을 조각으로 받아 마지막에 이어 붙이므로, 받는 중에는 진행률만 올라가고 디스크에는 아무것도 안 보인다. 248MB짜리 파일을 받다가 중간에 끊고 확인하니 캐시의 `blobs/<해시>.incomplete`가 0바이트였고, 실제로 받은 조각은 눈에 보이는 파일로 남지 않았다. 전송 로그에는 파일 전체가 블록 하나로 잡혀 있었다.

그래서 "임시 파일이 안 커지니 멈췄다"는 판단은 틀리기 쉽다. 같은 명령을 다시 돌리면 이어받지도 않는다. 1.2초씩 두 번 끊어 보니 이름이 다른 `.incomplete`가 두 개 생겼고, 첫 번째 파일 50MB는 그대로 남은 채 두 번째가 160MB까지 자랐다. 재시도가 실패가 아니라 디스크를 더 먹는 셈이다.

조각 단위 전송이 의심되면 Xet을 끄고 일반 HTTP로 받는다. 끄면 `blobs/<해시>.incomplete`에 받은 바이트가 실제로 쌓이기 때문에 진행 여부를 눈으로 볼 수 있다. 1.5초만 받고 끊었을 때 이 파일이 178MB까지 자라 있었다.

```
HF_HUB_DISABLE_XET=1 hf download <repo> <file>
```

이 변수도 import 시점에 읽히므로 파이썬 안에서 중간에 바꾸는 방식은 통하지 않는다. 프로세스를 띄울 때 붙이거나 실행 스크립트에 넣는다.

## 받기 전에 용량부터 확인한다

용량이 모자랄 때는 시작이 아니라 끝에서 터진다. 128MB짜리 임시 파티션에 548MB 파일을 받으니 진행률이 거의 끝까지 간 뒤에 이런 오류가 올라왔다.

```
RuntimeError: Task error: File reconstruction error: IO Error: No space left on device (os error 28)
```

Xet이 조각을 모아 파일을 쓰는 마지막 단계에서 실패한 것이라, 앞에서는 아무 징후가 없다. 중간에 끊긴 파일은 두 곳에 남는다. `--local-dir`로 받았다면 `<받은폴더>/.cache/huggingface/download/` 아래에, 캐시로 받았다면 `blobs/` 아래에 남는다. 캐시 쪽은 명령으로 치울 수 있다. 확인 프롬프트가 뜨니 자동화에서는 `-y`를 붙인다.

```
hf cache prune -y
```

`--local-dir`에 남은 조각은 이 명령이 치우지 않는다. 직접 지워야 한다.

## 다음에 또 멈추면 이 다섯 줄

```
echo $HF_HUB_OFFLINE
python3 -c "from huggingface_hub.constants import HF_HUB_CACHE; print(HF_HUB_CACHE)"
hf cache list
hf auth whoami
hf download <repo> <file> --dry-run
```

첫 줄이 값이 있으면 그게 원인이고, 둘째와 셋째가 서로 다른 경로를 가리키면 경로 문제, 넷째가 로그인 실패면 승인이나 토큰 문제다. 다섯째로 이름과 용량을 확인하면 남는 경우는 전송 정지뿐이다.

다만 프록시나 방화벽이 `huggingface.co`만 열어 두고 전송용 주소(`cas-server.xethub.hf.co` 같은)를 막아 둔 환경이라면 이 순서로는 풀리지 않는다. 문구는 계속 연결 실패로만 남고, 그때는 망을 관리하는 쪽에 어떤 주소를 열어야 하는지 물어야 한다. 가상환경이 꼬여 pip부터 다시 세워야 하는 상황은 [externally-managed-environment가 뜰 때](/2026/12/07/externally-managed-environment/)에 따로 적어 두었다.
