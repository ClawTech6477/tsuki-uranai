#!/usr/bin/env python3
"""吉方位(九星気学) 本命星×年のページを作る(2026-12-09)。
- 値は js/kyusei.js を node で動かして取る(ページと画面の計算を同じ部品にそろえる)
- 外枠は本番の about.html から取る(build.py を回すと後から足した FAQ・関連サイトが消えるため、build.py は呼ばない)
- 照合: 2027年の9つの星の吉方位は公開の暦(2996.info/kaiun/335 の見出し)と 9/9 一致(2026-12-09)
実行: ~/.openclaw/venv/bin/python3 ~/tsuki-uranai/_build/build_kippoui.py [年]
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://tsuki.clawtechjp.com/"
TODAY = "2026-12-09"
YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
SLUG = {1: "ippaku-suisei", 2: "jikoku-dosei", 3: "sanpeki-mokusei", 4: "shiroku-mokusei", 5: "goou-dosei",
        6: "roppaku-kinsei", 7: "shichiseki-kinsei", 8: "happaku-dosei", 9: "kyushi-kasei"}
GRID = ["北西", "北", "北東", "西", "中", "東", "南西", "南", "南東"]          # 地図と同じ向き(上が北)
DIRS = ["北", "北東", "東", "南東", "南", "南西", "西", "北西"]
OPP = {"北": "南", "南": "北", "東": "西", "西": "東", "北東": "南西", "南西": "北東", "北西": "南東", "南東": "北西"}
BRANCH_DIR = {"子": "北", "丑": "北東", "寅": "北東", "卯": "東", "辰": "南東", "巳": "南東", "午": "南", "未": "南西",
              "申": "南西", "酉": "西", "戌": "北西", "亥": "北西"}
STEMS = "甲乙丙丁戊己庚辛壬癸"

JS = r"""
require(process.argv[2]); require(process.argv[3]);
const K = globalThis.Kyusei, A = globalThis.Astro, y = +process.argv[4];
function risshun(yy) { let a = new Date(Date.UTC(yy, 1, 2)), b = new Date(Date.UTC(yy, 1, 6));
  const f = d => ((A.sunLon(d) - 315 + 540) % 360) - 180;
  for (let i = 0; i < 40; i++) { const m = new Date((a.getTime() + b.getTime()) / 2); if (f(m) >= 0) b = m; else a = m; }
  return new Date(b.getTime() + 9 * 3600000).toISOString().slice(0, 10); }
const ys = K.yearStar(y), out = { star: K.STAR, center: ys, branch: K.yearBranch(y), board: K.board(ys), good: {}, bad: {}, born: {},
  start: risshun(y), next: risshun(y + 1) };
for (let h = 1; h <= 9; h++) { out.good[h] = [...K.lucky(h, ys, K.yearBranch(y)).good];
  out.bad[h] = [...K.lucky(h, ys, K.yearBranch(y)).bad]; out.born[h] = []; }
// 月(節月): 立春(315°)から30°ごとの節入り。寅月(2)…子月(12)・丑月(1)
function sekki(lon, yy, mo) { let a = new Date(Date.UTC(yy, mo, 1)), b = new Date(Date.UTC(yy, mo, 12));
  const f = d => ((A.sunLon(d) - lon + 540) % 360) - 180;
  for (let i = 0; i < 40; i++) { const m = new Date((a.getTime() + b.getTime()) / 2); if (f(m) >= 0) b = m; else a = m; }
  return new Date(b.getTime() + 9 * 3600000).toISOString().slice(0, 16); }
out.months = [];
for (let k = 0; k < 12; k++) {
  const m = (k + 1) % 12 + 1, mo = (1 + k) % 12, yy = y + (1 + k >= 12 ? 1 : 0);
  const mc = K.monthCenter(ys, m), mb = K.monthBranch(m), row = { m: m, start: sekki((315 + 30 * k) % 360, yy, mo), center: mc, branch: mb, good: {} };
  for (let h = 1; h <= 9; h++) row.good[h] = [...K.lucky(h, mc, mb).good];
  out.months.push(row); }
for (let b = 1936; b <= y; b++) out.born[K.yearStar(b)].push(b);
console.log(JSON.stringify(out));
"""
D = json.loads(subprocess.run(["node", "-e", JS, "x", str(ROOT / "js/kyusei.js"), str(ROOT / "js/astro.js"), str(YEAR)],
                              capture_output=True, text=True, check=True).stdout)
STAR = D["star"]
POS = {v: k for k, v in D["board"].items()}          # 星 → 方位
KANSHI = STEMS[(YEAR - 4) % 10] + D["branch"]


def ymd(s, minus=0):
    import datetime
    d = datetime.date.fromisoformat(s) - datetime.timedelta(days=minus)
    return f"{d.year}年{d.month}月{d.day}日"


START, END = ymd(D["start"]), ymd(D["next"], 1)


def reasons(h):
    """方位 → 凶の名前の並び(盤から出す。kyusei.js の lucky と同じ決まり)"""
    r = {d: [] for d in DIRS}
    if POS[5] != "中":
        r[POS[5]].append("五黄殺"); r[OPP[POS[5]]].append("暗剣殺")
    r[OPP[BRANCH_DIR[D["branch"]]]].append("歳破")
    if POS[h] != "中":
        r[POS[h]].append("本命殺"); r[OPP[POS[h]]].append("本命的殺")
    return r


def shell():
    s = (ROOT / "about.html").read_text(encoding="utf-8")
    head, rest = s.split('<main id="main" class="ct-container">', 1)
    foot = rest.split("</main>", 1)[1]
    return head, foot


def page(fname, title, desc, h1, lead, body, ld, crumb, hero=None):
    head, foot = shell()
    url = BASE + fname.replace("index.html", "")
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*', r"\g<1>" + desc, head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*', r"\g<1>" + url, head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', r"\g<1>" + title, head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', r"\g<1>" + desc, head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*', r"\g<1>" + url, head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
    base_ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "description": desc,
               "dateModified": TODAY, "inLanguage": "ja",
               "publisher": {"@type": "Organization", "name": "ClawTech", "url": "https://clawtechjp.com/"},
               "isPartOf": {"@type": "WebSite", "name": "月の占い", "url": BASE}}
    head = head.replace("</head>", f'<script type="application/ld+json">{json.dumps([base_ld] + ld, ensure_ascii=False)}</script>\n</head>')
    head = head.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="/">', 1)   # 下の階層でも共通の css・ナビがそのまま効く
    head = head.replace('href="#main"', f'href="{fname}#main"').replace(' aria-current="page"', "")
    foot = re.sub(r"最終更新 \d{4}-\d{2}-\d{2}", f"最終更新 {TODAY}", foot)
    crumb_html = f'<nav class="ct-crumb" aria-label="パンくず"><a href="./">ホーム</a> › {crumb}</nav>\n'
    if hero:      # 2026-12-09 第3版: 夜空の帯+方位盤(見た目と動きの実測 visual_motion_20261209.json を受けて)
        top = hero(crumb_html, h1, lead)
    else:
        top = (crumb_html + '<section class="ct-section" style="padding-top:var(--ct-s-5);padding-bottom:var(--ct-s-2)">\n'
               f'<h1 class="ct-h1">{h1}</h1>\n<p class="ct-lead">{lead}</p>\n</section>')
    # 読了バー(11)・数字の数え上げ(04)は共通の ct-motion.js。方位盤・行き先の点の動きは kippoui.js と tsuki.css
    foot = foot.replace("</body>", '<script defer src="https://clawtechjp.com/ui/ct-motion.js"></script>\n</body>', 1)
    if "js/aff.js" not in foot:
        foot = foot.replace("</body>", '<script defer src="js/aff.js"></script>\n</body>', 1)
    html = (head.replace("<body>", '<body>\n<div class="ct-readbar" data-ct-progress aria-hidden="true"></div>', 1)
            + '<main id="main" class="ct-container">\n' + top + f'\n{body}\n</main>' + foot)
    out = ROOT / fname
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


# ---------- 2026-12-09 第3版: 夜空の帯と方位盤(SVG) ----------
# 競合の見た目と動きの実測(data/research/tsuki_kippoui/visual_motion_20261209.json): 吉方位の上位10件は
# 最初の画面が白〜明るい灰(9/10)、方位盤は画像の貼り付け(4件)か無し・SVG で描く物 0件、読み込み時の演出 0件。
# ここでは方位盤を SVG で描き、扇が開く・目盛りの輪が描かれる・吉の扇が光る、を CSS の動き(JS なしで動く)で入れる。
EDGE_DEG = [15, 75, 105, 165, 195, 255, 285, 345]      # 東西南北30度・ほか60度(画面の既定と同じ)


def _pt(c, r, deg):
    return c + r * math.sin(math.radians(deg)), c - r * math.cos(math.radians(deg))


def sky_svg():
    """星(決まった乱数で毎回同じ並び)と三日月。座標は割合・半径は px(縦長の画面でも星が大きくならない)。絵ファイルを使わない"""
    import random
    rnd = random.Random(YEAR * 7 + 3)
    stars = []
    for i in range(70):
        x, y = rnd.uniform(0, 100), rnd.uniform(0, 100)
        r = rnd.choice([.6, .7, .8, .9, 1.1, 1.4])
        stars.append(f'<circle cx="{x:.1f}%" cy="{y:.1f}%" r="{r}" style="--t:{rnd.randint(0, 1100)}ms;--o:{rnd.uniform(.3, .85):.2f}"/>')
    moon = ('<svg x="100%" y="14" width="56" height="56" viewBox="-6 -6 36 36" overflow="visible" class="kp-moon"><g transform="translate(-46 0)">'
            '<circle cx="12" cy="12" r="17" class="kp-moon__halo"/><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></g></svg>')
    return ('<svg class="kp-sky" aria-hidden="true" focusable="false">'
            f'<g class="kp-stars">{"".join(stars)}</g>{moon}</svg>\n')


def dial_svg(h):
    """年盤の方位盤。h=0 は一覧用(誰にとっても凶の方角だけ印)。色だけで区別しない=扇の中に「吉」「凶」の字"""
    C, R = 150, 104
    good = set(D["good"][str(h)]) if h else set()
    rs = reasons(h if h else 5)
    bad = {d for d in DIRS if (rs[d] if h else [k for k in rs[d] if k in ("五黄殺", "暗剣殺", "歳破")])}
    secs, labs = [], []
    for i, d in enumerate(DIRS):
        a0, a1 = EDGE_DEG[(i + 7) % 8], EDGE_DEG[i]
        if a1 < a0:
            a1 += 360
        p0, p1 = _pt(C, R, a0), _pt(C, R, a1)
        kind = "good" if d in good else ("bad" if d in bad else "mid")
        secs.append(f'<path d="M{C} {C}L{p0[0]:.1f} {p0[1]:.1f}A{R} {R} 0 0 1 {p1[0]:.1f} {p1[1]:.1f}Z" class="kp-dl-s kp-dl-s--{kind}" style="--i:{i}"/>')
        am = (a0 + a1) / 2
        tx, ty = _pt(C, R + 20, am)
        labs.append(f'<text x="{tx:.1f}" y="{ty + 5:.1f}" class="kp-dl-dir">{d}</text>')
        sx, sy = _pt(C, R * .66, am)
        mark = "吉" if kind == "good" else ("凶" if kind == "bad" else "")
        labs.append(f'<text x="{sx:.1f}" y="{sy - (3 if mark else -4):.1f}" class="kp-dl-star kp-dl-star--{kind}" style="--i:{i}">{STAR[D["board"][d]][:2]}</text>')
        if mark:
            labs.append(f'<text x="{sx:.1f}" y="{sy + 13:.1f}" class="kp-dl-mk kp-dl-mk--{kind}" style="--i:{i}">{mark}</text>')
    ticks = []
    for k in range(72):
        deg = k * 5
        r0 = R + 4
        r1 = R + (11 if deg % 15 == 0 else 7)
        a, b = _pt(C, r0, deg), _pt(C, r1, deg)
        ticks.append(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}")
    nx, ny = _pt(C, R + 34, 0)
    label = (f"{YEAR}年の年盤(上が北)。" + (f"{STAR[h]}の吉方位は{'・'.join(d for d in DIRS if d in good)}、凶方位は{'・'.join(d for d in DIRS if d in bad)}"
                                          if h else f"誰にとっても凶の方角は{'・'.join(d for d in DIRS if d in bad)}"))
    return (f'<svg class="kp-dial" viewBox="0 0 300 300" role="img" aria-label="{label}">'
            f'<circle cx="{C}" cy="{C}" r="{R + 26}" class="kp-dl-ring" pathLength="1"/>'
            f'<g class="kp-dl-rot"><path d="{"".join(ticks)}" class="kp-dl-tick"/></g>'
            f'<g class="kp-dl-secs">{"".join(secs)}</g>'
            f'<circle cx="{C}" cy="{C}" r="{R}" class="kp-dl-edge"/>'
            f'{"".join(labs)}'
            f'<circle cx="{C}" cy="{C}" r="30" class="kp-dl-mid"/>'
            f'<text x="{C}" y="{C + 1}" class="kp-dl-mid-s">{STAR[D["center"]][:2]}</text><text x="{C}" y="{C + 16}" class="kp-dl-mid-l">中宮</text>'
            f'<path d="M{nx:.1f} {ny - 7:.1f}l5 9h-10z" class="kp-dl-n"/></svg>')


def hero_html(h):
    """星ページ(h=1〜9)と一覧(h=0)の最初の画面。見出しとリード文は最初から見えている(LCP に出現の動きを掛けない)"""
    def build(crumb_html, h1, lead):
        if h:
            good = [d for d in DIRS if d in set(D["good"][str(h)])]
            rs = reasons(h)
            bad = [d for d in DIRS if rs[d]]
            chips = ('<div class="kp-hero__ans"><span class="kp-hero__k">吉方位</span>'
                     + "".join(f'<b class="kp-chip kp-chip--good" style="--i:{i}">{d}</b>' for i, d in enumerate(good))
                     + '</div><div class="kp-hero__ans kp-hero__ans--bad"><span class="kp-hero__k">凶方位</span>'
                     + "".join(f'<span class="kp-chip kp-chip--bad">{d}</span>' for d in bad) + "</div>")
            cta = (f'<a class="ct-btn ct-btn--primary ct-btn--shine kp-hero__cta" href="kippoui/{YEAR}/{SLUG[h]}.html#yukisaki">'
                   '自宅から見た行き先と宿を出す</a>') if STAGE.get("exits", True) else ""
        else:
            chips = ('<div class="kp-hero__ans kp-hero__ans--bad"><span class="kp-hero__k">誰にとっても凶</span>'
                     + "".join(f'<span class="kp-chip kp-chip--bad">{d}</span>' for d in DIRS
                               if [k for k in reasons(5)[d] if k in ("五黄殺", "暗剣殺", "歳破")]) + "</div>")
            cta = '<a class="ct-btn ct-btn--primary ct-btn--shine kp-hero__cta" href="kippoui/{0}/#kp-birth-sec">生年月日から本命星を出す</a>'.format(YEAR)
        w1, w2 = len(format(len(ORIGINS), ",")), len(str(AREAS["areas_with_hotels"]))
        stats = (f'<p class="kp-hero__stats"><span><b class="ct-num" data-ct-count="{len(ORIGINS)}" style="min-width:{w1}ch">{len(ORIGINS):,}</b>市区町村から</span>'
                 f'<span><b class="ct-num" data-ct-count="{AREAS["areas_with_hotels"]}" style="min-width:{w2}ch">{AREAS["areas_with_hotels"]}</b>地区の宿まで方角と距離を計算</span></p>')
        return (f'<section class="kp-hero"><div class="kp-hero__bg" aria-hidden="true"></div>{sky_svg()}'
                f'<div class="kp-hero__in">{crumb_html}<p class="kp-hero__ad">このページには広告(PR)を含みます。宿と電話占いのリンクから予約・申し込みがあると、運営者に紹介料が入ります。</p><div class="kp-hero__grid"><div class="kp-hero__txt">'
                f'<p class="kp-hero__eye">九星気学・{YEAR}年の年盤({START}〜{END})</p>'
                f'<h1 class="ct-h1 kp-hero__h1">{h1}</h1><p class="kp-hero__lead">{lead}</p>{chips}'
                f'{cta}{stats}</div>'
                f'<figure class="kp-hero__dial" data-kp-in>{dial_svg(h)}<figcaption>上が北・東西南北30度/ほか60度</figcaption></figure>'
                '</div></div></section>')
    return build


def board_html(h):
    good, rs = set(D["good"][str(h)]), reasons(h)
    cells = []
    for d in GRID:
        if d == "中":
            cells.append(f'<div class="kp-cell kp-mid" style="--i:{len(cells)}"><span class="kp-dir">中央</span><b>{STAR[D["center"]]}</b></div>')
            continue
        s = STAR[D["board"][d]]
        if d in good:
            cells.append(f'<div class="kp-cell kp-good" style="--i:{len(cells)}"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">◎ 吉方位</span></div>')
        elif rs[d]:
            cells.append(f'<div class="kp-cell kp-bad" style="--i:{len(cells)}"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">× {"・".join(rs[d])}</span></div>')
        else:
            cells.append(f'<div class="kp-cell" style="--i:{len(cells)}"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">― どちらでもない</span></div>')
    return ('<div class="kp-board" data-kp-in role="img" aria-label="' + f'{YEAR}年の年盤。{STAR[h]}の吉方位は{"・".join(d for d in DIRS if d in good)}' + '">'
            + "".join(cells) + "</div>")


def table_html(h):
    good, rs = set(D["good"][str(h)]), reasons(h)
    rows = ""
    for d in DIRS:
        v = "◎ 吉方位" if d in good else ("× 凶方位(" + "・".join(rs[d]) + ")" if rs[d] else "― 吉でも凶でもない")
        rows += f"<tr><th scope=\"row\">{d}</th><td>{STAR[D['board'][d]]}</td><td>{v}</td></tr>"
    return ('<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">方位</th><th scope="col">入っている星</th>'
            f'<th scope="col">{STAR[h]}から見て</th></tr></thead><tbody>{rows}</tbody></table></div>')


def md(iso):
    return f"{int(iso[5:7])}月{int(iso[8:10])}日"


# 2026-12-09 夕: 2026年のページ(年の途中で出す)用。組み立てた日までに終わった節月は「終了」と出し、旅行の候補から外す
def past(i):
    ms = D["months"]
    import datetime      # 週1の組み立て直しでも動くよう、書いた日(TODAY)ではなく組み立てた日で比べる
    return (ms[i + 1]["start"][:10] if i + 1 < len(ms) else D["next"]) <= datetime.date.today().isoformat()


ANY_PAST = any(past(i) for i in range(12))
OTHER_YEARS = sorted(int(q.name) for q in (ROOT / "kippoui").iterdir() if q.is_dir() and q.name.isdigit() and int(q.name) != YEAR
                     and (q / "index.html").exists())
DONE = ' <span class="kp-done">終了</span>'


def other_year_html(h=None):
    """同じ星(一覧なら一覧)の別の年のページへ。年の変わり目(立春)をまたぐ人が迷わないように"""
    if not OTHER_YEARS:
        return ""
    lis = "".join(
        f'<li><a href="kippoui/{y}/{(SLUG[h] + ".html") if h else ""}">{(STAR[h] + "の") if h else ""}{y}年の吉方位{"" if h else " 一覧"}</a>'
        f'({y}年2月の立春から)</li>' for y in OTHER_YEARS)
    return (f'<section class="ct-section"><h2 class="ct-h2">{"この星の" if h else ""}ほかの年の吉方位</h2><p class="ct-body">九星気学の1年は立春で切り替わります。'
            f'{YEAR}年の盤は{END}まで、その翌日からは次の年の盤で見ます。</p><ul class="kp-links">{lis}</ul></section>')


MONTH_NAME = {2: "寅", 3: "卯", 4: "辰", 5: "巳", 6: "午", 7: "未", 8: "申", 9: "酉", 10: "戌", 11: "亥", 12: "子", 1: "丑"}


def month_html(h):
    """12か月の表: 年も月も吉 / 月だけ吉(年では吉でも凶でもない方位)。年の凶に入る方位は出さない"""
    yg, yb = set(D["good"][str(h)]), set(D["bad"][str(h)])
    rows = ""
    ms = D["months"]
    for i, r in enumerate(ms):
        end = ms[i + 1]["start"] if i + 1 < len(ms) else D["next"] + "T00:00"
        import datetime
        e = datetime.date.fromisoformat(end[:10]) - datetime.timedelta(days=1)
        mg = [d for d in DIRS if d in set(r["good"][str(h)])]
        both = [d for d in mg if d in yg]
        only = [d for d in mg if d not in yg and d not in yb]
        y = int(r["start"][:4])
        rows += (f'<tr{" class=kp-past" if past(i) else ""}><th scope="row">{y}年{md(r["start"])}〜{(str(e.year) + "年") if e.year != y else ""}{e.month}月{e.day}日{DONE if past(i) else ""}</th>'
                 f'<td>{"・".join(both) or "なし"}</td><td>{"・".join(only) or "なし"}</td></tr>')
    return ('<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">期間(節入りから)</th>'
            '<th scope="col">年も月も吉</th><th scope="col">月だけ吉</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def faq_html(items):
    return ('<section class="ct-section tk-faq"><h2 class="ct-h2">よくある質問</h2>'
            + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in items) + "</section>")


def others(h=None):
    return ('<ul class="kp-links">' + "".join(
        f'<li><a href="kippoui/{YEAR}/{SLUG[i]}.html">{STAR[i]}</a></li>' for i in range(1, 10) if i != h) + "</ul>")


RULE = (f'<section class="ct-section"><h2 class="ct-h2">このページの出し方</h2><div class="ct-body">'
        f'<p>{YEAR}年({KANSHI})は{STAR[D["center"]]}が中央に入る年です。中央の星から、北西・西・北東・南・北・南西・東・南東の順に1つずつ星を置いて年盤を作ります。</p>'
        '<p>吉方位は、本命星と相性のよい星(五行で相生・比和の関係。五黄土星を除く)が入っている方位から、凶方位を除いた残りです。'
        '凶方位は、五黄殺(五黄土星の方位)・暗剣殺(その向かい)・歳破(その年の十二支の向かい)・本命殺(自分の星の方位)・本命的殺(その向かい)の5つを外しています。月の盤は、寅月(立春から)の中央の星を年の星で決め、月ごとに1つずつ戻して作ります。月の凶方位は歳破の代わりに月破(その月の十二支の向かい)を使います。節入りの日時は太陽の位置の計算で出し、国立天文台の暦要項と日付が合うことを確かめています。</p>'
        f'<p>計算はこのサイトの部品で行い、{YEAR}年の9つの星すべての結果が、公開されている暦の{YEAR}年の吉方位と一致することを確かめています(2026年12月9日)。'
        '方位の幅の取り方(8方位を45度ずつ/東西南北を30度・ほかを60度)は流派で分かれます。吉方位は九星気学の考え方によるもので、結果を約束するものではありません。</p>'
        '</div></section>')


def star_page(h):
    name, good = STAR[h], [d for d in DIRS if d in set(D["good"][str(h)])]
    g = "・".join(good)
    rs = reasons(h)
    bad = [d for d in DIRS if rs[d]]
    born = D["born"][str(h)]
    ans = f"{YEAR}年の{name}の吉方位は、九星気学では{g}の{len(good)}方位とされます。"
    items = [
        (f"{YEAR}年の{name}の吉方位はどこですか?", f"{g}の{len(good)}方位とされます。凶方位は{'・'.join(bad)}です。"),
        (f"{YEAR}年の吉方位はいつからいつまでですか?", f"九星気学の1年は立春で切り替わります。{YEAR}年の年盤は{START}(立春)から{END}までです。{YEAR}年1月1日から立春の前日までは前の年の盤で見ます。"),
        ("どこから見た方角ですか?", "ふだん寝起きしている自宅から見た方角とされます。方位の幅の取り方は流派で分かれるため、境目に近い行き先は別の方位に入る場合があります。"),
        (f"自分が{name}かどうかはどう確かめますか?", f"生まれた年で決まります。{name}は{born[0]}年・{born[1]}年…と9年おきです。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星になります。このページの上で生年月日を入れると、立春の日付まで計算して出します。"),
        ("吉方位旅行はどのくらいの距離・日数で行けばいいですか?", "流派で目安が違います。100km以上・2泊以上をすすめる考え方が多い一方で、近場の日帰りでもよいとする考え方もあります。このページの行き先一覧は、距離の条件を100km以上・300km以上・35km以上・近場も含める、から選べます。"),
        ("サイトによって吉方位が違うのはなぜですか?", "主な理由は3つです。方位の幅の取り方(30度・60度か45度か)、真北か磁北か、凶方位として外す種類の数(このページは五黄殺・暗剣殺・歳破・本命殺・本命的殺の5つ)が流派で違うためです。年の盤そのものはどの流派でも同じです。"),
        ("凶方位に行ってしまったらどうすればいいですか?", "通勤や買い物のような毎日の移動は気にしなくてよいとする流派がほとんどです。引っ越しや長い滞在で気になる場合は、その後に吉方位へ出かける、神社で方位除けを受けるといった方法が伝えられています。"),
        ("家族で本命星が違う時は、どの方角に行けばいいですか?", "全員の吉方位が重なる方角を選ぶのが理想とされます。重ならない時は、旅行の目的に一番関わる人(引っ越しなら世帯主など)の吉方位を優先する考え方が一般的です。それぞれの星のページで行き先一覧を出して見比べてください。"),
    ]
    fhtml, fn = finder_html(h) if STAGE.get("exits", True) else ("", 0)
    body = f"""<section class="ct-section"><h2 class="ct-h2">{YEAR}年の年盤と{name}の吉方位</h2>
<p class="ct-caption">地図と同じ向き(上が北)で並べています。◎=吉方位 / ×=凶方位 / ―=どちらでもない</p>
{board_html(h)}
{table_html(h)}</section>
<section class="ct-section"><h2 class="ct-h2">{YEAR}年の月ごとの{name}の吉方位</h2>
<p class="ct-caption">九星気学の月は節入りの日で切り替わります。「年も月も吉」がいちばん強い方位とされ、「月だけ吉」は年の盤では吉でも凶でもない方位のうち、その月の盤で吉になる方位です。年の盤で凶の方位は、月が吉でも出していません。</p>
{month_html(h)}</section>
{travel_months_html(h)}
{mean_html(h)}
{fhtml}
{cities_html(h)}
{family_html(h)}
{HOWTO}
{birth_html(h)}
{char_html(h)}
<section class="ct-section"><h2 class="ct-h2">{name}の生まれ年</h2><div class="ct-body">
<p>{'・'.join(str(b) for b in born)}年生まれ。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星で見ます。</p></div></section>
{RULE}
<section class="ct-section"><h2 class="ct-h2">ほかの本命星の{YEAR}年の吉方位</h2>{others(h)}
<p><a href="kippoui/{YEAR}/">{YEAR}年の吉方位 9つの星の一覧</a></p></section>
{other_year_html(h)}
{faq_html(items)}
<section class="ct-section">{tel_box("faq")}</section>
{data_script(h)}"""
    page(f"kippoui/{YEAR}/{SLUG[h]}.html", f"{name}の{YEAR}年の吉方位は{g}｜月の占い",
         f"{ans}期間は{START}(立春)から{END}まで。年盤の図と8方位ごとの吉凶、月ごとの吉方位に加え、自宅の市区町村から見た吉方位の行き先と評価の高い宿を出せます。",
         f'<span class="tk-nw">{name}の</span><span class="tk-nw">{YEAR}年の吉方位</span>',
         ans, body, [faq_ld(items)],
         f'<a href="kippoui/{YEAR}/">{YEAR}年の吉方位</a> › {name}', hero=hero_html(h))


def common_bad_html():
    r = reasons(5)          # 五黄土星の時は本命殺も五黄殺と同じ所なので、誰にとっても凶の3つだけを取る
    lis = "".join(f"<li><b>{d}</b>: {k}。{KYOU[k]}。</li>" for d in DIRS for k in r[d] if k in ("五黄殺", "暗剣殺", "歳破"))
    return (f'<section class="ct-section"><h2 class="ct-h2">{YEAR}年は誰にとっても凶の方角</h2><p class="ct-body">本命星に関係なく、次の方角は{YEAR}年の年盤で凶とされます。引っ越しや長い滞在の行き先には選ばないのが九星気学の考え方です。</p>'
            f'<ul class="kp-list">{lis}</ul>{tel_box("kyou")}</section>')


def hub_page():
    rows = "".join(
        f'<tr><th scope="row"><a href="kippoui/{YEAR}/{SLUG[h]}.html">{STAR[h]}</a></th><td>{"・".join(d for d in DIRS if d in set(D["good"][str(h)]))}</td>'
        f'<td>{"・".join(str(b) for b in D["born"][str(h)][-4:])}年 ほか</td></tr>' for h in range(1, 10))
    items = [(f"{YEAR}年の吉方位はいつからですか?", f"{START}の立春からです。{END}まで同じ年盤で見ます。"),
             ("本命星はどう決まりますか?", "生まれた年で決まります。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星になります。"),
             ("吉方位の行き先はどう探せばいいですか?", "本命星のページの「あなたの家から見た吉方位の行き先と宿」で、住んでいる市区町村と行く月を選ぶと、吉方位に入る行き先と評価の高い宿が出ます。"),
             ("サイトによって吉方位が違うのはなぜですか?", "方位の幅の取り方(30度・60度か45度か)、真北か磁北か、外す凶方位の種類が流派で違うためです。年の盤そのものはどの流派でも同じです。")]
    body = f"""<section class="ct-section"><h2 class="ct-h2">本命星ごとの{YEAR}年の吉方位</h2>
<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">本命星</th><th scope="col">吉方位</th><th scope="col">生まれ年</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="ct-caption">星の名前を押すと、年盤の図と8方位ごとの吉凶、自宅から見た吉方位の行き先と宿が見られます。</p></section>
{birth_html()}
{hub_examples_html() if STAGE.get("exits", True) else ""}
{month_matrix_html()}
{common_bad_html()}
{HOWTO}
{RULE}
{other_year_html()}
{faq_html(items)}
<section class="ct-section">{tel_box("faq")}</section>
{data_script(0)}"""
    page(f"kippoui/{YEAR}/index.html", f"{YEAR}年の吉方位 一覧(本命星9つ)｜月の占い",
         f"{YEAR}年({KANSHI}・{STAR[D['center']]}中宮)の吉方位を、一白水星から九紫火星まで本命星ごとに一覧にしました。期間は{START}の立春から{END}まで。生まれ年から本命星も確かめられます。",
         f'<span class="tk-nw">{YEAR}年の吉方位</span> <span class="tk-nw">本命星9つの一覧</span>',
         f"{YEAR}年は{STAR[D['center']]}が中央に入る年です。{START}(立春)から{END}までの吉方位を、本命星ごとにまとめました。",
         body, [faq_ld(items)], f"{YEAR}年の吉方位", hero=hero_html(0))


# ---------- 2026-12-09 第2版: 競合の実測(data/research/tsuki_kippoui/competitors_20261209.json)を受けて足した段 ----------
import math
MEAN = {1: "人との交わり・信頼・落ち着き", 2: "家庭・勤勉・物事の土台", 3: "物事の始まり・発展・言葉", 4: "縁・信用・遠くとの取引や結婚の話",
        5: "", 6: "仕事・目上からの引き立て・決断", 7: "お金・楽しみ・会話や恋愛", 8: "変化・受け継ぐこと・住まいや蓄え", 9: "名誉・知恵・美しさ・物事を明らかにすること"}
KYOU = {"五黄殺": "五黄土星が入っている方位。誰にとっても凶とされ、自分から崩れるような災いを招きやすいと言われます",
        "暗剣殺": "五黄殺の向かいの方位。誰にとっても凶とされ、外から思いがけない災いが来やすいと言われます",
        "歳破": "その年の十二支の向かいの方位。誰にとっても凶とされ、話や約束が破れやすいと言われます",
        "本命殺": "自分の星が入っている方位。体調や自分自身に響きやすいとされます",
        "本命的殺": "自分の星の向かいの方位。判断を誤りやすく、思惑が外れやすいとされます"}
STAGE = json.loads((ROOT / "_build/kippoui_stage.json").read_text(encoding="utf-8"))   # 4週・8週の判定で書き換わる(exits=false で宿の段を外す)
ORIGIN_DEFAULT = "131016"          # 東京都千代田区(画面の初期値・JS が無い時の表)
MIN_KM = 100
ORIGINS = json.loads((ROOT / "data/kippoui/origins.json").read_text(encoding="utf-8"))["origins"]
AREAS = json.loads((ROOT / "data/kippoui/areas.json").read_text(encoding="utf-8"))
EDGE30 = [15, 75, 105, 165, 195, 255, 285, 345]


def _months():
    import datetime
    out = []
    for i, r in enumerate(D["months"]):
        end = D["months"][i + 1]["start"] if i + 1 < len(D["months"]) else D["next"] + "T00:00"
        e = datetime.date.fromisoformat(end[:10]) - datetime.timedelta(days=1)
        y = int(r["start"][:4])
        out.append({"m": r["m"], "label": f'{y}年{md(r["start"])}〜{(str(e.year) + "年") if e.year != y else ""}{e.month}月{e.day}日'})
    return out


MONTHS = _months()


def data_script(h):
    d = {"y": YEAR, "h": h, "ys": D["center"], "yb": D["branch"], "origin": ORIGIN_DEFAULT, "months": MONTHS}
    return (f'<script type="application/json" id="kp-data">{json.dumps(d, ensure_ascii=False)}</script>'
            '<script src="js/astro.js" defer></script><script src="js/kyusei.js" defer></script><script src="js/kippoui.js" defer></script>')


def _bearing(a, b):
    R = math.pi / 180
    p1, p2, dl = a["lat"] * R, b["lat"] * R, (b["lng"] - a["lng"]) * R
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def _km(a, b):
    R = math.pi / 180
    dp, dl = (b["lat"] - a["lat"]) * R, (b["lng"] - a["lng"]) * R
    s = math.sin(dp / 2) ** 2 + math.cos(a["lat"] * R) * math.cos(b["lat"] * R) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(s))


def _sector(b, w):
    """kippoui.js の sector と同じ決まり"""
    if w == 45:
        i = int(((b + 22.5) % 360) // 45); rel = (b + 22.5) % 45
        return DIRS[i], min(rel, 45 - rel)
    k = 0
    while k < 8 and b >= EDGE30[k]:
        k += 1
    return DIRS[k % 8], min(min(abs(b - x), 360 - abs(b - x)) for x in EDGE30)


def _yen(n):
    return f"¥{int(n):,}〜" if n else ""


def hotel_li(t, src):
    img = f'<img src="{t["img"]}" alt="" width="56" height="56" loading="lazy">' if t.get("img") else ""
    m = f" ・ 最安 {_yen(t['min'])}" if t.get("min") else ""
    return (f'<li><a href="{t["url"]}" rel="sponsored noopener" target="_blank" data-aff="rakuten_travel" data-src="{src}">{img}'
            f'<span class="kp-h-n">{t["name"]}</span><span class="kp-h-m">評価 {t.get("review") or "—"}({(t.get("reviews") or 0):,}件){m}</span></a></li>')


def static_finder(h):
    """JS が動かない時・検索エンジン向けの初期表示(東京都千代田区から・年盤・30°/60°・真北・100km以上)。画面の初期の結果と同じ"""
    o = next(x for x in ORIGINS if x["c"] == ORIGIN_DEFAULT)
    good = set(D["good"][str(h)])
    rows = []
    for a in AREAS["areas"]:
        b = _bearing(o, a); d, edge = _sector(b, 30); d2, _ = _sector(b, 45); k = _km(o, a)
        if d in good and k >= MIN_KM:
            rows.append({"a": a, "b": b, "km": k, "d": d, "edge": edge, "both": d == d2})
    best = lambda x: (10 if x["both"] else 0) + (5 if x["edge"] >= 3 else 0) + ((x["a"]["top"] or [{}])[0].get("review") or 0)
    out = (f'<div class="kp-find-head"><div><p class="kp-find-sum"><b>東京都千代田区</b>から見た{YEAR}年の年盤の吉方位は<b>{"・".join(d for d in DIRS if d in good)}</b>。'
           f'{MIN_KM}km以上離れた行き先は{len(rows)}地区です。</p><p class="ct-caption">東西南北を30度、ほかを60度で分け、真北で見ています。出発地や月を変えると、下の一覧が入れ替わります。</p></div></div>')
    ndir = len({x["d"] for x in rows})
    for d in DIRS:
        xs = sorted([x for x in rows if x["d"] == d], key=best, reverse=True)
        if not xs:
            continue
        out += f'<h3 class="ct-h3 kp-dir-h">{d}の行き先 <span class="kp-dir-n">{len(xs)}地区</span></h3><ol class="kp-areas">'
        for x in xs[:(5 if ndir > 1 else 8)]:
            a = x["a"]
            pills = ('<span class="ct-pill ct-pill--ok">どちらの幅でも同じ方位</span>' if x["both"] else "") + ('<span class="ct-pill">方位の境目</span>' if x["edge"] < 3 else "")
            out += (f'<li class="kp-area"><div class="kp-area-h"><b>{a["pref"]} {a["name"]}</b><span class="ct-num">{round(x["km"])}km・{round(x["b"])}度</span>{pills}</div>'
                    '<ul class="kp-hotels">' + "".join(hotel_li(t, "static") for t in a["top"] if t.get("url")) + "</ul></li>")
        out += "</ol>"
    return out, len(rows)


CITIES = ["011002", "041009", "141003", "231002", "271004", "341002", "401307"]


def near(o, good, w=30, min_km=MIN_KM):
    rows = []
    for a in AREAS["areas"]:
        b = _bearing(o, a); d, edge = _sector(b, w); d2, _ = _sector(b, 45); k = _km(o, a)
        if d in good and k >= min_km:
            rows.append({"a": a, "b": b, "km": k, "d": d, "edge": edge, "both": d == d2})
    return rows


def family_html(h):
    me = set(D["good"][str(h)])
    tr = ""
    for k in range(1, 10):
        if k == h:
            continue
        com = [d for d in DIRS if d in me and d in set(D["good"][str(k)])]
        tr += f'<tr><th scope="row"><a href="kippoui/{YEAR}/{SLUG[k]}.html">{STAR[k]}</a></th><td>{"・".join(com) or "なし"}</td></tr>'
    return (f'<section class="ct-section"><h2 class="ct-h2">家族や友人と行くなら: {STAR[h]}と吉方位が重なる星</h2>'
            f'<p class="ct-body">一緒に行く人の本命星と{YEAR}年の吉方位が重なる方角を一覧にしました。「なし」の組み合わせは、年の盤では同じ方角を取れません。その場合は月の盤で重なる月を探すか、旅の目的に一番関わる人の方角を優先する考え方があります。</p>'
            f'<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">相手の本命星</th><th scope="col">{STAR[h]}と重なる吉方位</th></tr></thead><tbody>{tr}</tbody></table></div></section>')


def cities_html(h):
    good = set(D["good"][str(h)])
    tr = ""
    for c in CITIES:
        o = next(x for x in ORIGINS if x["c"] == c)
        rows = near(o, good)
        for d in DIRS:
            xs = sorted([x for x in rows if x["d"] == d and x["both"] and x["edge"] >= 3], key=lambda x: x["km"])
            if not xs:
                continue
            ex = "、".join(f'{x["a"]["name"].split("・")[0]}({x["a"]["pref"]}・{round(x["km"])}km)' for x in xs[:3])
            tr += f'<tr><th scope="row">{o["n"]}</th><td>{d}</td><td>{ex}</td></tr>'
    return (f'<section class="ct-section"><h2 class="ct-h2">主な都市から見た{STAR[h]}の{YEAR}年の吉方位の行き先</h2>'
            '<p class="ct-caption">年の盤・100km以上・方位の幅を30度/60度と45度のどちらで分けても同じ方位に入り、境目から3度以上離れた行き先を、近い順に3つまで載せています。海の方角など、陸の行き先がない方位は載っていません。</p>'
            f'<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">出発地</th><th scope="col">方位</th><th scope="col">行き先の例</th></tr></thead><tbody>{tr}</tbody></table></div></section>')


def hub_examples_html():
    o = next(x for x in ORIGINS if x["c"] == ORIGIN_DEFAULT)
    lis = ""
    for h in range(1, 10):
        rows = [x for x in near(o, set(D["good"][str(h)])) if x["both"] and x["edge"] >= 3]
        rows.sort(key=lambda x: -((x["a"]["top"] or [{}])[0].get("review") or 0))
        if not rows:
            continue
        x = rows[0]; t = next((t for t in x["a"]["top"] if t.get("url")), None)
        if not t:
            continue
        lis += (f'<li class="kp-area"><div class="kp-area-h"><b><a href="kippoui/{YEAR}/{SLUG[h]}.html#yukisaki">{STAR[h]}</a></b><span>{x["d"]}・{x["a"]["pref"]} {x["a"]["name"]}</span><span class="ct-num">{round(x["km"])}km</span></div>'
                f'<ul class="kp-hotels">{hotel_li(t, "hub")}</ul></li>')
    return (f'<section class="ct-section"><h2 class="ct-h2">東京から行ける{YEAR}年の吉方位の行き先(星ごとに1つ)</h2>'
            '<p class="kp-pr-note"><span class="ct-pr">PR</span> 宿のリンクは楽天トラベルのアフィリエイトリンクです。宿は評価の高い順で選んでいます。</p>'
            f'<ol class="kp-areas">{lis}</ol><p class="ct-caption">東京都千代田区から・年の盤・100km以上で選んだ例です。住んでいる市区町村や行く月を変えるには、星の名前を押して各ページの行き先一覧を使ってください。</p>'
            f'<p class="ct-note">宿の情報: <a href="https://webservice.rakuten.co.jp/" rel="noopener" target="_blank">Supported by Rakuten Developers</a>(楽天トラベル {AREAS["built"][:10]} 時点)</p></section>')


def finder_html(h):
    res, n = static_finder(h)
    months = "".join(f'<option value="{i}"{" disabled" if past(i) else ""}>{r["label"]}{"(終了)" if past(i) else ""}</option>' for i, r in enumerate(MONTHS))
    pr = ('<p class="kp-pr-note"><span class="ct-pr">PR</span> 宿のリンクは楽天トラベルのアフィリエイトリンクです。予約されると運営者に紹介料が入ります。'
          '宿の並びは評価(レビュー20件以上の平均)の高い順で、紹介料の多い少ないでは決めていません。料金は楽天トラベルの最安の目安で、日付や人数で変わります。</p>')
    return f"""<section class="ct-section" id="yukisaki"><h2 class="ct-h2">あなたの家から見た{STAR[h]}の吉方位の行き先と宿</h2>
<p class="ct-body">吉方位は「自宅から見た方角」で決まります。都道府県庁からではなく、住んでいる市区町村から楽天トラベルの{AREAS["areas_with_hotels"]}地区までの方角と距離を計算し、吉方位に入る行き先と、そこで評価の高い宿を出します。</p>
{pr}
<form id="kp-find" class="kp-find ct-panel" novalidate>
<div class="kp-f-row"><label>都道府県<select id="kp-pref" class="ct-input"><option>東京都</option></select></label>
<label>市区町村<select id="kp-city" class="ct-input"><option value="{ORIGIN_DEFAULT}">千代田区</option></select></label></div>
<div class="kp-f-row"><label>いつ行くか<select id="kp-month" class="ct-input"><option value="-1">{YEAR}年の年盤(引っ越し・長い滞在)</option>{months}</select></label>
<label>距離<select id="kp-min" class="ct-input"><option value="100">100km以上</option><option value="300">300km以上</option><option value="35">35km以上</option><option value="0">近場も含める</option></select></label></div>
<div class="kp-f-row"><label>方位の幅<select id="kp-w" class="ct-input"><option value="30">東西南北30度・ほか60度</option><option value="45">8方位とも45度</option></select></label>
<label class="kp-check"><input type="checkbox" id="kp-mag"> 磁北で見る(地磁気の偏角を入れる)</label></div>
<button type="submit" class="ct-btn ct-btn--primary">この条件で行き先を出す</button>
<p id="kp-status" class="ct-caption" aria-live="polite"></p>
</form>
<div id="kp-result" aria-live="polite" data-kp-in>{res}</div>
<p class="ct-note kp-credit">宿の情報: <a href="https://webservice.rakuten.co.jp/" rel="noopener" target="_blank">Supported by Rakuten Developers</a>(楽天トラベル {AREAS["built"][:10]} 時点)。行き先の位置は地区内の宿の位置の中央値です。月を選ぶと「年の盤で凶ではなく、その月の盤で吉」の方位で探します。</p>
</section>""", n


CHAR = {1: "水の星。人に合わせる柔らかさと、表に出さない芯の強さを持つとされます。人の話をよく聞き、信頼で道を開くタイプと言われます",
        2: "大地の星。面倒見がよく、こつこつ積み上げる努力家とされます。表に立つより支える役で力を出し、時間をかけて実を結ぶと言われます",
        3: "雷の星。思い立ったらすぐ動く行動力と、言葉の明るさを持つとされます。始めるのは得意で、続ける工夫をすると伸びると言われます",
        4: "風の星。人当たりがよく、縁をつなぐのが上手とされます。遠くの人や土地との縁にも恵まれやすく、信用が財産になると言われます",
        5: "九つの星の中心にある星。強い意志と押しの強さを持ち、良くも悪くも周りへの影響が大きいとされます。面倒を引き受ける親分肌と言われます",
        6: "天の星。責任感と向上心が強く、人の上に立つ役が回ってきやすいとされます。妥協が苦手なぶん、任された仕事はやり切ると言われます",
        7: "沢の星。会話と楽しむことが上手で、人を和ませるとされます。お金や食との縁も強く、遊び心が運を呼ぶと言われます",
        8: "山の星。じっくり考えてから動く粘り強さを持つとされます。人生の途中で大きな変化を迎えやすく、蓄えや不動産に縁があると言われます",
        9: "火の星。華やかで頭の回転が速く、美しい物や学びに惹かれるとされます。直感が鋭いぶん、熱しやすく冷めやすいとも言われます"}


def travel_months_html(h):
    """年も月も吉の方位がある月を文で並べる(旅行の時期の目安)"""
    yg, yb = set(D["good"][str(h)]), set(D["bad"][str(h)])
    both, only = [], []
    for i, (r, mo) in enumerate(zip(D["months"], MONTHS)):
        if past(i):
            continue
        mg = [d for d in DIRS if d in set(r["good"][str(h)])]
        b = [d for d in mg if d in yg]
        o = [d for d in mg if d not in yg and d not in yb]
        if b:
            both.append(f"{mo['label']}の{'・'.join(b)}")
        elif o:
            only.append(f"{mo['label'].split('〜')[0]}からの月の{'・'.join(o)}")
    t = (f"<p>{YEAR}年に{STAR[h]}が旅行の時期を選ぶなら、年も月も吉になる月がいちばんの候補です。"
         + (f"{YEAR}年の盤が使えるのは{END}までです。" if ANY_PAST else "")
         + ((("これからの期間で該当するのは" if ANY_PAST else "該当するのは") + "、".join(both) + "です。</p>") if both
            else ("これからの期間には、該当する月がありません。</p>" if ANY_PAST else "該当するのはありません。</p>")))
    if ANY_PAST and not both and OTHER_YEARS:
        ny = min(y for y in OTHER_YEARS if y > YEAR) if any(y > YEAR for y in OTHER_YEARS) else None
        if ny:
            t += f'<p>立春のあとの旅行は、<a href="kippoui/{ny}/{SLUG[h]}.html">{STAR[h]}の{ny}年の吉方位</a>で月ごとの候補を確かめられます。</p>'
    if only:
        t += f"<p>それ以外の月でも、年の盤で凶ではない方位がその月に吉になる時があります({'、'.join(only[:6])}など)。短い旅行や日帰りなら、こうした月を使う考え方もあります。</p>"
    return f'<section class="ct-section"><h2 class="ct-h2">{YEAR}年に{STAR[h]}が旅行に向いた月</h2><div class="ct-body">{t}</div></section>'


def char_html(h):
    return f'<section class="ct-section"><h2 class="ct-h2">{STAR[h]}はどんな星か</h2><div class="ct-body"><p>{CHAR[h]}。九星気学では、生まれ年の星を「本命星」と呼び、その人の性質と方位の吉凶を見る基準にします。</p></div></section>'


def month_matrix_html():
    head = "".join(f'<th scope="col">{STAR[h][:2]}</th>' for h in range(1, 10))
    rows = ""
    yg = {h: set(D["good"][str(h)]) for h in range(1, 10)}
    for i, (r, mo) in enumerate(zip(D["months"], MONTHS)):
        cells = "".join(f'<td>{"・".join(d for d in DIRS if d in set(r["good"][str(h)]) and d in yg[h]) or "―"}</td>' for h in range(1, 10))
        rows += f'<tr{" class=kp-past" if past(i) else ""}><th scope="row">{mo["label"].split("〜")[0]}〜{DONE if past(i) else ""}</th>{cells}</tr>'
    return (f'<section class="ct-section"><h2 class="ct-h2">{YEAR}年の月ごとの吉方位 早見表(年も月も吉)</h2>'
            '<p class="ct-caption">年の盤と月の盤の両方で吉になる方位です。旅行の時期選びの目安に使われます。「―」はその月に両方で吉になる方位が無いことを表します。横にスクロールできます。</p>'
            f'<div class="kp-scroll"><table class="ct-table kp-table kp-matrix"><thead><tr><th scope="col">節入り</th>{head}</tr></thead><tbody>{rows}</tbody></table></div></section>')


def birth_html(h=None):
    return ('<section class="ct-section" id="kp-birth-sec"><h2 class="ct-h2">生年月日から本命星を出す</h2>'
            '<form id="kp-birth" class="kp-birth ct-panel"><label>生年月日<input type="date" id="kp-bd" class="ct-input" min="1920-01-01" max="2030-12-31" required></label>'
            '<button type="submit" class="ct-btn ct-btn--primary">本命星を出す</button></form>'
            '<div id="kp-birth-out" aria-live="polite"></div>'
            '<p class="ct-caption">立春の前(2月3日ごろまで)に生まれた人は前の年の星になります。この境目は毎年の立春の日付で計算しています。入力した日付はどこにも送りません。</p></section>')


def mean_html(h):
    good = [d for d in DIRS if d in set(D["good"][str(h)])]
    rs = reasons(h)
    lis = "".join(f'<li><b>{d}</b>({STAR[D["board"][d]]}が入る): {MEAN[D["board"][d]]}にまつわる運気をもらえる方位とされます。</li>' for d in good)
    bad = "".join(f'<li><b>{d}</b>: {"・".join(rs[d])}。' + "。".join(KYOU[k] for k in rs[d]) + "。</li>" for d in DIRS if rs[d])
    return (f'<section class="ct-section"><h2 class="ct-h2">{YEAR}年の{STAR[h]}の吉方位で期待されること</h2>'
            '<p class="ct-body">九星気学では、その年にその方位へ入っている星の性質を持ち帰ると考えます。</p>'
            f'<ul class="kp-list">{lis}</ul></section>'
            f'<section class="ct-section"><h2 class="ct-h2">{YEAR}年に{STAR[h]}が避けたい方角(凶方位)</h2>'
            '<p class="ct-body">凶方位への引っ越しや長い旅行は避けるのが九星気学の考え方です。通勤や買い物のような毎日の移動は気にしなくてよいとする流派がほとんどです。</p>'
            f'<ul class="kp-list">{bad}</ul>{tel_box("kyou")}</section>')



# ---------- 2026-12-09 第3版: ココナラ電話占い(A8 s00000012624002・掲載サイト 007=tsuki で発行したリンク) ----------
# 置き場: 凶方位の段の終わりと、よくある質問の直後(方角で迷った時の次の一手)。PR 表記+rel=sponsored+site_click(program=coconala_tel)
# A8 の決まり: 広告とわかる表示を最初の画面に置く(夜空の帯の上)・リンクは発行したまま変えない・掲載URLは公開後に提出
# リンク・文言・並びは _build/aff_exit.py と _build/aff_links.js が正(ここに直書きしない)
PHONE_SVG = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.9.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>')


def tel_box(kind):
    """2026-12-09 午後: 出口は aff_exit.py(リンク表 aff_links.js・案件の並び・置き場の学習)に一本化。印の間を apply が描き直す"""
    import aff_exit
    return aff_exit.box(kind, "kippoui")


HOWTO = ('<section class="ct-section"><h2 class="ct-h2">方角の測り方で結果が変わる3つの点</h2><div class="ct-body">'
         '<p><b>1. どこから測るか。</b>ふだん寝起きしている自宅が起点です。都道府県庁や最寄り駅を起点にすると、県境近くに住む人ほど方角がずれます。このページは市区町村の役所の位置から測っています。</p>'
         '<p><b>2. 方位の幅。</b>東西南北を30度・ほかを60度とする分け方と、8方位を45度ずつ分ける分け方があります。境目の近くでは、分け方次第で同じ行き先が別の方位になります。上の行き先一覧で「どちらの幅でも同じ方位」と出た所なら、どちらで見ても同じ結果です。</p>'
         '<p><b>3. 真北か磁北か。</b>地図の上(真北)と方位磁針の指す北(磁北)は、日本では西へ5〜10度ほどずれています。どちらを使うかも流派で分かれるため、行き先一覧では切り替えられるようにしました。</p>'
         '<p>方角は、メルカトル図法の地図に定規で線を引くとずれます。正しいのは自宅を中心にした正距方位図法の地図で、このページの計算もその地図と同じ向き(大圏の向き)で出しています。</p></div></section>'
         '<section class="ct-section"><h2 class="ct-h2">吉方位旅行の決め方</h2><ol class="kp-steps">'
         '<li><b>時期を決める</b>旅行や数日の滞在は月の盤を、引っ越しは年の盤と月の盤の両方を見るのが一般的です。月の盤は節入りの日で切り替わります。</li>'
         '<li><b>方角を確かめる</b>行き先一覧で出発地と月を選ぶと、その月に吉になる方角の地区だけが残ります。</li>'
         '<li><b>距離と日数の目安を決める</b>流派によって目安は違い、100km以上・2泊以上をすすめる考え方もあれば、近場の日帰りでもよいとする考え方もあります。無理のない範囲で選んでください。</li>'
         '<li><b>宿を選ぶ</b>評価の高い宿を地区ごとに3軒まで出しています。気になる宿は楽天トラベルで空室と料金を確かめてください。</li></ol>'
         '<p class="ct-caption">吉方位は九星気学の考え方で、何かを約束するものではありません。体調や予算を優先して、楽しめる旅にしてください。</p></section>')


for h in range(1, 10):
    star_page(h)
hub_page()
(ROOT / "_build" / f"kippoui_{YEAR}.json").write_text(json.dumps(
    {"year": YEAR, "built": TODAY, "start": D["start"], "next": D["next"],
     "months": [{"m": r["m"], "start": r["start"], "center": STAR[r["center"]]} for r in D["months"]],
     "good": {STAR[int(k)]: [d for d in DIRS if d in v] for k, v in D["good"].items()},
     "pages": [f"kippoui/{YEAR}/"] + [f"kippoui/{YEAR}/{SLUG[h]}.html" for h in range(1, 10)]}, ensure_ascii=False, indent=1), encoding="utf-8")
import aff_exit as _ax
_ax.apply()   # 1ページに出口が1か所だけのページ(一覧)は説明を全部書く形に描き直す
print("built", YEAR, 10, "pages")
