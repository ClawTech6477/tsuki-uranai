/* kyusei.js — 九星気学 年盤・月盤の吉方位(試作 docs/specs/research/kippoui_kyusei_proto.py の移植)
 * 計算は全部ブラウザ内。入力は送信しない。
 * 照合: 2026年の年の吉方位9つが公開の暦(2996.info)と9/9一致した試作のロジックをそのまま移植
 */
(function (g) {
  "use strict";
  var STAR = ["", "一白水星", "二黒土星", "三碧木星", "四緑木星", "五黄土星", "六白金星", "七赤金星", "八白土星", "九紫火星"];
  var ELEM = { 1: "水", 2: "土", 3: "木", 4: "木", 5: "土", 6: "金", 7: "金", 8: "土", 9: "火" };
  var GEN = { "木": "火", "火": "土", "土": "金", "金": "水", "水": "木" };
  var ORDER = ["中", "北西", "西", "北東", "南", "北", "南西", "東", "南東"];
  var OPP = { "北": "南", "南": "北", "東": "西", "西": "東", "北東": "南西", "南西": "北東", "北西": "南東", "南東": "北西" };
  var BRANCHES = "子丑寅卯辰巳午未申酉戌亥";
  var BRANCH_DIR = { "子": "北", "丑": "北東", "寅": "北東", "卯": "東", "辰": "南東", "巳": "南東", "午": "南", "未": "南西", "申": "南西", "酉": "西", "戌": "北西", "亥": "北西" };
  // 寅月の中宮: 年の九星ごと(試作pyの辞書そのまま。子午卯酉年=8, 寅申巳亥年=2, 辰戌丑未年=5 の整理と一致)
  var MONTH_FIRST = { 1: 8, 4: 8, 7: 8, 3: 5, 6: 5, 9: 5, 2: 2, 5: 2, 8: 2 };

  function mod(a, b) { return ((a % b) + b) % b; }

  function board(center) {
    var b = {};
    for (var i = 0; i < 9; i++) b[ORDER[i]] = mod(center - 1 + i, 9) + 1;
    return b;
  }
  function yearStar(y) { var v = mod(11 - mod(y, 9), 9); return v || 9; }
  function yearBranch(y) { return BRANCHES[mod(y - 4, 12)]; }
  // m = 節月(2=寅月…12=子月,1=丑月。1月は前年の星で引く)
  function monthCenter(ystar, m) {
    var first = MONTH_FIRST[ystar];
    var k = mod(m - 2, 12);
    return mod(first - 1 - k, 9) + 1;
  }
  function monthBranch(m) { return BRANCHES[mod(m, 12)]; }

  // 戻り値: { good: Set<方位>, bad: Set<方位> }
  function lucky(honmei, center, haBranch) {
    var b = board(center), pos = {}, k;
    for (k in b) pos[b[k]] = k;
    var bad = new Set();
    if (pos[5] !== "中") { bad.add(pos[5]); bad.add(OPP[pos[5]]); }
    bad.add(OPP[BRANCH_DIR[haBranch]]);
    if (pos[honmei] !== "中") { bad.add(pos[honmei]); bad.add(OPP[pos[honmei]]); }
    var e = ELEM[honmei];
    var good = new Set([e, GEN[e]]);
    for (k in GEN) if (GEN[k] === e) good.add(k);
    var out = new Set();
    for (var s = 1; s <= 9; s++) {
      if (s === 5 || s === honmei) continue;
      if (good.has(ELEM[s]) && pos[s] !== "中" && !bad.has(pos[s])) out.add(pos[s]);
    }
    return { good: out, bad: bad };
  }

  g.Kyusei = {
    STAR: STAR, board: board, yearStar: yearStar, yearBranch: yearBranch,
    monthCenter: monthCenter, monthBranch: monthBranch, lucky: lucky
  };
})(typeof window !== "undefined" ? window : globalThis);
