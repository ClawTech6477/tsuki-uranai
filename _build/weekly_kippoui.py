#!/usr/bin/env python3
"""吉方位の宿データを週1で取り直して、ページの宿の欄も作り直して公開する(2026-12-09・票 310e94e8)。
- build_areas.py(楽天トラベル 312地区・評価の高い宿3軒・自社の成果リンク)→ 合格条件を満たした時だけ areas.json を置き換える
- build_kippoui.py(年のページ。宿の初期表示が areas.json から入る)
- 変わった時だけ commit・push(GitHub Pages で本番に出る)。失敗は Discord に1行
実行(launchd com.openclaw.tsuki_kippoui_weekly・月曜 05:20): bash ~/openclaw/run_with_env.sh python3 ~/tsuki-uranai/_build/weekly_kippoui.py
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(Path.home() / ".openclaw/venv/bin/python3")
YEARS = ["2027"]


def run(args):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    print(r.stdout[-2000:], r.stderr[-2000:])
    return r.returncode == 0, (r.stdout + r.stderr)[-300:]


def fail(msg):
    try:
        sys.path.insert(0, str(Path.home() / "openclaw/scripts"))
        from ops import discord_out
        discord_out.send(f"[吉方位 週1の宿データ] 止まった: {msg}")
    except Exception as e:  # noqa: BLE001
        print("通知できない", e)
    sys.exit(1)


ok, tail = run([PY, "_build/build_areas.py"])
if not ok:
    fail("宿データの取り直しが合格条件を満たさない(本番の areas.json は前のまま) " + tail)
for y in YEARS:
    ok, tail = run([PY, "_build/build_kippoui.py", y])
    if not ok:
        fail(f"{y}年のページの組み立て " + tail)
if not subprocess.run(["git", "status", "--porcelain", "data/kippoui", "kippoui"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
    print("変わりなし"); sys.exit(0)
subprocess.run(["git", "add", "data/kippoui", "kippoui", "_build"], cwd=ROOT, check=True)
subprocess.run(["git", "commit", "-q", "-m", "吉方位: 週1の宿データ更新(楽天トラベル)"], cwd=ROOT, check=True)
r = subprocess.run(["git", "push", "-q"], cwd=ROOT, capture_output=True, text=True)
if r.returncode:
    fail("push " + r.stderr[-200:])
print("公開した")
