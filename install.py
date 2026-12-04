#!/usr/bin/env python3
"""window-colors 설치기 — 색 팔레트(와 글꼴)를 에디터 설정 파일에 합친다.
NANA made · MIT

파이썬 3.8 이상만 있으면 된다(추가 설치 없음). 윈도우·맥·리눅스 공통.

쓰는 법
  python install.py --palette lime-white                 지금 폴더의 .vscode/settings.json 에 적용
  python install.py --palette orange-white --fonts       글꼴도 같이
  python install.py --palette lime-white --folder <폴더>  다른 폴더에 적용
  python install.py --palette lime-white --user           모든 창(사용자 설정)에 적용
  python install.py --user --app cursor --palette lime-white   에디터가 여럿이면 하나를 고른다
  python install.py --palette lime-white --dry           아무것도 쓰지 않고 무엇이 바뀔지만 본다
  python install.py --revert                             처음 적용하기 전 상태로 되돌린다

합치는 규칙
  - 팔레트에 있는 키만 덮어쓰고 나머지 설정은 그대로 둔다.
  - workbench.colorCustomizations 안에서는 "[Default Light Modern]" 블록만 통째로 바꾼다.
    다른 테마 블록과 테마 밖에 적어 둔 색은 그대로다.
  - 같은 명령을 몇 번 돌려도 결과가 같다.
  - 쓰기 전에 settings.json.bak-colorkit 으로 백업한다(처음 한 번만, 가장 원래 상태를 지킨다).
  - 주석이나 후행 쉼표가 들어 있어 안전하게 읽을 수 없는 설정 파일은 건드리지 않고,
    붙여 넣을 JSON 조각만 출력한다.

종료 코드: 0 정상 · 1 오류(없는 폴더·백업 없음 등) · 2 읽을 수 없는 설정(건드리지 않음)
"""
from __future__ import annotations

import argparse
import codecs
import json
import os
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):  # 윈도우 콘솔에서 한글이 깨지지 않게
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BAK_SUFFIX = ".bak-colorkit"
COLORS_KEY = "workbench.colorCustomizations"
THEME_BLOCK = "[Default Light Modern]"
HERE = Path(__file__).resolve().parent

# 지원 에디터: 이름 -> (표시 이름, 사용자 설정 폴더 이름 후보)
APPS = {
    "antigravity": ("Antigravity IDE", ["Antigravity IDE", "Antigravity"]),
    "vscode": ("VS Code", ["Code"]),
    "vscode-insiders": ("VS Code Insiders", ["Code - Insiders"]),
    "cursor": ("Cursor", ["Cursor"]),
    "windsurf": ("Windsurf", ["Windsurf"]),
    "vscodium": ("VSCodium", ["VSCodium"]),
}


# ═════════════════════════════════════════════════════════════════════
# 사용자 설정 위치
# ═════════════════════════════════════════════════════════════════════
def user_base(plat=None, env=None, home=None) -> Path:
    """에디터 설정 폴더들이 모여 있는 곳. (테스트하기 쉽게 플랫폼·환경을 인자로 받는다)"""
    plat = sys.platform if plat is None else plat
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    if plat.startswith("win"):
        return Path(env.get("APPDATA") or (home / "AppData" / "Roaming"))
    if plat == "darwin":
        return home / "Library" / "Application Support"
    return Path(env.get("XDG_CONFIG_HOME") or (home / ".config"))


def find_apps(base: Path):
    """설치된 흔적(<base>/<이름>/User 폴더)이 있는 에디터 목록: [(이름, 표시, User 폴더)]"""
    found = []
    for key, (label, dirs) in APPS.items():
        for d in dirs:
            user_dir = base / d / "User"
            if user_dir.is_dir():
                found.append((key, label, user_dir))
                break
    return found


# ═════════════════════════════════════════════════════════════════════
# 설정 파일 읽기·쓰기
# ═════════════════════════════════════════════════════════════════════
class Settings:
    """settings.json 한 개. state: 'new'(없음/빈 파일) · 'ok' · 'unreadable'"""

    def __init__(self, path: Path):
        self.path = path
        self.data = {}
        self.state = "new"
        self.bom = False
        self.newline = "\n"
        self.indent = "    "
        self.raw = b""
        self.existed = path.is_file()
        if not self.existed:
            return
        self.raw = path.read_bytes()
        self.bom = self.raw.startswith(codecs.BOM_UTF8)
        try:
            text = self.raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            self.state = "unreadable"
            return
        if "\r\n" in text:
            self.newline = "\r\n"
        m = re.search(r'\n([ \t]+)"', text)
        if m:
            self.indent = m.group(1)
        if not text.strip():
            return
        try:
            data = json.loads(text)
        except ValueError:
            self.state = "unreadable"
            return
        if not isinstance(data, dict):
            self.state = "unreadable"
            return
        self.data = data
        self.state = "ok"

    def render(self) -> bytes:
        text = json.dumps(self.data, indent=self.indent, ensure_ascii=False) + "\n"
        text = text.replace("\n", self.newline)
        return (codecs.BOM_UTF8 if self.bom else b"") + text.encode("utf-8")


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def block_diff(old: dict, new: dict) -> int:
    """색 블록에서 값이 달라지거나 생기거나 사라지는 키의 개수."""
    n = sum(1 for k, v in new.items() if k not in old or old[k] != v)
    n += sum(1 for k in old if k not in new)
    return n


def merge(data: dict, preset: dict):
    """data 를 제자리에서 고친다. 돌려주는 것: (바뀐 색 키 수, 바뀐 다른 설정 키 수)"""
    colors = other = 0
    for key, val in preset.items():
        if key == COLORS_KEY:
            cur = data.get(COLORS_KEY)
            if not isinstance(cur, dict):
                cur = {}
            old = cur.get(THEME_BLOCK)
            colors += block_diff(old if isinstance(old, dict) else {}, val[THEME_BLOCK])
            cur[THEME_BLOCK] = val[THEME_BLOCK]
            data[COLORS_KEY] = cur
        else:
            if key not in data or data[key] != val:
                other += 1
            data[key] = val
    return colors, other


def build_preset(palette, fonts: bool) -> dict:
    preset = {}
    if palette:
        preset.update(load_json(HERE / "palettes" / (palette + ".json")))
    if fonts:
        preset.update(load_json(HERE / "fonts.json"))
    return preset


def print_snippet(preset: dict):
    print("")
    print("    아래 줄들을 settings.json 맨 바깥 { } 안에 직접 붙여 넣는다.")
    print("    이미 workbench.colorCustomizations 가 있으면 그 안의 \"%s\" 블록만 바꾼다." % THEME_BLOCK)
    print("    (앞뒤 항목과 쉼표로 이어지는지 확인)")
    print("")
    body = json.dumps(preset, indent=2, ensure_ascii=False).splitlines()[1:-1]
    for line in body:
        print(line)
    print("")


# ═════════════════════════════════════════════════════════════════════
# 글꼴 점검 (경고만 한다 — 글꼴은 이 꾸러미에 들어 있지 않다)
# ═════════════════════════════════════════════════════════════════════
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def font_names() -> str:
    """이 컴퓨터에서 보이는 글꼴 이름·파일 이름을 소문자 한 덩어리 글로."""
    names = []
    dirs = []
    if sys.platform.startswith("win"):
        win = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
        if win:
            dirs.append(Path(win) / "Fonts")
        local = os.environ.get("LOCALAPPDATA")
        if local:
            dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(hive, r"Software\Microsoft\Windows NT\CurrentVersion\Fonts") as k:
                        i = 0
                        while True:
                            names.append(winreg.EnumValue(k, i)[0])
                            i += 1
                except OSError:
                    pass
        except ImportError:
            pass
    elif sys.platform == "darwin":
        home = Path.home()
        dirs += [Path("/System/Library/Fonts"), Path("/Library/Fonts"), home / "Library" / "Fonts"]
    else:
        home = Path.home()
        dirs += [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), home / ".fonts",
                 home / ".local" / "share" / "fonts"]
    for d in dirs:
        if not d.is_dir():
            continue
        for _root, _dirs, files in os.walk(str(d)):
            names.extend(files)
    return norm(" ".join(names))


def first_family(stack: str) -> str:
    return stack.split(",")[0].strip().strip("'\"")


def font_report(fonts_cfg: dict):
    wanted = []
    for key in ("chat.fontFamily", "editor.fontFamily"):
        if isinstance(fonts_cfg.get(key), str):
            fam = first_family(fonts_cfg[key])
            if fam and fam not in wanted:
                wanted.append(fam)
    have = font_names()
    for fam in wanted:
        if norm(fam) not in have:
            print("[글꼴] '%s' 이(가) 설치돼 있지 않은 것 같다. 이 꾸러미에는 글꼴이 들어 있지 않다." % fam)
            print("       설치하지 않아도 설정에 적힌 뒤쪽 대체 글꼴로 보인다. 쓰려면 직접 설치한다.")
        else:
            print("[글꼴] '%s' 확인됨" % fam)


# ═════════════════════════════════════════════════════════════════════
# 적용 · 되돌리기
# ═════════════════════════════════════════════════════════════════════
def backup_path(path: Path) -> Path:
    return path.with_name(path.name + BAK_SUFFIX)


def apply(path: Path, preset: dict, dry: bool) -> int:
    st = Settings(path)
    print("대상:", path)
    if st.state == "unreadable":
        print("[건드리지 않음] 이 설정 파일은 주석·후행 쉼표 등으로 안전하게 읽을 수 없다. 아무것도 쓰지 않았다.")
        print_snippet(preset)
        return 2
    colors, other = merge(st.data, preset)
    out = st.render()
    changed = colors + other
    print("바뀌는 키: %d개 (색 %d · 그 밖의 설정 %d)" % (changed, colors, other))
    if st.state == "ok" and out == st.raw:
        print("이미 같은 상태라 파일은 그대로 뒀다.")
    elif dry:
        print("(dry — 아무것도 쓰지 않았다)")
    else:
        bak = backup_path(path)
        if not bak.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            if st.existed:
                shutil.copy2(str(path), str(bak))
            else:
                bak.write_bytes(b"")  # 0바이트 = 원래 파일이 없었다는 표시
            print("백업:", bak.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp-colorkit")
        tmp.write_bytes(out)
        os.replace(str(tmp), str(path))
        print("썼다.")
    if st.data.get("window.autoDetectColorScheme") is True:
        print("[주의] 이 파일에 window.autoDetectColorScheme 이 true 로 켜져 있다. OS 밝기에 따라 다른 테마로 바뀌면")
        print("       이 색이 안 먹는다 → 이 값을 false 로 바꾸거나 지운다.")
    return 0


def revert(path: Path, dry: bool) -> int:
    bak = backup_path(path)
    print("대상:", path)
    if not bak.exists():
        print("[멈춤] 백업(%s)이 없다 — 되돌릴 것이 없다." % bak.name)
        return 1
    if bak.stat().st_size == 0:
        print("처음엔 설정 파일이 없었다 → 파일을 지운다." + (" (dry)" if dry else ""))
        if not dry:
            if path.exists():
                path.unlink()
            bak.unlink()
    else:
        print("백업으로 되돌린다." + (" (dry)" if dry else ""))
        if not dry:
            shutil.copyfile(str(bak), str(path))
            bak.unlink()
    if not dry:
        print("되돌렸다. 창을 다시 불러오면(Developer: Reload Window) 원래 색이 돌아온다.")
    return 0


def next_steps():
    print("")
    print("다음 순서")
    print("  1) 테마가 \"Default Light Modern\" 인지 확인한다(이 도구가 workbench.colorTheme 도 맞춰 둔다).")
    print("  2) window.autoDetectColorScheme 이 켜져 있으면 색이 안 먹을 수 있다 → 끈다.")
    print("  3) 창을 다시 불러온다: 명령 팔레트 → Developer: Reload Window")
    print("  4) (선택) 채팅 입력창·보내기 버튼 색까지 맞추려면 patch-claude-ext-css.py 를 돌린다.")


# ═════════════════════════════════════════════════════════════════════
def available_palettes():
    d = HERE / "palettes"
    return sorted(p.stem for p in d.glob("*.json")) if d.is_dir() else []


def resolve_target(a):
    """설정 파일 경로를 구한다. 돌려주는 것: (경로 또는 None, 종료 코드)"""
    if a.user:
        base = user_base()
        apps = find_apps(base)
        if a.editor:
            hit = [x for x in apps if x[0] == a.editor]
            if not hit:
                print("[멈춤] '%s' 의 사용자 설정 폴더가 없다(%s). 한 번도 실행하지 않았거나 이름이 다르다." % (a.editor, base))
                return None, 1
            apps = hit
        if not apps:
            print("[멈춤] 에디터 사용자 설정 폴더를 못 찾았다: %s" % base)
            print("       지원: " + ", ".join("%s(%s)" % (k, v[0]) for k, v in APPS.items()))
            return None, 1
        if len(apps) > 1:
            print("에디터가 여러 개 보인다. --app 으로 하나를 고른다:")
            for key, label, user_dir in apps:
                print("  --app %-16s %s" % (key, label))
            return None, 1
        key, label, user_dir = apps[0]
        print("에디터: %s" % label)
        return user_dir / "settings.json", 0
    folder = Path(a.folder).expanduser() if a.folder else Path.cwd()
    folder = folder.resolve()
    if not folder.is_dir():
        print("[멈춤] 폴더가 없다: %s" % folder)
        return None, 1
    if folder == HERE:
        print("[멈춤] 여기는 꾸러미 폴더다. 색을 입힐 작업 폴더로 이동해서 돌리거나 --folder <폴더> 를 쓴다.")
        return None, 1
    return folder / ".vscode" / "settings.json", 0


def main(argv=None) -> int:
    pal = available_palettes()
    ap = argparse.ArgumentParser(description="색 팔레트(와 글꼴)를 에디터 설정에 합친다")
    ap.add_argument("--palette", choices=pal, help="팔레트 이름: " + " | ".join(pal))
    ap.add_argument("--fonts", action="store_true", help="글꼴 설정(fonts.json)도 합친다")
    ap.add_argument("--folder", metavar="폴더", help="이 폴더의 .vscode/settings.json (기본: 지금 폴더)")
    ap.add_argument("--user", action="store_true", help="폴더 대신 사용자 설정(모든 창)")
    ap.add_argument("--app", dest="editor", choices=list(APPS), help="--user 일 때 에디터 고르기")
    ap.add_argument("--dry", action="store_true", help="아무것도 쓰지 않고 바뀔 내용만 본다")
    ap.add_argument("--revert", action="store_true", help="처음 적용하기 전(백업) 상태로 되돌린다")
    a = ap.parse_args(argv)

    if a.editor:
        a.user = True
    if a.user and a.folder:
        print("[멈춤] --folder 와 --user(--app) 는 같이 쓸 수 없다.")
        return 1
    if not a.revert and not a.palette and not a.fonts:
        ap.print_usage()
        print("[멈춤] --palette 또는 --fonts 를 고른다. 팔레트: " + ", ".join(pal))
        return 1

    path, code = resolve_target(a)
    if path is None:
        return code
    if a.revert:
        return revert(path, a.dry)

    preset = build_preset(a.palette, a.fonts)
    code = apply(path, preset, a.dry)
    if a.fonts:
        font_report(load_json(HERE / "fonts.json"))
    if code == 0 and not a.dry:
        next_steps()
    return code


if __name__ == "__main__":
    sys.exit(main())
