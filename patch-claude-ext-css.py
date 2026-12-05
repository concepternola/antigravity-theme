#!/usr/bin/env python3
"""Claude Code 확장의 채팅 화면(CSS)이 에디터 테마 색을 읽게 만드는 선택 도구.
NANA made · MIT

!! 먼저 읽을 것 !!
  - 비공식이다. 확장 제작사와 아무 관계가 없다.
  - 확장 파일을 내 컴퓨터에서 직접 수정한다(확장 폴더 안의 webview/*.css 뒤에 규칙을 덧붙임).
  - 확장이 업데이트되면 폴더가 새로 생겨 패치가 사라진다. 그때마다 이 스크립트를 다시 돌린다.
  - 언제든 `--revert` 로 원래 파일로 되돌린다. 원본은 `*.bak-colorkit` 로 보관한다.
  - 이 꾸러미에는 확장 파일이 들어 있지 않다. 내 컴퓨터에 설치된 것만 건드린다.

왜 필요한가
  채팅 입력창 테두리, 포커스 링, 보내기·멈춤 버튼, 권한 모드 표시, 작업 중 표시는 확장이 자기 색으로 칠한다.
  그래서 에디터 색을 바꿔도 채팅 안쪽만 그대로다. 이 도구는 그 자리들이 아래 테마 색 키를 읽게 바꾼다.
  색 값을 CSS 에 박지 않으므로, 한 번 패치한 뒤 색을 바꾸는 건 설정(팔레트)만 고치면 된다.
  "작업 중 표시"는 진행 중인 줄 앞의 점(잔잔한 파문), 그 줄의 이름표 칩·경과 시간·도구 이름 글자,
  입력창의 "N agent" 알약을 가리킨다.

읽는 테마 색 키 (설정에 없으면 파랑 계열 중립 기본색이 쓰이니, 팔레트에 이 키들이 다 들어 있어야 어색하지 않다)
  focusBorder                       테두리·포커스 링
  textLink.foreground               진행 중 표시의 글자·점(읽히는 포인트 색)
  button.background                 보내기·멈춤 버튼, 작업 중 알약의 면
  button.foreground                 그 면 위의 글자·아이콘
  button.hoverBackground            눌렀을 때 면
  list.activeSelectionBackground    연한 배경(알약·모드 표시·진행 중 이름표 칩)
  inputOption.activeBorder          입력창 평소 테두리

쓰는 법:  python patch-claude-ext-css.py [--dry] [--revert] [--ext-dir <폴더>]
  기본: 아래 위치에서 anthropic.claude-code-<버전> 폴더를 찾아, 위치마다 버전이 가장 높은 것을 패치한다.
    ~/.vscode/extensions · ~/.vscode-insiders/extensions · ~/.cursor/extensions
    ~/.windsurf/extensions · ~/.antigravity-ide/extensions · ~/.vscode-oss/extensions
  --ext-dir 은 확장 폴더 하나, 또는 확장들이 모인 폴더를 직접 가리킨다(이때는 기본 위치를 보지 않는다).
  패치한 뒤에는 창마다 명령 팔레트의 `Developer: Reload Webviews` 를 한 번 한다.

CSS 클래스 이름 끝의 해시(inputContainer_xxxxxx 꼴)는 확장 빌드마다 바뀐다. 코드에 박지 않고
  ① 옛 디자인 규칙은 해시를 와일드카드로 받고 규칙 내용으로 거르고,
  ② 새 디자인 규칙은 CSS 에서 이름을 찾아 쓰고, 못 찾으면 [class*=이름_] 속성 선택자로 대신한다.
항상 `*.bak-colorkit` 원본에서 시작하므로 몇 번을 돌려도 결과가 같다.
패치한 규칙이 0개면 확장 구조가 바뀐 것이다 — 크게 경고하고 아무것도 쓰지 않는다.

종료 코드: 0 정상 · 1 오류 · 2 패치한 규칙 0개 · 3 확장을 못 찾음
"""
from __future__ import annotations

import argparse
import platform
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):  # 윈도우 콘솔에서 한글이 깨지지 않게
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# 테마 색을 읽는 값(두 번째 값은 그 키가 없을 때의 중립 기본색)
EDGE = "var(--vscode-focusBorder,#0078D4)"
FILL = "var(--vscode-button-background,#0078D4)"
FILL_HOVER = "var(--vscode-button-hoverBackground,#026EC7)"
ON_FILL = "var(--vscode-button-foreground,#FFFFFF)"
TINT = "var(--vscode-list-activeSelectionBackground,#0078D41F)"
IDLE = "var(--vscode-inputOption-activeBorder,#0078D48C)"
# 읽히는 포인트 글자색: focusBorder 는 잉크(거의 검정)로 둘 수도 있어서, 글자·점에는 링크 색을 쓴다.
ACCENT = "var(--vscode-textLink-foreground,#0078D4)"

BAK = ".bak-colorkit"
MARK = "window-colors-patch"
EXT_RE = re.compile(r"^anthropic\.claude-code-(\d+(?:\.\d+)*)(?:-(.+))?$")
ROOTS = [".vscode", ".vscode-insiders", ".cursor", ".windsurf", ".antigravity-ide", ".vscode-oss"]

def running_block(breathe=None):
    """「지금 하는 일」 강조 CSS. 옛·새 디자인 공통이다. 클래스 해시는 확장 빌드마다 바뀌므로
    [class*=이름_] 와 data-* 속성 선택자로만 잡는다.
      · 진행 중 줄(서브에이전트·도구)의 앞 점: 깜빡이는 대신 잔잔한 파문(고리가 퍼지며 사라짐) + 포인트색
      · 진행 중 줄의 글자: 이름은 연한 칩(틴트), 경과 시간·도구 이름은 포인트색
      · 입력창 "N agent" 알약: 일하는 중이거나 허락을 기다릴 때 포인트색 면으로 채우고 파문(대기는 더 빠르게)
      색은 전부 테마 색 키를 읽는다: 글자·점 = textLink.foreground, 면 = button.background,
      칩 = list.activeSelectionBackground.
    breathe: 새 디자인의 점 숨쉬기 키프레임 이름(없으면 None). 있으면 파문과 같이 돌린다."""
    dot = "[class*=timelineMessage_][class*=dotProgress_]:not([data-under-card] *)"
    run = "body [data-agents-dot=running][data-agents-dot=running][data-agents-dot=running]"
    wait = "body [data-agents-dot=waiting][data-agents-dot=waiting][data-agents-dot=waiting]"
    row = "[class*=focusFoldRow_]:has(>[class*=runningLabel_])>span"
    rules = [
        "@keyframes wc-ring{0%{box-shadow:0 0 0 0 color-mix(in srgb," + ACCENT + " 55%,transparent)}"
        "75%,100%{box-shadow:0 0 0 7px color-mix(in srgb," + ACCENT + " 0%,transparent)}}",
        "@keyframes wc-ring-fill{0%{box-shadow:0 0 0 0 color-mix(in srgb," + FILL + " 60%,transparent)}"
        "75%,100%{box-shadow:0 0 0 8px color-mix(in srgb," + FILL + " 0%,transparent)}}",
        dot + ":before{background-color:" + ACCENT + ";opacity:1;animation:1.5s ease-out infinite wc-ring}",
    ]
    if breathe:
        rules.append("[data-look=new] " + dot + ":before{animation:1.4s ease-in-out infinite " + breathe
                     + ",1.5s ease-out infinite wc-ring}")
    rules += [
        "body [class*=runningLabel_]{background:" + TINT + ";border-radius:4px;padding:0 6px}",
        "body [class*=runningLabel_],body [class*=runningLabel_] *{color:" + ACCENT + "!important;font-weight:600}",
        "body " + row + ",body " + row + " *{color:" + ACCENT + "!important;opacity:1;font-weight:500}",
        "[data-look=new] [class*=dotProgress_]:not([data-under-card] *) [class*=toolSummary_] [class*=toolNameText_]"
        "{color:" + ACCENT + ";font-weight:600}",
        "[data-look=new] [class*=dotProgress_] [class*=toolNameText_][data-delay]:after{color:" + ACCENT + "}",
        run + "," + wait + "{background:" + FILL + ";color:" + ON_FILL + ";font-weight:500;animation:1.6s ease-out infinite wc-ring-fill}",
        wait + "{animation-duration:1s}",
        run + ":hover," + wait + ":hover{background:" + FILL_HOVER + "}",
        "body [data-agents-dot=running] [data-status-dot],body [data-agents-dot=waiting] [data-status-dot]"
        "{--app-status-busy:" + ON_FILL + ";--app-status-pending:" + ON_FILL + "}",
        "@media (prefers-reduced-motion:reduce){[class*=timelineMessage_][class*=dotProgress_]:before,[data-agents-dot]{animation:none!important}}",
    ]
    return "".join(r + "\n" for r in rules)


# ── 규칙 모양 (해시는 와일드카드) ────────────────────────────────────────
# 옛 디자인: Auto·bypass 모드가 오류 빨강을 빌려 쓰는 규칙
MODE_RULE = re.compile(r"([^{}]*data-permission-mode=(?:auto|bypassPermissions)[^{}]*)\{([^{}]*)\}")
# 옛 디자인: 입력창 평소 테두리·포커스 링
BOX_RULE = re.compile(r"(\.inputContainer_[\w-]+(?:\[data-permission-mode=(?:acceptEdits|plan)\])?(?::focus-within)?)\{([^{}]*)\}")
FOCUS_RING = re.compile(
    r"--focus-ring-color:var\(--app-claude-orange\)"
    r"|--focus-ring-color:var\(--app-primary-foreground\)"
    r"|--focus-ring-color:var\(--vscode-focusBorder,var\(--app-button-background\)\)"
)
ANY_RULE = re.compile(r"([^{}]*)\{([^{}]*)\}")


# ═════════════════════════════════════════════════════════════════════
# 확장 폴더 찾기
# ═════════════════════════════════════════════════════════════════════
def native_tag() -> str:
    plat = {"win32": "win32", "darwin": "darwin"}.get(sys.platform, "linux")
    mach = platform.machine().lower()
    return "%s-%s" % (plat, "arm64" if mach in ("arm64", "aarch64") else "x64")


def best_in(root: Path):
    """root 안의 anthropic.claude-code-* 중 버전이 가장 높은 폴더(없으면 None)."""
    if not root.is_dir():
        return None
    best = None
    for d in root.iterdir():
        m = EXT_RE.match(d.name)
        if not m or not d.is_dir():
            continue
        ver = tuple(int(x) for x in m.group(1).split("."))
        key = (ver, (d / "webview").is_dir(), m.group(2) == native_tag(), d.name)
        if best is None or key > best[0]:
            best = (key, d)
    return best[1] if best else None


def find_extensions(ext_dir):
    """패치할 확장 폴더 목록."""
    if ext_dir:
        p = Path(ext_dir).expanduser()
        if (p / "webview").is_dir():
            return [p]
        b = best_in(p)
        return [b] if b else []
    found = []
    for r in ROOTS:
        b = best_in(Path.home() / r / "extensions")
        if b is not None:
            found.append(b)
    return found


# ═════════════════════════════════════════════════════════════════════
# CSS 에서 이름 발견 (해시를 몰라도 되게)
# ═════════════════════════════════════════════════════════════════════
def uniq(xs):
    return list(dict.fromkeys(xs))


def discover(css: str) -> dict:
    """확장 CSS 글 전체에서 「이 일을 하는 클래스」의 실제 이름을 찾는다."""
    d = {}
    d["input_new"] = uniq(re.findall(r"\.(inputContainer_[\w-]+)\{--mode-color:var\(--app-brand-edge\)", css))
    d["send_new"] = uniq(re.findall(
        r"\.(sendButton_[\w-]+)\[data-permission-mode=auto\]\{background-color:var\(--app-claude-clay-button-orange\)\}", css))
    # 확장 고유의 주황을 그대로 둘 것: 주황을 직접 읽는 규칙을 가진 마스코트·경고 표시
    sel_text = "\n".join(m.group(1) for m in ANY_RULE.finditer(css) if "var(--app-claude-orange)" in m.group(2))
    keep = []
    for base in ("perch", "usageFillHigh", "warningBranchPill"):
        keep += uniq(re.findall(r"\.(%s_[\w-]+)" % base, sel_text))
    d["keep_orange"] = keep
    d["has_new_look"] = "data-look=new" in css
    bm = re.search(r"@keyframes (breathe_[\w-]+)", css)  # 새 디자인의 점 숨쉬기 애니메이션 이름
    d["breathe"] = bm.group(1) if bm else None
    return d


def build_tail(d: dict):
    """원본 CSS 뒤에 덧붙일 글. 돌려주는 것: (글, 구조를 찾아서 덧붙인 블록 수, 못 찾은 항목들)

    「진행 중 강조」 블록은 속성 선택자라서 구조를 못 찾아도 항상 붙는다. 그래서 블록 수에는 세지 않는다
    (규칙 0개 경고가 이 블록 때문에 가려지지 않게)."""
    out = "\n/* %s: running state */\n" % MARK + running_block(d["breathe"])
    if not d["has_new_look"]:
        return out, 0, []
    blocks, missing, lines = 0, [], []
    lines.append("body[data-look=new],body[data-look=new].vscode-light{--app-brand-edge:%s;--app-brand-text:%s;"
                 "--app-brand-fill-strong:%s;--app-brand-tint:%s;--app-main-button-text:%s;--app-spinner-foreground:%s;"
                 # 권한 묻기 「Yes」 같은 주 버튼: 확장 기본은 면=검정·글자=흰색이다.
                 # 글자만 button.foreground 로 바꾸면 어두운 글자색일 때 검정 위 검정이 되니 면·테두리·hover 도 같이 바꾼다.
                 "--app-main-button-fill:%s;--app-main-button-border:%s;--app-main-button-hover:%s}"
                 % (EDGE, EDGE, FILL_HOVER, TINT, ON_FILL, EDGE, FILL, FILL, FILL_HOVER))
    lines.append("body[data-look=new]{--app-claude-orange:%s;--app-claude-clay-button-orange:%s}" % (EDGE, FILL))
    blocks += 1

    if d["keep_orange"]:
        lines.append(",".join("body[data-look=new] .%s" % c for c in d["keep_orange"]) + "{--app-claude-orange:#d97757}")
        blocks += 1
    else:
        missing.append("마스코트·경고 색 유지")

    if d["send_new"]:
        sels = []
        for s in d["send_new"]:
            sels += ["body[data-look=new] .%s[data-permission-mode=auto]" % s, "body[data-look=new] .%s" % s]
        lines.append(",".join(sels) + "{background-color:%s;color:%s}" % (FILL, ON_FILL))
        blocks += 1
    else:
        lines.append("body[data-look=new] [class*=sendButton_][data-permission-mode=auto],"
                     "body[data-look=new] [class*=sendButton_]{background-color:%s;color:%s}" % (FILL, ON_FILL))
        missing.append("새 디자인 보내기 버튼(속성 선택자로 대신함)")

    if d["input_new"]:
        for c in d["input_new"]:
            lines.append("body[data-look=new] .%s:not(:focus-within){border-color:%s}" % (c, IDLE))
            lines.append("body[data-look=new] .%s[data-permission-mode=bypassPermissions]{--mode-color:%s;--mode-tint:%s}"
                         % (c, EDGE, TINT))
        blocks += 1
    else:
        lines.append("body[data-look=new] [class*=inputContainer_]:not(:focus-within){border-color:%s}" % IDLE)
        lines.append("body[data-look=new] [class*=inputContainer_][data-permission-mode=bypassPermissions]"
                     "{--mode-color:%s;--mode-tint:%s}" % (EDGE, TINT))
        missing.append("새 디자인 입력창(속성 선택자로 대신함)")

    out += "\n/* %s: newLook */\n" % MARK + "".join(l + "\n" for l in lines)
    return out, blocks, missing


def patch_text(src: str, tail: str, name: str, dry: bool):
    cnt = {"mode": 0, "box": 0}

    def sub_mode(m):
        body = m.group(2)
        if "--app-error-foreground" not in body:
            return m.group(0)
        cnt["mode"] += 1
        b2 = body.replace("background-color:var(--app-error-foreground)", "background-color:" + FILL)
        b2 = b2.replace("var(--app-error-foreground)", EDGE)
        if dry:
            print("  [%s] %s" % (name, m.group(1).strip()[:100]))
        return m.group(1) + "{" + b2 + "}"

    def sub_box(m):
        body = m.group(2)
        b2 = body.replace("border:1px solid var(--app-input-border)", "border:1px solid " + IDLE)
        b2 = FOCUS_RING.sub("--focus-ring-color:" + EDGE, b2)
        if b2 == body:
            return m.group(0)
        cnt["box"] += 1
        if dry:
            print("  [%s] %s" % (name, m.group(1)))
        return m.group(1) + "{" + b2 + "}"

    out = MODE_RULE.sub(sub_mode, src)
    out = BOX_RULE.sub(sub_box, out)
    return out + tail, cnt


def read_text(p: Path) -> str:
    with open(str(p), encoding="utf-8", newline="") as f:  # 줄바꿈을 건드리지 않는다
        return f.read()


def write_text(p: Path, s: str):
    with open(str(p), "w", encoding="utf-8", newline="") as f:
        f.write(s)


def loud_zero(ext_name: str):
    bar = "!" * 70
    print(bar, file=sys.stderr)
    print("[경고] %s: 패치한 규칙이 0개다. 확장 CSS 구조가 바뀐 것 같다. 이 확장에는 아무것도 쓰지 않았다." % ext_name,
          file=sys.stderr)
    print("       (이 스크립트의 규칙 모양을 새 확장에 맞게 고쳐야 한다. 원래대로 두는 건 안전하다.)", file=sys.stderr)
    print(bar, file=sys.stderr)


# ═════════════════════════════════════════════════════════════════════
def do_one(ext: Path, dry: bool, revert: bool) -> int:
    """확장 폴더 하나 처리. 0 정상 · 1 오류 · 2 패치한 규칙 0개"""
    print("확장:", ext.name)
    web = ext / "webview"
    if not web.is_dir():
        print("[멈춤] webview 폴더가 없다: %s" % web, file=sys.stderr)
        return 1
    files = []
    for p in sorted(web.glob("*.css")):
        bak = p.with_name(p.name + BAK)
        probe = bak if bak.exists() else p
        if "--app-claude-orange" in read_text(probe):
            files.append((p, bak))
    if not files:
        print("[멈춤] 패치할 CSS 가 없다(--app-claude-orange 를 가진 파일 0개): %s" % web, file=sys.stderr)
        return 2

    if revert:
        for p, bak in files:
            if bak.exists():
                if not dry:
                    shutil.copyfile(str(bak), str(p))
                print(" ", p.name, "원본으로 되돌림" + (" (dry)" if dry else ""))
            else:
                print(" ", p.name, "백업이 없어 되돌릴 것이 없다")
        return 0

    srcs = {}
    for p, bak in files:
        if bak.exists():
            srcs[p] = read_text(bak)
        else:
            cur = read_text(p)
            if MARK in cur:
                print("[멈춤] %s 는 이미 패치돼 있는데 원본 백업(%s)이 없다. 확장을 다시 설치해 원본을 받은 뒤 돌린다."
                      % (p.name, bak.name), file=sys.stderr)
                return 1
            srcs[p] = cur

    tail, blocks, missing = build_tail(discover("\n".join(srcs.values())))
    plan, total = [], 0
    for p, bak in files:
        out, cnt = patch_text(srcs[p], tail, p.name, dry)
        total += cnt["mode"] + cnt["box"] + blocks
        print("  %s: 옛 디자인 규칙 — 모드 %d · 입력창 %d / 덧붙인 블록 %d / 진행 중 강조 블록 1(합계에 안 셈)"
              % (p.name, cnt["mode"], cnt["box"], blocks))
        plan.append((p, bak, out))
    for m in missing:
        print("  [주의] 못 찾음 — %s" % m)
    if total == 0:
        loud_zero(ext.name)
        return 2
    if dry:
        print("  합계", total, "(dry — 아무것도 안 썼다)")
        return 0
    for p, bak, out in plan:
        if not bak.exists():
            shutil.copyfile(str(p), str(bak))
        write_text(p, out)
    print("  합계", total)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Claude Code 확장 채팅 CSS 가 에디터 테마 색을 읽게 패치한다(비공식·선택)")
    ap.add_argument("--dry", action="store_true", help="아무것도 쓰지 않고 무엇을 바꿀지만 본다")
    ap.add_argument("--revert", action="store_true", help="원본(*%s)으로 되돌린다" % BAK)
    ap.add_argument("--ext-dir", metavar="폴더", help="확장 폴더 하나, 또는 확장들이 모인 폴더를 직접 지정")
    a = ap.parse_args(argv)

    exts = find_extensions(a.ext_dir)
    if not exts:
        print("[알림] Claude Code 확장(anthropic.claude-code-*)을 못 찾았다. --ext-dir 로 폴더를 직접 알려 준다.")
        return 3
    worst = 0
    for ext in exts:
        worst = max(worst, do_one(ext, a.dry, a.revert))
    if not a.dry and not a.revert and worst == 0:
        print("다음: 창마다 Developer: Reload Webviews 를 한 번 한다(그 창의 채팅 탭 작업이 끊기니 쉴 때).")
    return worst


if __name__ == "__main__":
    sys.exit(main())
