#!/usr/bin/env python3
"""吉方位の行き先データ(楽天トラベルの地区)を作り置きする(2026-12-09・骨格案 第2版『行き先のデータ』)。
- 地区一覧: 楽天トラベル GetAreaClass(全国の小地区。細かい地区を持つ小地区は細かい地区ごとに宿を取って1つにまとめる)
- 地区ごとに宿を最大30軒取り、代表位置=宿の位置の中央値、評価の高い宿3軒(名前・評価・件数・最安値・位置・宿番号)を残す
- 出力: data/kippoui/areas.json(画面が読む静的ファイル。鍵は入れない。宿へのリンクは自社の成果リンク hb.afl のみ=公開リンクに必ず載る ID なので秘密ではない)
- 合格: 地区数が一覧と同じ・全地区に位置がある(欠けがあれば非0で終わる)
実行(週1回): bash ~/.openclaw/run_with_env.sh python3 ~/tsuki-uranai/_build/build_areas.py
"""
import json, os, statistics, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kippoui" / "areas.json"
API = "https://openapi.rakuten.co.jp/engine/api/Travel/"
APP = os.environ.get("RAKUTEN_APPLICATION_ID", "")
KEY = os.environ.get("RAKUTEN_ACCESS_KEY", "")
AFF = os.environ.get("RAKUTEN_AFFILIATE_ID", "")   # 自社の成果リンク(hb.afl)を宿ごとに返してもらう(4/4 出口 2026-12-09)
ORIGIN = os.environ.get("RAKUTEN_ORIGIN_URL", "https://clawtechjp.com")
JST = timezone(timedelta(hours=9))


def call(path, **params):
    q = {"applicationId": APP, "accessKey": KEY, "affiliateId": AFF, "format": "json", "formatVersion": 2, **params}
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(q),
                                 headers={"User-Agent": "claw-empire/1.0", "Referer": ORIGIN + "/", "Origin": ORIGIN})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:          # 宿が0軒の地区は 404(not_found)
                return {}
            if e.code == 429 or e.code >= 500:
                time.sleep(3 * (i + 1)); continue
            raise
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"取得できない: {path} {params}")


def hotels(pref, small, detail=None):
    p = {"largeClassCode": "japan", "middleClassCode": pref, "smallClassCode": small, "hits": 30, "datumType": 1}
    if detail:
        p["detailClassCode"] = detail
    d = call("SimpleHotelSearch/20170426", **p)
    out = []
    for h in d.get("hotels", []):
        b = h[0]["hotelBasicInfo"] if isinstance(h, list) else h.get("hotel", [{}])[0].get("hotelBasicInfo", {})
        if not b or not b.get("latitude"):
            continue
        out.append({"no": b.get("hotelNo"), "name": b.get("hotelName"), "lat": round(float(b["latitude"]), 5),
                    "lng": round(float(b["longitude"]), 5), "review": b.get("reviewAverage"),
                    "reviews": b.get("reviewCount") or 0, "min": b.get("hotelMinCharge"),
                    "url": u if (u := b.get("hotelInformationUrl") or "").startswith("https://hb.afl.rakuten.co.jp/") else "",
                    "img": b.get("hotelThumbnailUrl") or ""})
    return out


def main():
    if not (APP and KEY and AFF):
        sys.exit("楽天の鍵・アフィIDが環境に無い(run_with_env.sh 経由で動かす)")
    ac = call("GetAreaClass/20140210")["areaClasses"]["largeClasses"][0]["middleClasses"]
    areas, empty = [], []
    for m in ac:
        for s in m["smallClasses"]:
            ds = s.get("detailClasses") or []
            hs = []
            for d in (ds or [None]):
                hs += hotels(m["middleClassCode"], s["smallClassCode"], d["detailClassCode"] if d else None)
                time.sleep(1.1)
            if not hs:
                empty.append(s["smallClassName"]); continue
            rated = [h for h in hs if h["review"] and h["reviews"] >= 20] or [h for h in hs if h["review"]]
            top = sorted(rated, key=lambda h: (-(h["review"] or 0), -h["reviews"]))[:3]
            areas.append({"pref": m["middleClassName"], "pref_code": m["middleClassCode"], "code": s["smallClassCode"],
                          "name": s["smallClassName"], "lat": round(statistics.median(h["lat"] for h in hs), 4),
                          "lng": round(statistics.median(h["lng"] for h in hs), 4), "n": len(hs), "top": top})
    total = sum(len(m["smallClasses"]) for m in ac)
    prefs = len({a["pref"] for a in areas})
    doc = {"built": datetime.now(JST).isoformat(timespec="minutes"), "source": "楽天トラベル 地区・宿検索",
           "small_classes": total, "areas_with_hotels": len(areas), "prefs": prefs, "empty": empty, "areas": areas}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    bad = [a["name"] for a in areas if not (20 < a["lat"] < 46 and 122 < a["lng"] < 154)]
    nolink = sum(1 for a in areas for h in a["top"] if not h["url"])
    print(f"地区 {total} / 宿のある地区 {len(areas)} / 都道府県 {prefs} / 宿0 {len(empty)} {empty[:10]} / 位置の外れ {bad} / 成果リンク欠け {nolink}")
    if bad or nolink or prefs != 47 or len(areas) + len(empty) != total:
        sys.exit("合格条件を満たさない → 本番のファイルは置き換えない(控え: " + str(tmp) + ")")
    tmp.replace(OUT)
    print("書いた:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
