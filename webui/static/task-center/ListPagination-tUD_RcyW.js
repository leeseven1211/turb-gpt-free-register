import { C as e, F as t, L as n, U as r, _ as i, d as a, ft as o, h as s, ht as c, l, m as u, nt as d, o as f, q as p, t as m, v as h, x as g } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as _ } from "./usePageScroll-LtKp46lw.js";
// src/components/ListPagination.vue?vue&type=script&setup=true&lang.ts
var v = ["aria-label", "aria-busy"], y = { class: "list-pagination__layout" }, b = { class: "list-pagination__controls" }, x = { class: "list-pagination__pages" }, S = ["disabled"], C = [
	"aria-label",
	"aria-current",
	"disabled",
	"onClick"
], w = {
	key: 1,
	class: "list-pagination__ellipsis",
	"aria-hidden": "true"
}, T = {
	class: "list-pagination__mobile-page",
	"aria-live": "polite"
}, E = ["disabled"], D = [
	"aria-invalid",
	"title",
	"disabled"
], O = ["disabled"], k = { class: "list-pagination__meta" }, A = {
	class: "list-pagination__range",
	"aria-live": "polite"
}, j = { key: 0 }, M = { class: "list-pagination__size" }, N = ["value", "disabled"], P = ["value"], F = {
	key: 0,
	class: "list-pagination__error",
	role: "alert"
}, I = /*#__PURE__*/ m(/* @__PURE__ */ e({
	__name: "ListPagination",
	props: {
		page: {},
		size: {},
		total: {},
		pages: {},
		busy: {
			type: Boolean,
			default: !1
		},
		compact: { type: Boolean },
		label: { default: "列表分页" },
		pageSizes: { default: () => [
			20,
			50,
			100
		] }
	},
	emits: ["update:page", "update:size"],
	setup(e, { emit: m }) {
		let I = e, L = m, { pager: R } = _(() => `${I.page}:${I.size}`), z = u(() => Math.max(0, Math.floor(I.total) || 0)), B = u(() => Math.max(1, Math.floor(I.size) || 1)), V = u(() => Math.max(1, Math.floor(I.pages || Math.ceil(z.value / B.value)) || 1)), H = u(() => Math.min(V.value, Math.max(1, Math.floor(I.page) || 1))), U = u(() => z.value ? Math.min(z.value, (H.value - 1) * B.value + 1) : 0), W = u(() => Math.min(z.value, H.value * B.value)), G = u(() => [.../* @__PURE__ */ new Set([...I.pageSizes, B.value])].filter((e) => Number.isInteger(e) && e > 0).sort((e, t) => e - t)), K = d(String(H.value)), q = d(!1);
		r([H, V], () => {
			K.value = String(H.value), q.value = !1;
		});
		let J = u(() => {
			let e = V.value;
			return e <= 7 ? Array.from({ length: e }, (e, t) => t + 1) : H.value <= 4 ? [
				1,
				2,
				3,
				4,
				5,
				"after",
				e
			] : H.value >= e - 3 ? [
				1,
				"before",
				e - 4,
				e - 3,
				e - 2,
				e - 1,
				e
			] : [
				1,
				"before",
				H.value - 1,
				H.value,
				H.value + 1,
				"after",
				e
			];
		});
		function Y(e) {
			if (I.busy || !z.value) return;
			let t = Math.min(V.value, Math.max(1, e));
			K.value = String(t), q.value = !1, t !== H.value && L("update:page", t);
		}
		function X() {
			if (I.busy || !z.value) return;
			let e = Number(K.value.trim());
			!/^\d+$/.test(K.value.trim()) || !Number.isSafeInteger(e) ? q.value = !0 : Y(e);
		}
		function Z(e) {
			if (I.busy) return;
			let t = Number(e.target.value);
			G.value.includes(t) && t !== B.value && (L("update:page", 1), L("update:size", t));
		}
		return (r, u) => (t(), h("nav", {
			ref_key: "pager",
			ref: R,
			class: o(["tc-pagination list-pagination", { "list-pagination--compact": e.compact }]),
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [s("div", y, [
			s("div", b, [s("div", x, [
				s("button", {
					type: "button",
					class: "list-pagination__button list-pagination__previous",
					disabled: e.busy || !z.value || H.value <= 1,
					onClick: u[0] ||= (e) => Y(H.value - 1)
				}, " 上一页 ", 8, S),
				(t(!0), h(a, null, n(J.value, (n) => (t(), h(a, { key: n }, [typeof n == "number" ? (t(), h("button", {
					key: 0,
					type: "button",
					class: o(["list-pagination__button list-pagination__number", { "is-current": n === H.value }]),
					"aria-label": `第 ${n} 页`,
					"aria-current": n === H.value ? "page" : void 0,
					disabled: e.busy || !z.value || n === H.value,
					onClick: (e) => Y(n)
				}, c(n), 11, C)) : (t(), h("span", w, "…"))], 64))), 128)),
				s("span", T, c(H.value) + " / " + c(V.value), 1),
				s("button", {
					type: "button",
					class: "list-pagination__button list-pagination__next",
					disabled: e.busy || !z.value || H.value >= V.value,
					onClick: u[1] ||= (e) => Y(H.value + 1)
				}, " 下一页 ", 8, E)
			]), s("form", {
				class: "list-pagination__jump",
				novalidate: "",
				onSubmit: l(X, ["prevent"])
			}, [s("label", null, [
				u[4] ||= g("跳至 ", -1),
				p(s("input", {
					"onUpdate:modelValue": u[2] ||= (e) => K.value = e,
					"aria-label": "跳转页码",
					"aria-invalid": q.value || void 0,
					title: `输入 1 至 ${V.value} 的整数页码`,
					type: "text",
					inputmode: "numeric",
					pattern: "[0-9]*",
					autocomplete: "off",
					disabled: e.busy || !z.value || V.value <= 1,
					onInput: u[3] ||= (e) => q.value = !1
				}, null, 40, D), [[f, K.value]]),
				u[5] ||= g(" 页", -1)
			]), s("button", {
				class: "list-pagination__button",
				type: "submit",
				disabled: e.busy || !z.value || V.value <= 1
			}, " 跳转 ", 8, O)], 32)]),
			s("div", k, [s("span", A, [z.value ? (t(), h("span", j, c(U.value.toLocaleString()) + "–" + c(W.value.toLocaleString()) + " / ", 1)) : i("", !0), g("共 " + c(z.value.toLocaleString()) + " 条", 1)]), s("label", M, [u[6] ||= g("每页 ", -1), s("select", {
				"aria-label": "每页条数",
				value: B.value,
				disabled: e.busy,
				onChange: Z
			}, [(t(!0), h(a, null, n(G.value, (e) => (t(), h("option", {
				key: e,
				value: e
			}, c(e) + " 条", 9, P))), 128))], 40, N)])]),
			q.value ? (t(), h("span", F, "请输入整数页码")) : i("", !0)
		])], 10, v));
	}
}), [["__scopeId", "data-v-224ffce4"]]);
export { I as t };
