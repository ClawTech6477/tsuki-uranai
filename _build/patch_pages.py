#!/usr/bin/env python3
"""公開中の HTML(トップ・月星座・相性・数秘)に、出口の印・月相の飾り・aff.js を差し込む(2026-12-09)。
build.py は公開中より古い(LLMO の質問欄・吉方位の節・題名は後から HTML に直接入った)ので、組み直さずにここで足す。何度流しても同じ結果。"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_build"))
import aff_exit  # noqa: E402
from build import phases_html  # noqa: E402  (build.py は import だけでは組み直さないよう __main__ で守る)

PAGES = {"index.html": ("index", None), "tsuki.html": ("tsuki", "moon-result"), "aisho.html": ("aisho", "aisho-result"), "suuhi.html": ("suuhi", "suuhi-result")}


def patch(f: Path, page: str, rid):
    s = f.read_text(encoding="utf-8")
    o = s
    if 'class="tk-phases"' not in s:
        s = s.replace('<h1 class="ct-h1">', phases_html() + '<h1 class="ct-h1">', 1)
    if rid and "<!--aff:result:" not in s:
        s = re.sub(r'(<div id="' + rid + r'"[^>]*></div>)', lambda m: m.group(1) + "\n" + aff_exit.box("result", page), s, count=1)
    if "<!--aff:end:" not in s:
        # よくある質問(サイト本体の tk-faq)の節の直後
        m = re.search(r'<section class="ct-section tk-faq">.*?</section>', s, re.S)
        if m:
            s = s[:m.end()] + '\n<section class="ct-section">' + aff_exit.box("end", page) + "</section>" + s[m.end():]
    if "js/aff.js" not in s:
        s = s.replace('<script defer src="js/site.js"></script>', '<script defer src="js/site.js"></script><script defer src="js/aff.js"></script>', 1)
    if s != o:
        f.write_text(s, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    ch = [n for n, (p, r) in PAGES.items() if patch(ROOT / n, p, r)]
    ch += aff_exit.apply()
    print("patched", ch)
