# window-colors

VS Code 계열 에디터의 창 색을 바꾸는 작은 설정 모음입니다. 흰 바탕에 포인트 색 하나를 얹은 팔레트 2종이 들어 있습니다.
폴더(창)마다 다른 팔레트를 쓰면, 창이 여러 개일 때 지금 어느 창인지 색만 보고 알 수 있습니다.

> **NANA made** — 이 꾸러미에 찍은 도장입니다. 라이선스 문구, 스크립트 머리말, 아래 그림 귀퉁이에도 같은 도장이 있습니다.

| 팔레트 | 모습 |
|---|---|
| `lime-white` | 흰 바탕, 라임 `#C8F53C` 포인트, 글자는 거의 검정 `#1B1B1B`, 링크는 올리브 `#4E6D0A` |
| `orange-white` | 흰 바탕, 얇은 회색 선, 오렌지 `#F4701F` 포인트, 링크는 진한 주황 `#D65A11` |

![lime-white](images/lime-white.png)
![orange-white](images/orange-white.png)

위 그림은 직접 그린 모형이며 실제 화면 캡처가 아닙니다.

## 지원하는 에디터

Antigravity IDE, VS Code, VS Code Insiders, Cursor, Windsurf, VSCodium

색을 칠하는 설정(`workbench.colorCustomizations`)은 VS Code 계열이 모두 쓰는 표준 기능이라, 폴더에 설치하는 방식은 에디터 종류와 상관없이 같습니다.
다만 이 꾸러미는 Antigravity IDE 를 기준으로 만들었고, 다른 에디터는 실제 앱을 띄워서 색이 칠해지는 것까지는 확인하지 못했으니, 거기서는 안 될 수도 있습니다.
다른 에디터에 대해서는 설정 파일을 쓰는 위치를 찾고 되돌리는 동작만 임시 폴더로 시험했습니다. 안 되는 게 있으면 알려 주세요.

## 쓰는 법 (3가지, 편한 것으로)

### 1. 직접 붙여 넣기 (도구 없음)

`palettes/lime-white.json` 안의 내용을 열어서, 색을 입히려는 폴더의 `.vscode/settings.json` 에 붙여 넣습니다.
이미 `workbench.colorCustomizations` 가 있으면 그 안의 `"[Default Light Modern]"` 블록만 바꿉니다.

### 2. 폴더 하나에 설치

색을 입힐 폴더로 이동해서 실행합니다. (Python 3.8 이상이 필요합니다. 맥·리눅스는 `python3`)

```
python install.py --palette lime-white
python install.py --palette orange-white --fonts      # 글꼴 설정도 같이
python install.py --palette lime-white --folder <폴더>  # 다른 폴더를 지정
python install.py --palette lime-white --dry          # 쓰지 않고 바뀔 내용만 보기
```

### 3. 모든 창에 설치 (사용자 설정)

```
python install.py --palette lime-white --user
python install.py --palette lime-white --user --app cursor   # 에디터가 여럿이면 하나 고르기
```

에디터가 여러 개 설치돼 있으면 목록을 보여 주고 `--app` 으로 고르게 합니다.

설치기는 팔레트에 있는 키만 덮어쓰고 나머지 설정은 그대로 둡니다. 몇 번 돌려도 결과가 같습니다.
쓰기 전에 `settings.json.bak-colorkit` 으로 백업합니다. 주석이 들어 있어 안전하게 읽을 수 없는 설정 파일은
건드리지 않고, 붙여 넣을 내용만 출력합니다.

## 적용이 안 될 때

- 테마가 `Default Light Modern` 이어야 합니다. 설치기가 `workbench.colorTheme` 도 맞춰 둡니다.
- `window.autoDetectColorScheme` 이 켜져 있으면 OS 밝기에 따라 다른 테마로 바뀌어 색이 안 먹을 수 있습니다. 끄세요.
- 설정을 바꾼 뒤 창을 다시 불러옵니다: 명령 팔레트 → `Developer: Reload Window`

## 되돌리기

```
python install.py --revert                  # 지금 폴더
python install.py --revert --user --app cursor
```

처음 적용하기 직전 상태로 돌아갑니다. 그 뒤에 직접 고친 설정도 함께 되돌아가니, 필요하면 백업 파일을 먼저 확인하세요.

## 글꼴

글꼴은 이 꾸러미에 들어 있지 않습니다. `--fonts` 는 채팅에 Pretendard, 편집기와 터미널에 Cascadia Mono 를 쓰도록
설정만 바꿉니다. 설치돼 있지 않으면 설정에 적힌 뒤쪽 대체 글꼴로 보입니다. 쓰고 싶다면 직접 설치하세요.
설치기는 글꼴이 없을 때 경고만 하고 아무것도 설치하지 않습니다.

## 선택: 채팅 확장 화면까지 맞추기 (비공식)

Claude Code 확장의 채팅 입력창 테두리, 보내기 버튼, 권한 모드 표시, 작업 중 표시는 확장이 자기 색으로 칠해서
에디터 색을 바꿔도 그대로입니다. `patch-claude-ext-css.py` 는 이 자리들이 에디터 테마 색을 읽게 바꿉니다.
작업 중 표시는 진행 중인 줄 앞의 점(잔잔한 파문), 그 줄의 이름표 칩·경과 시간 글자, 입력창의 `N agent` 알약입니다.

![chat](images/chat-patch.png)

패치가 읽는 테마 색 키는 아래 7개입니다. 팔레트에 모두 들어 있어서 따로 할 일은 없고, 직접 만든 팔레트에서
빠뜨리면 파랑 계열 기본색이 나옵니다.

| 키 | 칠하는 곳 |
|---|---|
| `focusBorder` | 테두리, 포커스 링 |
| `textLink.foreground` | 진행 중 표시의 글자·점 |
| `button.background` / `button.foreground` | 보내기·멈춤 버튼, `N agent` 알약의 면과 그 위의 글자 |
| `button.hoverBackground` | 눌렀을 때의 면 |
| `list.activeSelectionBackground` | 연한 배경(모드 알약, 진행 중 이름표 칩) |
| `inputOption.activeBorder` | 입력창 평소 테두리 |

```
python patch-claude-ext-css.py --dry      # 먼저 무엇이 바뀔지 보기
python patch-claude-ext-css.py            # 적용
python patch-claude-ext-css.py --revert   # 언제든 원래대로
```

반드시 알아 둘 것:

- 비공식입니다. 확장 제작사와 관계가 없습니다.
- 내 컴퓨터에 설치된 확장의 파일(`webview/*.css`)을 직접 고칩니다. 원본은 `*.bak-colorkit` 으로 남깁니다.
- 지원 에디터별 확장 폴더를 찾아서, 폴더마다 가장 높은 버전 하나씩 패치합니다. 못 찾으면 `--ext-dir <확장 폴더>` 로 알려 주세요.
- 확장이 업데이트되면 패치가 사라집니다. 그때 다시 실행하세요.
- 확장 구조가 바뀌면 규칙이 0개로 나올 수 있고, 이때는 경고만 하고 아무것도 쓰지 않습니다.
- 적용 뒤에 창마다 `Developer: Reload Webviews` 를 한 번 합니다. 진행 중인 채팅 작업이 끊길 수 있으니 쉴 때 하세요.

## 구성

```
palettes/lime-white.json     색 팔레트
palettes/orange-white.json
fonts.json                   글꼴 설정(선택)
install.py                   설치·되돌리기
patch-claude-ext-css.py      채팅 화면 패치(선택, 비공식)
images/                      모형 그림
```

---

## English (short)

Two small color palettes (`lime-white`, `orange-white`) for VS Code family editors, plus a stdlib-only installer.
Give each project folder its own accent color so you can tell windows apart at a glance.

- Supported: Antigravity IDE, VS Code, VS Code Insiders, Cursor, Windsurf, VSCodium.
  Built against Antigravity IDE. The other editors were not run as real apps (only settings-path detection and revert were
  tested in temporary folders), so it may not work there.
- `python install.py --palette lime-white` writes `.vscode/settings.json` in the current folder.
  `--user` targets user settings, `--fonts` adds font settings, `--dry` previews, `--revert` restores the backup.
- It only overwrites the palette's keys, replaces only the `[Default Light Modern]` block, backs up to
  `settings.json.bak-colorkit`, and leaves unreadable JSONC (comments) untouched while printing a snippet to paste.
- Fonts are not bundled; the font settings fall back to generic families if the fonts are missing.
- Optional and unofficial: `patch-claude-ext-css.py` edits the installed Claude Code extension's CSS locally so its
  input box, send button and "running" indicators (dots, name chip, `N agent` pill) follow the theme.
  Re-run it after every extension update; `--revert` undoes it.
- The images are drawn mockups, not real screenshots. MIT license. NANA made.
