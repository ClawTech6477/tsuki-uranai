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
YEARS = ["2026", "2027"]   # 2026-12-09 夕: 2026年の9ページ+一覧を足した(過ぎた月の「終了」の印は組み立てた日で変わる)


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


# ---------- 2026-12-09 段の判定(ループ台帳 kippoui_stage_gate)と出口の置き場の学習(tsuki_fortune_exit) ----------
# 骨格案の 4週・8週の線を、数字から _build/kippoui_stage.json に機械で書く(読み手 build_kippoui.py)。数字の出どころ:
#   検索表示・読まれたセッション = site_focus_loop が毎週書く data/site_focus.json の groups.tsuki.kippoui(28日)
#   宿のクリック = GA4 cta_click link_id=tk_prog_rakuten_travel(28日・kippoui.js)
import json
from datetime import date

STAGE = ROOT / "_build/kippoui_stage.json"


def stage_gate(today=None):
    today = today or date.today()
    st = json.loads(STAGE.read_text(encoding="utf-8"))
    sf = json.loads((Path.home() / ".openclaw/data/site_focus.json").read_text(encoding="utf-8"))
    g = ((sf.get("groups") or {}).get("tsuki") or {}).get("kippoui") or {}
    imp, eng = g.get("imp"), g.get("eng")
    try:
        sys.path.insert(0, str(Path.home() / "openclaw/scripts"))
        import a8_link_sync as S
        hotel = (S.cta_ctr("tsuki.clawtechjp.com", days=28).get("tk_prog_rakuten_travel") or (0, 0))[1]
    except Exception:  # noqa: BLE001
        hotel = None
    why, new = [], dict(st)
    if imp is None:
        return None
    if today >= date(2027, 1, 6) and st.get("stage", 1) == 1 and not st.get("gate4_done"):
        new["gate4_done"] = str(today)
        if imp >= 300:
            new["stage"] = 2; why.append(f"4週: /kippoui/ の検索表示28日 {imp} ≥ 300 → stage 2(出発地ページを足す段)")
        elif imp < 100:
            new["stop_new_pages"] = True; why.append(f"4週: 検索表示28日 {imp} < 100 → 年ページ以外を足すのを止める")
        else:
            why.append(f"4週: 検索表示28日 {imp}(100〜299)→ stage 1 のまま")
    if today >= date(2027, 2, 3) and not st.get("gate8_done") and hotel is not None:
        new["gate8_done"] = str(today)
        if (eng or 0) < 100 or hotel < 10:
            new["exits"] = False; why.append(f"8週: 読まれた28日 {eng}・宿のクリック28日 {hotel} → 宿の段を外す(exits=false)")
        else:
            why.append(f"8週: 読まれた28日 {eng}・宿のクリック28日 {hotel} → 宿の段を続ける")
    new["last_measure"] = {"date": str(today), "imp_28d": imp, "eng_28d": eng, "hotel_click_28d": hotel}
    if why:
        new["why"] = " / ".join(why); new["updated"] = str(today)
    STAGE.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    if why:
        try:
            from ops import discord_out
            discord_out.send("[吉方位 段の判定] " + new["why"])
        except Exception:  # noqa: BLE001
            pass
    return why


try:
    print("段の判定", stage_gate())
except Exception as e:  # noqa: BLE001
    print("段の判定できない", e)
ok, tail = run([PY, "_build/aff_exit.py", "learn"])   # 置き場ごとのクリック率 → aff_weights.json(止めた/戻した時は全ページを描き直す)


ok, tail = run([PY, "_build/build_areas.py"])
if not ok:
    fail("宿データの取り直しが合格条件を満たさない(本番の areas.json は前のまま) " + tail)
for y in YEARS:
    ok, tail = run([PY, "_build/build_kippoui.py", y])
    if not ok:
        fail(f"{y}年のページの組み立て " + tail)
if not subprocess.run(["git", "status", "--porcelain", "data/kippoui", "kippoui", "_build/kippoui_stage.json", "_build/aff_weights.json", "index.html", "tsuki.html", "aisho.html", "suuhi.html"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
    print("変わりなし"); sys.exit(0)
subprocess.run(["git", "add", "data/kippoui", "kippoui", "_build", "index.html", "tsuki.html", "aisho.html", "suuhi.html"], cwd=ROOT, check=True)
subprocess.run(["git", "commit", "-q", "-m", "吉方位: 週1の宿データ更新(楽天トラベル)"], cwd=ROOT, check=True)
r = subprocess.run(["git", "push", "-q"], cwd=ROOT, capture_output=True, text=True)
if r.returncode:
    fail("push " + r.stderr[-200:])
print("公開した")
