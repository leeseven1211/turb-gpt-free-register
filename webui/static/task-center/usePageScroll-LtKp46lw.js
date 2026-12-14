import { C as e, F as t, R as n, U as r, _ as i, ft as a, h as o, ht as s, nt as c, v as l } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/components/TableState.vue?vue&type=script&setup=true&lang.ts
var u = { class: "ui-table__state-row" }, d = ["colspan"], f = ["role"], p = {
	key: 0,
	class: "ui-spinner",
	"aria-hidden": "true"
}, m = { key: 1 }, h = /* @__PURE__ */ e({
	__name: "TableState",
	props: {
		colspan: {},
		loading: {
			type: Boolean,
			default: !1
		},
		error: {
			type: [String, Boolean],
			default: ""
		},
		title: { default: "没有匹配的记录" },
		text: { default: "" },
		loadingTitle: { default: "正在加载…" },
		loadingText: { default: "" },
		errorTitle: { default: "加载失败" },
		retryLabel: { default: "" }
	},
	emits: ["retry"],
	setup(e, { emit: r }) {
		let c = e, h = r, g = () => !c.loading && !!c.error;
		return (r, c) => (t(), l("tr", u, [o("td", { colspan: e.colspan }, [o("div", {
			class: a(["ui-table-state", { "is-error": g() }]),
			role: g() ? "alert" : "status"
		}, [
			e.loading ? (t(), l("span", p)) : i("", !0),
			o("strong", null, s(e.loading ? e.loadingTitle : g() ? e.errorTitle : e.title), 1),
			(e.loading ? e.loadingText : g() ? typeof e.error == "string" && e.error.trim() : e.text) ? (t(), l("p", m, s(e.loading ? e.loadingText : g() ? e.error : e.text), 1)) : i("", !0),
			g() && e.retryLabel ? (t(), l("button", {
				key: 2,
				type: "button",
				class: "ui-button",
				onClick: c[0] ||= (e) => h("retry")
			}, s(e.retryLabel), 1)) : i("", !0),
			n(r.$slots, "default")
		], 10, f)], 8, d)]));
	}
});
// src/shared/usePageScroll.ts
function g(e) {
	let t = c();
	function n() {
		let e = t.value;
		if (!e) return;
		let n = _(e);
		if (n && (n.scrollTop = 0, n.getBoundingClientRect().top < 0 || n.closest("[data-list-outer]")?.scrollTop)) {
			let e = n.closest("[data-list-outer]");
			e && e.scrollHeight > e.clientHeight ? e.scrollTop = 0 : n.getBoundingClientRect().top < 0 && n.scrollIntoView?.({
				block: "start",
				inline: "nearest"
			});
		}
	}
	return e && r(e, n, { flush: "post" }), {
		pager: t,
		toStart: n
	};
}
function _(e) {
	for (let t = e.previousElementSibling; t && !t.matches("nav.list-pagination, nav.cursor-pagination"); t = t.previousElementSibling) {
		if (t.matches("[data-list-scroll], .ui-table-scroll")) return t;
		let e = t.querySelector("[data-list-scroll], .ui-table-scroll");
		if (e) return e;
	}
}
export { h as n, g as t };
