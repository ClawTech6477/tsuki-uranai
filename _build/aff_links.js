/* 月の占い(A8 掲載サイト 007)の電話占い・占いサービスの出口のリンク表。ページは _build/aff_exit.py がこの表から組み立てる。
   - 承認されたら a8_link_sync(sync_extra_sites)が "#..." を 007 で発行したリンクに書き換える
   - 終了・解除の知らせで a8_end_guard が "#終了:sID" に書き換える(=その出口は全ページから消え、次の案件が繰り上がる)
   - どちらの後も a8_sites.json の post_build(aff_exit.py apply)が全ページの出口を描き直してから push する
   並び: 実効EPC(A8 の 1クリックあたり×確定率・EFF_EPC)× クリック率の倍率(CTR_W。a8_link_sync.sync_ctr_w が毎日 GA4 から書く)
   案件の選び方の記録: data/research/tsuki_kippoui/fortune_exit_20261209.json */
const AFFILIATE_URLS = {
  madia: "#madia", // s00000027461001
  sera: "#sera", // s00000022005002
  kizuna: "#kizuna", // s00000017482001
  coconala_tel: "https://px.a8.net/svt/ejp?a8mat=4BGGBB+3O6DPE+2PEO+BZO4J", // s00000012624002
};

/* 実効EPC(円・2026-12-04 A8 の実測 EPC×確定率)。a8_link_sync が提携済みの実測で書き換える */
const EFF_EPC = {
  madia: 120.8,
  sera: 91.5,
  kizuna: 23.7,
  coconala_tel: 13.4,
};

/* ct-aff-loop: 案件ごとのクリック率の倍率(a8mat の案件部分 → 倍率。データが無ければ1) */
var CTR_W = {
  "3O6DPE+2PEO": 1.0,
};
