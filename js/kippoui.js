/* kippoui.js — 吉方位ページの画面の処理(2026-12-09)
 * 1) 生年月日 → 本命星(立春の前に生まれた人は前の年の星。立春は太陽の位置 astro.js で出す)
 * 2) 自宅の市区町村から見た方角で、吉方位に入る行き先(楽天トラベルの地区)と評価の高い宿を出す
 *    方角は大圏の初めの向き(正距方位図法の地図で見る向きと同じ)。磁北は国土地理院の偏角の近似式(2020.0)
 * 3) 宿のリンクの押下を site_click で数える
 * 計算はすべてブラウザの中。入力は送らない。出発地だけ、選んだ時にこの端末へ保存する。
 */
(function () {
  "use strict";
  var K = window.Kyusei, A = window.Astro;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // 0) 画面に入った時の動き(01 フェードアップ・02 盤のマスの時間差)。動きを減らす設定・古いブラウザでは何もしない=最初から完成形
  (function fx() {
    if (!("IntersectionObserver" in window) || (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches)) return;
    var vh = innerHeight;
    var secs = $$("main > .ct-section").filter(function (s) { return s.getBoundingClientRect().top > vh * 0.9; });
    var boards = $$("[data-kp-in]").filter(function (b) { return b.getBoundingClientRect().top > vh * 0.9; });
    $$("[data-kp-in]").forEach(function (b) { if (boards.indexOf(b) < 0) b.classList.add("is-in"); });
    secs.forEach(function (s) { s.classList.add("kp-rv"); });
    document.documentElement.classList.add("kp-fx");
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); e.target.classList.add("is-in"); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    secs.concat(boards).forEach(function (el) { io.observe(el); });
  })();
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var D = (function () { try { return JSON.parse($("#kp-data").textContent); } catch (e) { return null; } })();
  var DIRS = ["北", "北東", "東", "南東", "南", "南西", "西", "北西"];
  var SLUG = ["", "ippaku-suisei", "jikoku-dosei", "sanpeki-mokusei", "shiroku-mokusei", "goou-dosei", "roppaku-kinsei", "shichiseki-kinsei", "happaku-dosei", "kyushi-kasei"];
  var STORE = "tsuki_kp_origin_v1";
  function track(name, p) { try { window.gtag && gtag("event", name, p); } catch (e) {} }

  /* 宿のリンク(静的に置いた物も、あとで描いた物も) */
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a[data-aff]");
    if (!a) return;
    track("site_click", { program: a.getAttribute("data-aff"), src: a.getAttribute("data-src") || "", page: location.pathname, transport_type: "beacon" });
    /* 2026-12-09: 案件ごとの数を GA4 の既定の linkId で数える(段の判定 kippoui_stage_gate が tk_prog_rakuten_travel を読む)。出口の札は aff.js が別に送る */
    if (!a.closest(".tk-exit")) track("cta_click", { link_id: "tk_prog_" + a.getAttribute("data-aff"), transport_type: "beacon" });
  });

  /* ---------- 1) 本命星 ---------- */
  function risshun(y) {
    var a = Date.UTC(y, 1, 2), b = Date.UTC(y, 1, 6);
    var f = function (t) { return ((A.sunLon(new Date(t)) - 315 + 540) % 360) - 180; };
    for (var i = 0; i < 40; i++) { var m = (a + b) / 2; if (f(m) >= 0) b = m; else a = m; }
    return new Date(b + 9 * 3600000);                     // 日本時間の日時(UTC の値として持つ)
  }
  var bf = $("#kp-birth");
  if (bf && K && A) {
    bf.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var out = $("#kp-birth-out"), v = ($("#kp-bd").value || "").split("-").map(Number);
      if (v.length !== 3 || !(v[0] > 1900 && v[0] < 2100)) { out.innerHTML = "<p>生年月日を入れてください。</p>"; return; }
      var r = risshun(v[0]), rd = r.getUTCDate(), before = v[1] < 2 || (v[1] === 2 && v[2] < rd);
      var y = before ? v[0] - 1 : v[0], h = K.yearStar(y);
      var note = before ? "立春(" + v[0] + "年2月" + rd + "日)より前の生まれなので、" + y + "年の星で見ます。" :
        (v[1] === 2 && v[2] === rd ? "立春の当日生まれです。生まれた時刻が立春の時刻(" + r.getUTCHours() + "時" + String(r.getUTCMinutes()).padStart(2, "0") + "分)より前なら、前の年の" + K.STAR[K.yearStar(v[0] - 1)] + "になります。" : "");
      var link = D ? "kippoui/" + D.y + "/" + SLUG[h] + ".html" : "";
      var here = D && D.h === h;
      out.innerHTML = '<p class="kp-born-res">あなたの本命星は <b>' + K.STAR[h] + "</b> です。" + esc(note) + "</p>" +
        (link && !here ? '<p><a class="ct-btn ct-btn--primary" href="' + link + '">' + K.STAR[h] + "の" + D.y + "年の吉方位を見る</a></p>" : (here ? "<p>このページがあなたの星のページです。</p>" : ""));
      track("tool_use", { tool: "kippoui_birth" });
    });
  }

  /* ---------- 2) 行き先と宿 ---------- */
  var F = $("#kp-find");
  if (!F || !D || !K) return;
  var R = Math.PI / 180, origins = null, areas = null, loading = null;

  function bearing(a, b) {
    var p1 = a.lat * R, p2 = b.lat * R, dl = (b.lng - a.lng) * R;
    var y = Math.sin(dl) * Math.cos(p2), x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
    return (Math.atan2(y, x) / R + 360) % 360;
  }
  function km(a, b) {
    var dp = (b.lat - a.lat) * R, dl = (b.lng - a.lng) * R;
    var s = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(a.lat * R) * Math.cos(b.lat * R) * Math.sin(dl / 2) * Math.sin(dl / 2);
    return 6371 * 2 * Math.asin(Math.sqrt(s));
  }
  // 磁北の偏角(西偏・度)。国土地理院 2020.0 の近似式
  function decl(o) {
    var dp = o.lat - 37, dl = o.lng - 138;
    return (7 * 60 + 40.585 + 18.462 * dp - 6.761 * dl - 0.961 * dp * dp - 0.855 * dp * dl - 0.240 * dl * dl) / 60;
  }
  // 方位の幅: w=45 は8方位を45度ずつ / w=30 は東西南北30度・ほか60度
  var EDGE30 = [15, 75, 105, 165, 195, 255, 285, 345];
  function sector(b, w) {
    if (w === 45) {
      var i = Math.floor(((b + 22.5) % 360) / 45), rel = (b + 22.5) % 45;
      return { d: DIRS[i], edge: Math.min(rel, 45 - rel) };
    }
    var k = 0; while (k < 8 && b >= EDGE30[k]) k++;
    var d = DIRS[k % 8], e = 360;
    EDGE30.forEach(function (x) { var t = Math.abs(b - x); e = Math.min(e, t, 360 - t); });
    return { d: d, edge: e };
  }
  function goodSet(monthIdx) {
    var y = K.lucky(D.h, D.ys, D.yb);
    if (monthIdx < 0) return { good: y.good, label: D.y + "年の年盤" };
    var mo = D.months[monthIdx], m = K.lucky(D.h, K.monthCenter(D.ys, mo.m), K.monthBranch(mo.m)), g = new Set();
    m.good.forEach(function (d) { if (!y.bad.has(d)) g.add(d); });
    return { good: g, both: y.good, label: mo.label };
  }

  function load() {
    if (loading) return loading;
    $("#kp-status").textContent = "行き先のデータを読み込んでいます…";
    loading = Promise.all([fetch("data/kippoui/origins.json").then(function (r) { return r.json(); }),
      fetch("data/kippoui/areas.json").then(function (r) { return r.json(); })]).then(function (v) {
      origins = v[0].origins; areas = v[1].areas;
      var pf = $("#kp-pref"), seen = {};
      pf.innerHTML = origins.filter(function (o) { if (seen[o.p]) return false; seen[o.p] = 1; return true; })
        .map(function (o) { return "<option>" + esc(o.p) + "</option>"; }).join("");
      var saved = null; try { saved = localStorage.getItem(STORE); } catch (e) {}
      var start = origins.filter(function (o) { return o.c === (saved || D.origin); })[0] || origins.filter(function (o) { return o.c === D.origin; })[0];
      pf.value = start.p; cities(start.c);
      $("#kp-status").textContent = "";
      F.classList.add("is-ready");
    }).catch(function () { $("#kp-status").textContent = "データを読み込めませんでした。通信の状態を確かめて、もう一度開いてください。"; loading = null; });
    return loading;
  }
  function cities(sel) {
    var p = $("#kp-pref").value, cs = $("#kp-city");
    cs.innerHTML = origins.filter(function (o) { return o.p === p; }).map(function (o) { return '<option value="' + o.c + '">' + esc(o.n) + "</option>"; }).join("");
    if (sel) cs.value = sel;
  }

  function compass(o, w, good, rows, mag) {
    // 上が北。半径は距離の平方根(近い所もつぶれないように)。最大 1,600km
    var C = 150, Rr = 130, max = Math.sqrt(1600), parts = [];
    var edges = w === 45 ? [22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5] : EDGE30;
    for (var i = 0; i < 8; i++) {
      var a0 = edges[(i + 7) % 8], a1 = edges[i], d = DIRS[i];
      if (a1 < a0) a1 += 360;
      var p0 = [C + Rr * Math.sin(a0 * R), C - Rr * Math.cos(a0 * R)], p1 = [C + Rr * Math.sin(a1 * R), C - Rr * Math.cos(a1 * R)];
      parts.push('<path d="M' + C + " " + C + "L" + p0[0].toFixed(1) + " " + p0[1].toFixed(1) + "A" + Rr + " " + Rr + " 0 " + (a1 - a0 > 180 ? 1 : 0) + " 1 " + p1[0].toFixed(1) + " " + p1[1].toFixed(1) + 'Z" class="' + (good.has(d) ? "kp-sec kp-sec--good" : "kp-sec") + '" style="--i:' + i + '"/>');
      var am = (a0 + a1) / 2, tx = C + (Rr + 12) * Math.sin(am * R), ty = C - (Rr + 12) * Math.cos(am * R) + 4;
      parts.push('<text x="' + tx.toFixed(1) + '" y="' + ty.toFixed(1) + '" class="kp-cmp-t">' + d + "</text>");
    }
    [400, 1000].forEach(function (r) { parts.push('<circle cx="' + C + '" cy="' + C + '" r="' + (Rr * Math.sqrt(r) / max).toFixed(1) + '" class="kp-ring"/><text x="' + (C + 3) + '" y="' + (C - Rr * Math.sqrt(r) / max - 3).toFixed(1) + '" class="kp-cmp-s">' + r + "km</text>"); });
    // 行き先の点: 家に近い順に現れる(吉の点は 0.45 秒から 1.1 秒まで・それ以外は薄く先に出す)
    var okRank = rows.filter(function (x) { return x.ok; }).sort(function (p, q) { return p.km - q.km; });
    var rank = new Map(); okRank.forEach(function (x, i) { rank.set(x, i); });
    var step = okRank.length > 1 ? Math.min(40, 650 / (okRank.length - 1)) : 0;
    rows.forEach(function (x) {
      var r = Rr * Math.min(Math.sqrt(x.km), max) / max, b = x.b * R;
      var dl = x.ok ? Math.round(450 + rank.get(x) * step) : Math.round(200 + Math.min(x.km, 1600) / 8);
      parts.push('<circle cx="' + (C + r * Math.sin(b)).toFixed(1) + '" cy="' + (C - r * Math.cos(b)).toFixed(1) + '" r="' + (x.ok ? 3.2 : 1.6) + '" class="' + (x.ok ? "kp-dot kp-dot--ok" : "kp-dot") + '" style="--d:' + dl + '"/>');
    });
    parts.push('<circle cx="' + C + '" cy="' + C + '" r="4" class="kp-home-wave"/><circle cx="' + C + '" cy="' + C + '" r="4" class="kp-home"/>');
    return '<svg viewBox="-10 -10 320 320" class="kp-compass" role="img" aria-label="' + esc(o.p + o.n) + "から見た方位と行き先(" + (mag ? "磁北" : "真北") + "・金色の範囲が吉方位)" + '">' + parts.join("") + "</svg>";
  }

  function yen(n) { return n ? "¥" + Number(n).toLocaleString("ja-JP") + "〜" : ""; }
  function hotelLi(t, src) {
    return '<li><a href="' + esc(t.url) + '" rel="sponsored noopener" target="_blank" data-aff="rakuten_travel" data-src="' + src + '">' +
      (t.img ? '<img src="' + esc(t.img) + '" alt="" width="56" height="56" loading="lazy">' : "") +
      '<span class="kp-h-n">' + esc(t.name) + '</span><span class="kp-h-m">評価 ' + (t.review || "—") + "(" + (t.reviews || 0).toLocaleString("ja-JP") + "件)" + (t.min ? " ・ 最安 " + yen(t.min) : "") + "</span></a></li>";
  }

  function run() {
    var c = $("#kp-city").value, o = origins.filter(function (x) { return x.c === c; })[0]; if (!o) return;
    var w = +$("#kp-w").value, mag = $("#kp-mag").checked, min = +$("#kp-min").value, mi = +$("#kp-month").value;
    var G = goodSet(mi), dc = mag ? decl(o) : 0, other = w === 45 ? 30 : 45;
    var rows = areas.map(function (a) {
      var b = (bearing(o, a) + dc + 360) % 360, s = sector(b, w), s2 = sector(b, other), k = km(o, a);
      return { a: a, b: b, km: k, d: s.d, edge: s.edge, ok: G.good.has(s.d) && k >= min && k >= 10, both: s.d === s2.d };
    });
    var hit = rows.filter(function (x) { return x.ok; });
    var by = {};
    hit.forEach(function (x) { (by[x.d] = by[x.d] || []).push(x); });
    var best = function (x) { return (x.both ? 1 : 0) * 10 + (x.edge >= 3 ? 1 : 0) * 5 + ((x.a.top[0] || {}).review || 0); };
    var html = '<div class="kp-find-head">' + compass(o, w, G.good, rows, mag) + '<div><p class="kp-find-sum"><b>' + esc(o.p + o.n) + "</b>から見た" + esc(G.label) + "の吉方位は<b>" +
      (DIRS.filter(function (d) { return G.good.has(d); }).join("・") || "ありません") + "</b>。" + (min ? min + "km以上" : "10km以上") + "離れた行き先は<b class=\"ct-num\" data-ct-count=\"" + hit.length + "\" data-ct-dur=\"700\">" + hit.length + "</b>地区です。</p>" +
      '<p class="ct-caption">' + (w === 45 ? "8方位を45度ずつで分けています。" : "東西南北を30度、ほかを60度で分けています。") + (mag ? "磁北で見ています(この場所の偏角は西へ約" + dc.toFixed(1) + "度)。" : "真北で見ています。") +
      "「どちらの幅でも同じ方位」の印は、30度・60度で分けても45度で分けても同じ方位に入る行き先です。</p></div></div>";
    if (!hit.length) html += '<p class="ct-callout">この条件では行き先が見つかりませんでした。距離の条件を下げるか、別の月を選んでください。海に向いた方角では陸の行き先がないこともあります。</p>';
    DIRS.forEach(function (d) {
      var xs = (by[d] || []).sort(function (p, q) { return best(q) - best(p); });
      if (!xs.length) return;
      html += '<h3 class="ct-h3 kp-dir-h">' + d + "の行き先 <span class=\"kp-dir-n\">" + xs.length + "地区</span></h3><ol class=\"kp-areas\">";
      xs.forEach(function (x, i) {
        html += '<li class="kp-area' + (i >= 3 ? " kp-more" : "") + '"' + (i >= 3 ? " hidden" : "") + '><div class="kp-area-h"><b>' + esc(x.a.pref + " " + x.a.name) + '</b><span class="ct-num">' + Math.round(x.km) + "km・" + Math.round(x.b) + "度</span>" +
          (x.both ? '<span class="ct-pill ct-pill--ok">どちらの幅でも同じ方位</span>' : "") + (x.edge < 3 ? '<span class="ct-pill">方位の境目</span>' : "") + "</div>" +
          '<ul class="kp-hotels">' + x.a.top.filter(function (t) { return t.url; }).map(function (t) { return hotelLi(t, "finder"); }).join("") + "</ul></li>";
      });
      html += "</ol>" + (xs.length > 3 ? '<button type="button" class="ct-btn ct-btn--ghost kp-more-btn">' + d + "の残り" + (xs.length - 3) + "地区を見る</button>" : "");
    });
    $("#kp-result").innerHTML = html;
    try { window.CT && CT.count($("#kp-result")); } catch (e) {}
    $$(".kp-area", $("#kp-result")).forEach(function (li) { li.classList.add("ct-card--lift"); });
    track("tool_use", { tool: "kippoui_finder" });
  }

  $("#kp-result").addEventListener("click", function (ev) {
    var b = ev.target.closest(".kp-more-btn"); if (!b) return;
    var ol = b.previousElementSibling; $$(".kp-more", ol).forEach(function (li) { li.hidden = false; }); b.remove();
  });
  F.addEventListener("submit", function (ev) { ev.preventDefault(); load().then(run); });
  F.addEventListener("focusin", function () { load(); }, { once: true });
  $("#kp-pref").addEventListener("change", function () { if (origins) cities(); });
  $("#kp-city").addEventListener("change", function () { try { localStorage.setItem(STORE, this.value); } catch (e) {} });
  ["#kp-w", "#kp-mag", "#kp-min", "#kp-month"].forEach(function (s) { $(s).addEventListener("change", function () { if (areas) run(); }); });
  // 保存した出発地があれば、近づいた時に読んで描き直す
  var saved = null; try { saved = localStorage.getItem(STORE); } catch (e) {}
  if (saved && saved !== D.origin && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); load().then(run); } }, { rootMargin: "400px" });
    io.observe(F);
  }
})();
