import { C as e, F as t, R as n, _ as r, ft as i, h as a, v as o } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import "./usePageScroll-LtKp46lw.js";
// src/components/ListToolbar.vue?vue&type=script&setup=true&lang.ts
var s = { class: "ui-list-toolbar__main" }, c = {
	key: 0,
	class: "ui-list-toolbar__actions"
}, l = /* @__PURE__ */ e({
	__name: "ListToolbar",
	props: { filtered: { type: Boolean } },
	setup(e) {
		return (l, u) => (t(), o("div", { class: i(["ui-list-toolbar", { "is-filtered": e.filtered }]) }, [a("div", s, [n(l.$slots, "default")]), l.$slots.actions ? (t(), o("div", c, [n(l.$slots, "actions")])) : r("", !0)], 2));
	}
});
export { l as t };
