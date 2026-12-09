#!/usr/bin/env python3
"""月の占いの「電話占い・占いサービスへの出口」を組み立てる(2026-12-09 UU「ココナラの電話占い スピ系に刺さるやつで行くのが筋」)。

置き場(競合の実測 data/research/tsuki_kippoui/fortune_exit_20261209.json):
  占いサイトの出口は本文の終わり(79〜100%)が多く、PR 表記を近くに置く所はほぼ無い。押し売りの不満が多いので、
  1ページ最大2か所・1か所に案件1つ(+控えめな2番手の文字リンク)。診断ページは「結果が出た後」にだけ出す。
  - result: 診断の結果の直後(月星座・相性・数秘術)。結果が出るまで隠す(js/aff.js が出す)
  - end:    ページの終わり(よくある質問の後)。トップ・診断ページ
  - kyou / faq: 吉方位の凶方位の段の終わり・よくある質問の後(build_kippoui.py)
ページには <!--aff:<slot>:<page>--> 〜 <!--/aff--> を置き、`aff_exit.py apply` がその間を描き直す
(承認・終了でリンク表が変わった時に a8_link_sync / a8_end_guard が post_build として呼ぶ)。

並び: 実効EPC(EFF_EPC)× クリック率の倍率(CTR_W)。リンクが "#" の案件(申請中・終了)は出さない。
学習: `aff_exit.py learn` が GA4 の cta_view / cta_click(link_id=tk_slot_<slot>)を読み、
  _build/aff_weights.json の slots[<slot>].on を変える(表示300回以上でクリック率が他の置き場の平均の 1/4 未満 → 止める=押し売りを減らす)。
  ループ台帳 tsuki_fortune_exit。
"""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "_build/aff_links.js"
WEIGHTS = ROOT / "_build/aff_weights.json"

# 案件の中身(載せる文は確かめられる事だけ。特典は広告主の案内として書き、条件は公式で確かめてもらう)
PROGRAMS = {
    "coconala_tel": {"name": "ココナラ電話占い", "by": "株式会社ココナラ", "pid": "s00000012624002",
                     "what": "登録している占い師に電話で相談できるサービス。料金は占い師ごとに1分あたりで決まっていて、相談の前に画面で確かめられます。",
                     "btn": "電話占い【ココナラ】を見る", "offer": ""},
    "madia": {"name": "電話占いマディア", "by": "電話占いマディア", "pid": "s00000027461001",
              "what": "24時間、占い師に電話で相談できるサービスです。",
              "btn": "電話占いマディアを見る", "offer": "広告主の案内では、初めての方に無料分の特典があります(内容と条件は公式ページで確かめてください)。"},
    "sera": {"name": "電話占いセラ", "by": "電話占いセラ", "pid": "s00000022005002",
             "what": "占い師に電話で相談できるサービスです。",
             "btn": "電話占いセラを見る", "offer": "初めての方向けの特典があるかは、公式ページで確かめてください。"},
    "kizuna": {"name": "電話占い 絆", "by": "電話占いとメール占いの「絆」", "pid": "s00000017482001",
               "what": "電話とメールで占い師に相談できるサービスです。",
               "btn": "電話占い 絆を見る", "offer": "初めての方向けの特典があるかは、公式ページで確かめてください。"},
}

# 置き場ごとの見出しと前置き(読者の状況に合わせる。「必ず当たる」等の断定はしない)
SLOT_TEXT = {
    ("result", "tsuki"): ("月星座の読み解きを、人に聞いてみたい時は", "月星座は気持ちの動き方を表すとされます。今の悩みに当てはめた読み方は、西洋占星術を扱う占い師に電話で相談することもできます。"),
    ("result", "aisho"): ("2人のことを、もっと具体的に聞きたい時は", "月星座の相性は「どう違うか」までです。相手の気持ちや、これからの関わり方を自分の事情で聞きたい時は、占い師に電話で相談する方法もあります。"),
    ("result", "suuhi"): ("今年の流れを、自分の事情で聞きたい時は", "数秘術の数字はテーマを表すものです。仕事や恋愛の具体的な迷いに当てはめた読み方は、数秘術を扱う占い師に聞くこともできます。"),
    ("end", "index"): ("占い師に直接聞いてみたい時は", "このサイトの診断は生年月日から計算できる所までです。今の悩みを話して読み解いてほしい時は、電話占いで相談する方法もあります。"),
    ("end", "tsuki"): ("ひとりで決めきれない時は", "月星座や新月・満月の読み方は流派で少しずつ違います。自分の事情に当てはめた読み方は、占い師に電話で聞くこともできます。"),
    ("end", "aisho"): ("相性の結果で迷った時は", "相性の読み物は一般的な傾向です。2人の今の状況に当てはめた話は、占い師に電話で相談することもできます。"),
    ("end", "suuhi"): ("数字の意味を自分の事情で聞きたい時は", "ライフパスナンバーと個人年の読み方を、今の悩みに当てはめて占い師に聞くこともできます。"),
    ("kyou", "kippoui"): ("凶方位に引っ越すことになった時は", "転勤や家の事情で凶方位へ移ることが決まった、家族の本命星で吉方位が重ならない。そんな時は、九星気学を扱う占い師に電話で事情を話して、時期や方位除けの考え方を聞く方法もあります。"),
    ("faq", "kippoui"): ("このページで決めきれない時は", "流派で答えが分かれる境目の方角や、自分の事情に当てはめた時の考え方は、九星気学を扱う占い師に電話で聞くこともできます。"),
}
PHONE_SVG = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.9.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>')
FULL_SLOTS = {"result", "kyou"}   # 1ページに2か所ある時、説明を全部書くのは最初に見える方だけ(同じ文の繰り返しを避ける)
MARK_RX = re.compile(r"<!--aff:([a-z]+):([a-z]+)-->.*?<!--/aff-->", re.S)


def table() -> dict:
    src = TABLE.read_text(encoding="utf-8")
    def block(name):
        m = re.search(r"(?:const|var) " + name + r" = \{(.*?)\n\};", src, re.S)
        return m.group(1) if m else ""
    urls = dict(re.findall(r'^\s*(\w+):\s*"([^"]*)"', block("AFFILIATE_URLS"), re.M))
    epc = {k: float(v) for k, v in re.findall(r'^\s*(\w+):\s*([\d.]+)', block("EFF_EPC"), re.M)}
    ctr = {k: float(v) for k, v in re.findall(r'^\s*"([0-9A-Z+]+)":\s*([\d.]+)', block("CTR_W"), re.M)}
    return {"urls": urls, "epc": epc, "ctr": ctr}


def a8key(url: str) -> str | None:
    m = re.search(r"a8mat=[0-9A-Z]+\+([0-9A-Z]+\+[0-9A-Z]+)", url or "")
    return m.group(1) if m else None


def ranked(t: dict | None = None) -> list:
    """出せる案件(リンクが http)を 実効EPC×クリック率の倍率 の順に"""
    t = t or table()
    live = [(k, u) for k, u in t["urls"].items() if u.startswith("http") and k in PROGRAMS]
    sc = lambda k, u: t["epc"].get(k, 1.0) * t["ctr"].get(a8key(u) or "", 1.0)
    return sorted(live, key=lambda x: -sc(*x))


def weights() -> dict:
    try:
        return json.loads(WEIGHTS.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"slots": {}}


def box(slot: str, page: str, inner_only: bool = False, only_one: bool = False) -> str:
    """置き場1つ分。出せる案件が無い・置き場が止められている時は空(印だけ残す)"""
    head, tail = f"<!--aff:{slot}:{page}-->", "<!--/aff-->"
    w = (weights().get("slots") or {}).get(slot, {})
    r = ranked()
    if not r or w.get("on") is False or (slot, page) not in SLOT_TEXT:
        return "" if inner_only else head + tail
    (k, url), alt = r[0], (r[1] if len(r) > 1 else None)
    p = PROGRAMS[k]
    h, lead = SLOT_TEXT[(slot, page)]
    lid = a8key(url) or k
    imp = url.replace("px.a8.net/svt/ejp?", "www15.a8.net/0.gif?") if "a8mat=" in url else ""
    hidden = ' hidden data-aff-after-result' if slot == "result" else ""
    full = slot in FULL_SLOTS or only_one   # 1ページに1か所だけの時は全部書く
    alt_html = ""
    if alt:
        ap = PROGRAMS[alt[0]]
        alt_html = (f'<p class="tk-exit__alt">ほかに <a href="{html.escape(alt[1])}" rel="nofollow sponsored noopener" target="_blank" '
                    f'data-aff="{alt[0]}" data-src="{slot}" data-lid="{a8key(alt[1]) or alt[0]}" data-slot="{slot}">{ap["name"]}</a> も選べます(広告)。</p>')
    inner = (f'<aside class="tk-exit kp-tel ct-card--lift" data-slot="{slot}"{hidden} aria-label="占い師に相談できるサービス(広告)">'
             f'<div class="tk-exit__ic kp-tel__ic">{PHONE_SVG}</div><div class="tk-exit__body kp-tel__body">'
             f'<p class="tk-exit__h kp-tel__h"><span class="ct-pr">PR</span> {h}</p><p class="kp-tel__b">{lead}</p>'
             + (f'<p class="tk-exit__what">{p["name"]}は、{p["what"]}{(" " + p["offer"]) if p["offer"] else ""}</p>' if full else "")
             + f'<a class="tk-exit__a kp-tel__a" href="{html.escape(url)}" rel="nofollow sponsored noopener" target="_blank" '
             f'data-aff="{k}" data-src="{slot}" data-lid="{lid}" data-slot="{slot}">{p["btn"]}</a>'
             + (f'<img class="kp-imp" border="0" width="1" height="1" src="{html.escape(imp)}" alt="">' if imp else "")
             + alt_html
             + ('<p class="kp-tel__n">このサイトの診断は最後まで無料で、続きを有料にすることはありません。電話占いを使うかどうかは自由です。広告のリンクです(申し込みがあると運営者に紹介料が入ります)。占いは何かを約束するものではありません。料金は相談の前に公式ページで確かめてください。</p>'
                if full else '<p class="kp-tel__n">広告のリンクです。料金は占い師ごとに違うので、相談の前に公式ページで確かめてください。</p>')
             + '</div></aside>')
    return inner if inner_only else head + inner + tail


def apply(dry: bool = False) -> list:
    """公開ページの印の間を、今のリンク表で描き直す。戻り値: 変わったファイル"""
    changed = []
    for f in sorted(ROOT.rglob("*.html")):
        if "_build" in f.parts or ".git" in f.parts:
            continue
        src = f.read_text(encoding="utf-8")
        if "<!--aff:" not in src:
            continue
        one = len(MARK_RX.findall(src)) == 1
        new = MARK_RX.sub(lambda m: box(m.group(1), m.group(2), only_one=one), src)
        if new != src:
            changed.append(str(f.relative_to(ROOT)))
            if not dry:
                f.write_text(new, encoding="utf-8")
    return changed


# ---------- 学習(置き場ごとのクリック率で、出す/止めるを変える) ----------
PRIOR_N = 50
MIN_VIEWS = 300
OFF_RATIO = 0.25


def learn(dry: bool = False, days: int = 28) -> dict:
    sys.path.insert(0, str(Path.home() / "openclaw/scripts"))
    import a8_link_sync as S   # GA4 の読み口(cta_ctr)を使い回す
    raw = S.cta_ctr("tsuki.clawtechjp.com", days=days)
    sl = {k[len("tk_slot_"):]: v for k, v in raw.items() if k.startswith("tk_slot_")}
    w = weights()
    slots = w.setdefault("slots", {})
    tv = sum(v for v, _ in sl.values()); p0 = (sum(c for _, c in sl.values()) / tv) if tv else 0.0
    notes = []
    for s, (v, c) in sorted(sl.items()):
        cur = slots.setdefault(s, {"on": True})
        others = [(vv, cc) for ss, (vv, cc) in sl.items() if ss != s]
        po = (sum(cc for _, cc in others) / max(1, sum(vv for vv, _ in others))) if others else p0
        sm = (c + PRIOR_N * p0) / (v + PRIOR_N) if p0 else 0.0
        cur.update({"views": v, "clicks": c, "ctr": round(c / v, 4) if v else 0})
        if v >= MIN_VIEWS and po > 0 and sm < po * OFF_RATIO and cur.get("on", True):
            cur["on"] = False; cur["why"] = f"{date.today()} 表示{v}・クリック{c}(平滑{sm:.2%})が他の置き場の平均{po:.2%}の1/4未満"
            notes.append(f"{s} を止めた")
        elif cur.get("on") is False and v >= MIN_VIEWS and sm >= po * 0.5:
            cur["on"] = True; cur["why"] = f"{date.today()} 戻した(平滑{sm:.2%} ≥ 他の平均の半分)"
            notes.append(f"{s} を戻した")
    w["updated"] = str(date.today()); w["p0"] = round(p0, 4); w["views_total"] = tv
    if not dry:
        WEIGHTS.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"slots": sl, "notes": notes, "p0": p0}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    dry = "--dry-run" in sys.argv
    if cmd == "apply":
        ch = apply(dry)
        print(json.dumps({"changed": ch}, ensure_ascii=False))
    elif cmd == "learn":
        r = learn(dry)
        if r["notes"] and not dry:
            ch = apply()
            print(json.dumps({"learn": r["notes"], "changed": ch}, ensure_ascii=False))
        else:
            print(json.dumps({"learn": r["notes"], "p0": r["p0"], "slots": {k: list(v) for k, v in r["slots"].items()}}, ensure_ascii=False))
    else:
        print(json.dumps({"ranked": ranked(), "weights": weights()}, ensure_ascii=False, indent=1))
