/* 月の占い: 占いサービスへの出口(_build/aff_exit.py が組み立て)の計測と表示(2026-12-09)
   - 表示(画面に半分入った): cta_view を 案件(link_id=a8mat の案件部分)と 置き場(link_id=tk_slot_<slot>)の2つで送る
   - 押した: cta_click を同じ2つ + site_click{program,src,page}
   a8_link_sync.sync_ctr_w が案件の並び、aff_exit.py learn が置き場の出す/止めるを、この数字で毎日変える
   - 結果の直後の出口(data-aff-after-result)は、診断の結果が出た時だけ出す */
(function () {
  "use strict";
  function send(n, p) { try { window.gtag && gtag("event", n, p); } catch (e) {} }
  var seen = typeof WeakSet === "function" ? new WeakSet() : null;
  var io = ("IntersectionObserver" in window) ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      var box = e.target, a = box.querySelector("a[data-lid]");
      if (a) { send("cta_view", { link_id: a.getAttribute("data-lid") }); send("cta_view", { link_id: "tk_slot_" + box.getAttribute("data-slot") }); }
      io.unobserve(box);
    });
  }, { threshold: 0.5 }) : null;
  function watch(box) { if (io && !box.hidden && (!seen || !seen.has(box))) { if (seen) seen.add(box); io.observe(box); } }
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest(".tk-exit a[data-aff]");
    if (!a) return;
    var slot = a.getAttribute("data-slot") || "";
    send("cta_click", { link_id: a.getAttribute("data-lid"), transport_type: "beacon" });
    send("cta_click", { link_id: "tk_slot_" + slot, transport_type: "beacon" });
    if (!document.querySelector('script[src*="kippoui.js"]')) send("site_click", { program: a.getAttribute("data-aff"), src: slot, page: location.pathname, transport_type: "beacon" });
  }, true);
  function init() {
    var boxes = [].slice.call(document.querySelectorAll(".tk-exit"));
    boxes.forEach(watch);
    var later = boxes.filter(function (b) { return b.hasAttribute("data-aff-after-result"); });
    if (!later.length) return;
    var res = document.querySelector(".tk-result");
    if (!res || !("MutationObserver" in window)) return;
    var mo = new MutationObserver(function () {
      if (!res.hidden && res.textContent.trim()) { later.forEach(function (b) { b.hidden = false; watch(b); }); }
    });
    mo.observe(res, { attributes: true, attributeFilter: ["hidden"], childList: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
