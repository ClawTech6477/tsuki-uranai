#!/usr/bin/env python3
"""js/kyusei.js が試作(docs/specs/research/kippoui_kyusei_proto.py)と同じ答えを出すかの総当たり試験。
年の盤: 2024〜2030 × 本命星9 / 月の盤: 同じ年 × 節月12 × 本命星9。使い方: python3 tools/test_kyusei.py(node が要る)"""
import importlib.util, json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("proto", Path.home() / "openclaw/docs/specs/research/kippoui_kyusei_proto.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
JS = """
require(process.argv[2]); const K = globalThis.Kyusei; const out = {};
for (let y = 2024; y <= 2030; y++) { const ys = K.yearStar(y);
  for (let h = 1; h <= 9; h++) { const r = K.lucky(h, ys, K.yearBranch(y)); out[`Y${y}-${h}`] = [...r.good].sort();
    for (let m = 1; m <= 12; m++) { const s = m === 1 ? K.yearStar(y - 1) : ys; const q = K.lucky(h, K.monthCenter(s, m), K.monthBranch(m)); out[`M${y}-${m}-${h}`] = [...q.good].sort(); } } }
console.log(JSON.stringify(out));
"""
js = json.loads(subprocess.run(["node", "-e", JS, "x", str(R / "js/kyusei.js")], capture_output=True, text=True, check=True).stdout)
def good(x): return sorted(x[0] if isinstance(x, tuple) else (x.get("good") if isinstance(x, dict) else x))
bad = n = 0
for y in range(2024, 2031):
    ys = P.year_star(y)
    for h in range(1, 10):
        n += 1; a = good(P.lucky(h, ys, P.year_branch(y)))
        if a != js[f"Y{y}-{h}"]: bad += 1; print("年の盤が違う", y, h, a, js[f"Y{y}-{h}"])
        for m in range(1, 13):
            n += 1; s = P.year_star(y - 1) if m == 1 else ys
            a = good(P.lucky(h, P.month_center(s, m), P.month_branch(m)))
            if a != js[f"M{y}-{m}-{h}"]: bad += 1; print("月の盤が違う", y, m, h, a, js[f"M{y}-{m}-{h}"])
print(f"試験 {n} 件 / 食い違い {bad} 件"); sys.exit(1 if bad else 0)
