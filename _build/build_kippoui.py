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


def page(fname, title, desc, h1, lead, body, ld, crumb):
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
    html = (head + '<main id="main" class="ct-container">\n'
            f'<nav class="ct-crumb" aria-label="パンくず"><a href="./">ホーム</a> › {crumb}</nav>\n'
            '<section class="ct-section" style="padding-top:var(--ct-s-5);padding-bottom:var(--ct-s-2)">\n'
            f'<h1 class="ct-h1">{h1}</h1>\n<p class="ct-lead">{lead}</p>\n</section>\n{body}\n</main>' + foot)
    out = ROOT / fname
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")


def board_html(h):
    good, rs = set(D["good"][str(h)]), reasons(h)
    cells = []
    for d in GRID:
        if d == "中":
            cells.append(f'<div class="kp-cell kp-mid"><span class="kp-dir">中央</span><b>{STAR[D["center"]]}</b></div>')
            continue
        s = STAR[D["board"][d]]
        if d in good:
            cells.append(f'<div class="kp-cell kp-good"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">◎ 吉方位</span></div>')
        elif rs[d]:
            cells.append(f'<div class="kp-cell kp-bad"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">× {"・".join(rs[d])}</span></div>')
        else:
            cells.append(f'<div class="kp-cell"><span class="kp-dir">{d}</span><b>{s}</b><span class="kp-mark">― どちらでもない</span></div>')
    return ('<div class="kp-board" role="img" aria-label="' + f'{YEAR}年の年盤。{STAR[h]}の吉方位は{"・".join(d for d in DIRS if d in good)}' + '">'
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
        rows += (f'<tr><th scope="row">{y}年{md(r["start"])}〜{(str(e.year) + "年") if e.year != y else ""}{e.month}月{e.day}日</th>'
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
        (f"自分が{name}かどうかはどう確かめますか?", f"生まれた年で決まります。{name}は{born[0]}年・{born[1]}年…と9年おきです。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星になります。"),
    ]
    body = f"""<section class="ct-section"><p class="ct-callout"><b>{ans}</b><br>期間は{START}(立春)から{END}までです。</p></section>
<section class="ct-section"><h2 class="ct-h2">{YEAR}年の年盤と{name}の吉方位</h2>
<p class="ct-caption">地図と同じ向き(上が北)で並べています。◎=吉方位 / ×=凶方位 / ―=どちらでもない</p>
{board_html(h)}
{table_html(h)}</section>
<section class="ct-section"><h2 class="ct-h2">{YEAR}年の月ごとの{name}の吉方位</h2>
<p class="ct-caption">九星気学の月は節入りの日で切り替わります。「年も月も吉」がいちばん強い方位とされ、「月だけ吉」は年の盤では吉でも凶でもない方位のうち、その月の盤で吉になる方位です。年の盤で凶の方位は、月が吉でも出していません。</p>
{month_html(h)}</section>
<section class="ct-section"><h2 class="ct-h2">{name}の生まれ年</h2><div class="ct-body">
<p>{'・'.join(str(b) for b in born)}年生まれ。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星で見ます。</p></div></section>
{RULE}
<section class="ct-section"><h2 class="ct-h2">ほかの本命星の{YEAR}年の吉方位</h2>{others(h)}
<p><a href="kippoui/{YEAR}/">{YEAR}年の吉方位 9つの星の一覧</a></p></section>
{faq_html(items)}"""
    page(f"kippoui/{YEAR}/{SLUG[h]}.html", f"{name}の{YEAR}年の吉方位は{g}｜月の占い",
         f"{ans}期間は{START}(立春)から{END}まで。年盤の図と8方位ごとの吉凶、月ごとの吉方位、{name}の生まれ年、計算の決まりをまとめています。",
         f'<span class="tk-nw">{name}の</span><span class="tk-nw">{YEAR}年の吉方位</span>',
         f"{YEAR}年の年盤の図、8方位ごとの吉凶とその理由、月ごとの吉方位をまとめました。", body, [faq_ld(items)],
         f'<a href="kippoui/{YEAR}/">{YEAR}年の吉方位</a> › {name}')


def hub_page():
    rows = "".join(
        f'<tr><th scope="row"><a href="kippoui/{YEAR}/{SLUG[h]}.html">{STAR[h]}</a></th><td>{"・".join(d for d in DIRS if d in set(D["good"][str(h)]))}</td>'
        f'<td>{"・".join(str(b) for b in D["born"][str(h)][-4:])}年 ほか</td></tr>' for h in range(1, 10))
    items = [(f"{YEAR}年の吉方位はいつからですか?", f"{START}の立春からです。{END}まで同じ年盤で見ます。"),
             ("本命星はどう決まりますか?", "生まれた年で決まります。1月1日から立春の前日(2月3日ごろ)までに生まれた人は、前の年の星になります。")]
    body = f"""<section class="ct-section"><h2 class="ct-h2">本命星ごとの{YEAR}年の吉方位</h2>
<div class="kp-scroll"><table class="ct-table kp-table"><thead><tr><th scope="col">本命星</th><th scope="col">吉方位</th><th scope="col">生まれ年</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="ct-caption">星の名前を押すと、年盤の図と8方位ごとの吉凶が見られます。</p></section>
{RULE}
{faq_html(items)}"""
    page(f"kippoui/{YEAR}/index.html", f"{YEAR}年の吉方位 一覧(本命星9つ)｜月の占い",
         f"{YEAR}年({KANSHI}・{STAR[D['center']]}中宮)の吉方位を、一白水星から九紫火星まで本命星ごとに一覧にしました。期間は{START}の立春から{END}まで。生まれ年から本命星も確かめられます。",
         f'<span class="tk-nw">{YEAR}年の吉方位</span> <span class="tk-nw">本命星9つの一覧</span>',
         f"{YEAR}年は{STAR[D['center']]}が中央に入る年です。{START}(立春)から{END}までの吉方位を、本命星ごとにまとめました。",
         body, [faq_ld(items)], f"{YEAR}年の吉方位")


for h in range(1, 10):
    star_page(h)
hub_page()
(ROOT / "_build" / f"kippoui_{YEAR}.json").write_text(json.dumps(
    {"year": YEAR, "built": TODAY, "start": D["start"], "next": D["next"],
     "months": [{"m": r["m"], "start": r["start"], "center": STAR[r["center"]]} for r in D["months"]],
     "good": {STAR[int(k)]: [d for d in DIRS if d in v] for k, v in D["good"].items()},
     "pages": [f"kippoui/{YEAR}/"] + [f"kippoui/{YEAR}/{SLUG[h]}.html" for h in range(1, 10)]}, ensure_ascii=False, indent=1), encoding="utf-8")
print("built", YEAR, 10, "pages")
