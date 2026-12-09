#!/usr/bin/env python3
"""吉方位の出発地(市区町村の位置)を作る(2026-12-09・骨格案 第2版『出発地』)。
- 一覧の正: 総務省「全国地方公共団体コード」(団体の表+政令指定都市の区の表)
- 位置: Wikidata の座標(P625・全国地方公共団体コード P429 で突き合わせ)。Wikidata は CC0 で商用可・出典表示の義務なし(ページには出典を書く)
  国土数値情報の市区町村役場(P34)は「非商用」なので使わない(2026-12-09 一覧ページで確認)
- 出力: data/kippoui/origins.json  [{"c":コード,"p":都道府県,"n":名前,"lat","lng"}]
- 合格: 総務省の一覧の全件に位置がある(欠けは名前を出して非0で終わる)
実行(年1回・合併があった時): ~/.openclaw/venv/bin/python3 ~/tsuki-uranai/_build/build_origins.py
"""
import csv, io, json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kippoui" / "origins.json"
SOUMU_PAGE = "https://www.soumu.go.jp/denshijiti/code.html"
UA = {"User-Agent": "claw-empire-sitebuild/1.0"}
SPARQL = """SELECT ?code ?coord WHERE { ?item wdt:P429 ?code ; wdt:P625 ?coord .
 FILTER NOT EXISTS { ?item wdt:P576 ?end } }"""


def get(url, **kw):
    req = urllib.request.Request(url, headers={**UA, **kw})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def soumu():
    page = get(SOUMU_PAGE).decode("utf-8", "ignore")
    href = re.search(r'href="(/main_content/\d+\.xlsx)"', page).group(1)
    wb = openpyxl.load_workbook(io.BytesIO(get("https://www.soumu.go.jp" + href)), read_only=True)
    out = {}
    for ws in wb.worksheets[:2]:
        for row in list(ws.iter_rows(values_only=True))[1:]:
            code, pref, name = row[0], row[1], row[2]
            if code and name and re.fullmatch(r"\d{6}", str(code)):
                out[str(code)] = (pref, name)
    return out, href


def wikidata():
    """取った表は _build/cache/wikidata_p429.csv に控える(Wikidata は混むと1分1回に絞る。取れない時は控えを使う)"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": SPARQL})
    cache = ROOT / "_build" / "cache" / "wikidata_p429.csv"
    try:
        text = get(url, Accept="text/csv").decode("utf-8")
        cache.parent.mkdir(exist_ok=True); cache.write_text(text, encoding="utf-8")
    except urllib.error.HTTPError as e:
        if not cache.exists():
            raise
        print(f"Wikidata {e.code} → 控え {cache} を使う")
        text = cache.read_text(encoding="utf-8")
    pos = {}
    for r in csv.DictReader(io.StringIO(text)):
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r["coord"])
        if m and r["code"] not in pos:
            pos[r["code"]] = (round(float(m.group(2)), 4), round(float(m.group(1)), 4))
    return pos


def main():
    names, href = soumu()
    pos = wikidata()
    rows, miss = [], []
    for code, (pref, name) in sorted(names.items()):
        p = pos.get(code)
        if not p or not (20 < p[0] < 46 and 122 < p[1] < 154):
            miss.append(f"{pref}{name}({code})"); continue
        rows.append({"c": code, "p": pref, "n": name, "lat": p[0], "lng": p[1]})
    print(f"総務省の一覧 {len(names)}(表 {href})/ 位置あり {len(rows)} / 欠け {len(miss)} {miss[:20]}")
    if miss:
        sys.exit("位置の欠けがある → 書かない")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"source": "総務省 全国地方公共団体コード / 位置 Wikidata(CC0)", "n": len(rows),
                               "origins": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("書いた:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
